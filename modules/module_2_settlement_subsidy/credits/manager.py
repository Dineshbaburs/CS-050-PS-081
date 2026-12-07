"""Non-cash credit note ledger manager enforcing BR-06, BR-12, EC-08, and EC-12."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import (
    ZERO,
    ZERO_CURRENCY,
    EngineConfig,
    quantize_currency,
    require_resolved_policy,
)
from shared.exceptions import ConfigurationError, ValidationError
from shared.models import AnnualSettlementRecord, CreditLedgerState, MonthlyBillRecord
from shared.validators import require_non_empty_id
from modules.module_2_settlement_subsidy.credits.repository import CreditTranche, CreditsRepository


def _parse_settlement_start_year(settlement_year: str) -> int:
    try:
        start_str = settlement_year.split("-", 1)[0]
        return int(start_str)
    except (AttributeError, ValueError) as exc:
        raise ValidationError(
            f"Invalid settlement_year format '{settlement_year}'. Expected 'YYYY-YYYY'.",
            code="INVALID_SETTLEMENT_YEAR",
        ) from exc


@dataclass(frozen=True)
class PreparedBillCreditOffset:
    """Validated, pre-commit credit offset result for a single MonthlyBillRecord."""

    bill: MonthlyBillRecord
    credit_offset_rs: Decimal
    bill_principal_after_credit_rs: Decimal
    ledger_state: CreditLedgerState
    remaining_tranches: tuple[CreditTranche, ...]
    primary_settlement_id: str | None


class CreditsManager:
    """Manages non-cash credit issuance, rollover, and principal-only bill offsets."""

    def __init__(self, config: EngineConfig) -> None:
        self._config = config
        self._repo = CreditsRepository()

    def _quantize(self, amount: Decimal) -> Decimal:
        return quantize_currency(
            amount,
            places=self._config.precision.currency_decimal_places,
            rounding_mode=self._config.precision.rounding_mode,
        )

    def _ensure_non_cash_enabled(self) -> None:
        if not self._config.settlement.credit_note_non_cash:
            raise ConfigurationError(
                "PS-081 BR-06 forbids cash conversion of settlement credit notes.",
                code="INVALID_NON_CASH_SETTLEMENT_CONFIG",
            )

    def deposit_settlement_credit(
        self,
        settlement: AnnualSettlementRecord,
        *,
        billing_year: int,
        billing_month: int,
    ) -> CreditLedgerState | None:
        """Deposit positive March settlement credit as a non-cash tranche; omit zero (EC-07)."""
        self._ensure_non_cash_enabled()
        if not settlement.is_non_cash:
            raise ValidationError(
                "Settlement credit deposit must be marked is_non_cash=True.",
                code="NON_CASH_VIOLATION",
            )
        if not settlement.credit_note_issued or settlement.credit_note_amount_rs <= ZERO:
            return None

        opening = self._quantize(self._repo.get_balance(settlement.consumer_id))
        added = self._quantize(settlement.credit_note_amount_rs)
        closing = self._quantize(opening + added)
        start_year = _parse_settlement_start_year(settlement.settlement_year)

        self._repo.add_tranche(
            settlement.consumer_id,
            CreditTranche(
                settlement_id=settlement.settlement_id,
                origin_settlement_year=settlement.settlement_year,
                origin_start_year=start_year,
                remaining_rs=added,
            ),
        )
        state = CreditLedgerState(
            consumer_id=settlement.consumer_id,
            billing_year=billing_year,
            billing_month=billing_month,
            opening_credit_rs=opening,
            credit_added_rs=added,
            credit_applied_to_bill_rs=self._quantize(ZERO_CURRENCY),
            closing_credit_rs=closing,
            source_settlement_ids=(settlement.settlement_id,),
        )
        return self._repo.append_ledger_state(state)

    def prepare_bill_offset(self, bill: MonthlyBillRecord) -> PreparedBillCreditOffset:
        """Compute non-cash credit offset against bill principal ONLY (never mutates state)."""
        self._ensure_non_cash_enabled()
        self._repo.ensure_bill_not_offset(bill.bill_id)

        bill_start_year = _parse_settlement_start_year(bill.settlement_year)
        existing_tranches = self._repo.get_tranches(bill.consumer_id)

        eligible_tranches: list[CreditTranche] = []
        retained_future_or_inactive: list[CreditTranche] = []

        for tranche in existing_tranches:
            if tranche.remaining_rs <= ZERO_CURRENCY:
                continue
            # March Y..Y+1 settlement offsets Y+1..Y+2 onward, never retroactive/same-year bills.
            if bill_start_year < tranche.origin_start_year + 1:
                retained_future_or_inactive.append(tranche)
                continue
            if bill_start_year >= tranche.origin_start_year + 2:
                allow_multi_year = require_resolved_policy(
                    self._config.settlement.multi_year_credit_rollover,
                    "UQ-12",
                    "whether unused credit note balances carry forward beyond one settlement year",
                )
                if not allow_multi_year:
                    # Expired older tranche cannot carry into settlement years beyond +1.
                    continue
            eligible_tranches.append(tranche)

        eligible_opening = self._quantize(
            sum((t.remaining_rs for t in eligible_tranches), ZERO_CURRENCY)
        )
        remaining_to_offset = self._quantize(min(eligible_opening, bill.gross_bill_rs))
        applied_total = remaining_to_offset
        principal_after_credit = self._quantize(bill.gross_bill_rs - applied_total)

        updated_tranches: list[CreditTranche] = list(retained_future_or_inactive)
        used_ids: list[str] = []

        for tranche in eligible_tranches:
            if remaining_to_offset <= ZERO_CURRENCY:
                updated_tranches.append(tranche)
                continue
            deduct = min(tranche.remaining_rs, remaining_to_offset)
            leftover = self._quantize(tranche.remaining_rs - deduct)
            remaining_to_offset = self._quantize(remaining_to_offset - deduct)
            if deduct > ZERO_CURRENCY:
                used_ids.append(tranche.settlement_id)
            if leftover > ZERO_CURRENCY:
                updated_tranches.append(
                    CreditTranche(
                        settlement_id=tranche.settlement_id,
                        origin_settlement_year=tranche.origin_settlement_year,
                        origin_start_year=tranche.origin_start_year,
                        remaining_rs=leftover,
                    )
                )

        # Total opening/closing balance across all non-expired retained tranches for the consumer.
        opening_total = self._quantize(
            sum((t.remaining_rs for t in eligible_tranches), ZERO_CURRENCY)
            + sum((t.remaining_rs for t in retained_future_or_inactive), ZERO_CURRENCY)
        )
        closing_total = self._quantize(opening_total - applied_total)

        ledger_state = CreditLedgerState(
            consumer_id=bill.consumer_id,
            billing_year=bill.billing_year,
            billing_month=bill.billing_month,
            opening_credit_rs=opening_total,
            credit_added_rs=self._quantize(ZERO_CURRENCY),
            credit_applied_to_bill_rs=applied_total,
            closing_credit_rs=closing_total,
            source_settlement_ids=tuple(used_ids),
        )
        primary_settlement_id = used_ids[-1] if used_ids else None
        return PreparedBillCreditOffset(
            bill=bill,
            credit_offset_rs=applied_total,
            bill_principal_after_credit_rs=principal_after_credit,
            ledger_state=ledger_state,
            remaining_tranches=tuple(updated_tranches),
            primary_settlement_id=primary_settlement_id,
        )

    def commit_bill_offset(self, prepared: PreparedBillCreditOffset) -> CreditLedgerState:
        """Persist a prepared credit offset transaction."""
        self._repo.ensure_bill_not_offset(prepared.bill.bill_id)
        self._repo.replace_tranches(
            prepared.bill.consumer_id,
            list(prepared.remaining_tranches),
        )
        return self._repo.append_ledger_state(
            prepared.ledger_state,
            bill_id=prepared.bill.bill_id,
        )

    def has_bill_offset(self, bill_id: str) -> bool:
        return self._repo.has_bill_offset(bill_id)

    def get_balance(self, consumer_id: str) -> Decimal:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._quantize(self._repo.get_balance(cid))

    def get_history(self, consumer_id: str) -> tuple[CreditLedgerState, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.get_history(cid)

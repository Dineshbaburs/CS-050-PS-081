"""Annual settlement workflow manager (BR-06, EC-07)."""

from __future__ import annotations

from datetime import date

from shared.config import EngineConfig
from shared.exceptions import ConfigurationError
from shared.models import AnnualSettlementRecord, MonthlyBillRecord, make_settlement_id
from shared.validators import require_non_empty_id
from modules.module_2_settlement_subsidy.annual_settlement.calculator import calculate_march_settlement
from modules.module_2_settlement_subsidy.annual_settlement.repository import AnnualSettlementRepository
from modules.module_2_settlement_subsidy.boundary_validator import validate_incoming_march_bill


class AnnualSettlementManager:
    """Validates March MonthlyBillRecords, prevents duplicates, and prepares settlements."""

    def __init__(self, config: EngineConfig) -> None:
        self._config = config
        self._repo = AnnualSettlementRepository()

    def prepare_settlement(
        self,
        bill: MonthlyBillRecord,
        settlement_date: date | None = None,
    ) -> AnnualSettlementRecord:
        """Validate inputs and construct AnnualSettlementRecord without mutating repositories."""
        if not self._config.settlement.credit_note_non_cash:
            raise ConfigurationError(
                "PS-081 BR-06 requires credit_note_non_cash=True (cash payouts are prohibited).",
                code="INVALID_NON_CASH_SETTLEMENT_CONFIG",
            )

        valid_bill, resolved_date = validate_incoming_march_bill(bill, self._config, settlement_date)
        self._repo.ensure_not_settled(valid_bill.consumer_id, valid_bill.settlement_year)

        calc = calculate_march_settlement(
            march_bank_kwh=valid_bill.closing_bank_kwh,
            config=self._config,
        )
        return AnnualSettlementRecord(
            settlement_id=make_settlement_id(valid_bill.consumer_id, valid_bill.settlement_year),
            consumer_id=valid_bill.consumer_id,
            settlement_year=valid_bill.settlement_year,
            march_bank_kwh=calc.march_bank_kwh,
            feed_in_tariff_rate_rs=calc.feed_in_tariff_rate_rs,
            credit_note_amount_rs=calc.credit_note_amount_rs,
            credit_note_issued=calc.credit_note_issued,
            bank_reset_confirmed=True,
            is_non_cash=self._config.settlement.credit_note_non_cash,
            settlement_date=resolved_date,
        )

    def commit_settlement(self, record: AnnualSettlementRecord) -> AnnualSettlementRecord:
        """Persist a prepared AnnualSettlementRecord."""
        return self._repo.save(record)

    def get_settlement(self, consumer_id: str, settlement_year: str) -> AnnualSettlementRecord:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        s_year = require_non_empty_id(settlement_year, "settlement_year")
        return self._repo.get(cid, s_year)

    def get_history(self, consumer_id: str) -> tuple[AnnualSettlementRecord, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.history(cid)

    def latest_settlement_id(self, consumer_id: str) -> str | None:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.latest_settlement_id(cid)

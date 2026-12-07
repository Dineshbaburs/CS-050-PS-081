"""Public facade for Module 2 (Annual Settlement, Subsidy and Payment Engine)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Sequence

from shared.config import EngineConfig, load_engine_config
from shared.models import (
    AnnualSettlementRecord,
    ConsumerRecord,
    CreditLedgerState,
    InspectionEventInput,
    MonthlyBillRecord,
    PaymentAdjustmentRecord,
    PaymentInput,
    SolarInstallationRecord,
    SubsidyRecord,
)
from shared.validators import require_non_empty_id
from modules.module_2_settlement_subsidy.annual_settlement import AnnualSettlementManager
from modules.module_2_settlement_subsidy.boundary_validator import validate_incoming_bill
from modules.module_2_settlement_subsidy.credits import CreditsManager
from modules.module_2_settlement_subsidy.payments import PaymentsManager
from modules.module_2_settlement_subsidy.reports import (
    format_annual_credit_note,
    format_consumer_settlement_summary,
    format_subsidy_disbursement_schedule,
)
from modules.module_2_settlement_subsidy.subsidy import SubsidyManager


class Module2SettlementSubsidyEngine:
    """Independent, stateful orchestrator implementing SettlementSubsidyProtocol."""

    def __init__(
        self,
        config: EngineConfig | None = None,
        *,
        scheme_effective_year: int | None = None,
    ) -> None:
        self._config = config if config is not None else load_engine_config()
        self._settlements = AnnualSettlementManager(self._config)
        self._credits = CreditsManager(self._config)
        self._subsidies = SubsidyManager(
            self._config,
            scheme_effective_year=scheme_effective_year,
        )
        self._payments = PaymentsManager(self._config)

    @property
    def config(self) -> EngineConfig:
        return self._config

    def evaluate_subsidy(
        self,
        consumer: ConsumerRecord,
        installation: SolarInstallationRecord | None,
        inspection: InspectionEventInput | None = None,
    ) -> SubsidyRecord:
        return self._subsidies.evaluate_subsidy(consumer, installation, inspection)

    def apply_bill_credit_offset(
        self, bill: MonthlyBillRecord
    ) -> tuple[PaymentAdjustmentRecord, CreditLedgerState]:
        valid_bill = validate_incoming_bill(bill, self._config)
        prepared_offset = self._credits.prepare_bill_offset(valid_bill)
        ledger_state = self._credits.commit_bill_offset(prepared_offset)
        adjustment = self._payments.create_initial_offset_adjustment(
            prepared_offset=prepared_offset,
            fallback_settlement_id=self._settlements.latest_settlement_id(valid_bill.consumer_id),
        )
        return adjustment, ledger_state

    def record_payment(
        self, bill: MonthlyBillRecord, payment: PaymentInput
    ) -> PaymentAdjustmentRecord:
        valid_bill = validate_incoming_bill(bill, self._config)
        existing = self._payments.get_by_bill_id(valid_bill.bill_id)
        pending_offset = None
        if existing is None and not self._credits.has_bill_offset(valid_bill.bill_id):
            pending_offset = self._credits.prepare_bill_offset(valid_bill)

        prepared_tx = self._payments.prepare_payment(
            bill=valid_bill,
            payment=payment,
            pending_offset=pending_offset,
            fallback_settlement_id=self._settlements.latest_settlement_id(valid_bill.consumer_id),
        )
        # Commit atomically only after payment validation and BR-11 interest checks pass.
        if prepared_tx.pending_credit_offset is not None:
            self._credits.commit_bill_offset(prepared_tx.pending_credit_offset)
        return self._payments.commit_payment(prepared_tx)

    def process_march_settlement(
        self,
        bill: MonthlyBillRecord,
        settlement_date: date | None = None,
    ) -> AnnualSettlementRecord:
        prepared = self._settlements.prepare_settlement(bill, settlement_date=settlement_date)
        settlement = self._settlements.commit_settlement(prepared)
        self._credits.deposit_settlement_credit(
            settlement,
            billing_year=bill.billing_year,
            billing_month=bill.billing_month,
        )
        return settlement

    def get_settlement(self, consumer_id: str, settlement_year: str) -> AnnualSettlementRecord:
        return self._settlements.get_settlement(consumer_id, settlement_year)

    def get_settlement_history(self, consumer_id: str) -> tuple[AnnualSettlementRecord, ...]:
        return self._settlements.get_history(consumer_id)

    def get_subsidy_record(self, installation_id: str) -> SubsidyRecord:
        return self._subsidies.get_by_installation(installation_id)

    def get_consumer_subsidy_records(self, consumer_id: str) -> tuple[SubsidyRecord, ...]:
        return self._subsidies.get_by_consumer(consumer_id)

    def get_credit_balance(self, consumer_id: str) -> Decimal:
        return self._credits.get_balance(consumer_id)

    def get_credit_history(self, consumer_id: str) -> tuple[CreditLedgerState, ...]:
        return self._credits.get_history(consumer_id)

    def get_payment_history(self, consumer_id: str) -> tuple[PaymentAdjustmentRecord, ...]:
        return self._payments.get_history(consumer_id)

    def format_credit_note_report(self, settlement: AnnualSettlementRecord) -> str | None:
        return format_annual_credit_note(
            settlement,
            currency_places=self._config.precision.currency_decimal_places,
        )

    def format_subsidy_schedule_report(self, records: Sequence[SubsidyRecord]) -> str:
        return format_subsidy_disbursement_schedule(
            records,
            currency_places=self._config.precision.currency_decimal_places,
            rounding_mode=self._config.precision.rounding_mode,
        )

    def format_settlement_summary_report(self, consumer_id: str) -> str:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return format_consumer_settlement_summary(
            consumer_id=cid,
            settlements=self.get_settlement_history(cid),
            credit_balance_rs=self.get_credit_balance(cid),
            credit_history=self.get_credit_history(cid),
            payments=self.get_payment_history(cid),
            currency_places=self._config.precision.currency_decimal_places,
            rounding_mode=self._config.precision.rounding_mode,
        )

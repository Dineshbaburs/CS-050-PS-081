"""Protocol interface for Module 2 (Annual Settlement, Subsidy and Payment Engine)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Protocol, Sequence, runtime_checkable

from shared.models.inputs import InspectionEventInput, PaymentInput
from shared.models.records import (
    AnnualSettlementRecord,
    ConsumerRecord,
    CreditLedgerState,
    MonthlyBillRecord,
    PaymentAdjustmentRecord,
    SolarInstallationRecord,
    SubsidyRecord,
)


@runtime_checkable
class SettlementSubsidyProtocol(Protocol):
    """Public contract implemented by modules/module_2_settlement_subsidy/."""

    def evaluate_subsidy(
        self,
        consumer: ConsumerRecord,
        installation: SolarInstallationRecord | None,
        inspection: InspectionEventInput | None = None,
    ) -> SubsidyRecord:
        """Evaluate capital subsidy eligibility, 90-day inspection window, and tranche schedule."""
        ...

    def apply_bill_credit_offset(
        self, bill: MonthlyBillRecord
    ) -> tuple[PaymentAdjustmentRecord, CreditLedgerState]:
        """Idempotently offset a MonthlyBillRecord principal using available non-cash credits."""
        ...

    def record_payment(
        self, bill: MonthlyBillRecord, payment: PaymentInput
    ) -> PaymentAdjustmentRecord:
        """Record payment, evaluate 15-day grace, and apply late simple interest excl. duty/credits."""
        ...

    def process_march_settlement(
        self,
        bill: MonthlyBillRecord,
        settlement_date: date | None = None,
    ) -> AnnualSettlementRecord:
        """Settle March closing banked units at feed-in tariff and issue non-cash credit note."""
        ...

    def get_settlement(self, consumer_id: str, settlement_year: str) -> AnnualSettlementRecord:
        """Retrieve an annual settlement record or raise EntityNotFoundError."""
        ...

    def get_settlement_history(self, consumer_id: str) -> tuple[AnnualSettlementRecord, ...]:
        """Return all annual settlements recorded for a consumer."""
        ...

    def get_subsidy_record(self, installation_id: str) -> SubsidyRecord:
        """Retrieve subsidy record for an installation or raise EntityNotFoundError."""
        ...

    def get_credit_balance(self, consumer_id: str) -> Decimal:
        """Return consumer's unexhausted non-cash credit note balance in Rs."""
        ...

    def get_credit_history(self, consumer_id: str) -> tuple[CreditLedgerState, ...]:
        """Return chronological credit ledger states for a consumer."""
        ...

    def get_payment_history(self, consumer_id: str) -> tuple[PaymentAdjustmentRecord, ...]:
        """Return chronological payment adjustment history for a consumer."""
        ...

    def format_credit_note_report(self, settlement: AnnualSettlementRecord) -> str | None:
        """Format printable Annual Settlement Credit Note, or None when suppressed (EC-07)."""
        ...

    def format_subsidy_schedule_report(self, records: Sequence[SubsidyRecord]) -> str:
        """Format official Subsidy Disbursement Schedule report."""
        ...

    def format_settlement_summary_report(self, consumer_id: str) -> str:
        """Format consumer payment & credit note summary with verified Decimal totals."""
        ...

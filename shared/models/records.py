"""Frozen domain & cross-module integration DTOs matching docs/data-dictionary.md and docs/integration-contract.md."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from shared.models.enums import (
    ConsumerCategory,
    ExportCapStatus,
    InspectionResult,
    PaymentStatus,
    ReadingValidationStatus,
    SubsidyStatus,
)
from shared.models.inputs import InspectionEventInput


@dataclass(frozen=True)
class ConsumerRecord:
    """Validated master consumer entity produced by Module 1."""

    consumer_id: str
    consumer_name: str
    category: ConsumerCategory
    sanctioned_load_kw: Decimal
    connection_date: date
    has_solar: bool = False


@dataclass(frozen=True)
class SolarInstallationRecord:
    """Validated rooftop solar plant entity produced by Module 1."""

    installation_id: str
    consumer_id: str
    capacity_kwp: Decimal
    commissioning_date: date
    subsidy_eligible: bool


@dataclass(frozen=True)
class ValidatedReadingRecord:
    """Plausibility-checked and capacity-cap evaluated monthly reading emitted by Module 1."""

    reading_id: str
    consumer_id: str
    billing_year: int
    billing_month: int
    raw_import_kwh: Decimal
    raw_export_kwh: Decimal
    validated_import_kwh: Decimal
    validated_export_kwh: Decimal
    max_plausible_export_kwh: Decimal | None
    validation_status: ReadingValidationStatus
    effective_export_kwh: Decimal
    forfeited_kwh: Decimal
    export_cap_status: ExportCapStatus
    reading_date: date | None = None
    audit_notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class MonthlyBillRecord:
    """Immutable billing & banking handoff DTO emitted by Module 1 for Module 2."""

    bill_id: str
    consumer_id: str
    reading_id: str
    billing_year: int
    billing_month: int
    settlement_year: str
    opening_bank_kwh: Decimal
    net_units_kwh: Decimal
    bank_drawn_kwh: Decimal
    surplus_banked_kwh: Decimal
    closing_bank_kwh: Decimal
    net_billed_units_kwh: Decimal
    billing_capacity_kw: Decimal
    fixed_charge_rs: Decimal
    energy_charge_rs: Decimal
    duty_base_rs: Decimal
    electricity_duty_rs: Decimal
    gross_bill_rs: Decimal
    bill_date: date
    due_date: date
    is_march_settlement_month: bool


@dataclass(frozen=True)
class AnnualSettlementRecord:
    """Annual March banked-unit settlement record emitted by Module 2 (BR-06)."""

    settlement_id: str
    consumer_id: str
    settlement_year: str
    march_bank_kwh: Decimal
    feed_in_tariff_rate_rs: Decimal
    credit_note_amount_rs: Decimal
    credit_note_issued: bool
    bank_reset_confirmed: bool
    is_non_cash: bool
    settlement_date: date


@dataclass(frozen=True)
class CreditLedgerState:
    """Monthly credit note balance snapshot managed by Module 2 (BR-06, BR-12)."""

    consumer_id: str
    billing_year: int
    billing_month: int
    opening_credit_rs: Decimal
    credit_added_rs: Decimal
    credit_applied_to_bill_rs: Decimal
    closing_credit_rs: Decimal
    source_settlement_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class SubsidyRecord:
    """Central subsidy evaluation and disbursement schedule record emitted by Module 2 (BR-08, BR-09)."""

    subsidy_id: str
    consumer_id: str
    installation_id: str
    capacity_kwp: Decimal
    base_subsidy_rs: Decimal
    commissioning_date: date
    inspection_date: date | None
    inspection_result: InspectionResult
    days_to_inspection: int | None
    is_lapsed: bool
    penalty_deduction_rs: Decimal
    final_subsidy_rs: Decimal
    scheduled_disbursement_date: date | None
    status: SubsidyStatus
    inspection_history: tuple[InspectionEventInput, ...] = ()


@dataclass(frozen=True)
class PaymentAdjustmentRecord:
    """Bill credit-offset and late-interest payment record emitted by Module 2 (BR-11, BR-12)."""

    payment_id: str | None
    bill_id: str
    consumer_id: str
    settlement_year: str
    settlement_id: str | None
    billing_year: int
    billing_month: int
    gross_bill_rs: Decimal
    credit_offset_applied_rs: Decimal
    bill_principal_after_credit_rs: Decimal
    payment_date: date | None
    days_late: int
    late_interest_base_rs: Decimal
    late_interest_rs: Decimal
    total_payable_rs: Decimal
    amount_paid_rs: Decimal
    outstanding_balance_rs: Decimal
    payment_status: PaymentStatus


@dataclass(frozen=True)
class MonthlyConsumerLedger:
    """Consolidated read-only ledger view assembled by Application without recalculation."""

    consumer: ConsumerRecord
    installation: SolarInstallationRecord | None
    reading: ValidatedReadingRecord
    bill: MonthlyBillRecord
    payment_adjustment: PaymentAdjustmentRecord
    credit_state: CreditLedgerState

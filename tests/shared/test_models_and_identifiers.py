"""Unit tests for canonical identifiers, enums, and frozen DTOs."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import date
from decimal import Decimal

import pytest

from shared.exceptions import ValidationError
from shared.models import (
    AnnualSettlementRecord,
    ConsumerCategory,
    ConsumerRecord,
    ConsumerRegistrationInput,
    CreditLedgerState,
    ExportCapStatus,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    MonthlyConsumerLedger,
    MonthlyReadingInput,
    PaymentAdjustmentRecord,
    PaymentInput,
    PaymentStatus,
    ReadingValidationStatus,
    SolarInstallationInput,
    SolarInstallationRecord,
    SubsidyRecord,
    SubsidyStatus,
    ValidatedReadingRecord,
    format_period_id,
    make_bill_id,
    make_payment_id,
    make_reading_id,
    make_settlement_id,
    make_subsidy_id,
    normalize_identifier,
)


def test_canonical_identifier_generation_and_validation() -> None:
    assert normalize_identifier(" C101 ") == "C101"
    assert format_period_id(2025, 4) == "2025-04"
    assert make_reading_id("C101", 2025, 4) == "C101:2025-04"
    bill_id = make_bill_id("C101", 2025, 4)
    assert bill_id == "BILL:C101:2025-04"
    assert make_settlement_id("C101", "2025-2026") == "SET:C101:2025-2026"
    assert make_subsidy_id("C101", "SOL-101") == "SUB:C101:SOL-101"
    assert make_payment_id(bill_id, 1) == "PAY:BILL:C101:2025-04:1"

    for bad in ("", "   ", "-bad", "C 101"):
        with pytest.raises(ValidationError):
            normalize_identifier(bad)
    with pytest.raises(ValidationError):
        make_payment_id(bill_id, 0)


def test_dto_immutability_and_decimal_fields() -> None:
    reg = ConsumerRegistrationInput(
        consumer_id="C101",
        consumer_name="Asha Nair",
        category=ConsumerCategory.DOMESTIC,
        sanctioned_load_kw=Decimal("3.0"),
        connection_date=date(2024, 5, 1),
    )
    inst_in = SolarInstallationInput(
        installation_id="SOL-101",
        consumer_id="C101",
        capacity_kwp=Decimal("2.5"),
        commissioning_date=date(2025, 4, 15),
        subsidy_eligible=True,
    )
    read_in = MonthlyReadingInput(
        consumer_id="C101",
        billing_year=2025,
        billing_month=4,
        import_kwh=Decimal("120"),
        export_kwh=Decimal("150"),
    )
    insp_in = InspectionEventInput(
        consumer_id="C101",
        installation_id="SOL-101",
        inspection_date=date(2025, 6, 1),
        result=InspectionResult.PASS,
    )
    pay_in = PaymentInput(
        payment_id="PAY-1",
        consumer_id="C101",
        bill_id="BILL:C101:2025-04",
        payment_date=date(2025, 5, 10),
        amount_paid_rs=Decimal("150.00"),
    )

    consumer = ConsumerRecord(
        consumer_id=reg.consumer_id,
        consumer_name=reg.consumer_name,
        category=reg.category,
        sanctioned_load_kw=reg.sanctioned_load_kw,
        connection_date=reg.connection_date,
        has_solar=True,
    )
    installation = SolarInstallationRecord(
        installation_id=inst_in.installation_id,
        consumer_id=inst_in.consumer_id,
        capacity_kwp=inst_in.capacity_kwp,
        commissioning_date=inst_in.commissioning_date,
        subsidy_eligible=inst_in.subsidy_eligible,
    )
    reading = ValidatedReadingRecord(
        reading_id="C101:2025-04",
        consumer_id=read_in.consumer_id,
        billing_year=2025,
        billing_month=4,
        raw_import_kwh=read_in.import_kwh,
        raw_export_kwh=read_in.export_kwh,
        validated_import_kwh=read_in.import_kwh,
        validated_export_kwh=read_in.export_kwh,
        max_plausible_export_kwh=Decimal("450.00"),
        validation_status=ReadingValidationStatus.ACCEPTED,
        effective_export_kwh=Decimal("150"),
        forfeited_kwh=Decimal("0"),
        export_cap_status=ExportCapStatus.WITHIN_CAP,
    )
    bill = MonthlyBillRecord(
        bill_id="BILL:C101:2025-04",
        consumer_id="C101",
        reading_id="C101:2025-04",
        billing_year=2025,
        billing_month=4,
        settlement_year="2025-2026",
        opening_bank_kwh=Decimal("0"),
        net_units_kwh=Decimal("-30"),
        bank_drawn_kwh=Decimal("0"),
        surplus_banked_kwh=Decimal("30"),
        closing_bank_kwh=Decimal("30"),
        net_billed_units_kwh=Decimal("0"),
        billing_capacity_kw=Decimal("3.0"),
        fixed_charge_rs=Decimal("150.00"),
        energy_charge_rs=Decimal("0.00"),
        duty_base_rs=Decimal("0.00"),
        electricity_duty_rs=Decimal("0.00"),
        gross_bill_rs=Decimal("150.00"),
        bill_date=date(2025, 4, 30),
        due_date=date(2025, 5, 15),
        is_march_settlement_month=False,
    )
    settlement = AnnualSettlementRecord(
        settlement_id="SET:C101:2025-2026",
        consumer_id="C101",
        settlement_year="2025-2026",
        march_bank_kwh=Decimal("30"),
        feed_in_tariff_rate_rs=Decimal("3.00"),
        credit_note_amount_rs=Decimal("90.00"),
        credit_note_issued=True,
        bank_reset_confirmed=True,
        is_non_cash=True,
        settlement_date=date(2026, 3, 31),
    )
    credit_state = CreditLedgerState(
        consumer_id="C101",
        billing_year=2025,
        billing_month=4,
        opening_credit_rs=Decimal("0.00"),
        credit_added_rs=Decimal("0.00"),
        credit_applied_to_bill_rs=Decimal("0.00"),
        closing_credit_rs=Decimal("0.00"),
    )
    subsidy = SubsidyRecord(
        subsidy_id="SUB:C101:SOL-101",
        consumer_id="C101",
        installation_id="SOL-101",
        capacity_kwp=Decimal("2.5"),
        base_subsidy_rs=Decimal("69000.00"),
        commissioning_date=date(2025, 4, 15),
        inspection_date=date(2025, 6, 1),
        inspection_result=insp_in.result,
        days_to_inspection=47,
        is_lapsed=False,
        penalty_deduction_rs=Decimal("0.00"),
        final_subsidy_rs=Decimal("69000.00"),
        scheduled_disbursement_date=date(2025, 7, 1),
        status=SubsidyStatus.APPROVED_SCHEDULED,
        inspection_history=(insp_in,),
    )
    pay_adj = PaymentAdjustmentRecord(
        payment_id=pay_in.payment_id,
        bill_id=bill.bill_id,
        consumer_id="C101",
        settlement_year="2025-2026",
        settlement_id=None,
        billing_year=2025,
        billing_month=4,
        gross_bill_rs=Decimal("150.00"),
        credit_offset_applied_rs=Decimal("0.00"),
        bill_principal_after_credit_rs=Decimal("150.00"),
        payment_date=pay_in.payment_date,
        days_late=0,
        late_interest_base_rs=Decimal("150.00"),
        late_interest_rs=Decimal("0.00"),
        total_payable_rs=Decimal("150.00"),
        amount_paid_rs=pay_in.amount_paid_rs,
        outstanding_balance_rs=Decimal("0.00"),
        payment_status=PaymentStatus.PAID_ON_TIME,
    )
    ledger = MonthlyConsumerLedger(
        consumer=consumer,
        installation=installation,
        reading=reading,
        bill=bill,
        payment_adjustment=pay_adj,
        credit_state=credit_state,
    )

    assert settlement.is_non_cash is True
    assert subsidy.status == SubsidyStatus.APPROVED_SCHEDULED
    assert ledger.bill.gross_bill_rs == Decimal("150.00")

    with pytest.raises(FrozenInstanceError):
        bill.gross_bill_rs = Decimal("0.00")  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        consumer.sanctioned_load_kw = Decimal("9.0")  # type: ignore[misc]

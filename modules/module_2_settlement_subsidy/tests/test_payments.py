"""Tests for BR-11 payment validation, Day 15 vs 16 grace, late interest & duplicate guards."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from shared.exceptions import DuplicateRecordError, UnresolvedRuleError, ValidationError
from shared.models import PaymentInput, PaymentStatus
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine
from modules.module_2_settlement_subsidy.tests.conftest import make_bill


def test_day15_grace_period_boundary_and_duty_exclusion_ec11_tc_r11_01_02(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    # Bill issued 2026-10-01 -> due_date 2026-10-16 (Day 15). Fixed + Energy = 1000, Duty = 90 -> Gross = 1090.
    oct_bill = make_bill(
        "C201",
        year=2026,
        month=10,
        closing_bank_kwh="0",
        fixed_charge_rs="200.00",
        energy_charge_rs="800.00",
        electricity_duty_rs="90.00",
        bill_date=date(2026, 10, 1),
    )
    # Day 15 exact (2026-10-16): zero interest, PAID_ON_TIME
    on_time = configured_engine.record_payment(
        oct_bill,
        PaymentInput("PAY-OCT-1", "C201", oct_bill.bill_id, date(2026, 10, 16), Decimal("1090.00")),
    )
    assert on_time.days_late == 0
    assert on_time.late_interest_base_rs == Decimal("1000.00")
    assert on_time.late_interest_rs == Decimal("0.00")
    assert on_time.payment_status == PaymentStatus.PAID_ON_TIME
    assert on_time.outstanding_balance_rs == Decimal("0.00")

    # Day 25 (10 days after due_date on Oct 26): interest strictly on (200+800)=1000 * (0.015/30) * 10 = Rs 5.00
    nov_bill = make_bill(
        "C201",
        year=2026,
        month=11,
        closing_bank_kwh="0",
        fixed_charge_rs="200.00",
        energy_charge_rs="800.00",
        electricity_duty_rs="90.00",
        bill_date=date(2026, 10, 1),  # due Oct 16
    )
    late = configured_engine.record_payment(
        nov_bill,
        PaymentInput("PAY-NOV-1", "C201", nov_bill.bill_id, date(2026, 10, 26), Decimal("1095.00")),
    )
    assert late.days_late == 10
    assert late.late_interest_base_rs == Decimal("1000.00")
    assert late.late_interest_rs == Decimal("5.00")
    assert late.total_payable_rs == Decimal("1095.00")
    assert late.payment_status == PaymentStatus.PAID_LATE


def test_duplicate_payment_id_and_duplicate_bill_payment_rejected(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    bill1 = make_bill("C201", year=2026, month=4, bill_date=date(2026, 4, 1))
    bill2 = make_bill("C201", year=2026, month=5, bill_date=date(2026, 5, 1))

    configured_engine.record_payment(
        bill1, PaymentInput("PAY-DUP", "C201", bill1.bill_id, date(2026, 4, 5), bill1.gross_bill_rs)
    )
    # Duplicate payment_id across another bill
    with pytest.raises(DuplicateRecordError, match="Duplicate payment_id"):
        configured_engine.record_payment(
            bill2, PaymentInput("PAY-DUP", "C201", bill2.bill_id, date(2026, 5, 5), bill2.gross_bill_rs)
        )
    # Second payment against already settled bill1
    with pytest.raises(DuplicateRecordError, match="already has recorded payment"):
        configured_engine.record_payment(
            bill1, PaymentInput("PAY-NEW", "C201", bill1.bill_id, date(2026, 4, 6), Decimal("1.00"))
        )
    assert len(configured_engine.get_payment_history("C201")) == 1


def test_partial_overpayment_and_atomic_rollback_on_late_unresolved_hook(
    default_engine: Module2SettlementSubsidyEngine,
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    # Default config allows Day-15 on-time payment cleanly, but blocks Day-16+ until proration policy confirmed
    default_engine.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="100"))  # Rs 300 credit
    apr_bill = make_bill(
        "C201",
        year=2026,
        month=4,
        closing_bank_kwh="0",
        fixed_charge_rs="100.00",
        energy_charge_rs="400.00",
        electricity_duty_rs="36.00",
        bill_date=date(2026, 4, 1),  # due Apr 16
    )
    # Submitting late payment without prior offset triggers UnresolvedRuleError and MUST NOT consume credits!
    with pytest.raises(UnresolvedRuleError):
        default_engine.record_payment(
            apr_bill,
            PaymentInput("PAY-LATE-ERR", "C201", apr_bill.bill_id, date(2026, 4, 20), Decimal("240.00")),
        )
    assert default_engine.get_credit_balance("C201") == Decimal("300.00")
    assert default_engine.get_payment_history("C201") == ()

    # On configured engine: verify overpayment rejection and partial payment state tracking
    bill_part = make_bill(
        "C203",
        year=2026,
        month=4,
        closing_bank_kwh="0",
        fixed_charge_rs="100.00",
        energy_charge_rs="400.00",
        electricity_duty_rs="36.00",  # gross 536.00
        bill_date=date(2026, 4, 1),
    )
    with pytest.raises(ValidationError, match="exceeds total payable"):
        configured_engine.record_payment(
            bill_part,
            PaymentInput("PAY-OVER", "C203", bill_part.bill_id, date(2026, 4, 5), Decimal("600.00")),
        )

    part = configured_engine.record_payment(
        bill_part,
        PaymentInput("PAY-PART-1", "C203", bill_part.bill_id, date(2026, 4, 10), Decimal("200.00")),
    )
    assert part.payment_status == PaymentStatus.PARTIALLY_PAID
    assert part.outstanding_balance_rs == Decimal("336.00")

    # Credit-settled bill with 0 payable rejects extra cash payment
    configured_engine.process_march_settlement(make_bill("C204", year=2026, month=3, closing_bank_kwh="300"))
    bill_cred = make_bill("C204", year=2026, month=4, closing_bank_kwh="0", fixed_charge_rs="150.00", energy_charge_rs="0.00", electricity_duty_rs="0.00")
    configured_engine.apply_bill_credit_offset(bill_cred)
    with pytest.raises(DuplicateRecordError, match="settled by credit"):
        configured_engine.record_payment(
            bill_cred,
            PaymentInput("PAY-DUP-CRED", "C204", bill_cred.bill_id, date(2026, 4, 2), Decimal("150.00")),
        )

"""Tests for BR-06/BR-12 non-cash credit ledger, EC-08 rollover, EC-12 interest ban & UQ-12."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from shared.exceptions import ConfigurationError, DuplicateRecordError, UnresolvedRuleError
from shared.models import PaymentInput, PaymentStatus
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine
from modules.module_2_settlement_subsidy.tests.conftest import build_test_config, make_bill


def test_credit_rollover_across_april_and_may_ec08_tc_r12_01(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    # March 2026 closing bank = 666.67? Use exact integer 500 kWh -> Rs 1500.00, or ~667 -> Rs 2000 via 667 kWh? Keep clean numbers: 500 kWh = 1500.00.
    march_bill = make_bill("C201", year=2026, month=3, closing_bank_kwh="500")
    default_engine.process_march_settlement(march_bill)

    april_bill = make_bill(
        "C201",
        year=2026,
        month=4,
        closing_bank_kwh="0",
        fixed_charge_rs="150.00",
        energy_charge_rs="600.00",
        electricity_duty_rs="50.00",  # total = 800.00
    )
    adj_apr, led_apr = default_engine.apply_bill_credit_offset(april_bill)
    assert adj_apr.gross_bill_rs == Decimal("800.00")
    assert adj_apr.credit_offset_applied_rs == Decimal("800.00")
    assert adj_apr.bill_principal_after_credit_rs == Decimal("0.00")
    assert adj_apr.outstanding_balance_rs == Decimal("0.00")
    assert adj_apr.payment_status == PaymentStatus.OFFSET_BY_CREDIT
    assert adj_apr.settlement_id == "SET:C201:2025-2026"
    assert led_apr.opening_credit_rs == Decimal("1500.00")
    assert led_apr.credit_applied_to_bill_rs == Decimal("800.00")
    assert led_apr.closing_credit_rs == Decimal("700.00")

    may_bill = make_bill(
        "C201",
        year=2026,
        month=5,
        closing_bank_kwh="0",
        fixed_charge_rs="200.00",
        energy_charge_rs="900.00",
        electricity_duty_rs="100.00",  # total = 1200.00
    )
    adj_may, led_may = default_engine.apply_bill_credit_offset(may_bill)
    assert adj_may.credit_offset_applied_rs == Decimal("700.00")
    assert adj_may.bill_principal_after_credit_rs == Decimal("500.00")
    assert adj_may.outstanding_balance_rs == Decimal("500.00")
    assert adj_may.payment_status == PaymentStatus.UNPAID
    assert led_may.opening_credit_rs == Decimal("700.00")
    assert led_may.closing_credit_rs == Decimal("0.00")
    assert default_engine.get_credit_balance("C201") == Decimal("0.00")


def test_duplicate_bill_offset_blocked_and_same_year_march_not_self_offset(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    march_bill = make_bill("C201", year=2026, month=3, closing_bank_kwh="200", fixed_charge_rs="150.00", energy_charge_rs="0.00", electricity_duty_rs="0.00")
    # Simulate out-of-order attempt: March settlement runs first, then someone tries to offset the same March bill.
    configured_engine.process_march_settlement(march_bill)
    adj_march, _ = configured_engine.apply_bill_credit_offset(march_bill)

    assert adj_march.credit_offset_applied_rs == Decimal("0.00")
    assert adj_march.bill_principal_after_credit_rs == Decimal("150.00")
    assert configured_engine.get_credit_balance("C201") == Decimal("600.00")

    with pytest.raises(DuplicateRecordError, match="already been evaluated"):
        configured_engine.apply_bill_credit_offset(march_bill)


def test_credit_note_prohibited_from_offsetting_late_interest_ec12_tc_r11_03() -> None:
    cfg = build_test_config({"payment": {"proration_denominator_policy": "30_days", "late_day_count_start_policy": "from_due_date"}})
    engine = Module2SettlementSubsidyEngine(config=cfg)
    engine.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="200"))  # Rs 600 credit

    # Regular charges = Rs 500 (fixed 100 + energy 400 + duty 0). Payment 100 days late -> 500*(0.015/30)*100 = Rs 25.00
    # Wait: test exact TC-R11-03 proportions: charges 500, late interest 50 (200 days late or fixed+energy=500 -> interest = 50.00).
    apr_bill = make_bill(
        "C201",
        year=2026,
        month=4,
        closing_bank_kwh="0",
        fixed_charge_rs="100.00",
        energy_charge_rs="400.00",
        electricity_duty_rs="0.00",
        bill_date=date(2026, 4, 1),  # due 2026-04-16
    )
    adj, _ = engine.apply_bill_credit_offset(apr_bill)
    assert adj.credit_offset_applied_rs == Decimal("500.00")
    assert adj.bill_principal_after_credit_rs == Decimal("0.00")
    assert engine.get_credit_balance("C201") == Decimal("100.00")

    # Pay 200 days past due_date -> interest = 500 * (0.015/30) * 200 = Rs 50.00 (cannot use remaining Rs 100 credit!)
    pay_date = apr_bill.due_date + timedelta(days=200)
    paid_adj = engine.record_payment(
        apr_bill,
        PaymentInput("PAY-LATE-EC12", "C201", apr_bill.bill_id, pay_date, Decimal("50.00")),
    )
    assert paid_adj.late_interest_rs == Decimal("50.00")
    assert paid_adj.total_payable_rs == Decimal("50.00")
    assert paid_adj.outstanding_balance_rs == Decimal("0.00")
    assert paid_adj.payment_status == PaymentStatus.PAID_LATE
    assert engine.get_credit_balance("C201") == Decimal("100.00")


def test_non_cash_requirement_and_multi_year_credit_rollover_policy_hook() -> None:
    bad_cfg = build_test_config({"settlement": {"credit_note_non_cash": False}})
    bad_engine = Module2SettlementSubsidyEngine(config=bad_cfg)
    with pytest.raises(ConfigurationError, match="cash payouts are prohibited"):
        bad_engine.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="100"))

    # Default multi_year_credit_rollover=None raises UnresolvedRuleError only when crossing into Year +2 (2027-2028)
    engine_unset = Module2SettlementSubsidyEngine(config=build_test_config())
    engine_unset.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="100"))  # 2025-2026 -> credit Rs 300
    apr_2027 = make_bill("C201", year=2027, month=4, closing_bank_kwh="0", fixed_charge_rs="150.00", energy_charge_rs="0.00", electricity_duty_rs="0.00")
    with pytest.raises(UnresolvedRuleError):
        engine_unset.apply_bill_credit_offset(apr_2027)

    # Configured True preserves multi-year rollover; False expires unused prior tranche
    engine_roll = Module2SettlementSubsidyEngine(config=build_test_config({"settlement": {"multi_year_credit_rollover": True}}))
    engine_roll.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="100"))
    adj_roll, _ = engine_roll.apply_bill_credit_offset(apr_2027)
    assert adj_roll.credit_offset_applied_rs == Decimal("150.00")

    engine_expire = Module2SettlementSubsidyEngine(config=build_test_config({"settlement": {"multi_year_credit_rollover": False}}))
    engine_expire.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="100"))
    adj_exp, _ = engine_expire.apply_bill_credit_offset(apr_2027)
    assert adj_exp.credit_offset_applied_rs == Decimal("0.00")

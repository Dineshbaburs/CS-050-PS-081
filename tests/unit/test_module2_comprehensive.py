"""Phase 4 & 7 unit tests for Module 2: settlements, subsidies, payments, credits & reports."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal

import pytest

from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig, make_bill_id if False else None  # noqa: F401
from shared.exceptions import (
    ChronologyError,
    ConfigurationError,
    DuplicateRecordError,
    EntityNotFoundError,
    IntegrationContractError,
    UnresolvedRuleError,
    ValidationError,
)
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    PaymentInput,
    PaymentStatus,
    SolarInstallationRecord,
    SubsidyStatus,
    make_bill_id,
    make_reading_id,
)
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine


def _cfg(**section_overrides: dict) -> EngineConfig:
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["settlement"]["multi_year_credit_rollover"] = True
    raw["subsidy"]["prior_year_subsidy_policy"] = "pending_manual_rate"
    raw["subsidy"]["require_eligible_flag"] = True
    raw["payment"]["proration_denominator_policy"] = "30_days"
    raw["payment"]["late_day_count_start_policy"] = "from_due_date"
    for section, updates in section_overrides.items():
        raw[section].update(updates)
    return EngineConfig.from_mapping(raw)


def _bill(
    cid: str,
    year: int,
    month: int,
    *,
    closing_bank: str = "0",
    fixed: str = "150.00",
    energy: str = "400.00",
    duty: str = "36.00",
    bill_date: date | None = None,
) -> MonthlyBillRecord:
    sy = f"{year}-{year + 1}" if month >= 4 else f"{year - 1}-{year}"
    bdate = bill_date or date(year, month, 28)
    f_rs, e_rs, d_rs = Decimal(fixed), Decimal(energy), Decimal(duty)
    return MonthlyBillRecord(
        bill_id=make_bill_id(cid, year, month),
        consumer_id=cid,
        reading_id=make_reading_id(cid, year, month),
        billing_year=year,
        billing_month=month,
        settlement_year=sy,
        opening_bank_kwh=Decimal("0"),
        net_units_kwh=Decimal("0"),
        bank_drawn_kwh=Decimal("0"),
        surplus_banked_kwh=Decimal("0"),
        closing_bank_kwh=Decimal(closing_bank),
        net_billed_units_kwh=Decimal("0"),
        billing_capacity_kw=Decimal("3.0"),
        fixed_charge_rs=f_rs,
        energy_charge_rs=e_rs,
        duty_base_rs=e_rs,
        electricity_duty_rs=d_rs,
        gross_bill_rs=f_rs + e_rs + d_rs,
        bill_date=bdate,
        due_date=bdate + timedelta(days=15),
        is_march_settlement_month=(month == 3),
    )


def test_module2_rejects_zero_and_negative_payments_without_locking_bill() -> None:
    """DEF-07 / Phase 4: Rs 0.00 or negative cash payments must fail ValidationError and leave bill UNPAID."""
    engine = Module2SettlementSubsidyEngine(config=_cfg())
    bill = _bill("C1", 2026, 4, fixed="150.00", energy="400.00", duty="36.00", bill_date=date(2026, 4, 1))

    with pytest.raises(ValidationError):
        engine.record_payment(
            bill,
            PaymentInput("PAY-NEG", "C1", bill.bill_id, date(2026, 4, 5), Decimal("-50.00")),
        )

    # Zero-rupee payment MUST NOT be accepted to lock payment_id onto an unpaid Rs 586 bill!
    with pytest.raises(ValidationError):
        engine.record_payment(
            bill,
            PaymentInput("PAY-ZERO", "C1", bill.bill_id, date(2026, 4, 5), Decimal("0.00")),
        )

    # Subsequent real cash payment must succeed cleanly because PAY-ZERO did not lock the bill
    paid = engine.record_payment(
        bill,
        PaymentInput("PAY-REAL", "C1", bill.bill_id, date(2026, 4, 10), Decimal("586.00")),
    )
    assert paid.payment_status == PaymentStatus.PAID_ON_TIME
    assert paid.outstanding_balance_rs == Decimal("0.00")


def test_module2_proration_denominator_and_day_start_modes() -> None:
    # Mode 1: days_in_bill_month (Apr 2026 = 30d; Jul 2026 = 31d) + from_due_date
    cfg_cal = _cfg(payment={"proration_denominator_policy": "days_in_bill_month", "late_day_count_start_policy": "from_due_date"})
    eng_cal = Module2SettlementSubsidyEngine(config=cfg_cal)
    jul_bill = _bill("C1", 2026, 7, fixed="200.00", energy="800.00", duty="72.00", bill_date=date(2026, 7, 1))
    # Due 2026-07-16; Pay 2026-07-31 -> 15 days overdue; denom = 31 days -> 1000 * (0.015 / 31) * 15 = 7.258... -> Rs 7.26
    adj_jul = eng_cal.record_payment(
        jul_bill,
        PaymentInput("PAY-JUL", "C1", jul_bill.bill_id, date(2026, 7, 31), Decimal("1079.26")),
    )
    assert adj_jul.days_late == 15
    assert adj_jul.late_interest_rs == Decimal("7.26")
    assert adj_jul.payment_status == PaymentStatus.PAID_LATE

    # Mode 2: from_bill_date start + 30_days denominator -> Day 16 (due+1) counts 16 days from bill_date
    cfg_bill = _cfg(payment={"proration_denominator_policy": "30_days", "late_day_count_start_policy": "from_bill_date"})
    eng_bill = Module2SettlementSubsidyEngine(config=cfg_bill)
    aug_bill = _bill("C1", 2026, 8, fixed="200.00", energy="800.00", duty="72.00", bill_date=date(2026, 8, 1))
    # Due 2026-08-16; pay Day 16 = 2026-08-17 -> 16 days * 1000 * (0.015/30) = Rs 8.00!
    adj_aug = eng_bill.record_payment(
        aug_bill,
        PaymentInput("PAY-AUG", "C1", aug_bill.bill_id, date(2026, 8, 17), Decimal("1080.00")),
    )
    assert adj_aug.days_late == 16
    assert adj_aug.late_interest_rs == Decimal("8.00")


def test_module2_multi_year_credit_expiry_and_empty_reports() -> None:
    cfg_no_carry = _cfg(settlement={"multi_year_credit_rollover": False})
    eng = Module2SettlementSubsidyEngine(config=cfg_no_carry)

    # March 2026 (2025-2026) -> Rs 600 credit
    eng.process_march_settlement(_bill("C1", 2026, 3, closing_bank="200"))
    # Valid in 2026-2027 (Apr 2026): offsets Rs 200 -> Rs 400 remains
    b_2026 = _bill("C1", 2026, 4, fixed="100.00", energy="100.00", duty="0.00")
    adj1, led1 = eng.apply_bill_credit_offset(b_2026)
    assert adj1.credit_offset_applied_rs == Decimal("200.00")
    assert led1.closing_credit_rs == Decimal("400.00")

    # Jump to 2027-2028 (origin 2025 + 2 = 2027): multi_year_credit_rollover=False expires remaining tranche
    b_2027 = _bill("C1", 2027, 4, fixed="150.00", energy="100.00", duty="0.00")
    adj2, led2 = eng.apply_bill_credit_offset(b_2027)
    assert adj2.credit_offset_applied_rs == Decimal("0.00")
    assert led2.closing_credit_rs == Decimal("0.00")
    assert eng.get_credit_balance("C1") == Decimal("0.00")

    # Empty datasets report cleanly without crashes
    empty_sched = eng.format_subsidy_schedule_report(())
    assert "No subsidy records available." in empty_sched
    assert "Final Disbursement: Rs 0.00" in empty_sched

    empty_summary = eng.format_settlement_summary_report("UNSEEN_C")
    assert "Annual Settlements : 0" in empty_summary
    assert "Outstanding Bal. : Rs 0.00" in empty_summary


def test_module2_subsidy_fail_then_reinspected_and_prior_year_same_as_current() -> None:
    cfg = _cfg(subsidy={"prior_year_subsidy_policy": "same_as_current"})
    eng = Module2SettlementSubsidyEngine(config=cfg)

    c = ConsumerRecord("C1", "Dom", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), has_solar=True)
    # Commissioned March 31 (prior-year EC-05 -> configured same_as_current -> 3.0 kWp = Rs 78,000)
    inst = SolarInstallationRecord("SOL-1", "C1", Decimal("3.0"), date(2025, 3, 31), True)

    # Attempt 1: FAIL on Day 40 -> REJECTED
    sub1 = eng.evaluate_subsidy(c, inst, InspectionEventInput("C1", "SOL-1", date(2025, 5, 10), InspectionResult.FAIL))
    assert sub1.status == SubsidyStatus.REJECTED
    assert sub1.final_subsidy_rs == Decimal("0.00")

    # Chronology check: earlier date raises ChronologyError
    with pytest.raises(ChronologyError):
        eng.evaluate_subsidy(c, inst, InspectionEventInput("C1", "SOL-1", date(2025, 5, 1), InspectionResult.PASS))

    # Attempt 2: PASS on Day 100 with is_refiled=True -> REFILED_WITH_PENALTY (Rs 78,000 - 7,800 = 70,200)
    sub2 = eng.evaluate_subsidy(
        c,
        inst,
        InspectionEventInput("C1", "SOL-1", date(2025, 7, 9), InspectionResult.PASS, is_refiled=True),
    )
    assert sub2.status == SubsidyStatus.REFILED_WITH_PENALTY
    assert sub2.days_to_inspection == 100
    assert sub2.penalty_deduction_rs == Decimal("7800.00")
    assert sub2.final_subsidy_rs == Decimal("70200.00")
    assert sub2.scheduled_disbursement_date == date(2025, 8, 8)
    assert len(sub2.inspection_history) == 2

    # Missing lookups raise EntityNotFoundError cleanly
    with pytest.raises(EntityNotFoundError):
        eng.get_subsidy_record("NO_SUCH_SOLAR")
    with pytest.raises(EntityNotFoundError):
        eng.get_settlement("C1", "2090-2091")

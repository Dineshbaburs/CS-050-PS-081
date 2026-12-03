"""Edwin Sam Liju — Comprehensive validation tests for all 8 mandatory PS-081 edge cases."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig
from shared.exceptions import UnresolvedRuleError
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    ConsumerRegistrationInput,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    MonthlyReadingInput,
    PaymentInput,
    PaymentStatus,
    ReadingValidationStatus,
    SolarInstallationInput,
    SolarInstallationRecord,
    SubsidyStatus,
)
from application.command_parser import ParsedBatchInput
from application.orchestrator import SolarApplicationRunner
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine


def _cfg(**section_overrides: dict) -> EngineConfig:
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["tariff"]["ec02_zero_billed_duty_policy"] = "pre_drawdown_slab_charge"
    raw["validation"]["estimation_target_fields"] = "import_and_export"
    raw["validation"]["early_month_fallback_policy"] = "average_available"
    raw["validation"]["missing_reading_policy"] = "raise_error"
    raw["validation"]["non_solar_nonzero_export_policy"] = "reject"
    raw["net_metering"]["apply_cap_to_estimated_readings"] = True
    raw["settlement"]["multi_year_credit_rollover"] = True
    raw["subsidy"]["prior_year_subsidy_policy"] = "pending_manual_rate"
    raw["subsidy"]["require_eligible_flag"] = True
    raw["payment"]["proration_denominator_policy"] = "30_days"
    raw["payment"]["late_day_count_start_policy"] = "from_due_date"
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    for section, updates in section_overrides.items():
        raw[section].update(updates)
    return EngineConfig.from_mapping(raw)


def test_edge_01_net_zero_equals_fixed_charge_plus_zero_duty() -> None:
    """EC-01: When import == export (net == 0), gross bill = fixed charge + Rs 0.00 energy + Rs 0.00 duty."""
    m1 = Module1MeteringBillingEngine(config=_cfg())
    m1.register_consumer(ConsumerRegistrationInput("EC01", "Zero Net", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)))
    m1.register_solar_installation(SolarInstallationInput("SOL-EC01", "EC01", Decimal("2.0"), date(2025, 4, 1), True))

    _, bill = m1.process_monthly_reading(MonthlyReadingInput("EC01", 2025, 4, Decimal("180"), Decimal("180")))
    assert bill.net_units_kwh == Decimal("0")
    assert bill.net_billed_units_kwh == Decimal("0")
    assert bill.fixed_charge_rs == Decimal("150.00")
    assert bill.energy_charge_rs == Decimal("0.00")
    assert bill.electricity_duty_rs == Decimal("0.00")
    assert bill.gross_bill_rs == Decimal("150.00")


def test_edge_02_banked_equals_positive_net_billed_zero_nonzero_duty_base() -> None:
    """EC-02: Banked kWh == net positive kWh -> net_billed=0, energy=0, duty base = pre-drawdown slab charge."""
    m1 = Module1MeteringBillingEngine(config=_cfg())
    m1.register_consumer(ConsumerRegistrationInput("EC02", "Duty Base", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)))
    m1.register_solar_installation(SolarInstallationInput("SOL-EC02", "EC02", Decimal("2.0"), date(2025, 4, 1), True))

    # Month 1 creates bank = 150 kWh; Month 2 has net = +150 kWh -> drawdown leaves 0 billed units
    m1.process_monthly_reading(MonthlyReadingInput("EC02", 2025, 4, Decimal("100"), Decimal("250")))
    _, may_bill = m1.process_monthly_reading(MonthlyReadingInput("EC02", 2025, 5, Decimal("250"), Decimal("100")))

    # Pre-drawdown slab on 150 kWh = 100*4.00 + 50*5.50 = 675.00; 9% duty = 60.75
    assert may_bill.bank_drawn_kwh == Decimal("150")
    assert may_bill.closing_bank_kwh == Decimal("0")
    assert may_bill.net_billed_units_kwh == Decimal("0")
    assert may_bill.energy_charge_rs == Decimal("0.00")
    assert may_bill.duty_base_rs == Decimal("675.00")
    assert may_bill.electricity_duty_rs == Decimal("60.75")
    assert may_bill.gross_bill_rs == Decimal("160.75")


def test_edge_03_2_5_kw_domestic_subsidy_split_69000() -> None:
    """EC-03: 2.5 kWp domestic installation receives (2.0 * 30,000) + (0.5 * 18,000) = Rs 69,000.00."""
    m2 = Module2SettlementSubsidyEngine(config=_cfg())
    consumer = ConsumerRecord("EC03", "Half Tier", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), True)
    inst = SolarInstallationRecord("SOL-EC03", "EC03", Decimal("2.5"), date(2025, 4, 1), True)
    insp = InspectionEventInput("EC03", "SOL-EC03", date(2025, 5, 1), InspectionResult.PASS)

    subsidy = m2.evaluate_subsidy(consumer, inst, insp)
    assert subsidy.base_subsidy_rs == Decimal("69000.00")
    assert subsidy.final_subsidy_rs == Decimal("69000.00")
    assert subsidy.status == SubsidyStatus.APPROVED_SCHEDULED


def test_edge_04_inspection_day_90_allowed_vs_day_91_lapsed_and_refiling_penalty() -> None:
    """EC-04: Day 90 exact inspection approves 100%; Day 91 lapses and re-filing applies 10% penalty."""
    m2 = Module2SettlementSubsidyEngine(config=_cfg())
    c90 = ConsumerRecord("D90", "Day90", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), True)
    c91 = ConsumerRecord("D91", "Day91", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), True)

    s90 = m2.evaluate_subsidy(
        c90,
        SolarInstallationRecord("SOL-90", "D90", Decimal("3.0"), date(2025, 4, 1), True),
        InspectionEventInput("D90", "SOL-90", date(2025, 6, 30), InspectionResult.PASS),  # +90d
    )
    assert s90.days_to_inspection == 90
    assert s90.is_lapsed is False
    assert s90.status == SubsidyStatus.APPROVED_SCHEDULED
    assert s90.final_subsidy_rs == Decimal("78000.00")
    assert s90.scheduled_disbursement_date == date(2025, 7, 30)

    inst91 = SolarInstallationRecord("SOL-91", "D91", Decimal("3.0"), date(2025, 4, 1), True)
    s91_lapse = m2.evaluate_subsidy(
        c91,
        inst91,
        InspectionEventInput("D91", "SOL-91", date(2025, 7, 1), InspectionResult.PASS, is_refiled=False),  # +91d
    )
    assert s91_lapse.days_to_inspection == 91
    assert s91_lapse.is_lapsed is True
    assert s91_lapse.status == SubsidyStatus.LAPSED
    assert s91_lapse.final_subsidy_rs == Decimal("0.00")

    s91_refile = m2.evaluate_subsidy(
        c91,
        inst91,
        InspectionEventInput("D91", "SOL-91", date(2025, 7, 15), InspectionResult.PASS, is_refiled=True),
    )
    assert s91_refile.status == SubsidyStatus.REFILED_WITH_PENALTY
    assert s91_refile.penalty_deduction_rs == Decimal("7800.00")
    assert s91_refile.final_subsidy_rs == Decimal("70200.00")


def test_edge_05_march_31_commissioning_triggers_prior_year_rule() -> None:
    """EC-05: Commissioning on 31 March raises UnresolvedRuleError by default or tracks pending_manual_rate."""
    default_m2 = Module2SettlementSubsidyEngine()
    c = ConsumerRecord("M31", "PriorYr", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1), True)
    inst = SolarInstallationRecord("SOL-M31", "M31", Decimal("2.0"), date(2025, 3, 31), True)
    insp = InspectionEventInput("M31", "SOL-M31", date(2025, 5, 1), InspectionResult.PASS)

    with pytest.raises(UnresolvedRuleError):
        default_m2.evaluate_subsidy(c, inst, insp)

    pending_m2 = Module2SettlementSubsidyEngine(config=_cfg(subsidy={"prior_year_subsidy_policy": "pending_manual_rate"}))
    rec = pending_m2.evaluate_subsidy(c, inst, insp)
    assert rec.status == SubsidyStatus.PRIOR_YEAR_PENDING_RATE
    assert rec.final_subsidy_rs == Decimal("0.00")


def test_edge_06_28_day_february_plant_factor_boundary_and_estimation() -> None:
    """EC-06: Non-leap Feb uses 28 days -> max = kWp * 24 * 28 * 0.25 = 504.00 for 3 kWp."""
    m1 = Module1MeteringBillingEngine(config=_cfg())
    m1.register_consumer(ConsumerRegistrationInput("FEB", "Feb PF", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)))
    m1.register_solar_installation(SolarInstallationInput("SOL-FEB", "FEB", Decimal("3.0"), date(2025, 4, 1), True))

    # Build 3 accepted baseline months (Nov, Dec, Jan)
    m1.process_monthly_reading(MonthlyReadingInput("FEB", 2025, 11, Decimal("120"), Decimal("150")))
    m1.process_monthly_reading(MonthlyReadingInput("FEB", 2025, 12, Decimal("150"), Decimal("180")))
    m1.process_monthly_reading(MonthlyReadingInput("FEB", 2026, 1, Decimal("180"), Decimal("210")))

    # Exactly 504.01 kWh (> 504.00 max in 28-day Feb 2026) -> REJECTED_IMPLAUSIBLE -> ESTIMATED
    feb_reading, _ = m1.process_monthly_reading(MonthlyReadingInput("FEB", 2026, 2, Decimal("210"), Decimal("504.01")))
    assert feb_reading.max_plausible_export_kwh == Decimal("504.00")
    assert feb_reading.validation_status == ReadingValidationStatus.ESTIMATED
    assert feb_reading.validated_import_kwh == Decimal("150.00")
    assert feb_reading.validated_export_kwh == Decimal("180.00")


def test_edge_07_zero_bank_march_settlement_suppresses_credit_note() -> None:
    """EC-07: Zero banked balance in March settles at Rs 0.00, sets credit_note_issued=False, and omits print."""
    m2 = Module2SettlementSubsidyEngine(config=_cfg())
    march_bill = MonthlyBillRecord(
        bill_id="BILL:Z0:2026-03",
        consumer_id="Z0",
        reading_id="Z0:2026-03",
        billing_year=2026,
        billing_month=3,
        settlement_year="2025-2026",
        opening_bank_kwh=Decimal("0"),
        net_units_kwh=Decimal("100"),
        bank_drawn_kwh=Decimal("0"),
        surplus_banked_kwh=Decimal("0"),
        closing_bank_kwh=Decimal("0"),
        net_billed_units_kwh=Decimal("100"),
        billing_capacity_kw=Decimal("2.0"),
        fixed_charge_rs=Decimal("100.00"),
        energy_charge_rs=Decimal("400.00"),
        duty_base_rs=Decimal("400.00"),
        electricity_duty_rs=Decimal("36.00"),
        gross_bill_rs=Decimal("536.00"),
        bill_date=date(2026, 3, 31),
        due_date=date(2026, 4, 15),
        is_march_settlement_month=True,
    )
    settlement = m2.process_march_settlement(march_bill)
    assert settlement.credit_note_amount_rs == Decimal("0.00")
    assert settlement.credit_note_issued is False
    assert settlement.bank_reset_confirmed is True
    assert m2.format_credit_note_report(settlement) is None
    assert "Active Credit Balance: Rs 0.00" in m2.format_settlement_summary_report("Z0")
    # Also verify full application pipeline suppresses credit notes printout cleanly on zero March bank
    runner = SolarApplicationRunner(config=_cfg())
    res = runner.run_batch(
        ParsedBatchInput(
            consumers=(ConsumerRegistrationInput("Z0", "Zero Bank", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)),),
            installations=(SolarInstallationInput("SOL-Z0", "Z0", Decimal("2.0"), date(2025, 4, 1), True),),
            readings=(MonthlyReadingInput("Z0", 2026, 3, Decimal("100"), Decimal("0")),),
            inspections=(),
            payments=(),
        )
    )
    from application.report_formatter import format_credit_notes_section

    assert "None issued" in format_credit_notes_section(res, runner.module2)


def test_edge_08_credit_note_exceeds_april_bill_carry_forward_and_no_interest_offset() -> None:
    """EC-08 + EC-12: Large March credit offsets full April bill, carries remainder to May, but never covers late interest."""
    runner = SolarApplicationRunner(config=_cfg())
    res = runner.run_batch(
        ParsedBatchInput(
            consumers=(ConsumerRegistrationInput("EC08", "Carry", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)),),
            installations=(SolarInstallationInput("SOL-EC08", "EC08", Decimal("3.0"), date(2025, 4, 1), True),),
            readings=(
                MonthlyReadingInput("EC08", 2026, 3, Decimal("100"), Decimal("400"), bill_date=date(2026, 3, 31)),  # 300 bank * 3 = Rs 900 credit (max 558)
                MonthlyReadingInput("EC08", 2026, 4, Decimal("50"), Decimal("0"), bill_date=date(2026, 4, 1)),    # fixed 150 + 200 + 18 = 368
                MonthlyReadingInput("EC08", 2026, 5, Decimal("100"), Decimal("0"), bill_date=date(2026, 5, 1)),   # fixed 150 + 400 + 36 = 586 -> unpaid 54.00 after 532 credit!
            ),
            inspections=(),
            payments=(
                # Remaining credit before May = 900 - 368 = 532.00; May gross = 586.00 (principal after credit = 54.00)
                # Pay May 26 -> 10d late on (150+400)=550 -> interest = 550 * (0.015/30) * 10 = Rs 2.75 -> total = 54 + 2.75 = 56.75!
                PaymentInput("PAY-EC08-MAY", "EC08", "BILL:EC08:2026-05", date(2026, 5, 26), Decimal("56.75")),
            ),
        )
    )
    assert not res.errors
    apr = res.get_ledger("EC08", 2026, 4)
    may = res.get_ledger("EC08", 2026, 5)
    assert apr.credit_state.closing_credit_rs == Decimal("532.00")  # 900 - 368
    assert may.credit_state.closing_credit_rs == Decimal("0.00")    # 532 applied to 586 May bill
    assert may.payment_adjustment.late_interest_rs == Decimal("2.75")
    assert may.payment_adjustment.amount_paid_rs == Decimal("56.75")
    assert may.payment_adjustment.payment_status == PaymentStatus.PAID_LATE

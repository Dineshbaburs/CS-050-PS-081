"""Edwin Sam Liju — Validation tests for all official business rules (BR-01 through BR-12)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    ConsumerRegistrationInput,
    ExportCapStatus,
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


def _validation_config(**section_overrides: dict) -> EngineConfig:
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


def _setup_m1_prosumer(
    engine: Module1MeteringBillingEngine,
    cid: str,
    category: ConsumerCategory,
    load_kw: str,
    solar_kwp: str,
) -> tuple[ConsumerRecord, SolarInstallationRecord]:
    c = engine.register_consumer(
        ConsumerRegistrationInput(cid, f"Consumer {cid}", category, Decimal(load_kw), date(2024, 1, 1))
    )
    inst = engine.register_solar_installation(
        SolarInstallationInput(f"SOL-{cid}", cid, Decimal(solar_kwp), date(2025, 4, 1), True)
    )
    return c, inst


def test_br01_net_units_banking_and_april_to_march_carry_forward() -> None:
    """BR-01: Surplus negative net builds bank balance carried forward month-to-month Apr..Mar."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    _setup_m1_prosumer(m1, "BR01", ConsumerCategory.DOMESTIC, "3.0", "3.0")

    _, apr_bill = m1.process_monthly_reading(MonthlyReadingInput("BR01", 2025, 4, Decimal("120"), Decimal("270")))
    _, may_bill = m1.process_monthly_reading(MonthlyReadingInput("BR01", 2025, 5, Decimal("180"), Decimal("130")))
    _, jun_bill = m1.process_monthly_reading(MonthlyReadingInput("BR01", 2025, 6, Decimal("300"), Decimal("100")))

    # April: net = 120 - 270 = -150 -> bank closes at 150 kWh
    assert apr_bill.net_units_kwh == Decimal("-150")
    assert apr_bill.surplus_banked_kwh == Decimal("150")
    assert apr_bill.closing_bank_kwh == Decimal("150")
    assert apr_bill.net_billed_units_kwh == Decimal("0")

    # May: net = 180 - 130 = +50 -> draw 50 -> close 100, billed 0
    assert may_bill.opening_bank_kwh == Decimal("150")
    assert may_bill.bank_drawn_kwh == Decimal("50")
    assert may_bill.closing_bank_kwh == Decimal("100")
    assert may_bill.net_billed_units_kwh == Decimal("0")

    # June: net = 300 - 100 = +200 -> draw 100 -> close 0, billed 100
    assert jun_bill.opening_bank_kwh == Decimal("100")
    assert jun_bill.bank_drawn_kwh == Decimal("100")
    assert jun_bill.closing_bank_kwh == Decimal("0")
    assert jun_bill.net_billed_units_kwh == Decimal("100")


def test_br02_domestic_progressive_slabs_and_commercial_flat_tariff() -> None:
    """BR-02: Domestic 4.00/5.50/7.00/8.00 progressive slabs vs commercial Rs 9.00/kWh flat rate."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    m1.register_consumer(ConsumerRegistrationInput("DOM", "Dom", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)))
    m1.register_consumer(ConsumerRegistrationInput("COM", "Com", ConsumerCategory.COMMERCIAL, Decimal("5.0"), date(2024, 1, 1)))

    # Domestic 350 kWh: 100*4.00 + 100*5.50 + 100*7.00 + 50*8.00 = 400 + 550 + 700 + 400 = Rs 2,050.00
    _, dom_bill = m1.process_monthly_reading(MonthlyReadingInput("DOM", 2025, 4, Decimal("350"), Decimal("0")))
    assert dom_bill.energy_charge_rs == Decimal("2050.00")

    # Commercial 240 kWh: 240 * 9.00 = Rs 2,160.00
    _, com_bill = m1.process_monthly_reading(MonthlyReadingInput("COM", 2025, 4, Decimal("240"), Decimal("0")))
    assert com_bill.energy_charge_rs == Decimal("2160.00")


def test_br03_bank_drawdown_precedes_slabs_lowering_marginal_rate() -> None:
    """BR-03: Banked units reduce positive net BEFORE slab lookup, stripping top-slab charges first."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    _setup_m1_prosumer(m1, "BR03", ConsumerCategory.DOMESTIC, "3.0", "3.0")

    m1.process_monthly_reading(MonthlyReadingInput("BR03", 2025, 4, Decimal("100"), Decimal("250")))  # +150 bank
    _, may_bill = m1.process_monthly_reading(MonthlyReadingInput("BR03", 2025, 5, Decimal("350"), Decimal("100")))
    # Net = 250; Draw = 150 -> Billed = 100 -> 100 * 4.00 = Rs 400.00 (not top slabs 7.00/5.50!)
    assert may_bill.net_units_kwh == Decimal("250")
    assert may_bill.bank_drawn_kwh == Decimal("150")
    assert may_bill.net_billed_units_kwh == Decimal("100")
    assert may_bill.energy_charge_rs == Decimal("400.00")


def test_br04_fixed_charge_with_max_sanctioned_or_solar_capacity() -> None:
    """BR-04: Fixed charge bills on max(sanctioned_load_kw, solar_capacity_kwp) @ Rs 50 dom / Rs 150 comm."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    _setup_m1_prosumer(m1, "D_LOW", ConsumerCategory.DOMESTIC, "2.0", "5.0")    # max(2, 5)*50 = 250.00
    _setup_m1_prosumer(m1, "D_HIGH", ConsumerCategory.DOMESTIC, "4.0", "3.0")   # max(4, 3)*50 = 200.00
    _setup_m1_prosumer(m1, "C_OVER", ConsumerCategory.COMMERCIAL, "3.0", "6.0") # max(3, 6)*150 = 900.00

    _, b1 = m1.process_monthly_reading(MonthlyReadingInput("D_LOW", 2025, 4, Decimal("50"), Decimal("0")))
    _, b2 = m1.process_monthly_reading(MonthlyReadingInput("D_HIGH", 2025, 4, Decimal("50"), Decimal("0")))
    _, b3 = m1.process_monthly_reading(MonthlyReadingInput("C_OVER", 2025, 4, Decimal("50"), Decimal("0")))

    assert b1.billing_capacity_kw == Decimal("5.0") and b1.fixed_charge_rs == Decimal("250.00")
    assert b2.billing_capacity_kw == Decimal("4.0") and b2.fixed_charge_rs == Decimal("200.00")
    assert b3.billing_capacity_kw == Decimal("6.0") and b3.fixed_charge_rs == Decimal("900.00")


def test_br05_capacity_cap_forfeits_excess_export_when_solar_exceeds_load() -> None:
    """BR-05: When C > L and export > import, effective_export=import, excess=FORFEITED, bank delta=0."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    _setup_m1_prosumer(m1, "CAP", ConsumerCategory.DOMESTIC, "2.0", "4.0")

    reading, bill = m1.process_monthly_reading(MonthlyReadingInput("CAP", 2025, 4, Decimal("220"), Decimal("370")))
    assert reading.export_cap_status == ExportCapStatus.FORFEITED
    assert reading.effective_export_kwh == Decimal("220")
    assert reading.forfeited_kwh == Decimal("150")
    assert bill.surplus_banked_kwh == Decimal("0")
    assert bill.closing_bank_kwh == Decimal("0")
    assert any("FORFEITED" in evt for evt in m1.get_audit_events())


def test_br06_march_annual_settlement_credit_note_and_april_1_reset() -> None:
    """BR-06: March closing bank settles @ Rs 3.00/kWh non-cash Credit Note and April 1 bank resets to 0."""
    runner = SolarApplicationRunner(config=_validation_config())
    res = runner.run_batch(
        ParsedBatchInput(
            consumers=(ConsumerRegistrationInput("S1", "March Settle", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)),),
            installations=(SolarInstallationInput("SOL-S1", "S1", Decimal("3.0"), date(2025, 4, 1), True),),
            readings=(
                MonthlyReadingInput("S1", 2026, 3, Decimal("100"), Decimal("300")),  # March close = 200 -> Rs 600.00 credit
                MonthlyReadingInput("S1", 2026, 4, Decimal("200"), Decimal("100")),  # Apr opening bank = 0!
            ),
            inspections=(),
            payments=(),
        )
    )
    assert not res.errors
    settlement = res.settlements[0]
    assert settlement.march_bank_kwh == Decimal("200")
    assert settlement.feed_in_tariff_rate_rs == Decimal("3.00")
    assert settlement.credit_note_amount_rs == Decimal("600.00")
    assert settlement.credit_note_issued is True
    assert settlement.bank_reset_confirmed is True
    assert settlement.is_non_cash is True

    apr_ledger = res.get_ledger("S1", 2026, 4)
    assert apr_ledger.bill.opening_bank_kwh == Decimal("0")


def test_br07_electricity_duty_9pct_domestic_and_6pct_commercial_energy_only() -> None:
    """BR-07: Electricity duty levies 9% domestic / 6% commercial strictly on energy charge (never fixed)."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    _setup_m1_prosumer(m1, "DOM", ConsumerCategory.DOMESTIC, "2.0", "2.0")
    _setup_m1_prosumer(m1, "COM", ConsumerCategory.COMMERCIAL, "4.0", "4.0")

    # Domestic 100 kWh: fixed=100, energy=400, duty=400*0.09=36.00 -> gross=536.00
    _, db = m1.process_monthly_reading(MonthlyReadingInput("DOM", 2025, 4, Decimal("100"), Decimal("0")))
    assert db.fixed_charge_rs == Decimal("100.00")
    assert db.energy_charge_rs == Decimal("400.00")
    assert db.electricity_duty_rs == Decimal("36.00")
    assert db.gross_bill_rs == Decimal("536.00")

    # Commercial 100 kWh: fixed=600, energy=900, duty=900*0.06=54.00 -> gross=1554.00
    _, cb = m1.process_monthly_reading(MonthlyReadingInput("COM", 2025, 4, Decimal("100"), Decimal("0")))
    assert cb.fixed_charge_rs == Decimal("600.00")
    assert cb.energy_charge_rs == Decimal("900.00")
    assert cb.electricity_duty_rs == Decimal("54.00")
    assert cb.gross_bill_rs == Decimal("1554.00")


def test_br08_domestic_subsidy_tiers_cap_and_commercial_exclusion() -> None:
    """BR-08: Domestic tiers 2@30k + next 1@18k (Rs 78k cap); commercial gets Rs 0.00."""
    m2 = Module2SettlementSubsidyEngine(config=_validation_config())
    d_small = ConsumerRecord("D1", "Small", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1), True)
    d_large = ConsumerRecord("D2", "Large", ConsumerCategory.DOMESTIC, Decimal("5.0"), date(2024, 1, 1), True)
    comm = ConsumerRecord("C1", "Comm", ConsumerCategory.COMMERCIAL, Decimal("5.0"), date(2024, 1, 1), True)

    s_18 = m2.evaluate_subsidy(
        d_small,
        SolarInstallationRecord("S-18", "D1", Decimal("1.8"), date(2025, 4, 1), True),
        InspectionEventInput("D1", "S-18", date(2025, 5, 1), InspectionResult.PASS),
    )
    s_50 = m2.evaluate_subsidy(
        d_large,
        SolarInstallationRecord("S-50", "D2", Decimal("5.0"), date(2025, 4, 1), True),
        InspectionEventInput("D2", "S-50", date(2025, 5, 1), InspectionResult.PASS),
    )
    s_comm = m2.evaluate_subsidy(
        comm,
        SolarInstallationRecord("S-COM", "C1", Decimal("5.0"), date(2025, 4, 1), True),
        InspectionEventInput("C1", "S-COM", date(2025, 5, 1), InspectionResult.PASS),
    )

    assert s_18.final_subsidy_rs == Decimal("54000.00")  # 1.8 * 30,000
    assert s_50.final_subsidy_rs == Decimal("78000.00")  # capped at 78,000
    assert s_comm.status == SubsidyStatus.INELIGIBLE_COMMERCIAL
    assert s_comm.final_subsidy_rs == Decimal("0.00")


def test_br09_90_day_inspection_tranche_30_day_payout_and_lapse_penalty() -> None:
    """BR-09: PASS <= 90d approves 100% +30d tranche; > 90d triggers LAPSED and 10% re-file deduction."""
    m2 = Module2SettlementSubsidyEngine(config=_validation_config())
    c = ConsumerRecord("C9", "Insp", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), True)
    inst = SolarInstallationRecord("SOL-9", "C9", Decimal("3.0"), date(2025, 4, 1), True)

    lapsed = m2.evaluate_subsidy(
        c,
        inst,
        InspectionEventInput("C9", "SOL-9", date(2025, 7, 5), InspectionResult.PASS, is_refiled=False),  # Day 95
    )
    assert lapsed.status == SubsidyStatus.LAPSED
    assert lapsed.is_lapsed is True
    assert lapsed.final_subsidy_rs == Decimal("0.00")

    refiled = m2.evaluate_subsidy(
        c,
        inst,
        InspectionEventInput("C9", "SOL-9", date(2025, 7, 15), InspectionResult.PASS, is_refiled=True),  # Day 105
    )
    assert refiled.status == SubsidyStatus.REFILED_WITH_PENALTY
    assert refiled.penalty_deduction_rs == Decimal("7800.00")
    assert refiled.final_subsidy_rs == Decimal("70200.00")
    assert refiled.scheduled_disbursement_date == date(2025, 8, 14)  # inspection + 30 days


def test_br10_plant_factor_plausibility_and_three_month_accepted_estimation() -> None:
    """BR-10: Rejects export > kWp*24*days*0.25 and replaces month with mean of last 3 ACCEPTED months."""
    m1 = Module1MeteringBillingEngine(config=_validation_config())
    _setup_m1_prosumer(m1, "PF", ConsumerCategory.DOMESTIC, "4.0", "2.0")

    # Apr, May, Jun accepted; 2.0 kWp Jul (31d) max = 2*24*31*0.25 = 372 kWh
    m1.process_monthly_reading(MonthlyReadingInput("PF", 2025, 4, Decimal("120"), Decimal("180")))
    m1.process_monthly_reading(MonthlyReadingInput("PF", 2025, 5, Decimal("150"), Decimal("210")))
    m1.process_monthly_reading(MonthlyReadingInput("PF", 2025, 6, Decimal("180"), Decimal("240")))

    jul_reading, _ = m1.process_monthly_reading(MonthlyReadingInput("PF", 2025, 7, Decimal("200"), Decimal("400")))
    assert jul_reading.max_plausible_export_kwh == Decimal("372.00")
    assert jul_reading.validation_status == ReadingValidationStatus.ESTIMATED
    # Mean of last 3 accepted: import=(120+150+180)/3 = 150, export=(180+210+240)/3 = 210
    assert jul_reading.validated_import_kwh == Decimal("150.00")
    assert jul_reading.validated_export_kwh == Decimal("210.00")


def test_br11_late_payment_15_day_grace_and_1_5pct_interest_excluding_duty() -> None:
    """BR-11: Grace 15 days from bill_date; Day 16+ accrues 1.5%/mo simple interest on (fixed+energy) excl. duty."""
    m2 = Module2SettlementSubsidyEngine(config=_validation_config())
    bill = MonthlyBillRecord(
        bill_id="BILL:P1:2025-04",
        consumer_id="P1",
        reading_id="P1:2025-04",
        billing_year=2025,
        billing_month=4,
        settlement_year="2025-2026",
        opening_bank_kwh=Decimal("0"),
        net_units_kwh=Decimal("100"),
        bank_drawn_kwh=Decimal("0"),
        surplus_banked_kwh=Decimal("0"),
        closing_bank_kwh=Decimal("0"),
        net_billed_units_kwh=Decimal("100"),
        billing_capacity_kw=Decimal("2.0"),
        fixed_charge_rs=Decimal("200.00"),
        energy_charge_rs=Decimal("800.00"),
        duty_base_rs=Decimal("800.00"),
        electricity_duty_rs=Decimal("72.00"),
        gross_bill_rs=Decimal("1072.00"),
        bill_date=date(2025, 4, 1),
        due_date=date(2025, 4, 16),
        is_march_settlement_month=False,
    )
    # 10 days after due date (2025-04-26): interest = (200+800) * (0.015/30) * 10 = Rs 5.00 (duty excluded!)
    adj = m2.record_payment(bill, PaymentInput("PAY-BR11", "P1", bill.bill_id, date(2025, 4, 26), Decimal("1077.00")))
    assert adj.days_late == 10
    assert adj.late_interest_base_rs == Decimal("1000.00")
    assert adj.late_interest_rs == Decimal("5.00")
    assert adj.total_payable_rs == Decimal("1077.00")
    assert adj.payment_status == PaymentStatus.PAID_LATE


def test_br12_credit_note_carry_forward_and_non_cash_guarantee() -> None:
    """BR-12: Non-cash credit balance rolls automatically across future monthly bills."""
    runner = SolarApplicationRunner(config=_validation_config())
    res = runner.run_batch(
        ParsedBatchInput(
            consumers=(ConsumerRegistrationInput("C12", "Roll", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)),),
            installations=(SolarInstallationInput("SOL-12", "C12", Decimal("3.0"), date(2025, 4, 1), True),),
            readings=(
                MonthlyReadingInput("C12", 2026, 3, Decimal("100"), Decimal("500")),  # 400 bank * 3 = Rs 1,200 credit (max 558)
                MonthlyReadingInput("C12", 2026, 4, Decimal("100"), Decimal("0")),    # fixed 150 + 400 + 36 = 586 -> rem 614
                MonthlyReadingInput("C12", 2026, 5, Decimal("100"), Decimal("0")),    # fixed 150 + 400 + 36 = 586 -> rem 28
            ),
            inspections=(),
            payments=(),
        )
    )
    apr = res.get_ledger("C12", 2026, 4)
    may = res.get_ledger("C12", 2026, 5)
    assert apr.credit_state.closing_credit_rs == Decimal("614.00")
    assert apr.payment_adjustment.total_payable_rs == Decimal("0.00")
    assert may.credit_state.opening_credit_rs == Decimal("614.00")
    assert may.credit_state.closing_credit_rs == Decimal("28.00")
    assert res.settlements[0].is_non_cash is True

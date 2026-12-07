"""Phase 3 & 7 unit tests for Module 1: consumer, installation, readings, netting & billing."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from shared.config import DEFAULT_RULES_CONFIG_PATH, BillingPeriod, EngineConfig
from shared.exceptions import (
    ChronologyError,
    DuplicateRecordError,
    EntityNotFoundError,
    UnresolvedRuleError,
    ValidationError,
)
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    ExportCapStatus,
    MonthlyReadingInput,
    ReadingValidationStatus,
    SolarInstallationInput,
)
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_1_metering_billing.billing import (
    calculate_electricity_duty,
    calculate_energy_charge,
    calculate_fixed_charge,
    format_audit_report,
)
from modules.module_1_metering_billing.meter_readings import (
    compute_max_plausible_export,
    estimate_from_accepted_history,
    evaluate_reading_plausibility,
)
from modules.module_1_metering_billing.net_metering import (
    compute_net_and_bank_movement,
    evaluate_capacity_cap,
)


def _make_config(**section_overrides: dict) -> EngineConfig:
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["tariff"]["ec02_zero_billed_duty_policy"] = "pre_drawdown_slab_charge"
    raw["validation"]["estimation_target_fields"] = "import_and_export"
    raw["validation"]["early_month_fallback_policy"] = "average_available"
    raw["validation"]["missing_reading_policy"] = "raise_error"
    raw["validation"]["non_solar_nonzero_export_policy"] = "reject"
    raw["net_metering"]["apply_cap_to_estimated_readings"] = True
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    for section, updates in section_overrides.items():
        raw[section].update(updates)
    return EngineConfig.from_mapping(raw)


def _engine(**section_overrides: dict) -> Module1MeteringBillingEngine:
    return Module1MeteringBillingEngine(config=_make_config(**section_overrides))


def test_module1_rejects_pre_connection_billing_period_and_dates() -> None:
    """DEF-09 regression probe: cannot bill or record reading/bill dates prior to consumer.connection_date."""
    engine = _engine()
    engine.register_consumer(
        ConsumerRegistrationInput("C10", "Late Joiner", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2025, 6, 15))
    )

    # Reading period strictly before connection month (2025-05 < 2025-06) must be rejected
    with pytest.raises(ChronologyError):
        engine.process_monthly_reading(
            MonthlyReadingInput("C10", 2025, 5, Decimal("100"), Decimal("0"))
        )

    # Same month (2025-06) is valid when reading_date >= connection_date, invalid if reading_date < connection_date
    with pytest.raises(ChronologyError):
        engine.process_monthly_reading(
            MonthlyReadingInput("C10", 2025, 6, Decimal("100"), Decimal("0"), reading_date=date(2025, 6, 10))
        )
    with pytest.raises(ChronologyError):
        engine.process_monthly_reading(
            MonthlyReadingInput("C10", 2025, 6, Decimal("100"), Decimal("0"), bill_date=date(2025, 6, 14))
        )

    # Valid June 2025 reading succeeds cleanly
    _, bill = engine.process_monthly_reading(
        MonthlyReadingInput("C10", 2025, 6, Decimal("100"), Decimal("0"), reading_date=date(2025, 6, 30))
    )
    assert bill.gross_bill_rs == Decimal("536.00")  # Fixed 2*50=100 + 100*4=400 + 9%*400=36


def test_module1_pure_billing_calculations_independently_verified() -> None:
    cfg = _make_config()

    # Fixed charge BR-04: max(load, solar)
    engine = Module1MeteringBillingEngine(config=cfg)
    c_dom = engine.register_consumer(
        ConsumerRegistrationInput("D1", "Dom", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    inst_over = engine.register_solar_installation(
        SolarInstallationInput("S1", "D1", Decimal("4.5"), date(2024, 4, 1), True)
    )
    fc = calculate_fixed_charge(consumer=c_dom, installation=inst_over, config=cfg)
    assert fc.billing_capacity_kw == Decimal("4.5")
    assert fc.fixed_charge_rs == Decimal("225.00")  # 4.5 * 50.00
    assert fc.capacity_override_applied is True

    # Domestic slabs independent hand calculations:
    # 0 -> 0.00
    assert calculate_energy_charge(category=ConsumerCategory.DOMESTIC, net_billed_units_kwh=Decimal("0"), config=cfg) == Decimal("0.00")
    # 100.5 -> 100*4.00 + 0.5*5.50 = 400.00 + 2.75 = 402.75
    assert calculate_energy_charge(category=ConsumerCategory.DOMESTIC, net_billed_units_kwh=Decimal("100.5"), config=cfg) == Decimal("402.75")
    # 450 -> 100*4 + 100*5.5 + 100*7 + 150*8 = 400 + 550 + 700 + 1200 = 2850.00
    assert calculate_energy_charge(category=ConsumerCategory.DOMESTIC, net_billed_units_kwh=Decimal("450"), config=cfg) == Decimal("2850.00")
    # Commercial 250 -> 250 * 9.00 = 2250.00
    assert calculate_energy_charge(category=ConsumerCategory.COMMERCIAL, net_billed_units_kwh=Decimal("250"), config=cfg) == Decimal("2250.00")

    # Electricity duty BR-07 & EC-02 zero_duty vs pre_drawdown_slab_charge
    duty_pos = calculate_electricity_duty(
        category=ConsumerCategory.DOMESTIC,
        net_units_kwh=Decimal("200"),
        net_billed_units_kwh=Decimal("150"),
        billed_energy_charge_rs=Decimal("675.00"),
        config=cfg,
    )
    assert duty_pos.electricity_duty_rs == Decimal("60.75")  # 675 * 0.09

    zero_cfg = _make_config(tariff={"ec02_zero_billed_duty_policy": "zero_duty"})
    duty_ec02_zero = calculate_electricity_duty(
        category=ConsumerCategory.DOMESTIC,
        net_units_kwh=Decimal("150"),
        net_billed_units_kwh=Decimal("0"),
        billed_energy_charge_rs=Decimal("0.00"),
        config=zero_cfg,
    )
    assert duty_ec02_zero.electricity_duty_rs == Decimal("0.00")


def test_module1_plausibility_estimation_and_cap_on_estimated() -> None:
    cfg_no_est_cap = _make_config(net_metering={"apply_cap_to_estimated_readings": False})
    engine = Module1MeteringBillingEngine(config=cfg_no_est_cap)
    engine.register_consumer(
        ConsumerRegistrationInput("C1", "OverCap", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    engine.register_solar_installation(
        SolarInstallationInput("SOL-1", "C1", Decimal("4.0"), date(2025, 4, 1), True)
    )
    # Feed 3 accepted months (import=200, export=180 <= import, within BR-10 max 720/744) -> mean = (200, 180)
    # Actually test average export > import across accepted months when C=2, L=2 -> no, make 1st month cap=with_in then implausible:
    # Easier: invoke pure evaluate_capacity_cap with ESTIMATED status and export > import
    c = engine.get_consumer("C1")
    inst = engine.get_installation("C1")
    res_no_cap = evaluate_capacity_cap(
        consumer=c,
        installation=inst,
        billing_year=2025,
        billing_month=8,
        validated_import_kwh=Decimal("100"),
        validated_export_kwh=Decimal("200"),
        validation_status=ReadingValidationStatus.ESTIMATED,
        config=cfg_no_est_cap,
    )
    assert res_no_cap.status == ExportCapStatus.WITHIN_CAP
    assert res_no_cap.effective_export_kwh == Decimal("200")
    assert res_no_cap.forfeited_kwh == Decimal("0")

    # Plausibility ceiling math across Feb 2024 (29d), Feb 2026 (28d), Apr (30d), Jul (31d)
    assert compute_max_plausible_export(Decimal("4.0"), 2024, 2, cfg_no_est_cap) == Decimal("696.00")
    assert compute_max_plausible_export(Decimal("4.0"), 2026, 2, cfg_no_est_cap) == Decimal("672.00")
    assert compute_max_plausible_export(Decimal("4.0"), 2025, 4, cfg_no_est_cap) == Decimal("720.00")
    assert compute_max_plausible_export(Decimal("4.0"), 2025, 7, cfg_no_est_cap) == Decimal("744.00")

    # Zero accepted prior months on implausible Month 1 raises ValidationError under average_available
    with pytest.raises(ValidationError, match="zero accepted prior months"):
        estimate_from_accepted_history(
            consumer_id="C1",
            billing_year=2025,
            billing_month=4,
            raw_import_kwh=Decimal("100"),
            accepted_history=(),
            config=cfg_no_est_cap,
        )


def test_module1_zero_consumption_missing_reading_modes_and_audit_log() -> None:
    # Zero consumption (import=0, export=0) -> minimum bill = fixed charge + Rs 0.00 duty
    engine = _engine()
    engine.register_consumer(
        ConsumerRegistrationInput("CZ", "Zero Usage", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    r_z, b_z = engine.process_monthly_reading(MonthlyReadingInput("CZ", 2025, 4, Decimal("0"), Decimal("0")))
    assert r_z.export_cap_status == ExportCapStatus.NOT_APPLICABLE
    assert b_z.fixed_charge_rs == Decimal("100.00")
    assert b_z.energy_charge_rs == Decimal("0.00")
    assert b_z.electricity_duty_rs == Decimal("0.00")
    assert b_z.gross_bill_rs == Decimal("100.00")
    assert "No validation rejections" in format_audit_report(engine.get_audit_events())

    # Zero-fill missing reading policy works explicitly
    zero_miss_eng = _engine(validation={"missing_reading_policy": "zero_consumption"})
    zero_miss_eng.register_consumer(
        ConsumerRegistrationInput("CM", "Miss Zero", ConsumerCategory.COMMERCIAL, Decimal("3.0"), date(2024, 1, 1))
    )
    r_m, b_m = zero_miss_eng.process_missing_reading(
        consumer_id="CM", billing_year=2025, billing_month=4, bill_date=date(2025, 4, 30)
    )
    assert r_m.validation_status == ReadingValidationStatus.ESTIMATED
    assert b_m.fixed_charge_rs == Decimal("450.00")
    assert b_m.gross_bill_rs == Decimal("450.00")

    # Non-solar consumer with zero_export policy zeroes export and records audit note
    ns_zero = _engine(validation={"non_solar_nonzero_export_policy": "zero_export"})
    pl = evaluate_reading_plausibility(
        consumer_id="C_NS",
        billing_year=2025,
        billing_month=4,
        raw_import_kwh=Decimal("100"),
        raw_export_kwh=Decimal("40"),
        installation=None,
        config=ns_zero.config,
    )
    assert pl.validated_export_kwh == Decimal("0")
    assert pl.audit_note is not None and "NON_SOLAR_EXPORT_ZEROED" in pl.audit_note

    # Banking zero net case preserves bank unchanged
    bm = compute_net_and_bank_movement(
        validated_import_kwh=Decimal("100"),
        effective_export_kwh=Decimal("100"),
        previous_period=BillingPeriod(2025, 4),
        current_period=BillingPeriod(2025, 5),
        previous_closing_bank_kwh=Decimal("250"),
        has_solar=True,
    )
    assert bm.closing_bank_kwh == Decimal("250")
    assert bm.bank_drawn_kwh == Decimal("0")
    assert bm.surplus_banked_kwh == Decimal("0")

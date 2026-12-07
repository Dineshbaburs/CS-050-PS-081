"""Unit tests for Module 1 tariff slabs, fixed charges, electricity duty & boundary cases."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from shared.exceptions import UnresolvedRuleError
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    MonthlyReadingInput,
    SolarInstallationInput,
)
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_1_metering_billing.tests.conftest import build_test_config


def _setup(
    engine: Module1MeteringBillingEngine,
    *,
    cid: str = "C101",
    category: ConsumerCategory = ConsumerCategory.DOMESTIC,
    load_kw: str = "4.0",
    solar_kwp: str | None = "3.0",
) -> None:
    engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id=cid,
            consumer_name=f"Consumer {cid}",
            category=category,
            sanctioned_load_kw=Decimal(load_kw),
            connection_date=date(2024, 1, 1),
        )
    )
    if solar_kwp is not None:
        engine.register_solar_installation(
            SolarInstallationInput(
                installation_id=f"SOL-{cid}",
                consumer_id=cid,
                capacity_kwp=Decimal(solar_kwp),
                commissioning_date=date(2025, 4, 1),
                subsidy_eligible=True,
            )
        )


def test_domestic_progressive_slab_tiers_and_boundaries(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    cases = [
        ("C1", "80", Decimal("320.00")),     # Slab 1: 80 * 4.00
        ("C2", "100", Decimal("400.00")),    # Boundary 100
        ("C3", "150", Decimal("675.00")),    # 100*4 + 50*5.5 = 400 + 275
        ("C4", "200", Decimal("950.00")),    # Boundary 200: 400 + 550
        ("C5", "250", Decimal("1300.00")),   # 400 + 550 + 50*7 = 1300
        ("C6", "300", Decimal("1650.00")),   # Boundary 300: 400 + 550 + 700
        ("C7", "350", Decimal("2050.00")),   # Slab 4: 1650 + 50*8 = 2050
    ]
    for cid, billed_units, expected_energy in cases:
        _setup(configured_engine, cid=cid, load_kw="4.0", solar_kwp="3.0")
        _, bill = configured_engine.process_monthly_reading(
            MonthlyReadingInput(cid, 2025, 4, Decimal(billed_units), Decimal("0"))
        )
        assert bill.energy_charge_rs == expected_energy
        assert bill.fixed_charge_rs == Decimal("200.00")  # 4 * 50
        expected_duty = (expected_energy * Decimal("0.09")).quantize(Decimal("0.01"))
        assert bill.electricity_duty_rs == expected_duty
        assert bill.gross_bill_rs == Decimal("200.00") + expected_energy + expected_duty


def test_commercial_flat_tariff_and_solar_capacity_fixed_override(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    # Domestic override: load 3 kW < solar 6 kWp -> fixed billed on 6 kW = Rs 300.00 (BR-04, EC-09)
    _setup(configured_engine, cid="C_DOM", category=ConsumerCategory.DOMESTIC, load_kw="3.0", solar_kwp="6.0")
    _, b_dom = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C_DOM", 2025, 4, Decimal("100"), Decimal("100"))
    )
    assert b_dom.billing_capacity_kw == Decimal("6.0")
    assert b_dom.fixed_charge_rs == Decimal("300.00")
    assert b_dom.energy_charge_rs == Decimal("0.00")
    assert b_dom.electricity_duty_rs == Decimal("0.00")
    assert b_dom.gross_bill_rs == Decimal("300.00")  # EC-01 minimum bill

    # Commercial flat Rs 9.00 + 6% duty + Rs 150/kW fixed override (load 4 < solar 5 -> 5 * 150 = 750)
    _setup(configured_engine, cid="C_COM", category=ConsumerCategory.COMMERCIAL, load_kw="4.0", solar_kwp="5.0")
    _, b_com = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C_COM", 2025, 4, Decimal("300"), Decimal("50"))
    )
    assert b_com.billing_capacity_kw == Decimal("5.0")
    assert b_com.fixed_charge_rs == Decimal("750.00")
    assert b_com.energy_charge_rs == Decimal("2250.00")  # 250 * 9.00
    assert b_com.electricity_duty_rs == Decimal("135.00")  # 6% of 2250 (not on fixed!)
    assert b_com.gross_bill_rs == Decimal("3135.00")


def test_bank_drawdown_precedes_slabs_economic_effect(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    # Demonstrates BR-03: 150 net positive after 150 bank draw from 300 net yields Slab 1+2 rates, not Slab 3!
    _setup(configured_engine, cid="C_BR03", load_kw="5.0", solar_kwp="5.0")
    configured_engine.process_monthly_reading(
        MonthlyReadingInput("C_BR03", 2025, 4, Decimal("100"), Decimal("250"))  # bank = 150
    )
    _, b_may = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C_BR03", 2025, 5, Decimal("400"), Decimal("100"))  # net = 300, draw 150 -> billed 150
    )
    assert b_may.net_billed_units_kwh == Decimal("150")
    assert b_may.energy_charge_rs == Decimal("675.00")  # 100*4 + 50*5.50 (lower than top slab pricing!)


def test_ec02_bank_equals_positive_net_duty_handling(
    strict_default_engine: Module1MeteringBillingEngine,
) -> None:
    # Exact EC-02 configured: bank = 150, net = 150 -> billed = 0, energy = 0, duty base nonzero = Rs 675.00
    cfg = build_test_config({"tariff": {"ec02_zero_billed_duty_policy": "pre_drawdown_slab_charge"}})
    engine = Module1MeteringBillingEngine(config=cfg)
    _setup(engine, cid="C_EC02", load_kw="3.0", solar_kwp="3.0")

    engine.process_monthly_reading(
        MonthlyReadingInput("C_EC02", 2025, 4, Decimal("100"), Decimal("250"))  # bank = 150
    )
    _, b_may = engine.process_monthly_reading(
        MonthlyReadingInput("C_EC02", 2025, 5, Decimal("250"), Decimal("100"))  # net = 150 == bank 150
    )
    assert b_may.bank_drawn_kwh == Decimal("150")
    assert b_may.closing_bank_kwh == Decimal("0")
    assert b_may.net_billed_units_kwh == Decimal("0")
    assert b_may.energy_charge_rs == Decimal("0.00")
    assert b_may.duty_base_rs == Decimal("675.00")
    assert b_may.electricity_duty_rs == Decimal("60.75")  # 9% of 675.00
    assert b_may.gross_bill_rs == Decimal("210.75")      # 150 fixed + 0 energy + 60.75 duty

    # Unconfigured strict engine refuses to guess EC-02 formula
    _setup(strict_default_engine, cid="C_EC02_U", load_kw="3.0", solar_kwp="3.0")
    strict_default_engine.process_monthly_reading(
        MonthlyReadingInput("C_EC02_U", 2025, 4, Decimal("100"), Decimal("250"), bill_date=date(2025, 4, 30))
    )
    with pytest.raises(UnresolvedRuleError):
        strict_default_engine.process_monthly_reading(
            MonthlyReadingInput("C_EC02_U", 2025, 5, Decimal("250"), Decimal("100"), bill_date=date(2025, 5, 31))
        )

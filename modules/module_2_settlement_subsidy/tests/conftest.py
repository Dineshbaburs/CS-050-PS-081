"""Pytest fixtures and synthetic Module 1 contract DTO builders for standalone Module 2 testing."""

from __future__ import annotations

import copy
import json
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pytest

from shared.config import (
    DEFAULT_RULES_CONFIG_PATH,
    EngineConfig,
    get_settlement_year,
    load_engine_config,
)
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    MonthlyBillRecord,
    SolarInstallationRecord,
    make_bill_id,
    make_reading_id,
)
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine


def build_test_config(overrides: dict[str, Any] | None = None) -> EngineConfig:
    """Create EngineConfig from ps081_rules.json with explicit test policy overrides."""
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["payment"]["proration_denominator_policy"] = "30_days"
    raw["payment"]["late_day_count_start_policy"] = "from_due_date"
    raw["subsidy"]["require_eligible_flag"] = True
    if overrides:
        for section, values in overrides.items():
            target = raw.setdefault(section, {})
            if isinstance(target, dict) and isinstance(values, dict):
                target = copy.deepcopy(target)
                target.update(values)
                raw[section] = target
    return EngineConfig.from_mapping(raw)


def make_consumer(
    consumer_id: str = "C201",
    *,
    name: str = "Lakshmi Menon",
    category: ConsumerCategory = ConsumerCategory.DOMESTIC,
    load_kw: str = "3.0",
    connection_date: date = date(2024, 5, 1),
    has_solar: bool = True,
) -> ConsumerRecord:
    """Construct a contract-compliant Module 1 ConsumerRecord fixture."""
    return ConsumerRecord(
        consumer_id=consumer_id,
        consumer_name=name,
        category=category,
        sanctioned_load_kw=Decimal(load_kw),
        connection_date=connection_date,
        has_solar=has_solar,
    )


def make_installation(
    installation_id: str = "SOL-201",
    *,
    consumer_id: str = "C201",
    capacity_kwp: str = "2.5",
    commissioning_date: date = date(2025, 6, 10),
    subsidy_eligible: bool = True,
) -> SolarInstallationRecord:
    """Construct a contract-compliant Module 1 SolarInstallationRecord fixture."""
    return SolarInstallationRecord(
        installation_id=installation_id,
        consumer_id=consumer_id,
        capacity_kwp=Decimal(capacity_kwp),
        commissioning_date=commissioning_date,
        subsidy_eligible=subsidy_eligible,
    )


def make_bill(
    consumer_id: str = "C201",
    *,
    year: int = 2026,
    month: int = 3,
    closing_bank_kwh: str = "500",
    fixed_charge_rs: str = "200.00",
    energy_charge_rs: str = "800.00",
    electricity_duty_rs: str = "72.00",
    bill_date: date | None = None,
    gross_override_rs: Decimal | None = None,
    opening_bank_kwh: str = "0",
    net_units_kwh: str = "0",
    bank_drawn_kwh: str = "0",
    surplus_banked_kwh: str = "0",
    net_billed_units_kwh: str = "0",
) -> MonthlyBillRecord:
    """Construct a contract-compliant Module 1 MonthlyBillRecord without Module 1 runtime."""
    fixed = Decimal(fixed_charge_rs)
    energy = Decimal(energy_charge_rs)
    duty = Decimal(electricity_duty_rs)
    gross = gross_override_rs if gross_override_rs is not None else (fixed + energy + duty)
    resolved_bill_date = bill_date or date(year, month, 1)
    return MonthlyBillRecord(
        bill_id=make_bill_id(consumer_id, year, month),
        consumer_id=consumer_id,
        reading_id=make_reading_id(consumer_id, year, month),
        billing_year=year,
        billing_month=month,
        settlement_year=get_settlement_year(year, month),
        opening_bank_kwh=Decimal(opening_bank_kwh),
        net_units_kwh=Decimal(net_units_kwh),
        bank_drawn_kwh=Decimal(bank_drawn_kwh),
        surplus_banked_kwh=Decimal(surplus_banked_kwh),
        closing_bank_kwh=Decimal(closing_bank_kwh),
        net_billed_units_kwh=Decimal(net_billed_units_kwh),
        billing_capacity_kw=Decimal("3.0"),
        fixed_charge_rs=fixed,
        energy_charge_rs=energy,
        duty_base_rs=energy,
        electricity_duty_rs=duty,
        gross_bill_rs=gross,
        bill_date=resolved_bill_date,
        due_date=resolved_bill_date + timedelta(days=15),
        is_march_settlement_month=(month == 3),
    )


@pytest.fixture
def configured_engine() -> Module2SettlementSubsidyEngine:
    """Module 2 engine with explicit test policies enabled for resolved edge cases."""
    return Module2SettlementSubsidyEngine(config=build_test_config())


@pytest.fixture
def default_engine() -> Module2SettlementSubsidyEngine:
    """Module 2 engine backed directly by unedited ps081_rules.json."""
    return Module2SettlementSubsidyEngine(config=load_engine_config())

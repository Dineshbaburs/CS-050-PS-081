"""Standalone pytest configuration and config builders for Module 1 tests."""

from __future__ import annotations

import json
from typing import Any

import pytest

from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig
from modules.module_1_metering_billing import Module1MeteringBillingEngine


def build_test_config(overrides: dict[str, dict[str, Any]] | None = None) -> EngineConfig:
    """Load official PS-081 JSON rules with explicit test policy settings where needed."""
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["tariff"]["ec02_zero_billed_duty_policy"] = "pre_drawdown_slab_charge"
    raw["validation"]["estimation_target_fields"] = "import_and_export"
    raw["validation"]["early_month_fallback_policy"] = "reject_error"
    raw["validation"]["missing_reading_policy"] = "raise_error"
    raw["validation"]["non_solar_nonzero_export_policy"] = "reject"
    raw["net_metering"]["apply_cap_to_estimated_readings"] = True
    raw["precision"]["bill_date_derivation_policy"] = "month_end"

    if overrides:
        for sec, vals in overrides.items():
            raw[sec].update(vals)
    return EngineConfig.from_mapping(raw)


@pytest.fixture
def strict_default_engine() -> Module1MeteringBillingEngine:
    """Engine using unmodified ps081_rules.json (unconfirmed rules remain None)."""
    return Module1MeteringBillingEngine()


@pytest.fixture
def configured_engine() -> Module1MeteringBillingEngine:
    """Engine with explicit test policy overrides for full end-to-end execution."""
    return Module1MeteringBillingEngine(config=build_test_config())

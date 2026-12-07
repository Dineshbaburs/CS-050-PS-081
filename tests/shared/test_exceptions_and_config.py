"""Unit tests for shared exceptions and externalized PS-081 rule configuration."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from shared.config import (
    DEFAULT_RULES_CONFIG_PATH,
    EngineConfig,
    TariffConfig,
    TariffSlab,
    load_engine_config,
    require_resolved_policy,
)
from shared.exceptions import (
    ChronologyError,
    ConfigurationError,
    DuplicateRecordError,
    EntityNotFoundError,
    IntegrationContractError,
    SolarEngineError,
    UnresolvedRuleError,
    ValidationError,
)


def test_exception_hierarchy_and_metadata() -> None:
    subclasses = (
        ValidationError,
        DuplicateRecordError,
        EntityNotFoundError,
        ChronologyError,
        IntegrationContractError,
        UnresolvedRuleError,
        ConfigurationError,
    )
    for exc_cls in subclasses:
        err = exc_cls("sample error", code="ERR_CODE", details={"k": "v"})
        assert isinstance(err, SolarEngineError)
        assert err.message == "sample error"
        assert err.code == "ERR_CODE"
        assert err.details == {"k": "v"}


def test_default_ps081_config_matches_official_brief_values() -> None:
    assert DEFAULT_RULES_CONFIG_PATH.exists()
    cfg = load_engine_config()
    assert isinstance(cfg, EngineConfig)

    # BR-02 tariffs
    assert [(s.up_to_kwh, s.rate_rs) for s in cfg.tariff.domestic_slabs] == [
        (Decimal("100"), Decimal("4.00")),
        (Decimal("200"), Decimal("5.50")),
        (Decimal("300"), Decimal("7.00")),
        (None, Decimal("8.00")),
    ]
    assert cfg.tariff.commercial_flat_rate_rs == Decimal("9.00")

    # BR-04 fixed charges & BR-07 duties
    assert cfg.tariff.domestic_fixed_rate_rs == Decimal("50.00")
    assert cfg.tariff.commercial_fixed_rate_rs == Decimal("150.00")
    assert cfg.tariff.domestic_duty_rate == Decimal("0.09")
    assert cfg.tariff.commercial_duty_rate == Decimal("0.06")

    # BR-10 plausibility
    assert cfg.validation.plant_capacity_factor == Decimal("0.25")
    assert cfg.validation.hours_per_day == Decimal("24")
    assert cfg.validation.estimation_window_months == 3

    # BR-06 settlement
    assert cfg.settlement.feed_in_tariff_rs == Decimal("3.00")
    assert cfg.settlement.settlement_month == 3
    assert cfg.settlement.credit_note_non_cash is True
    assert cfg.settlement.suppress_zero_credit_note is True

    # BR-08 & BR-09 subsidy
    assert cfg.subsidy.scheme_effective_month == 4
    assert cfg.subsidy.scheme_effective_day == 1
    assert cfg.subsidy.tier1_max_kw == Decimal("2")
    assert cfg.subsidy.tier1_rate_per_kw_rs == Decimal("30000")
    assert cfg.subsidy.tier2_max_kw == Decimal("3")
    assert cfg.subsidy.tier2_rate_per_kw_rs == Decimal("18000")
    assert cfg.subsidy.max_subsidy_cap_rs == Decimal("78000")
    assert cfg.subsidy.inspection_window_days == 90
    assert cfg.subsidy.lapse_refiling_penalty_rate == Decimal("0.10")
    assert cfg.subsidy.disbursement_delay_days == 30

    # BR-11 payment
    assert cfg.payment.grace_period_days == 15
    assert cfg.payment.monthly_interest_rate == Decimal("0.015")


def test_unresolved_brief_policies_raise_explicit_error_when_unset() -> None:
    cfg = load_engine_config()
    with pytest.raises(UnresolvedRuleError):
        require_resolved_policy(cfg.tariff.ec02_zero_billed_duty_policy, "EC-02", "nonzero duty base")
    with pytest.raises(UnresolvedRuleError):
        require_resolved_policy(cfg.subsidy.prior_year_subsidy_policy, "EC-05", "31 March rate")
    with pytest.raises(UnresolvedRuleError):
        require_resolved_policy(cfg.payment.proration_denominator_policy, "BR-11", "day denominator")
    assert require_resolved_policy("30_days", "BR-11", "day denominator") == "30_days"


def test_invalid_config_raises_configuration_error(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.json"
    with pytest.raises(ConfigurationError):
        load_engine_config(missing)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_engine_config(bad_json)

    with pytest.raises(ConfigurationError):
        TariffConfig(
            domestic_slabs=(
                TariffSlab(Decimal("200"), Decimal("4.00")),
                TariffSlab(Decimal("100"), Decimal("5.50")),
                TariffSlab(None, Decimal("8.00")),
            ),
            commercial_flat_rate_rs=Decimal("9.00"),
            domestic_fixed_rate_rs=Decimal("50.00"),
            commercial_fixed_rate_rs=Decimal("150.00"),
            domestic_duty_rate=Decimal("0.09"),
            commercial_duty_rate=Decimal("0.06"),
        )


def test_custom_external_config_override(tmp_path: Path) -> None:
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["payment"]["proration_denominator_policy"] = "30_days"
    custom_path = tmp_path / "custom_rules.json"
    custom_path.write_text(json.dumps(raw), encoding="utf-8")

    cfg = load_engine_config(custom_path)
    assert cfg.payment.proration_denominator_policy == "30_days"

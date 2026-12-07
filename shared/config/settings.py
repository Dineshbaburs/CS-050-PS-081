"""Externalized rule configuration dataclasses and JSON loader for CS-050 PS-081."""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping

from shared.config.precision import SUPPORTED_ROUNDING_MODES, to_decimal
from shared.exceptions.errors import ConfigurationError, UnresolvedRuleError

DEFAULT_RULES_CONFIG_PATH = Path(__file__).resolve().with_name("ps081_rules.json")


def _require_section(raw: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    section = raw.get(key)
    if not isinstance(section, Mapping):
        raise ConfigurationError(
            f"Missing or invalid configuration section '{key}'.",
            code="INVALID_CONFIG_SECTION",
        )
    return section


def _require_int(section: Mapping[str, Any], key: str) -> int:
    val = section.get(key)
    if isinstance(val, bool) or not isinstance(val, int):
        raise ConfigurationError(f"Config key '{key}' must be an integer, got {val!r}.")
    return val


def _require_bool(section: Mapping[str, Any], key: str) -> bool:
    val = section.get(key)
    if not isinstance(val, bool):
        raise ConfigurationError(f"Config key '{key}' must be a boolean, got {val!r}.")
    return val


def _optional_str(section: Mapping[str, Any], key: str) -> str | None:
    val = section.get(key)
    if val is None:
        return None
    if not isinstance(val, str) or not val.strip():
        raise ConfigurationError(f"Config key '{key}' must be null or a non-empty string.")
    return val.strip()


def _optional_bool(section: Mapping[str, Any], key: str) -> bool | None:
    val = section.get(key)
    if val is None:
        return None
    if not isinstance(val, bool):
        raise ConfigurationError(f"Config key '{key}' must be null or boolean.")
    return val


def require_resolved_policy(policy_value: Any, rule_ref: str, description: str) -> Any:
    """Guard open brief ambiguities: raise UnresolvedRuleError when unset instead of guessing."""
    if policy_value is None:
        raise UnresolvedRuleError(
            f"Rule {rule_ref} requires confirmation/configuration before evaluation: {description}",
            code="UNRESOLVED_RULE",
            details={"rule_ref": rule_ref, "description": description},
        )
    return policy_value


@dataclass(frozen=True)
class TariffSlab:
    """Single progressive tariff tier (inclusive upper kWh bound or None for open top tier)."""

    up_to_kwh: Decimal | None
    rate_rs: Decimal

    def __post_init__(self) -> None:
        if self.up_to_kwh is not None and to_decimal(self.up_to_kwh, "up_to_kwh") <= 0:
            raise ConfigurationError("TariffSlab up_to_kwh must be > 0 when set.")
        if to_decimal(self.rate_rs, "rate_rs") < 0:
            raise ConfigurationError("TariffSlab rate_rs cannot be negative.")


@dataclass(frozen=True)
class TariffConfig:
    """Tariff slabs, fixed charges, and electricity duty percentages (BR-02, BR-04, BR-07)."""

    domestic_slabs: tuple[TariffSlab, ...]
    commercial_flat_rate_rs: Decimal
    domestic_fixed_rate_rs: Decimal
    commercial_fixed_rate_rs: Decimal
    domestic_duty_rate: Decimal
    commercial_duty_rate: Decimal
    ec02_zero_billed_duty_policy: str | None = None

    def __post_init__(self) -> None:
        if not self.domestic_slabs:
            raise ConfigurationError("domestic_slabs cannot be empty.")
        prev_bound: Decimal | None = Decimal("0")
        for idx, slab in enumerate(self.domestic_slabs):
            if slab.up_to_kwh is None:
                if idx != len(self.domestic_slabs) - 1:
                    raise ConfigurationError("Open-ended tariff slab must be the final slab.")
            else:
                if prev_bound is None or slab.up_to_kwh <= prev_bound:
                    raise ConfigurationError("Domestic tariff slab upper bounds must strictly increase.")
                prev_bound = slab.up_to_kwh
        if self.domestic_slabs[-1].up_to_kwh is not None:
            raise ConfigurationError("Final domestic tariff slab must have up_to_kwh=None.")


@dataclass(frozen=True)
class MeterValidationConfig:
    """Plausibility factor and historical estimation configuration (BR-10)."""

    plant_capacity_factor: Decimal
    hours_per_day: Decimal
    estimation_window_months: int
    estimation_target_fields: str | None = None
    early_month_fallback_policy: str | None = None
    missing_reading_policy: str | None = None
    non_solar_nonzero_export_policy: str | None = None


@dataclass(frozen=True)
class NetMeteringConfig:
    """Settlement cycle boundary and solar capacity cap configuration (BR-01, BR-03, BR-05)."""

    settlement_start_month: int
    settlement_end_month: int
    capacity_cap_ratio: Decimal
    apply_cap_to_estimated_readings: bool | None = None


@dataclass(frozen=True)
class SettlementConfig:
    """March annual settlement feed-in rate and credit note configuration (BR-06, BR-12)."""

    feed_in_tariff_rs: Decimal
    settlement_month: int
    credit_note_non_cash: bool
    suppress_zero_credit_note: bool
    multi_year_credit_rollover: bool | None = None


@dataclass(frozen=True)
class SubsidyConfig:
    """Central capital subsidy tiers, cap, and inspection window configuration (BR-08, BR-09)."""

    scheme_effective_month: int
    scheme_effective_day: int
    tier1_max_kw: Decimal
    tier1_rate_per_kw_rs: Decimal
    tier2_max_kw: Decimal
    tier2_rate_per_kw_rs: Decimal
    max_subsidy_cap_rs: Decimal
    inspection_window_days: int
    lapse_refiling_penalty_rate: Decimal
    disbursement_delay_days: int
    prior_year_subsidy_policy: str | None = None
    require_eligible_flag: bool | None = None


@dataclass(frozen=True)
class PaymentConfig:
    """Grace period and simple late interest configuration (BR-11)."""

    grace_period_days: int
    monthly_interest_rate: Decimal
    proration_denominator_policy: str | None = None
    late_day_count_start_policy: str | None = None


@dataclass(frozen=True)
class PrecisionConfig:
    """Currency/kWh rounding precision and date derivation policy configuration."""

    currency_decimal_places: int
    kwh_decimal_places: int
    rounding_mode: str
    bill_date_derivation_policy: str | None = None

    def __post_init__(self) -> None:
        if self.currency_decimal_places < 0 or self.kwh_decimal_places < 0:
            raise ConfigurationError("Decimal places cannot be negative.")
        if self.rounding_mode not in SUPPORTED_ROUNDING_MODES:
            raise ConfigurationError(f"Unsupported rounding_mode: {self.rounding_mode!r}.")


@dataclass(frozen=True)
class EngineConfig:
    """Root configuration object shared by Module 1, Module 2, and Application."""

    tariff: TariffConfig
    validation: MeterValidationConfig
    net_metering: NetMeteringConfig
    settlement: SettlementConfig
    subsidy: SubsidyConfig
    payment: PaymentConfig
    precision: PrecisionConfig

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> EngineConfig:
        """Build an EngineConfig from a validated dictionary/JSON mapping."""
        t_sec = _require_section(raw, "tariff")
        slabs_raw = t_sec.get("domestic_slabs")
        if not isinstance(slabs_raw, list) or not slabs_raw:
            raise ConfigurationError("tariff.domestic_slabs must be a non-empty list.")
        slabs = tuple(
            TariffSlab(
                up_to_kwh=None
                if item.get("up_to_kwh") is None
                else to_decimal(item["up_to_kwh"], "tariff.up_to_kwh"),
                rate_rs=to_decimal(item["rate_rs"], "tariff.rate_rs"),
            )
            for item in slabs_raw
        )

        v_sec = _require_section(raw, "validation")
        nm_sec = _require_section(raw, "net_metering")
        st_sec = _require_section(raw, "settlement")
        sb_sec = _require_section(raw, "subsidy")
        py_sec = _require_section(raw, "payment")
        pr_sec = _require_section(raw, "precision")

        return cls(
            tariff=TariffConfig(
                domestic_slabs=slabs,
                commercial_flat_rate_rs=to_decimal(t_sec["commercial_flat_rate_rs"], "commercial_flat_rate_rs"),
                domestic_fixed_rate_rs=to_decimal(t_sec["domestic_fixed_rate_rs"], "domestic_fixed_rate_rs"),
                commercial_fixed_rate_rs=to_decimal(t_sec["commercial_fixed_rate_rs"], "commercial_fixed_rate_rs"),
                domestic_duty_rate=to_decimal(t_sec["domestic_duty_rate"], "domestic_duty_rate"),
                commercial_duty_rate=to_decimal(t_sec["commercial_duty_rate"], "commercial_duty_rate"),
                ec02_zero_billed_duty_policy=_optional_str(t_sec, "ec02_zero_billed_duty_policy"),
            ),
            validation=MeterValidationConfig(
                plant_capacity_factor=to_decimal(v_sec["plant_capacity_factor"], "plant_capacity_factor"),
                hours_per_day=to_decimal(v_sec["hours_per_day"], "hours_per_day"),
                estimation_window_months=_require_int(v_sec, "estimation_window_months"),
                estimation_target_fields=_optional_str(v_sec, "estimation_target_fields"),
                early_month_fallback_policy=_optional_str(v_sec, "early_month_fallback_policy"),
                missing_reading_policy=_optional_str(v_sec, "missing_reading_policy"),
                non_solar_nonzero_export_policy=_optional_str(v_sec, "non_solar_nonzero_export_policy"),
            ),
            net_metering=NetMeteringConfig(
                settlement_start_month=_require_int(nm_sec, "settlement_start_month"),
                settlement_end_month=_require_int(nm_sec, "settlement_end_month"),
                capacity_cap_ratio=to_decimal(nm_sec["capacity_cap_ratio"], "capacity_cap_ratio"),
                apply_cap_to_estimated_readings=_optional_bool(nm_sec, "apply_cap_to_estimated_readings"),
            ),
            settlement=SettlementConfig(
                feed_in_tariff_rs=to_decimal(st_sec["feed_in_tariff_rs"], "feed_in_tariff_rs"),
                settlement_month=_require_int(st_sec, "settlement_month"),
                credit_note_non_cash=_require_bool(st_sec, "credit_note_non_cash"),
                suppress_zero_credit_note=_require_bool(st_sec, "suppress_zero_credit_note"),
                multi_year_credit_rollover=_optional_bool(st_sec, "multi_year_credit_rollover"),
            ),
            subsidy=SubsidyConfig(
                scheme_effective_month=_require_int(sb_sec, "scheme_effective_month"),
                scheme_effective_day=_require_int(sb_sec, "scheme_effective_day"),
                tier1_max_kw=to_decimal(sb_sec["tier1_max_kw"], "tier1_max_kw"),
                tier1_rate_per_kw_rs=to_decimal(sb_sec["tier1_rate_per_kw_rs"], "tier1_rate_per_kw_rs"),
                tier2_max_kw=to_decimal(sb_sec["tier2_max_kw"], "tier2_max_kw"),
                tier2_rate_per_kw_rs=to_decimal(sb_sec["tier2_rate_per_kw_rs"], "tier2_rate_per_kw_rs"),
                max_subsidy_cap_rs=to_decimal(sb_sec["max_subsidy_cap_rs"], "max_subsidy_cap_rs"),
                inspection_window_days=_require_int(sb_sec, "inspection_window_days"),
                lapse_refiling_penalty_rate=to_decimal(sb_sec["lapse_refiling_penalty_rate"], "lapse_refiling_penalty_rate"),
                disbursement_delay_days=_require_int(sb_sec, "disbursement_delay_days"),
                prior_year_subsidy_policy=_optional_str(sb_sec, "prior_year_subsidy_policy"),
                require_eligible_flag=_optional_bool(sb_sec, "require_eligible_flag"),
            ),
            payment=PaymentConfig(
                grace_period_days=_require_int(py_sec, "grace_period_days"),
                monthly_interest_rate=to_decimal(py_sec["monthly_interest_rate"], "monthly_interest_rate"),
                proration_denominator_policy=_optional_str(py_sec, "proration_denominator_policy"),
                late_day_count_start_policy=_optional_str(py_sec, "late_day_count_start_policy"),
            ),
            precision=PrecisionConfig(
                currency_decimal_places=_require_int(pr_sec, "currency_decimal_places"),
                kwh_decimal_places=_require_int(pr_sec, "kwh_decimal_places"),
                rounding_mode=str(pr_sec["rounding_mode"]),
                bill_date_derivation_policy=_optional_str(pr_sec, "bill_date_derivation_policy"),
            ),
        )


def load_engine_config(config_path: str | Path | None = None) -> EngineConfig:
    """Load EngineConfig from external JSON configuration (defaults to ps081_rules.json)."""
    path = DEFAULT_RULES_CONFIG_PATH if config_path is None else Path(config_path)
    try:
        raw_text = path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except OSError as exc:
        raise ConfigurationError(f"Unable to read config file '{path}': {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigurationError(f"Invalid JSON in config file '{path}': {exc}") from exc

    if not isinstance(data, Mapping):
        raise ConfigurationError("Root JSON configuration must be an object.")
    return EngineConfig.from_mapping(data)

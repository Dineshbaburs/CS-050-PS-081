"""Pure BR-08 central subsidy tier and BR-09 re-filing penalty math in Decimal."""

from __future__ import annotations

from decimal import Decimal

from shared.config import ZERO, ZERO_CURRENCY, EngineConfig, quantize_currency


def calculate_base_subsidy(capacity_kwp: Decimal, config: EngineConfig) -> Decimal:
    """Compute tiered domestic central subsidy up to Rs 78,000 cap (BR-08, EC-03)."""
    tier1_max = config.subsidy.tier1_max_kw
    tier2_max = config.subsidy.tier2_max_kw
    tier1_rate = config.subsidy.tier1_rate_per_kw_rs
    tier2_rate = config.subsidy.tier2_rate_per_kw_rs
    cap = config.subsidy.max_subsidy_cap_rs

    tier1_kw = min(capacity_kwp, tier1_max)
    tier2_span = max(ZERO, tier2_max - tier1_max)
    tier2_kw = min(max(ZERO, capacity_kwp - tier1_max), tier2_span)

    raw_subsidy = (tier1_kw * tier1_rate) + (tier2_kw * tier2_rate)
    capped = min(raw_subsidy, cap)
    return quantize_currency(
        capped,
        places=config.precision.currency_decimal_places,
        rounding_mode=config.precision.rounding_mode,
    )


def apply_lapse_penalty(base_subsidy_rs: Decimal, config: EngineConfig) -> tuple[Decimal, Decimal]:
    """Compute 10% re-filing penalty deduction and net payable subsidy (BR-09)."""
    places = config.precision.currency_decimal_places
    mode = config.precision.rounding_mode
    penalty = quantize_currency(
        base_subsidy_rs * config.subsidy.lapse_refiling_penalty_rate,
        places=places,
        rounding_mode=mode,
    )
    final_amount = quantize_currency(
        max(ZERO_CURRENCY, base_subsidy_rs - penalty),
        places=places,
        rounding_mode=mode,
    )
    return penalty, final_amount

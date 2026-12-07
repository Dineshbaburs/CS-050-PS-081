"""Pure BR-02 progressive domestic slab and flat commercial energy tariff calculations."""

from __future__ import annotations

from decimal import Decimal

from shared.config import ZERO, ZERO_CURRENCY, EngineConfig, quantize_currency
from shared.models import ConsumerCategory


def calculate_energy_charge(
    *,
    category: ConsumerCategory,
    net_billed_units_kwh: Decimal,
    config: EngineConfig,
) -> Decimal:
    """Calculate monthly energy charge strictly on net billed units (BR-02)."""
    if net_billed_units_kwh <= ZERO:
        return quantize_currency(
            ZERO_CURRENCY,
            places=config.precision.currency_decimal_places,
            rounding_mode=config.precision.rounding_mode,
        )

    if category == ConsumerCategory.COMMERCIAL:
        raw_charge = net_billed_units_kwh * config.tariff.commercial_flat_rate_rs
    else:
        raw_charge = ZERO
        remaining = net_billed_units_kwh
        prev_limit = ZERO
        for slab in config.tariff.domestic_slabs:
            if remaining <= ZERO:
                break
            if slab.up_to_kwh is None:
                slice_units = remaining
            else:
                band_width = slab.up_to_kwh - prev_limit
                slice_units = min(remaining, band_width)
                prev_limit = slab.up_to_kwh
            raw_charge += slice_units * slab.rate_rs
            remaining -= slice_units

    return quantize_currency(
        raw_charge,
        places=config.precision.currency_decimal_places,
        rounding_mode=config.precision.rounding_mode,
    )

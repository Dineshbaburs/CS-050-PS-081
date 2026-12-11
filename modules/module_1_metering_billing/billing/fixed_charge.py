"""Pure BR-04 monthly fixed charge calculation (sanctioned load vs solar capacity override)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import EngineConfig, quantize_currency
from shared.models import ConsumerCategory, ConsumerRecord, SolarInstallationRecord


@dataclass(frozen=True)
class FixedChargeResult:
    """Computed billing capacity base and monthly fixed charge."""

    billing_capacity_kw: Decimal
    fixed_charge_rs: Decimal
    capacity_override_applied: bool


def calculate_fixed_charge(
    *,
    consumer: ConsumerRecord,
    installation: SolarInstallationRecord | None,
    config: EngineConfig,
    billing_year: int | None = None,
    billing_month: int | None = None,
) -> FixedChargeResult:
    """Compute BR-04 fixed charge on max(sanctioned_load_kw, solar capacity_kwp)."""
    commissioned = installation is not None and (
        billing_year is None
        or billing_month is None
        or (billing_year, billing_month)
        >= (installation.commissioning_date.year, installation.commissioning_date.month)
    )
    if commissioned and installation is not None and installation.capacity_kwp > consumer.sanctioned_load_kw:
        capacity_kw = installation.capacity_kwp
        override = True
    else:
        capacity_kw = consumer.sanctioned_load_kw
        override = False

    rate = (
        config.tariff.domestic_fixed_rate_rs
        if consumer.category == ConsumerCategory.DOMESTIC
        else config.tariff.commercial_fixed_rate_rs
    )
    amount = quantize_currency(
        capacity_kw * rate,
        places=config.precision.currency_decimal_places,
        rounding_mode=config.precision.rounding_mode,
    )
    return FixedChargeResult(
        billing_capacity_kw=capacity_kw,
        fixed_charge_rs=amount,
        capacity_override_applied=override,
    )

"""Pure BR-07 statutory electricity duty calculation with EC-02 edge policy hook."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import (
    ZERO,
    ZERO_CURRENCY,
    EngineConfig,
    quantize_currency,
    require_resolved_policy,
)
from shared.exceptions import ValidationError
from shared.models import ConsumerCategory
from modules.module_1_metering_billing.billing.tariff_slabs import calculate_energy_charge


@dataclass(frozen=True)
class ElectricityDutyResult:
    """Computed electricity duty base and statutory duty amount."""

    duty_base_rs: Decimal
    electricity_duty_rs: Decimal


def calculate_electricity_duty(
    *,
    category: ConsumerCategory,
    net_units_kwh: Decimal,
    net_billed_units_kwh: Decimal,
    billed_energy_charge_rs: Decimal,
    config: EngineConfig,
) -> ElectricityDutyResult:
    """Compute statutory electricity duty (9% domestic / 6% commercial on energy charge only)."""
    duty_rate = (
        config.tariff.domestic_duty_rate
        if category == ConsumerCategory.DOMESTIC
        else config.tariff.commercial_duty_rate
    )
    places = config.precision.currency_decimal_places
    mode = config.precision.rounding_mode

    if net_billed_units_kwh > ZERO:
        duty = quantize_currency(
            billed_energy_charge_rs * duty_rate,
            places=places,
            rounding_mode=mode,
        )
        return ElectricityDutyResult(duty_base_rs=billed_energy_charge_rs, electricity_duty_rs=duty)

    # EC-02: Banked units >= net positive units -> net billed is 0, while pre-drawdown net_units > 0.
    if net_units_kwh > ZERO and net_billed_units_kwh == ZERO:
        policy = require_resolved_policy(
            config.tariff.ec02_zero_billed_duty_policy,
            "EC-02",
            "duty base when banked units exactly cancel positive net units (billed units = 0)",
        )
        if policy == "pre_drawdown_slab_charge":
            duty_base = calculate_energy_charge(
                category=category,
                net_billed_units_kwh=net_units_kwh,
                config=config,
            )
            duty = quantize_currency(duty_base * duty_rate, places=places, rounding_mode=mode)
            return ElectricityDutyResult(duty_base_rs=duty_base, electricity_duty_rs=duty)
        if policy == "zero_duty":
            zero_amt = quantize_currency(ZERO_CURRENCY, places=places, rounding_mode=mode)
            return ElectricityDutyResult(duty_base_rs=zero_amt, electricity_duty_rs=zero_amt)
        raise ValidationError(
            f"Unsupported ec02_zero_billed_duty_policy: {policy!r}.",
            code="INVALID_POLICY",
        )

    # EC-01 / Surplus month: net <= 0 -> duty on zero energy = Rs 0.00.
    zero_amt = quantize_currency(ZERO_CURRENCY, places=places, rounding_mode=mode)
    return ElectricityDutyResult(duty_base_rs=zero_amt, electricity_duty_rs=zero_amt)

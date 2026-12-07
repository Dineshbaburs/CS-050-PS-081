"""Pure BR-01, BR-03, BR-06 netting and energy-banking calculations."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import ZERO, BillingPeriod


@dataclass(frozen=True)
class BankingComputationResult:
    """Monthly net energy and energy-bank movement before tariff slab calculation."""

    opening_bank_kwh: Decimal
    net_units_kwh: Decimal
    bank_drawn_kwh: Decimal
    surplus_banked_kwh: Decimal
    closing_bank_kwh: Decimal
    net_billed_units_kwh: Decimal
    april_reset_applied: bool


def compute_net_and_bank_movement(
    *,
    validated_import_kwh: Decimal,
    effective_export_kwh: Decimal,
    previous_period: BillingPeriod | None,
    current_period: BillingPeriod,
    previous_closing_bank_kwh: Decimal,
    has_solar: bool,
) -> BankingComputationResult:
    """Compute monthly net energy and apply BR-03 bank drawdown BEFORE slabs."""
    if not has_solar:
        return BankingComputationResult(
            opening_bank_kwh=ZERO,
            net_units_kwh=validated_import_kwh,
            bank_drawn_kwh=ZERO,
            surplus_banked_kwh=ZERO,
            closing_bank_kwh=ZERO,
            net_billed_units_kwh=validated_import_kwh,
            april_reset_applied=False,
        )

    # BR-06: Bank carries month-to-month within April-March and resets to 0 on 1 April.
    april_reset = (
        previous_period is not None
        and previous_period.settlement_year != current_period.settlement_year
    )
    opening_bank = ZERO if april_reset else previous_closing_bank_kwh

    net_units = validated_import_kwh - effective_export_kwh
    if net_units > ZERO:
        bank_drawn = min(opening_bank, net_units)
        surplus_banked = ZERO
        closing_bank = opening_bank - bank_drawn
        net_billed = net_units - bank_drawn
    elif net_units < ZERO:
        bank_drawn = ZERO
        surplus_banked = abs(net_units)
        closing_bank = opening_bank + surplus_banked
        net_billed = ZERO
    else:
        bank_drawn = ZERO
        surplus_banked = ZERO
        closing_bank = opening_bank
        net_billed = ZERO

    return BankingComputationResult(
        opening_bank_kwh=opening_bank,
        net_units_kwh=net_units,
        bank_drawn_kwh=bank_drawn,
        surplus_banked_kwh=surplus_banked,
        closing_bank_kwh=closing_bank,
        net_billed_units_kwh=net_billed,
        april_reset_applied=april_reset,
    )

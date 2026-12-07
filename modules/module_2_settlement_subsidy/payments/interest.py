"""Pure BR-11 simple late-payment interest formulas (excluding duty & credit offsets)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from shared.config import (
    ZERO_CURRENCY,
    EngineConfig,
    days_in_month,
    quantize_currency,
    require_resolved_policy,
)
from shared.exceptions import ValidationError
from shared.models import MonthlyBillRecord


@dataclass(frozen=True)
class LateInterestResult:
    """Computed grace-period and simple late-payment interest breakdown (BR-11, EC-11)."""

    is_late: bool
    days_late: int
    late_interest_base_rs: Decimal
    late_interest_rs: Decimal


def _resolve_proration_denominator(bill: MonthlyBillRecord, policy: str) -> Decimal:
    if policy == "30_days":
        return Decimal("30")
    if policy == "days_in_bill_month":
        return Decimal(days_in_month(bill.billing_year, bill.billing_month))
    if policy == "365_div_12":
        return Decimal("365") / Decimal("12")
    raise ValidationError(
        f"Unsupported proration_denominator_policy: {policy!r}.",
        code="INVALID_POLICY",
    )


def _resolve_days_late(bill: MonthlyBillRecord, payment_date: date, policy: str) -> int:
    if policy == "from_due_date":
        return (payment_date - bill.due_date).days
    if policy == "from_bill_date":
        return (payment_date - bill.bill_date).days
    raise ValidationError(
        f"Unsupported late_day_count_start_policy: {policy!r}.",
        code="INVALID_POLICY",
    )


def calculate_late_interest(
    *,
    bill: MonthlyBillRecord,
    payment_date: date,
    config: EngineConfig,
) -> LateInterestResult:
    """Compute 1.5%/mo simple late interest on (energy + fixed) excluding duty (BR-11)."""
    places = config.precision.currency_decimal_places
    mode = config.precision.rounding_mode

    # BR-11 explicit base: fixed_charge_rs + energy_charge_rs (electricity_duty_rs excluded).
    base = quantize_currency(
        bill.fixed_charge_rs + bill.energy_charge_rs,
        places=places,
        rounding_mode=mode,
    )

    if payment_date <= bill.due_date:
        return LateInterestResult(
            is_late=False,
            days_late=0,
            late_interest_base_rs=base,
            late_interest_rs=quantize_currency(ZERO_CURRENCY, places=places, rounding_mode=mode),
        )

    start_policy = require_resolved_policy(
        config.payment.late_day_count_start_policy,
        "UQ-11",
        "late interest day-count start boundary (from_due_date vs from_bill_date)",
    )
    denom_policy = require_resolved_policy(
        config.payment.proration_denominator_policy,
        "UQ-11",
        "daily proration denominator for 1.5%/month simple late interest",
    )
    days_late = _resolve_days_late(bill, payment_date, start_policy)
    denominator = _resolve_proration_denominator(bill, denom_policy)

    raw_interest = base * (config.payment.monthly_interest_rate / denominator) * Decimal(days_late)
    interest = quantize_currency(raw_interest, places=places, rounding_mode=mode)
    return LateInterestResult(
        is_late=True,
        days_late=days_late,
        late_interest_base_rs=base,
        late_interest_rs=interest,
    )

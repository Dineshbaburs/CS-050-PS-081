"""Primitive input validation utilities shared across Module 1, Module 2, and Application."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from shared.config.periods import (
    BillingPeriod,
    parse_iso_date,
    validate_year_month,
)
from shared.config.precision import ZERO, to_decimal
from shared.exceptions.errors import ChronologyError, ValidationError
from shared.models.identifiers import normalize_identifier


def require_non_empty_id(value: str, field_name: str = "id") -> str:
    """Validate and normalize a required identifier string."""
    return normalize_identifier(value, field_name)


def require_non_empty_text(value: str, field_name: str = "text") -> str:
    """Validate and trim a required human-readable text field."""
    if not isinstance(value, str):
        raise ValidationError(
            f"Field '{field_name}' must be a string, got {type(value).__name__}.",
            code="INVALID_TEXT_TYPE",
        )
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(
            f"Field '{field_name}' cannot be empty or whitespace.",
            code="EMPTY_TEXT",
            details={"field": field_name},
        )
    return cleaned


def require_positive_decimal(
    value: Decimal | int | str,
    field_name: str = "value",
) -> Decimal:
    """Ensure a field parses as a finite Decimal strictly > 0."""
    dec = to_decimal(value, field_name)
    if dec <= ZERO:
        raise ValidationError(
            f"Field '{field_name}' must be > 0, got {dec}.",
            code="NON_POSITIVE_VALUE",
            details={"field": field_name, "value": str(dec)},
        )
    return dec


def require_non_negative_decimal(
    value: Decimal | int | str,
    field_name: str = "value",
) -> Decimal:
    """Ensure a field parses as a finite Decimal >= 0."""
    dec = to_decimal(value, field_name)
    if dec < ZERO:
        raise ValidationError(
            f"Field '{field_name}' cannot be negative, got {dec}.",
            code="NEGATIVE_VALUE",
            details={"field": field_name, "value": str(dec)},
        )
    return dec


def require_percentage_rate(
    value: Decimal | int | str,
    field_name: str = "rate",
) -> Decimal:
    """Ensure a decimal rate ratio satisfies 0 <= rate <= 1."""
    dec = to_decimal(value, field_name)
    if dec < ZERO or dec > Decimal("1"):
        raise ValidationError(
            f"Field '{field_name}' rate must be between 0 and 1 inclusive, got {dec}.",
            code="RATE_OUT_OF_RANGE",
            details={"field": field_name, "value": str(dec)},
        )
    return dec


def validate_billing_period(billing_year: int, billing_month: int) -> BillingPeriod:
    """Validate (year, month) integers and return a BillingPeriod value object."""
    year, month = validate_year_month(billing_year, billing_month)
    return BillingPeriod(year=year, month=month)


def validate_date_order(
    earlier: date | str,
    later: date | str,
    earlier_name: str = "start_date",
    later_name: str = "end_date",
) -> tuple[date, date]:
    """Validate that earlier_date <= later_date, raising ChronologyError otherwise."""
    earlier_dt = parse_iso_date(earlier, earlier_name)
    later_dt = parse_iso_date(later, later_name)
    if later_dt < earlier_dt:
        raise ChronologyError(
            f"{later_name} ({later_dt.isoformat()}) cannot precede {earlier_name} ({earlier_dt.isoformat()}).",
            code="DATE_ORDER_ERROR",
            details={earlier_name: earlier_dt.isoformat(), later_name: later_dt.isoformat()},
        )
    return earlier_dt, later_dt


def validate_chronological_period(
    previous: BillingPeriod | None,
    current: BillingPeriod,
) -> None:
    """Ensure incoming billing period is strictly later than previous billed period."""
    if previous is not None and current <= previous:
        raise ChronologyError(
            f"Billing period {current.period_key} must follow previous period {previous.period_key}.",
            code="OUT_OF_ORDER_PERIOD",
            details={"previous": previous.period_key, "current": current.period_key},
        )

"""Currency, Decimal arithmetic, and rounding utilities for CS-050 PS-081."""

from __future__ import annotations

from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
)

from shared.exceptions.errors import ValidationError

ZERO = Decimal("0")
ZERO_CURRENCY = Decimal("0.00")

SUPPORTED_ROUNDING_MODES: dict[str, str] = {
    "ROUND_HALF_UP": ROUND_HALF_UP,
    "ROUND_HALF_EVEN": ROUND_HALF_EVEN,
}


def to_decimal(
    value: Decimal | int | str,
    field_name: str = "value",
    *,
    allow_float: bool = False,
) -> Decimal:
    """Convert an exact value to a finite Decimal; reject booleans and binary floats by default."""
    if isinstance(value, bool):
        raise ValidationError(
            f"Field '{field_name}' cannot be a boolean.",
            code="INVALID_NUMERIC_TYPE",
            details={"field": field_name, "received_type": type(value).__name__},
        )
    if isinstance(value, float) and not allow_float:
        raise ValidationError(
            f"Field '{field_name}' must use Decimal, int, or str instead of binary float.",
            code="FLOAT_NOT_ALLOWED",
            details={"field": field_name},
        )
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError(
            f"Field '{field_name}' contains invalid numeric value: {value!r}.",
            code="INVALID_DECIMAL",
            details={"field": field_name, "value": repr(value)},
        ) from exc

    if not dec.is_finite():
        raise ValidationError(
            f"Field '{field_name}' must be finite, got {value!r}.",
            code="NON_FINITE_DECIMAL",
            details={"field": field_name, "value": repr(value)},
        )
    return dec


def _resolve_rounding(rounding_mode: str) -> str:
    if rounding_mode not in SUPPORTED_ROUNDING_MODES:
        raise ValidationError(
            f"Unsupported rounding mode '{rounding_mode}'.",
            code="INVALID_ROUNDING_MODE",
            details={"supported": sorted(SUPPORTED_ROUNDING_MODES)},
        )
    return SUPPORTED_ROUNDING_MODES[rounding_mode]


def _quantize_decimal(
    value: Decimal,
    field_name: str,
    *,
    places: int,
    rounding_mode: str,
) -> Decimal:
    dec = to_decimal(value, field_name)
    if places < 0:
        raise ValidationError(f"{field_name} decimal places cannot be negative.")
    quantum = Decimal("1") if places == 0 else Decimal(f"1e-{places}")
    rounding = _resolve_rounding(rounding_mode)
    try:
        return dec.quantize(quantum, rounding=rounding)
    except InvalidOperation as exc:
        raise ValidationError(
            f"Field '{field_name}' magnitude ({dec}) exceeds Decimal quantization precision bounds.",
            code="DECIMAL_PRECISION_OVERFLOW",
            details={"field": field_name, "value": str(dec)},
        ) from exc


def quantize_currency(
    amount: Decimal,
    *,
    places: int = 2,
    rounding_mode: str = "ROUND_HALF_UP",
) -> Decimal:
    """Round a monetary Decimal value to the configured currency decimal places."""
    return _quantize_decimal(amount, "amount", places=places, rounding_mode=rounding_mode)


def quantize_kwh(
    units: Decimal,
    *,
    places: int = 4,
    rounding_mode: str = "ROUND_HALF_UP",
) -> Decimal:
    """Round an energy or capacity Decimal value to configured fractional precision."""
    return _quantize_decimal(units, "units", places=places, rounding_mode=rounding_mode)


def format_currency_inr(amount: Decimal, *, places: int = 2) -> str:
    """Format a Decimal monetary amount cleanly for reports and ledgers."""
    rounded = quantize_currency(amount, places=places)
    return f"Rs {rounded:,.{places}f}"

"""Canonical identifier formatters and normalizers shared across Module 1 & Module 2."""

from __future__ import annotations

import re

from shared.config.periods import validate_year_month
from shared.exceptions.errors import ValidationError

_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")


def normalize_identifier(value: str, field_name: str = "id") -> str:
    """Trim whitespace and ensure identifier is non-empty with safe characters."""
    if not isinstance(value, str):
        raise ValidationError(
            f"Identifier '{field_name}' must be a string, got {type(value).__name__}.",
            code="INVALID_IDENTIFIER_TYPE",
        )
    cleaned = value.strip()
    if not cleaned or not _ID_PATTERN.match(cleaned):
        raise ValidationError(
            f"Identifier '{field_name}' must start with an alphanumeric character and contain only [A-Za-z0-9_.:-], got {value!r}.",
            code="INVALID_IDENTIFIER",
            details={"field": field_name, "value": value},
        )
    return cleaned


def format_period_id(billing_year: int, billing_month: int) -> str:
    """Format canonical billing period key ('YYYY-MM')."""
    year, month = validate_year_month(billing_year, billing_month)
    return f"{year:04d}-{month:02d}"


def make_reading_id(consumer_id: str, billing_year: int, billing_month: int) -> str:
    """Generate canonical meter reading ID ('{consumer_id}:{YYYY}-{MM}')."""
    cid = normalize_identifier(consumer_id, "consumer_id")
    period = format_period_id(billing_year, billing_month)
    return f"{cid}:{period}"


def make_bill_id(consumer_id: str, billing_year: int, billing_month: int) -> str:
    """Generate canonical monthly bill / ledger ID ('BILL:{consumer_id}:{YYYY}-{MM}')."""
    cid = normalize_identifier(consumer_id, "consumer_id")
    period = format_period_id(billing_year, billing_month)
    return f"BILL:{cid}:{period}"


def make_settlement_id(consumer_id: str, settlement_year: str) -> str:
    """Generate canonical annual settlement ID ('SET:{consumer_id}:{settlement_year}')."""
    cid = normalize_identifier(consumer_id, "consumer_id")
    s_year = normalize_identifier(settlement_year, "settlement_year")
    return f"SET:{cid}:{s_year}"


def make_subsidy_id(consumer_id: str, installation_id: str) -> str:
    """Generate canonical subsidy ID ('SUB:{consumer_id}:{installation_id}')."""
    cid = normalize_identifier(consumer_id, "consumer_id")
    iid = normalize_identifier(installation_id, "installation_id")
    return f"SUB:{cid}:{iid}"


def make_payment_id(bill_id: str, sequence: int = 1) -> str:
    """Generate deterministic payment transaction ID ('PAY:{bill_id}:{seq}')."""
    bid = normalize_identifier(bill_id, "bill_id")
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
        raise ValidationError(
            f"Payment sequence must be a positive integer, got {sequence!r}.",
            code="INVALID_PAYMENT_SEQUENCE",
        )
    return f"PAY:{bid}:{sequence}"

"""Unit tests for currency Decimal precision and date/period utilities."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

from shared.config import (
    ZERO,
    ZERO_CURRENCY,
    BillingPeriod,
    compute_due_date,
    days_elapsed,
    days_in_month,
    expected_settlement_periods,
    format_currency_inr,
    get_settlement_year,
    parse_iso_date,
    parse_period_key,
    quantize_currency,
    quantize_kwh,
    to_decimal,
)
from shared.exceptions import ChronologyError, ValidationError


def test_to_decimal_accepts_exact_types_and_rejects_float_bool_nan() -> None:
    assert ZERO == Decimal("0")
    assert ZERO_CURRENCY == Decimal("0.00")
    assert to_decimal(Decimal("12.34"), "amt") == Decimal("12.34")
    assert to_decimal(" 100.50 ", "amt") == Decimal("100.50")
    assert to_decimal(42, "amt") == Decimal("42")

    with pytest.raises(ValidationError):
        to_decimal(12.34, "amt")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        to_decimal(True, "amt")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        to_decimal("NaN", "amt")
    with pytest.raises(ValidationError):
        to_decimal("Infinity", "amt")
    with pytest.raises(ValidationError):
        to_decimal("not-a-number", "amt")


def test_quantize_currency_and_kwh() -> None:
    assert quantize_currency(Decimal("10.125")) == Decimal("10.13")
    assert quantize_currency(Decimal("10.125"), rounding_mode="ROUND_HALF_EVEN") == Decimal("10.12")
    assert quantize_currency(Decimal("10.50"), places=0) == Decimal("11")
    assert quantize_kwh(Decimal("33.33333")) == Decimal("33.3333")
    assert format_currency_inr(Decimal("78000")) == "Rs 78,000.00"


def test_days_in_month_handles_standard_and_leap_february() -> None:
    assert days_in_month(2025, 2) == 28
    assert days_in_month(2024, 2) == 29
    assert days_in_month(2025, 4) == 30
    assert days_in_month(2026, 3) == 31


def test_settlement_year_april_to_march_mapping() -> None:
    assert get_settlement_year(2025, 4) == "2025-2026"
    assert get_settlement_year(2025, 12) == "2025-2026"
    assert get_settlement_year(2026, 1) == "2025-2026"
    assert get_settlement_year(2026, 3) == "2025-2026"
    assert get_settlement_year(2026, 4) == "2026-2027"


def test_billing_period_navigation_and_sequence() -> None:
    apr = BillingPeriod(2025, 4)
    assert apr.period_key == "2025-04"
    assert apr.settlement_year == "2025-2026"
    assert apr.is_april_reset is True
    assert apr.is_march_settlement is False

    dec = BillingPeriod(2025, 12)
    assert dec.next_period() == BillingPeriod(2026, 1)
    assert dec.next_period().previous_period() == dec

    mar = BillingPeriod(2026, 3)
    assert mar.is_march_settlement is True
    assert mar.month_end_date == date(2026, 3, 31)

    seq = expected_settlement_periods(2025)
    assert len(seq) == 12
    assert seq[0] == apr
    assert seq[-1] == mar
    assert parse_period_key("2025-04") == apr

    with pytest.raises(ValidationError):
        BillingPeriod(2025, 13)
    with pytest.raises(ValidationError):
        parse_period_key("2025/04")


def test_date_parsing_due_date_and_elapsed_days() -> None:
    assert parse_iso_date("2025-04-01") == date(2025, 4, 1)
    assert parse_iso_date(date(2025, 4, 1)) == date(2025, 4, 1)

    with pytest.raises(ValidationError):
        parse_iso_date(datetime(2025, 4, 1, 10, 0))
    with pytest.raises(ValidationError):
        parse_iso_date("01-04-2025")

    assert compute_due_date(date(2025, 10, 1), 15) == date(2025, 10, 16)
    assert days_elapsed(date(2025, 4, 1), date(2025, 6, 30)) == 90
    assert days_elapsed(date(2025, 4, 1), date(2025, 7, 1)) == 91

    with pytest.raises(ChronologyError):
        days_elapsed(date(2025, 5, 1), date(2025, 4, 1))

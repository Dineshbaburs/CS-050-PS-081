"""Date parsing, billing period, and April-March settlement-year helpers."""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from shared.exceptions.errors import ChronologyError, ValidationError

MIN_BILLING_YEAR = 2000
MAX_BILLING_YEAR = 2099
SETTLEMENT_START_MONTH = 4  # April
SETTLEMENT_END_MONTH = 3    # March


def validate_year_month(billing_year: int, billing_month: int) -> tuple[int, int]:
    """Validate calendar billing year and month integers."""
    if isinstance(billing_year, bool) or not isinstance(billing_year, int):
        raise ValidationError(
            f"billing_year must be an integer, got {billing_year!r}.",
            code="INVALID_YEAR",
        )
    if isinstance(billing_month, bool) or not isinstance(billing_month, int):
        raise ValidationError(
            f"billing_month must be an integer, got {billing_month!r}.",
            code="INVALID_MONTH",
        )
    if not (MIN_BILLING_YEAR <= billing_year <= MAX_BILLING_YEAR):
        raise ValidationError(
            f"billing_year must be between {MIN_BILLING_YEAR} and {MAX_BILLING_YEAR}, got {billing_year}.",
            code="YEAR_OUT_OF_RANGE",
        )
    if not (1 <= billing_month <= 12):
        raise ValidationError(
            f"billing_month must be between 1 and 12, got {billing_month}.",
            code="MONTH_OUT_OF_RANGE",
        )
    return billing_year, billing_month


def days_in_month(billing_year: int, billing_month: int) -> int:
    """Return exact calendar days in the given month (handles 28 vs 29-day February)."""
    year, month = validate_year_month(billing_year, billing_month)
    return calendar.monthrange(year, month)[1]


def get_settlement_year(billing_year: int, billing_month: int) -> str:
    """Map a calendar month to the April-March settlement year label (e.g. '2025-2026')."""
    year, month = validate_year_month(billing_year, billing_month)
    start_year = year if month >= SETTLEMENT_START_MONTH else year - 1
    return f"{start_year}-{start_year + 1}"


def parse_iso_date(value: date | str, field_name: str = "date") -> date:
    """Parse an ISO-8601 date string ('YYYY-MM-DD') or return an exact datetime.date."""
    if type(value) is date:
        return value
    if isinstance(value, datetime):
        raise ValidationError(
            f"Field '{field_name}' must be a calendar date without time component.",
            code="DATETIME_NOT_ALLOWED",
        )
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"Field '{field_name}' must be a non-empty YYYY-MM-DD date string or date.",
            code="INVALID_DATE",
        )
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValidationError(
            f"Field '{field_name}' is not a valid ISO YYYY-MM-DD date: {value!r}.",
            code="INVALID_DATE_FORMAT",
        ) from exc


def parse_period_key(period_key: str) -> BillingPeriod:
    """Parse a 'YYYY-MM' period identifier string into a BillingPeriod."""
    if not isinstance(period_key, str):
        raise ValidationError(
            f"Billing period key must follow 'YYYY-MM', got {period_key!r}.",
            code="INVALID_PERIOD_KEY",
        )
    cleaned = period_key.strip()
    if not re.fullmatch(r"\d{4}-\d{1,2}", cleaned):
        raise ValidationError(
            f"Billing period key must follow 'YYYY-MM', got {period_key!r}.",
            code="INVALID_PERIOD_KEY",
        )
    yr_str, mo_str = cleaned.split("-")
    return BillingPeriod(year=int(yr_str), month=int(mo_str))


def compute_due_date(bill_date: date, grace_days: int = 15) -> date:
    """Compute payment due date by adding the configured grace period days to bill_date."""
    bill = parse_iso_date(bill_date, "bill_date")
    if isinstance(grace_days, bool) or not isinstance(grace_days, int) or grace_days < 0:
        raise ValidationError("grace_days must be a non-negative integer.", code="INVALID_GRACE_DAYS")
    try:
        return bill + timedelta(days=grace_days)
    except OverflowError as exc:
        from shared.exceptions import ValidationError as _ValidationError

        raise _ValidationError(
            f"Due date overflows supported calendar range from {bill} + {grace_days} days.",
            code="DATE_OVERFLOW",
        ) from exc


def days_elapsed(start_date: date, end_date: date, *, allow_negative: bool = False) -> int:
    """Return calendar days elapsed from start_date to end_date."""
    start = parse_iso_date(start_date, "start_date")
    end = parse_iso_date(end_date, "end_date")
    diff = (end - start).days
    if diff < 0 and not allow_negative:
        raise ChronologyError(
            f"End date {end.isoformat()} precedes start date {start.isoformat()}.",
            code="DATE_ORDER_ERROR",
            details={"start_date": start.isoformat(), "end_date": end.isoformat()},
        )
    return diff


@dataclass(frozen=True, order=True)
class BillingPeriod:
    """Canonical calendar billing month value object."""

    year: int
    month: int

    def __post_init__(self) -> None:
        validate_year_month(self.year, self.month)

    @property
    def period_key(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"

    @property
    def settlement_year(self) -> str:
        return get_settlement_year(self.year, self.month)

    @property
    def calendar_days(self) -> int:
        return days_in_month(self.year, self.month)

    @property
    def month_end_date(self) -> date:
        return date(self.year, self.month, self.calendar_days)

    @property
    def is_march_settlement(self) -> bool:
        return self.month == SETTLEMENT_END_MONTH

    @property
    def is_april_reset(self) -> bool:
        return self.month == SETTLEMENT_START_MONTH

    def next_period(self) -> BillingPeriod:
        if self.month == 12:
            return BillingPeriod(self.year + 1, 1)
        return BillingPeriod(self.year, self.month + 1)

    def previous_period(self) -> BillingPeriod:
        if self.month == 1:
            return BillingPeriod(self.year - 1, 12)
        return BillingPeriod(self.year, self.month - 1)


def expected_settlement_periods(start_april_year: int) -> tuple[BillingPeriod, ...]:
    """Return the 12 chronological BillingPeriods from April of start_april_year to March next year."""
    validate_year_month(start_april_year, SETTLEMENT_START_MONTH)
    periods: list[BillingPeriod] = []
    cur = BillingPeriod(start_april_year, SETTLEMENT_START_MONTH)
    for _ in range(12):
        periods.append(cur)
        cur = cur.next_period()
    return tuple(periods)

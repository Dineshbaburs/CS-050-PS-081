"""In-memory repository for validated reading history, duplicate detection & gap queries."""

from __future__ import annotations

from datetime import date
from typing import Sequence

from shared.config import BillingPeriod
from shared.exceptions import DuplicateRecordError
from shared.models import ReadingValidationStatus, ValidatedReadingRecord


class MeterReadingRepository:
    """Stores ValidatedReadingRecord entries chronologically per consumer."""

    def __init__(self) -> None:
        self._by_consumer_period: dict[tuple[str, int, int], ValidatedReadingRecord] = {}
        self._history_by_consumer: dict[str, list[ValidatedReadingRecord]] = {}

    def ensure_not_duplicate(self, consumer_id: str, year: int, month: int) -> None:
        key = (consumer_id, year, month)
        if key in self._by_consumer_period:
            raise DuplicateRecordError(
                f"Duplicate meter reading for consumer '{consumer_id}' in {year:04d}-{month:02d}.",
                code="DUPLICATE_METER_READING",
                details={"consumer_id": consumer_id, "billing_year": year, "billing_month": month},
            )

    def add(self, record: ValidatedReadingRecord) -> ValidatedReadingRecord:
        self.ensure_not_duplicate(record.consumer_id, record.billing_year, record.billing_month)
        key = (record.consumer_id, record.billing_year, record.billing_month)
        self._by_consumer_period[key] = record
        self._history_by_consumer.setdefault(record.consumer_id, []).append(record)
        return record

    def get_latest_period(self, consumer_id: str) -> BillingPeriod | None:
        records = self._history_by_consumer.get(consumer_id, [])
        if not records:
            return None
        last = records[-1]
        return BillingPeriod(last.billing_year, last.billing_month)

    def get_history(self, consumer_id: str) -> tuple[ValidatedReadingRecord, ...]:
        return tuple(self._history_by_consumer.get(consumer_id, ()))

    def get_accepted_history(self, consumer_id: str) -> tuple[ValidatedReadingRecord, ...]:
        return tuple(
            r
            for r in self._history_by_consumer.get(consumer_id, ())
            if r.validation_status == ReadingValidationStatus.ACCEPTED
        )

    def detect_missing_periods(
        self,
        consumer_id: str,
        expected_periods: Sequence[BillingPeriod],
        *,
        connection_date: date | None = None,
    ) -> tuple[BillingPeriod, ...]:
        recorded = {
            BillingPeriod(r.billing_year, r.billing_month)
            for r in self._history_by_consumer.get(consumer_id, ())
        }
        return tuple(
            p
            for p in expected_periods
            if p not in recorded
            and (
                connection_date is None
                or (p.year, p.month) >= (connection_date.year, connection_date.month)
            )
        )

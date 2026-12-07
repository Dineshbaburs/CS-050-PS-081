"""In-memory repository preserving chronological billing history and blocking duplicate billing."""

from __future__ import annotations

from shared.exceptions import DuplicateRecordError, EntityNotFoundError
from shared.models import MonthlyBillRecord


class BillingRepository:
    """Stores immutable MonthlyBillRecord history keyed by consumer and period."""

    def __init__(self) -> None:
        self._by_consumer_period: dict[tuple[str, int, int], MonthlyBillRecord] = {}
        self._by_consumer: dict[str, list[MonthlyBillRecord]] = {}

    def ensure_not_billed(self, consumer_id: str, year: int, month: int) -> None:
        key = (consumer_id, year, month)
        if key in self._by_consumer_period:
            raise DuplicateRecordError(
                f"Consumer '{consumer_id}' has already been billed for {year:04d}-{month:02d}.",
                code="DUPLICATE_BILLING",
                details={"consumer_id": consumer_id, "billing_year": year, "billing_month": month},
            )

    def add(self, bill: MonthlyBillRecord) -> MonthlyBillRecord:
        self.ensure_not_billed(bill.consumer_id, bill.billing_year, bill.billing_month)
        key = (bill.consumer_id, bill.billing_year, bill.billing_month)
        self._by_consumer_period[key] = bill
        self._by_consumer.setdefault(bill.consumer_id, []).append(bill)
        return bill

    def get(self, consumer_id: str, year: int, month: int) -> MonthlyBillRecord:
        key = (consumer_id, year, month)
        if key not in self._by_consumer_period:
            raise EntityNotFoundError(
                f"No monthly bill found for consumer '{consumer_id}' in {year:04d}-{month:02d}.",
                code="BILL_NOT_FOUND",
                details={"consumer_id": consumer_id, "billing_year": year, "billing_month": month},
            )
        return self._by_consumer_period[key]

    def get_history(self, consumer_id: str) -> tuple[MonthlyBillRecord, ...]:
        return tuple(self._by_consumer.get(consumer_id, ()))

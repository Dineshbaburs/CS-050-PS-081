"""In-memory PaymentAdjustmentRecord store preventing duplicate payments & double offsets."""

from __future__ import annotations

from shared.exceptions import DuplicateRecordError
from shared.models import PaymentAdjustmentRecord


class PaymentsRepository:
    """Stores per-bill PaymentAdjustmentRecords and seen transaction payment_ids."""

    def __init__(self) -> None:
        self._by_bill_id: dict[str, PaymentAdjustmentRecord] = {}
        self._by_consumer: dict[str, list[PaymentAdjustmentRecord]] = {}
        self._seen_payment_ids: set[str] = set()

    def get_by_bill_id(self, bill_id: str) -> PaymentAdjustmentRecord | None:
        return self._by_bill_id.get(bill_id)

    def ensure_payment_id_unique(self, payment_id: str) -> None:
        """Raise DuplicateRecordError if payment_id was already recorded."""
        if payment_id in self._seen_payment_ids:
            raise DuplicateRecordError(
                f"Duplicate payment_id '{payment_id}' rejected.",
                code="DUPLICATE_PAYMENT_ID",
                details={"payment_id": payment_id},
            )

    def save_or_update(self, record: PaymentAdjustmentRecord) -> PaymentAdjustmentRecord:
        """Persist or update the single per-bill PaymentAdjustmentRecord without double-counting."""
        self._by_bill_id[record.bill_id] = record
        if record.payment_id is not None:
            self._seen_payment_ids.add(record.payment_id)

        consumer_list = self._by_consumer.setdefault(record.consumer_id, [])
        for idx, existing in enumerate(consumer_list):
            if existing.bill_id == record.bill_id:
                consumer_list[idx] = record
                return record
        consumer_list.append(record)
        return record

    def history(self, consumer_id: str) -> tuple[PaymentAdjustmentRecord, ...]:
        """Return chronological per-bill payment adjustment records for a consumer."""
        return tuple(self._by_consumer.get(consumer_id, ()))

"""In-memory repository storing validated ConsumerRecord entities."""

from __future__ import annotations

from shared.exceptions import DuplicateRecordError, EntityNotFoundError
from shared.models import ConsumerRecord


class ConsumerRepository:
    """Stores consumers keyed by consumer_id and blocks duplicate registration."""

    def __init__(self) -> None:
        self._records: dict[str, ConsumerRecord] = {}

    def add(self, record: ConsumerRecord) -> ConsumerRecord:
        if record.consumer_id in self._records:
            raise DuplicateRecordError(
                f"Consumer '{record.consumer_id}' is already registered.",
                code="DUPLICATE_CONSUMER",
                details={"consumer_id": record.consumer_id},
            )
        self._records[record.consumer_id] = record
        return record

    def update(self, record: ConsumerRecord) -> ConsumerRecord:
        if record.consumer_id not in self._records:
            raise EntityNotFoundError(
                f"Consumer '{record.consumer_id}' is not registered.",
                code="CONSUMER_NOT_FOUND",
                details={"consumer_id": record.consumer_id},
            )
        self._records[record.consumer_id] = record
        return record

    def get(self, consumer_id: str) -> ConsumerRecord:
        if consumer_id not in self._records:
            raise EntityNotFoundError(
                f"Consumer '{consumer_id}' is not registered.",
                code="CONSUMER_NOT_FOUND",
                details={"consumer_id": consumer_id},
            )
        return self._records[consumer_id]

    def exists(self, consumer_id: str) -> bool:
        return consumer_id in self._records

    def list_all(self) -> tuple[ConsumerRecord, ...]:
        return tuple(self._records.values())

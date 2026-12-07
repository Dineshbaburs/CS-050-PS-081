"""In-memory chronological history repository for AnnualSettlementRecord entities."""

from __future__ import annotations

from shared.exceptions import DuplicateRecordError, EntityNotFoundError
from shared.models import AnnualSettlementRecord


class AnnualSettlementRepository:
    """Stores AnnualSettlementRecord instances keyed by (consumer_id, settlement_year)."""

    def __init__(self) -> None:
        self._by_key: dict[tuple[str, str], AnnualSettlementRecord] = {}
        self._by_consumer: dict[str, list[AnnualSettlementRecord]] = {}

    def ensure_not_settled(self, consumer_id: str, settlement_year: str) -> None:
        """Raise DuplicateRecordError if consumer+settlement_year was already settled."""
        if (consumer_id, settlement_year) in self._by_key:
            raise DuplicateRecordError(
                f"Annual settlement already processed for consumer '{consumer_id}' "
                f"in settlement year '{settlement_year}'.",
                code="DUPLICATE_ANNUAL_SETTLEMENT",
                details={"consumer_id": consumer_id, "settlement_year": settlement_year},
            )

    def save(self, record: AnnualSettlementRecord) -> AnnualSettlementRecord:
        """Persist a new AnnualSettlementRecord after verifying uniqueness."""
        key = (record.consumer_id, record.settlement_year)
        self.ensure_not_settled(record.consumer_id, record.settlement_year)
        self._by_key[key] = record
        self._by_consumer.setdefault(record.consumer_id, []).append(record)
        return record

    def get(self, consumer_id: str, settlement_year: str) -> AnnualSettlementRecord:
        """Return stored settlement record or raise EntityNotFoundError."""
        key = (consumer_id, settlement_year)
        if key not in self._by_key:
            raise EntityNotFoundError(
                f"Annual settlement not found for consumer '{consumer_id}' in '{settlement_year}'.",
                code="SETTLEMENT_NOT_FOUND",
                details={"consumer_id": consumer_id, "settlement_year": settlement_year},
            )
        return self._by_key[key]

    def history(self, consumer_id: str) -> tuple[AnnualSettlementRecord, ...]:
        """Return chronological settlement records for a consumer."""
        return tuple(self._by_consumer.get(consumer_id, ()))

    def latest_settlement_id(self, consumer_id: str) -> str | None:
        """Return the most recent settlement_id for a consumer, if any."""
        records = self._by_consumer.get(consumer_id)
        return records[-1].settlement_id if records else None

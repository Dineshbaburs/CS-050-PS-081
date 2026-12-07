"""In-memory SubsidyRecord repository preserving inspection lifecycle history."""

from __future__ import annotations

from shared.exceptions import EntityNotFoundError
from shared.models import SubsidyRecord


class SubsidyRepository:
    """Stores SubsidyRecord state keyed by installation_id and indexed by consumer_id."""

    def __init__(self) -> None:
        self._by_installation: dict[str, SubsidyRecord] = {}
        self._by_consumer: dict[str, list[SubsidyRecord]] = {}

    def get_optional_by_installation(self, installation_id: str) -> SubsidyRecord | None:
        return self._by_installation.get(installation_id)

    def get_by_installation(self, installation_id: str) -> SubsidyRecord:
        if installation_id not in self._by_installation:
            raise EntityNotFoundError(
                f"No subsidy record found for installation '{installation_id}'.",
                code="SUBSIDY_NOT_FOUND",
                details={"installation_id": installation_id},
            )
        return self._by_installation[installation_id]

    def get_by_consumer(self, consumer_id: str) -> tuple[SubsidyRecord, ...]:
        return tuple(self._by_consumer.get(consumer_id, ()))

    def save(self, record: SubsidyRecord, *, has_installation: bool) -> SubsidyRecord:
        if has_installation:
            self._by_installation[record.installation_id] = record
        existing_list = self._by_consumer.setdefault(record.consumer_id, [])
        replaced = False
        for idx, item in enumerate(existing_list):
            if item.subsidy_id == record.subsidy_id:
                existing_list[idx] = record
                replaced = True
                break
        if not replaced:
            existing_list.append(record)
        return record

"""In-memory repository for SolarInstallationRecord entities."""

from __future__ import annotations

from shared.exceptions import DuplicateRecordError
from shared.models import SolarInstallationRecord


class InstallationRepository:
    """Stores rooftop solar plants enforcing unique installation_id and 1 plant per consumer."""

    def __init__(self) -> None:
        self._by_installation_id: dict[str, SolarInstallationRecord] = {}
        self._by_consumer_id: dict[str, SolarInstallationRecord] = {}

    def add(self, record: SolarInstallationRecord) -> SolarInstallationRecord:
        if record.installation_id in self._by_installation_id:
            raise DuplicateRecordError(
                f"Solar installation '{record.installation_id}' is already registered.",
                code="DUPLICATE_INSTALLATION_ID",
                details={"installation_id": record.installation_id},
            )
        if record.consumer_id in self._by_consumer_id:
            raise DuplicateRecordError(
                f"Consumer '{record.consumer_id}' already has a registered solar installation.",
                code="CONSUMER_ALREADY_HAS_SOLAR",
                details={"consumer_id": record.consumer_id},
            )
        self._by_installation_id[record.installation_id] = record
        self._by_consumer_id[record.consumer_id] = record
        return record

    def get_by_consumer(self, consumer_id: str) -> SolarInstallationRecord | None:
        return self._by_consumer_id.get(consumer_id)

    def get_by_id(self, installation_id: str) -> SolarInstallationRecord | None:
        return self._by_installation_id.get(installation_id)

    def list_all(self) -> tuple[SolarInstallationRecord, ...]:
        return tuple(self._by_installation_id.values())

"""Solar installation validation and consumer linking manager."""

from __future__ import annotations

from shared.config import parse_iso_date
from shared.exceptions import ValidationError
from shared.models import SolarInstallationInput, SolarInstallationRecord
from shared.validators import (
    require_non_empty_id,
    require_positive_decimal,
    validate_date_order,
    validate_installation_record,
)
from modules.module_1_metering_billing.consumer.manager import ConsumerManager
from modules.module_1_metering_billing.installation.repository import InstallationRepository


class InstallationManager:
    """Validates and registers solar plants linked to existing consumers."""

    def __init__(
        self,
        consumer_manager: ConsumerManager,
        repository: InstallationRepository | None = None,
    ) -> None:
        self._consumers = consumer_manager
        self._repo = repository if repository is not None else InstallationRepository()

    def register_installation(self, data: SolarInstallationInput) -> SolarInstallationRecord:
        if not isinstance(data, SolarInstallationInput):
            raise ValidationError("Expected SolarInstallationInput DTO.")

        installation_id = require_non_empty_id(data.installation_id, "installation_id")
        consumer_id = require_non_empty_id(data.consumer_id, "consumer_id")
        consumer = self._consumers.get_consumer(consumer_id)

        capacity_kwp = require_positive_decimal(data.capacity_kwp, "capacity_kwp")
        commissioning_date = parse_iso_date(data.commissioning_date, "commissioning_date")
        if not isinstance(data.subsidy_eligible, bool):
            raise ValidationError(
                "subsidy_eligible must be a boolean.",
                code="INVALID_SUBSIDY_ELIGIBLE_FLAG",
            )

        validate_date_order(
            consumer.connection_date,
            commissioning_date,
            "connection_date",
            "commissioning_date",
        )

        record = SolarInstallationRecord(
            installation_id=installation_id,
            consumer_id=consumer_id,
            capacity_kwp=capacity_kwp,
            commissioning_date=commissioning_date,
            subsidy_eligible=data.subsidy_eligible,
        )
        validate_installation_record(record, consumer)
        stored = self._repo.add(record)
        self._consumers.mark_has_solar(consumer_id)
        return stored

    def get_by_consumer(self, consumer_id: str) -> SolarInstallationRecord | None:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        # Ensures caller fails explicitly if consumer_id is completely unknown.
        self._consumers.get_consumer(cid)
        return self._repo.get_by_consumer(cid)

    def list_installations(self) -> tuple[SolarInstallationRecord, ...]:
        return self._repo.list_all()

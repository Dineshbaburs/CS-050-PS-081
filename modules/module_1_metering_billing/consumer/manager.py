"""Consumer registration validation and lookup service."""

from __future__ import annotations

from shared.config import parse_iso_date
from shared.exceptions import ValidationError
from shared.models import ConsumerCategory, ConsumerRecord, ConsumerRegistrationInput
from shared.validators import (
    require_non_empty_id,
    require_non_empty_text,
    require_positive_decimal,
    validate_consumer_record,
)
from modules.module_1_metering_billing.consumer.repository import ConsumerRepository


class ConsumerManager:
    """Validates and manages electricity consumer and prosumer registrations."""

    def __init__(self, repository: ConsumerRepository | None = None) -> None:
        self._repo = repository if repository is not None else ConsumerRepository()

    def register_consumer(self, data: ConsumerRegistrationInput) -> ConsumerRecord:
        if not isinstance(data, ConsumerRegistrationInput):
            raise ValidationError("Expected ConsumerRegistrationInput DTO.")

        consumer_id = require_non_empty_id(data.consumer_id, "consumer_id")
        consumer_name = require_non_empty_text(data.consumer_name, "consumer_name")

        if isinstance(data.category, ConsumerCategory):
            category = data.category
        elif isinstance(data.category, str):
            try:
                category = ConsumerCategory(data.category.strip().lower())
            except ValueError as exc:
                raise ValidationError(
                    f"Invalid consumer category {data.category!r}; must be 'domestic' or 'commercial'.",
                    code="INVALID_CATEGORY",
                ) from exc
        else:
            raise ValidationError(
                f"Invalid consumer category type: {type(data.category).__name__}.",
                code="INVALID_CATEGORY",
            )

        sanctioned_load_kw = require_positive_decimal(data.sanctioned_load_kw, "sanctioned_load_kw")
        connection_date = parse_iso_date(data.connection_date, "connection_date")

        record = ConsumerRecord(
            consumer_id=consumer_id,
            consumer_name=consumer_name,
            category=category,
            sanctioned_load_kw=sanctioned_load_kw,
            connection_date=connection_date,
            has_solar=False,
        )
        validate_consumer_record(record)
        return self._repo.add(record)

    def mark_has_solar(self, consumer_id: str) -> ConsumerRecord:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        existing = self._repo.get(cid)
        if existing.has_solar:
            return existing
        updated = ConsumerRecord(
            consumer_id=existing.consumer_id,
            consumer_name=existing.consumer_name,
            category=existing.category,
            sanctioned_load_kw=existing.sanctioned_load_kw,
            connection_date=existing.connection_date,
            has_solar=True,
        )
        return self._repo.update(updated)

    def get_consumer(self, consumer_id: str) -> ConsumerRecord:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.get(cid)

    def list_consumers(self) -> tuple[ConsumerRecord, ...]:
        return self._repo.list_all()

"""Unit tests for Module 1 consumer management (consumer/ subpackage)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from shared.exceptions import DuplicateRecordError, EntityNotFoundError, ValidationError
from shared.models import ConsumerCategory, ConsumerRegistrationInput
from modules.module_1_metering_billing import Module1MeteringBillingEngine


def test_register_valid_domestic_and_commercial_consumers(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    c1 = configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id=" C101 ",
            consumer_name="Asha Nair",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("3.0"),
            connection_date=date(2024, 5, 1),
        )
    )
    c2 = configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C102",
            consumer_name="GreenMart Traders",
            category=ConsumerCategory.COMMERCIAL,
            sanctioned_load_kw=Decimal("10.0"),
            connection_date=date(2023, 8, 15),
        )
    )

    assert c1.consumer_id == "C101"
    assert c1.has_solar is False
    assert c2.category == ConsumerCategory.COMMERCIAL
    assert configured_engine.get_consumer("C101") == c1
    assert len(configured_engine.list_consumers()) == 2


def test_reject_invalid_consumer_records(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    # Negative load
    with pytest.raises(ValidationError):
        configured_engine.register_consumer(
            ConsumerRegistrationInput(
                consumer_id="C201",
                consumer_name="Bad Load",
                category=ConsumerCategory.DOMESTIC,
                sanctioned_load_kw=Decimal("-2.5"),
                connection_date=date(2024, 5, 1),
            )
        )

    # Zero load
    with pytest.raises(ValidationError):
        configured_engine.register_consumer(
            ConsumerRegistrationInput(
                consumer_id="C202",
                consumer_name="Zero Load",
                category=ConsumerCategory.DOMESTIC,
                sanctioned_load_kw=Decimal("0"),
                connection_date=date(2024, 5, 1),
            )
        )

    # Invalid category string passed dynamically
    with pytest.raises(ValidationError):
        configured_engine.register_consumer(
            ConsumerRegistrationInput(
                consumer_id="C203",
                consumer_name="Bad Category",
                category="industrial",  # type: ignore[arg-type]
                sanctioned_load_kw=Decimal("5"),
                connection_date=date(2024, 5, 1),
            )
        )

    # Empty consumer ID or name
    with pytest.raises(ValidationError):
        configured_engine.register_consumer(
            ConsumerRegistrationInput(
                consumer_id="   ",
                consumer_name="No ID",
                category=ConsumerCategory.DOMESTIC,
                sanctioned_load_kw=Decimal("5"),
                connection_date=date(2024, 5, 1),
            )
        )

    with pytest.raises(ValidationError):
        configured_engine.register_consumer(
            ConsumerRegistrationInput(
                consumer_id="C204",
                consumer_name="   ",
                category=ConsumerCategory.DOMESTIC,
                sanctioned_load_kw=Decimal("5"),
                connection_date=date(2024, 5, 1),
            )
        )


def test_duplicate_consumer_and_unknown_lookup(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    cmd = ConsumerRegistrationInput(
        consumer_id="C101",
        consumer_name="Asha Nair",
        category=ConsumerCategory.DOMESTIC,
        sanctioned_load_kw=Decimal("3.0"),
        connection_date=date(2024, 5, 1),
    )
    configured_engine.register_consumer(cmd)
    with pytest.raises(DuplicateRecordError):
        configured_engine.register_consumer(cmd)

    with pytest.raises(EntityNotFoundError):
        configured_engine.get_consumer("C999")

"""Unit tests for Module 1 solar installation management (installation/ subpackage)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from shared.exceptions import (
    ChronologyError,
    DuplicateRecordError,
    EntityNotFoundError,
    ValidationError,
)
from shared.models import ConsumerCategory, ConsumerRegistrationInput, SolarInstallationInput
from modules.module_1_metering_billing import Module1MeteringBillingEngine


def test_register_solar_installation_and_nonsolar_support(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C101",
            consumer_name="Solar Home",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("3.0"),
            connection_date=date(2024, 4, 1),
        )
    )
    configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C102",
            consumer_name="Grid Only Home",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("2.0"),
            connection_date=date(2024, 4, 1),
        )
    )

    inst = configured_engine.register_solar_installation(
        SolarInstallationInput(
            installation_id="SOL-101",
            consumer_id="C101",
            capacity_kwp=Decimal("3.0"),
            commissioning_date=date(2025, 4, 1),
            subsidy_eligible=True,
        )
    )

    assert inst.installation_id == "SOL-101"
    assert configured_engine.get_consumer("C101").has_solar is True
    assert configured_engine.get_installation("C101") == inst

    # Grid-only consumer returns None without crashing (supports 5 non-solar accounts in sample)
    assert configured_engine.get_consumer("C102").has_solar is False
    assert configured_engine.get_installation("C102") is None


def test_installation_validation_failures(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C101",
            consumer_name="Solar Home",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("3.0"),
            connection_date=date(2025, 1, 15),
        )
    )

    # Unregistered consumer
    with pytest.raises(EntityNotFoundError):
        configured_engine.register_solar_installation(
            SolarInstallationInput(
                installation_id="SOL-999",
                consumer_id="C999",
                capacity_kwp=Decimal("3.0"),
                commissioning_date=date(2025, 4, 1),
                subsidy_eligible=True,
            )
        )

    # Commissioning before connection_date
    with pytest.raises(ChronologyError):
        configured_engine.register_solar_installation(
            SolarInstallationInput(
                installation_id="SOL-BAD-DT",
                consumer_id="C101",
                capacity_kwp=Decimal("3.0"),
                commissioning_date=date(2024, 12, 31),
                subsidy_eligible=True,
            )
        )

    # Non-positive solar capacity
    with pytest.raises(ValidationError):
        configured_engine.register_solar_installation(
            SolarInstallationInput(
                installation_id="SOL-BAD-CAP",
                consumer_id="C101",
                capacity_kwp=Decimal("0"),
                commissioning_date=date(2025, 4, 1),
                subsidy_eligible=True,
            )
        )

    # Duplicate solar installation on same consumer
    configured_engine.register_solar_installation(
        SolarInstallationInput(
            installation_id="SOL-101",
            consumer_id="C101",
            capacity_kwp=Decimal("3.0"),
            commissioning_date=date(2025, 4, 1),
            subsidy_eligible=True,
        )
    )
    with pytest.raises(DuplicateRecordError):
        configured_engine.register_solar_installation(
            SolarInstallationInput(
                installation_id="SOL-102",
                consumer_id="C101",
                capacity_kwp=Decimal("2.0"),
                commissioning_date=date(2025, 5, 1),
                subsidy_eligible=True,
            )
        )

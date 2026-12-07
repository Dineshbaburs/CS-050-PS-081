"""Frozen input command DTOs shared by Application, Module 1, and Module 2."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from shared.models.enums import ConsumerCategory, InspectionResult


@dataclass(frozen=True)
class ConsumerRegistrationInput:
    """Raw consumer registration record parsed from DISCOM command files."""

    consumer_id: str
    consumer_name: str
    category: ConsumerCategory
    sanctioned_load_kw: Decimal
    connection_date: date


@dataclass(frozen=True)
class SolarInstallationInput:
    """Raw rooftop solar installation record linked to a consumer."""

    installation_id: str
    consumer_id: str
    capacity_kwp: Decimal
    commissioning_date: date
    subsidy_eligible: bool


@dataclass(frozen=True)
class MonthlyReadingInput:
    """Raw monthly bidirectional meter reading record."""

    consumer_id: str
    billing_year: int
    billing_month: int
    import_kwh: Decimal
    export_kwh: Decimal
    reading_date: date | None = None
    bill_date: date | None = None
    reading_id: str | None = None


@dataclass(frozen=True)
class InspectionEventInput:
    """Technical inspection record submitted for solar capital subsidy evaluation."""

    consumer_id: str
    installation_id: str
    inspection_date: date
    result: InspectionResult
    is_refiled: bool = False


@dataclass(frozen=True)
class PaymentInput:
    """Bill payment transaction submitted for settlement & late interest processing."""

    payment_id: str
    consumer_id: str
    bill_id: str
    payment_date: date
    amount_paid_rs: Decimal

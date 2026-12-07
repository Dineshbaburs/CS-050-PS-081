"""Protocol interface for Module 1 (Solar Metering and Billing Engine)."""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol, Sequence, runtime_checkable

from shared.config.periods import BillingPeriod
from shared.models.inputs import (
    ConsumerRegistrationInput,
    MonthlyReadingInput,
    SolarInstallationInput,
)
from shared.models.records import (
    ConsumerRecord,
    MonthlyBillRecord,
    SolarInstallationRecord,
    ValidatedReadingRecord,
)


@runtime_checkable
class MeteringBillingProtocol(Protocol):
    """Public contract implemented by modules/module_1_metering_billing/."""

    def register_consumer(self, data: ConsumerRegistrationInput) -> ConsumerRecord:
        """Validate and register a domestic or commercial consumer."""
        ...

    def register_solar_installation(self, data: SolarInstallationInput) -> SolarInstallationRecord:
        """Validate and link a solar plant (max 1 per consumer)."""
        ...

    def get_consumer(self, consumer_id: str) -> ConsumerRecord:
        """Retrieve a registered consumer record or raise EntityNotFoundError."""
        ...

    def get_installation(self, consumer_id: str) -> SolarInstallationRecord | None:
        """Return linked SolarInstallationRecord or None for grid-only consumers."""
        ...

    def list_consumers(self) -> tuple[ConsumerRecord, ...]:
        """Return all registered consumers."""
        ...

    def process_monthly_reading(
        self, reading: MonthlyReadingInput
    ) -> tuple[ValidatedReadingRecord, MonthlyBillRecord]:
        """Validate reading, apply net-metering/banking/cap, and compute itemized monthly bill."""
        ...

    def detect_missing_readings(
        self,
        consumer_id: str,
        expected_periods: Sequence[BillingPeriod],
    ) -> tuple[BillingPeriod, ...]:
        """Return expected billing periods absent from a consumer's reading history."""
        ...

    def get_bill(
        self, consumer_id: str, billing_year: int, billing_month: int
    ) -> MonthlyBillRecord:
        """Fetch an immutable MonthlyBillRecord for a consumer and billing month."""
        ...

    def get_bill_history(self, consumer_id: str) -> tuple[MonthlyBillRecord, ...]:
        """Return chronological monthly billing history for a consumer."""
        ...

    def get_reading_history(self, consumer_id: str) -> tuple[ValidatedReadingRecord, ...]:
        """Return chronological validated reading history for a consumer."""
        ...

    def get_current_bank_balance(self, consumer_id: str) -> Decimal:
        """Return the consumer's current accumulated banked energy units in kWh."""
        ...

    def get_audit_events(self) -> tuple[str, ...]:
        """Return recorded plausibility rejections, estimations, and FORFEITED logs."""
        ...

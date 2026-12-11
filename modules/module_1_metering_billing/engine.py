"""Public facade for Module 1 (Solar Metering and Billing Engine) implementing MeteringBillingProtocol."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Sequence

from shared.config import BillingPeriod, EngineConfig, load_engine_config
from shared.models import (
    ConsumerRecord,
    ConsumerRegistrationInput,
    MonthlyBillRecord,
    MonthlyReadingInput,
    SolarInstallationInput,
    SolarInstallationRecord,
    ValidatedReadingRecord,
)
from shared.validators import require_non_empty_id, validate_billing_period
from modules.module_1_metering_billing.billing import (
    BillingRepository,
    compute_monthly_bill,
    format_audit_report,
    format_monthly_billing_statement,
)
from modules.module_1_metering_billing.consumer import ConsumerManager
from modules.module_1_metering_billing.installation import InstallationManager
from modules.module_1_metering_billing.meter_readings import (
    MeterReadingManager,
    PreparedMeterReading,
)
from modules.module_1_metering_billing.net_metering import NetMeteringManager


class Module1MeteringBillingEngine:
    """Independent, stateful orchestrator for all Module 1 domain responsibilities."""

    def __init__(self, config: EngineConfig | None = None) -> None:
        self._config = config if config is not None else load_engine_config()
        self._consumers = ConsumerManager()
        self._installations = InstallationManager(self._consumers)
        self._readings = MeterReadingManager(self._config)
        self._net_metering = NetMeteringManager(self._config)
        self._bills = BillingRepository()
        self._audit_events: list[str] = []

    @property
    def config(self) -> EngineConfig:
        return self._config

    def register_consumer(self, data: ConsumerRegistrationInput) -> ConsumerRecord:
        return self._consumers.register_consumer(data)

    def register_solar_installation(self, data: SolarInstallationInput) -> SolarInstallationRecord:
        return self._installations.register_installation(data)

    def get_consumer(self, consumer_id: str) -> ConsumerRecord:
        return self._consumers.get_consumer(consumer_id)

    def get_installation(self, consumer_id: str) -> SolarInstallationRecord | None:
        return self._installations.get_by_consumer(consumer_id)

    def list_consumers(self) -> tuple[ConsumerRecord, ...]:
        return self._consumers.list_consumers()

    def process_monthly_reading(
        self, reading: MonthlyReadingInput
    ) -> tuple[ValidatedReadingRecord, MonthlyBillRecord]:
        cid = require_non_empty_id(reading.consumer_id, "consumer_id")
        consumer = self._consumers.get_consumer(cid)
        installation = self._installations.get_by_consumer(cid)

        # Duplicate billing guard checked upfront alongside reading uniqueness.
        period = validate_billing_period(reading.billing_year, reading.billing_month)
        self._bills.ensure_not_billed(cid, period.year, period.month)

        prepared = self._readings.prepare_reading(
            reading,
            installation=installation,
            connection_date=consumer.connection_date,
        )
        return self._finalize_month(
            consumer=consumer,
            installation=installation,
            prepared=prepared,
        )

    def process_missing_reading(
        self,
        *,
        consumer_id: str,
        billing_year: int,
        billing_month: int,
        bill_date: date | None = None,
    ) -> tuple[ValidatedReadingRecord, MonthlyBillRecord]:
        """Explicitly process a missing reading period under configured missing_reading_policy."""
        cid = require_non_empty_id(consumer_id, "consumer_id")
        consumer = self._consumers.get_consumer(cid)
        installation = self._installations.get_by_consumer(cid)
        period = validate_billing_period(billing_year, billing_month)
        self._bills.ensure_not_billed(cid, period.year, period.month)

        prepared = self._readings.resolve_missing_reading(
            consumer_id=cid,
            billing_year=period.year,
            billing_month=period.month,
            installation=installation,
            bill_date=bill_date,
            connection_date=consumer.connection_date,
        )
        return self._finalize_month(
            consumer=consumer,
            installation=installation,
            prepared=prepared,
        )

    def _finalize_month(
        self,
        *,
        consumer: ConsumerRecord,
        installation: SolarInstallationRecord | None,
        prepared: PreparedMeterReading,
    ) -> tuple[ValidatedReadingRecord, MonthlyBillRecord]:
        """Execute net-metering & billing purely, then commit atomically once validated."""
        nm_outcome = self._net_metering.evaluate_month(
            consumer=consumer,
            installation=installation,
            prepared_reading=prepared,
        )
        bill = compute_monthly_bill(
            consumer=consumer,
            installation=installation,
            prepared_reading=prepared,
            net_metering_outcome=nm_outcome,
            config=self._config,
        )

        notes = list(prepared.audit_notes)
        if nm_outcome.cap_result.audit_note:
            notes.append(nm_outcome.cap_result.audit_note)
        if nm_outcome.banking_result.april_reset_applied:
            notes.append(
                f"APRIL_BANK_RESET: {consumer.consumer_id} {prepared.period.period_key} "
                f"opening_bank reset to 0 kWh (BR-06)"
            )

        validated_reading = ValidatedReadingRecord(
            reading_id=prepared.reading_id,
            consumer_id=prepared.consumer_id,
            billing_year=prepared.period.year,
            billing_month=prepared.period.month,
            raw_import_kwh=prepared.raw_import_kwh,
            raw_export_kwh=prepared.raw_export_kwh,
            validated_import_kwh=prepared.validated_import_kwh,
            validated_export_kwh=prepared.validated_export_kwh,
            max_plausible_export_kwh=prepared.max_plausible_export_kwh,
            validation_status=prepared.validation_status,
            effective_export_kwh=nm_outcome.cap_result.effective_export_kwh,
            forfeited_kwh=nm_outcome.cap_result.forfeited_kwh,
            export_cap_status=nm_outcome.cap_result.status,
            reading_date=prepared.reading_date,
            audit_notes=tuple(notes),
        )

        # Atomic commit order: reading -> bank balance -> bill -> audit events.
        self._readings.repository.add(validated_reading)
        self._net_metering.commit_balance(
            consumer.consumer_id,
            prepared.period,
            nm_outcome.banking_result.closing_bank_kwh,
        )
        self._bills.add(bill)
        self._audit_events.extend(notes)

        return validated_reading, bill

    def detect_missing_readings(
        self,
        consumer_id: str,
        expected_periods: Sequence[BillingPeriod],
    ) -> tuple[BillingPeriod, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        consumer = self._consumers.get_consumer(cid)
        return self._readings.detect_missing_readings(
            cid,
            expected_periods,
            connection_date=consumer.connection_date,
        )

    def get_bill(
        self, consumer_id: str, billing_year: int, billing_month: int
    ) -> MonthlyBillRecord:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        period = validate_billing_period(billing_year, billing_month)
        return self._bills.get(cid, period.year, period.month)

    def get_bill_history(self, consumer_id: str) -> tuple[MonthlyBillRecord, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        self._consumers.get_consumer(cid)
        return self._bills.get_history(cid)

    def get_reading_history(self, consumer_id: str) -> tuple[ValidatedReadingRecord, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        self._consumers.get_consumer(cid)
        return self._readings.repository.get_history(cid)

    def get_current_bank_balance(self, consumer_id: str) -> Decimal:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        self._consumers.get_consumer(cid)
        return self._net_metering.get_current_balance(cid)

    def get_audit_events(self) -> tuple[str, ...]:
        return tuple(self._audit_events)

    def format_monthly_statement(
        self, consumer_id: str, billing_year: int, billing_month: int
    ) -> str:
        """Render printable Module 1 billing summary for a consumer and billing period."""
        cid = require_non_empty_id(consumer_id, "consumer_id")
        consumer = self.get_consumer(cid)
        bill = self.get_bill(cid, billing_year, billing_month)
        reading = next(
            r
            for r in self.get_reading_history(cid)
            if r.billing_year == billing_year and r.billing_month == billing_month
        )
        return format_monthly_billing_statement(consumer=consumer, reading=reading, bill=bill)

    def format_audit_log(self) -> str:
        """Render consolidated Module 1 plausibility, estimation, and FORFEITED audit log."""
        return format_audit_report(self._audit_events)

"""Meter reading validation, duplicate/missing guards, and BR-10 plausibility manager."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Sequence

from shared.config import (
    ZERO,
    BillingPeriod,
    EngineConfig,
    parse_iso_date,
    require_resolved_policy,
)
from shared.exceptions import ChronologyError, ValidationError
from shared.models import (
    MonthlyReadingInput,
    ReadingValidationStatus,
    SolarInstallationRecord,
    make_reading_id,
)
from shared.validators import (
    require_non_empty_id,
    require_non_negative_decimal,
    validate_billing_period,
    validate_chronological_period,
    validate_date_order,
)
from modules.module_1_metering_billing.meter_readings.estimator import estimate_from_accepted_history
from modules.module_1_metering_billing.meter_readings.plausibility import evaluate_reading_plausibility
from modules.module_1_metering_billing.meter_readings.repository import MeterReadingRepository


@dataclass(frozen=True)
class PreparedMeterReading:
    """Validated/estimated import & export ready for capacity-cap evaluation in net_metering."""

    reading_id: str
    consumer_id: str
    period: BillingPeriod
    raw_import_kwh: Decimal
    raw_export_kwh: Decimal
    validated_import_kwh: Decimal
    validated_export_kwh: Decimal
    max_plausible_export_kwh: Decimal | None
    validation_status: ReadingValidationStatus
    reading_date: date | None
    bill_date_override: date | None
    audit_notes: tuple[str, ...]


class MeterReadingManager:
    """Coordinates reading input validation, chronological gap checks, plausibility & estimation."""

    def __init__(
        self,
        config: EngineConfig,
        repository: MeterReadingRepository | None = None,
    ) -> None:
        self._config = config
        self._repo = repository if repository is not None else MeterReadingRepository()

    @property
    def repository(self) -> MeterReadingRepository:
        return self._repo

    @staticmethod
    def _validate_against_connection_date(
        *,
        period: BillingPeriod,
        connection_date: date | None,
        reading_date: date | None = None,
        bill_date: date | None = None,
    ) -> None:
        if connection_date is not None and (period.year, period.month) < (
            connection_date.year,
            connection_date.month,
        ):
            raise ChronologyError(
                f"Billing period {period.period_key} precedes consumer connection month "
                f"{connection_date.year:04d}-{connection_date.month:02d}.",
                code="PRE_CONNECTION_PERIOD",
                details={"period": period.period_key, "connection_date": connection_date.isoformat()},
            )
        period_start = date(period.year, period.month, 1)
        if reading_date is not None:
            if connection_date is not None:
                validate_date_order(connection_date, reading_date, "connection_date", "reading_date")
            validate_date_order(period_start, reading_date, "billing_period_start", "reading_date")
        if bill_date is not None:
            if connection_date is not None:
                validate_date_order(connection_date, bill_date, "connection_date", "bill_date")
            validate_date_order(period_start, bill_date, "billing_period_start", "bill_date")

    def prepare_reading(
        self,
        data: MonthlyReadingInput,
        *,
        installation: SolarInstallationRecord | None,
        connection_date: date | None = None,
    ) -> PreparedMeterReading:
        """Validate and evaluate reading WITHOUT committing yet (preserves atomicity)."""
        if not isinstance(data, MonthlyReadingInput):
            raise ValidationError("Expected MonthlyReadingInput DTO.")

        consumer_id = require_non_empty_id(data.consumer_id, "consumer_id")
        period = validate_billing_period(data.billing_year, data.billing_month)
        raw_import = require_non_negative_decimal(data.import_kwh, "import_kwh")
        raw_export = require_non_negative_decimal(data.export_kwh, "export_kwh")
        reading_date = (
            None if data.reading_date is None else parse_iso_date(data.reading_date, "reading_date")
        )
        bill_date = (
            None if data.bill_date is None else parse_iso_date(data.bill_date, "bill_date")
        )
        self._validate_against_connection_date(
            period=period,
            connection_date=connection_date,
            reading_date=reading_date,
            bill_date=bill_date,
        )
        reading_id = (
            require_non_empty_id(data.reading_id, "reading_id")
            if data.reading_id is not None
            else make_reading_id(consumer_id, period.year, period.month)
        )

        self._repo.ensure_not_duplicate(consumer_id, period.year, period.month)

        previous_period = self._repo.get_latest_period(consumer_id)
        validate_chronological_period(previous_period, period)

        if previous_period is not None and period != previous_period.next_period():
            missing_policy = require_resolved_policy(
                self._config.validation.missing_reading_policy,
                "M1-MISSING-READING",
                f"Consumer '{consumer_id}' jumped from {previous_period.period_key} to {period.period_key}.",
            )
            if missing_policy not in {
                "raise_error",
                "allow_gap",
                "zero_consumption",
                "estimate_from_history",
            }:
                raise ValidationError(
                    f"Unsupported missing_reading_policy: {missing_policy!r}.",
                    code="INVALID_POLICY",
                )
            if missing_policy == "raise_error":
                missing_list: list[str] = []
                cursor = previous_period.next_period()
                while cursor < period:
                    missing_list.append(cursor.period_key)
                    cursor = cursor.next_period()
                raise ChronologyError(
                    f"Missing monthly meter readings for consumer '{consumer_id}': {', '.join(missing_list)}.",
                    code="MISSING_MONTHLY_READING",
                    details={"consumer_id": consumer_id, "missing_periods": missing_list},
                )

        plausibility = evaluate_reading_plausibility(
            consumer_id=consumer_id,
            billing_year=period.year,
            billing_month=period.month,
            raw_import_kwh=raw_import,
            raw_export_kwh=raw_export,
            installation=installation,
            config=self._config,
        )

        notes: list[str] = []
        if plausibility.audit_note:
            notes.append(plausibility.audit_note)

        if plausibility.status == ReadingValidationStatus.REJECTED_IMPLAUSIBLE:
            accepted_history = self._repo.get_accepted_history(consumer_id)
            est = estimate_from_accepted_history(
                consumer_id=consumer_id,
                billing_year=period.year,
                billing_month=period.month,
                raw_import_kwh=raw_import,
                accepted_history=accepted_history,
                config=self._config,
            )
            notes.append(est.audit_note)
            final_status = ReadingValidationStatus.ESTIMATED
            val_import = est.estimated_import_kwh
            val_export = est.estimated_export_kwh
        else:
            final_status = plausibility.status
            val_import = plausibility.validated_import_kwh
            val_export = plausibility.validated_export_kwh

        return PreparedMeterReading(
            reading_id=reading_id,
            consumer_id=consumer_id,
            period=period,
            raw_import_kwh=raw_import,
            raw_export_kwh=raw_export,
            validated_import_kwh=val_import,
            validated_export_kwh=val_export,
            max_plausible_export_kwh=plausibility.max_plausible_export_kwh,
            validation_status=final_status,
            reading_date=reading_date,
            bill_date_override=bill_date,
            audit_notes=tuple(notes),
        )

    def resolve_missing_reading(
        self,
        *,
        consumer_id: str,
        billing_year: int,
        billing_month: int,
        installation: SolarInstallationRecord | None,
        bill_date: date | None = None,
        connection_date: date | None = None,
    ) -> PreparedMeterReading:
        """Handle an explicitly flagged missing month according to missing_reading_policy."""
        cid = require_non_empty_id(consumer_id, "consumer_id")
        period = validate_billing_period(billing_year, billing_month)
        parsed_bill_date = None if bill_date is None else parse_iso_date(bill_date, "bill_date")
        self._validate_against_connection_date(
            period=period,
            connection_date=connection_date,
            bill_date=parsed_bill_date,
        )
        self._repo.ensure_not_duplicate(cid, period.year, period.month)
        validate_chronological_period(self._repo.get_latest_period(cid), period)

        policy = require_resolved_policy(
            self._config.validation.missing_reading_policy,
            "M1-MISSING-READING",
            f"Missing meter reading for consumer '{cid}' in {period.period_key}.",
        )
        if policy == "raise_error":
            raise ValidationError(
                f"Missing meter reading for consumer '{cid}' in {period.period_key}.",
                code="MISSING_MONTHLY_READING",
                details={"consumer_id": cid, "period": period.period_key},
            )

        max_export = (
            None
            if installation is None
            else (
                installation.capacity_kwp
                * self._config.validation.hours_per_day
                * period.calendar_days
                * self._config.validation.plant_capacity_factor
            )
        )

        if policy == "zero_consumption":
            return PreparedMeterReading(
                reading_id=make_reading_id(cid, period.year, period.month),
                consumer_id=cid,
                period=period,
                raw_import_kwh=ZERO,
                raw_export_kwh=ZERO,
                validated_import_kwh=ZERO,
                validated_export_kwh=ZERO,
                max_plausible_export_kwh=max_export,
                validation_status=ReadingValidationStatus.ESTIMATED,
                reading_date=None,
                bill_date_override=parsed_bill_date,
                audit_notes=(f"MISSING_READING_ZERO_FILL: {cid} {period.period_key}",),
            )

        if policy == "estimate_from_history":
            est = estimate_from_accepted_history(
                consumer_id=cid,
                billing_year=period.year,
                billing_month=period.month,
                raw_import_kwh=ZERO,
                accepted_history=self._repo.get_accepted_history(cid),
                config=self._config,
            )
            return PreparedMeterReading(
                reading_id=make_reading_id(cid, period.year, period.month),
                consumer_id=cid,
                period=period,
                raw_import_kwh=ZERO,
                raw_export_kwh=ZERO,
                validated_import_kwh=est.estimated_import_kwh,
                validated_export_kwh=est.estimated_export_kwh,
                max_plausible_export_kwh=max_export,
                validation_status=ReadingValidationStatus.ESTIMATED,
                reading_date=None,
                bill_date_override=parsed_bill_date,
                audit_notes=(f"MISSING_READING_ESTIMATED: {est.audit_note}",),
            )

        raise ValidationError(
            f"Unsupported missing_reading_policy: {policy!r}.",
            code="INVALID_POLICY",
        )

    def detect_missing_readings(
        self,
        consumer_id: str,
        expected_periods: Sequence[BillingPeriod],
        *,
        connection_date: date | None = None,
    ) -> tuple[BillingPeriod, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.detect_missing_periods(
            cid,
            expected_periods,
            connection_date=connection_date,
        )

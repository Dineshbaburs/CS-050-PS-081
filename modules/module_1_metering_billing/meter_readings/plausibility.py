"""Pure BR-10 solar export plausibility calculation and non-solar guard."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import (
    ZERO,
    EngineConfig,
    days_in_month,
    require_resolved_policy,
)
from shared.exceptions import ValidationError
from shared.models import ReadingValidationStatus, SolarInstallationRecord


@dataclass(frozen=True)
class PlausibilityResult:
    """Outcome of checking reported import/export against BR-10 physical envelope."""

    status: ReadingValidationStatus
    max_plausible_export_kwh: Decimal | None
    validated_import_kwh: Decimal
    validated_export_kwh: Decimal
    audit_note: str | None = None


def compute_max_plausible_export(
    capacity_kwp: Decimal,
    billing_year: int,
    billing_month: int,
    config: EngineConfig,
) -> Decimal:
    """Compute theoretical max export: capacity_kwp * 24 * days_in_month * plant_factor (BR-10)."""
    days = Decimal(days_in_month(billing_year, billing_month))
    return (
        capacity_kwp
        * config.validation.hours_per_day
        * days
        * config.validation.plant_capacity_factor
    )


def evaluate_reading_plausibility(
    *,
    consumer_id: str,
    billing_year: int,
    billing_month: int,
    raw_import_kwh: Decimal,
    raw_export_kwh: Decimal,
    installation: SolarInstallationRecord | None,
    config: EngineConfig,
) -> PlausibilityResult:
    """Evaluate plausibility under BR-10 and handle non-solar export rules cleanly."""
    if installation is None:
        if raw_export_kwh > ZERO:
            policy = require_resolved_policy(
                config.validation.non_solar_nonzero_export_policy,
                "M1-NON-SOLAR-EXPORT",
                f"Consumer '{consumer_id}' has no solar plant but submitted export {raw_export_kwh} kWh.",
            )
            if policy == "reject":
                raise ValidationError(
                    f"Non-solar consumer '{consumer_id}' cannot have positive export_kwh ({raw_export_kwh}).",
                    code="NON_SOLAR_POSITIVE_EXPORT",
                )
            if policy == "zero_export":
                return PlausibilityResult(
                    status=ReadingValidationStatus.ACCEPTED,
                    max_plausible_export_kwh=None,
                    validated_import_kwh=raw_import_kwh,
                    validated_export_kwh=ZERO,
                    audit_note=(
                        f"NON_SOLAR_EXPORT_ZEROED: {consumer_id} {billing_year:04d}-{billing_month:02d} "
                        f"raw_export={raw_export_kwh} -> 0"
                    ),
                )
            raise ValidationError(
                f"Unsupported non_solar_nonzero_export_policy: {policy!r}.",
                code="INVALID_POLICY",
            )
        return PlausibilityResult(
            status=ReadingValidationStatus.ACCEPTED,
            max_plausible_export_kwh=None,
            validated_import_kwh=raw_import_kwh,
            validated_export_kwh=raw_export_kwh,
        )

    max_export = compute_max_plausible_export(
        installation.capacity_kwp,
        billing_year,
        billing_month,
        config,
    )
    if raw_export_kwh <= max_export:
        return PlausibilityResult(
            status=ReadingValidationStatus.ACCEPTED,
            max_plausible_export_kwh=max_export,
            validated_import_kwh=raw_import_kwh,
            validated_export_kwh=raw_export_kwh,
        )

    return PlausibilityResult(
        status=ReadingValidationStatus.REJECTED_IMPLAUSIBLE,
        max_plausible_export_kwh=max_export,
        validated_import_kwh=raw_import_kwh,
        validated_export_kwh=raw_export_kwh,
        audit_note=(
            f"REJECTED_IMPLAUSIBLE: {consumer_id} {billing_year:04d}-{billing_month:02d} "
            f"export={raw_export_kwh} exceeds {config.validation.plant_capacity_factor} PF cap {max_export}"
        ),
    )

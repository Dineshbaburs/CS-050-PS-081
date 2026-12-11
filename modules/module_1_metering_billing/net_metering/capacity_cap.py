"""Pure BR-05 solar capacity cap and excess export forfeiture logic."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import ZERO, EngineConfig, require_resolved_policy
from shared.models import (
    ConsumerRecord,
    ExportCapStatus,
    ReadingValidationStatus,
    SolarInstallationRecord,
)


@dataclass(frozen=True)
class CapacityCapResult:
    """Result of evaluating solar capacity cap against validated monthly import/export."""

    effective_export_kwh: Decimal
    forfeited_kwh: Decimal
    status: ExportCapStatus
    audit_note: str | None = None


def evaluate_capacity_cap(
    *,
    consumer: ConsumerRecord,
    installation: SolarInstallationRecord | None,
    billing_year: int,
    billing_month: int,
    validated_import_kwh: Decimal,
    validated_export_kwh: Decimal,
    validation_status: ReadingValidationStatus,
    config: EngineConfig,
) -> CapacityCapResult:
    """Apply BR-05 capacity cap: if solar kWp > sanctioned load kW, export > import is FORFEITED."""
    if installation is None:
        return CapacityCapResult(
            effective_export_kwh=ZERO,
            forfeited_kwh=ZERO,
            status=ExportCapStatus.NOT_APPLICABLE,
        )

    if (billing_year, billing_month) < (
        installation.commissioning_date.year,
        installation.commissioning_date.month,
    ):
        return CapacityCapResult(
            effective_export_kwh=validated_export_kwh,
            forfeited_kwh=ZERO,
            status=ExportCapStatus.NOT_APPLICABLE,
        )

    allowed_solar_limit = consumer.sanctioned_load_kw * config.net_metering.capacity_cap_ratio
    if installation.capacity_kwp <= allowed_solar_limit:
        return CapacityCapResult(
            effective_export_kwh=validated_export_kwh,
            forfeited_kwh=ZERO,
            status=ExportCapStatus.WITHIN_CAP,
        )

    if validated_export_kwh <= validated_import_kwh:
        return CapacityCapResult(
            effective_export_kwh=validated_export_kwh,
            forfeited_kwh=ZERO,
            status=ExportCapStatus.WITHIN_CAP,
        )

    if validation_status == ReadingValidationStatus.ESTIMATED:
        apply_cap = require_resolved_policy(
            config.net_metering.apply_cap_to_estimated_readings,
            "BR-05+BR-10",
            "whether capacity cap FORFEITED applies to ESTIMATED export readings",
        )
        if not apply_cap:
            return CapacityCapResult(
                effective_export_kwh=validated_export_kwh,
                forfeited_kwh=ZERO,
                status=ExportCapStatus.WITHIN_CAP,
            )

    forfeited = validated_export_kwh - validated_import_kwh
    note = (
        f"FORFEITED: {consumer.consumer_id} {billing_year:04d}-{billing_month:02d} "
        f"export={validated_export_kwh} exceeded import={validated_import_kwh} "
        f"(solar {installation.capacity_kwp} kWp > load {consumer.sanctioned_load_kw} kW); "
        f"forfeited={forfeited} kWh"
    )
    return CapacityCapResult(
        effective_export_kwh=validated_import_kwh,
        forfeited_kwh=forfeited,
        status=ExportCapStatus.FORFEITED,
        audit_note=note,
    )

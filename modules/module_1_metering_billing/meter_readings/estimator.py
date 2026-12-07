"""Pure BR-10 3-month accepted rolling average estimation engine."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from shared.config import (
    EngineConfig,
    quantize_kwh,
    require_resolved_policy,
)
from shared.exceptions import ValidationError
from shared.models import ReadingValidationStatus, ValidatedReadingRecord


@dataclass(frozen=True)
class EstimationResult:
    """Estimated import/export values substituted after REJECTED_IMPLAUSIBLE or missing reading."""

    estimated_import_kwh: Decimal
    estimated_export_kwh: Decimal
    months_used: int
    audit_note: str


def estimate_from_accepted_history(
    *,
    consumer_id: str,
    billing_year: int,
    billing_month: int,
    raw_import_kwh: Decimal,
    accepted_history: Sequence[ValidatedReadingRecord],
    config: EngineConfig,
) -> EstimationResult:
    """Compute arithmetic mean over the last N strictly ACCEPTED months per BR-10."""
    strictly_accepted = [
        r for r in accepted_history if r.validation_status == ReadingValidationStatus.ACCEPTED
    ]
    window_size = config.validation.estimation_window_months

    if len(strictly_accepted) < window_size:
        fallback = require_resolved_policy(
            config.validation.early_month_fallback_policy,
            "BR-10-EARLY",
            (
                f"Consumer '{consumer_id}' requires {window_size} prior ACCEPTED months for estimation "
                f"in {billing_year:04d}-{billing_month:02d}, found {len(strictly_accepted)}."
            ),
        )
        if fallback == "reject_error":
            raise ValidationError(
                f"Cannot estimate {consumer_id} {billing_year:04d}-{billing_month:02d}: "
                f"only {len(strictly_accepted)} accepted prior months exist (need {window_size}).",
                code="INSUFFICIENT_ESTIMATION_HISTORY",
            )
        if fallback == "average_available":
            if not strictly_accepted:
                raise ValidationError(
                    f"Cannot estimate {consumer_id} {billing_year:04d}-{billing_month:02d}: "
                    "zero accepted prior months exist.",
                    code="NO_ESTIMATION_HISTORY",
                )
            sample = strictly_accepted
        else:
            raise ValidationError(
                f"Unsupported early_month_fallback_policy: {fallback!r}.",
                code="INVALID_POLICY",
            )
    else:
        sample = strictly_accepted[-window_size:]

    target_fields = require_resolved_policy(
        config.validation.estimation_target_fields,
        "BR-10",
        "estimation_target_fields ('import_and_export' vs 'export_only')",
    )

    count = Decimal(len(sample))
    avg_export = quantize_kwh(
        sum((r.validated_export_kwh for r in sample), Decimal("0")) / count,
        places=config.precision.kwh_decimal_places,
        rounding_mode=config.precision.rounding_mode,
    )

    if target_fields == "import_and_export":
        est_import = quantize_kwh(
            sum((r.validated_import_kwh for r in sample), Decimal("0")) / count,
            places=config.precision.kwh_decimal_places,
            rounding_mode=config.precision.rounding_mode,
        )
    elif target_fields == "export_only":
        est_import = raw_import_kwh
    else:
        raise ValidationError(
            f"Unsupported estimation_target_fields: {target_fields!r}.",
            code="INVALID_POLICY",
        )

    note = (
        f"ESTIMATED: {consumer_id} {billing_year:04d}-{billing_month:02d} "
        f"using last {len(sample)} ACCEPTED months ({target_fields}) -> "
        f"import={est_import}, export={avg_export}"
    )
    return EstimationResult(
        estimated_import_kwh=est_import,
        estimated_export_kwh=avg_export,
        months_used=len(sample),
        audit_note=note,
    )

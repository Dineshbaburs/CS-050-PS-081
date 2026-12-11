"""Pure BR-09 technical inspection timeline, lapse window, and tranche scheduling."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from shared.config import ZERO_CURRENCY, EngineConfig, quantize_currency
from shared.models import InspectionEventInput, InspectionResult, SubsidyStatus
from modules.module_2_settlement_subsidy.subsidy.calculator import apply_lapse_penalty


@dataclass(frozen=True)
class InspectionEvaluationResult:
    """Computed subsidy outcome after applying BR-09 inspection timeline rules."""

    inspection_date: date | None
    inspection_result: InspectionResult
    days_to_inspection: int | None
    is_lapsed: bool
    penalty_deduction_rs: Decimal
    final_subsidy_rs: Decimal
    scheduled_disbursement_date: date | None
    status: SubsidyStatus


def evaluate_inspection_outcome(
    *,
    commissioning_date: date,
    base_subsidy_rs: Decimal,
    inspection: InspectionEventInput | None,
    was_previously_lapsed: bool,
    config: EngineConfig,
) -> InspectionEvaluationResult:
    """Evaluate 90-day inspection window, lapse state, re-filing penalty, and +30d disbursement."""
    places = config.precision.currency_decimal_places
    mode = config.precision.rounding_mode
    zero = quantize_currency(ZERO_CURRENCY, places=places, rounding_mode=mode)

    if inspection is None:
        return InspectionEvaluationResult(
            inspection_date=None,
            inspection_result=InspectionResult.PENDING,
            days_to_inspection=None,
            is_lapsed=was_previously_lapsed,
            penalty_deduction_rs=zero,
            final_subsidy_rs=zero,
            scheduled_disbursement_date=None,
            status=SubsidyStatus.LAPSED if was_previously_lapsed else SubsidyStatus.ELIGIBLE_PENDING_INSPECTION,
        )

    elapsed_days = (inspection.inspection_date - commissioning_date).days
    exceeded_window = elapsed_days > config.subsidy.inspection_window_days
    lapsed = was_previously_lapsed or exceeded_window

    if inspection.result == InspectionResult.PENDING:
        return InspectionEvaluationResult(
            inspection_date=inspection.inspection_date,
            inspection_result=InspectionResult.PENDING,
            days_to_inspection=elapsed_days,
            is_lapsed=lapsed,
            penalty_deduction_rs=zero,
            final_subsidy_rs=zero,
            scheduled_disbursement_date=None,
            status=SubsidyStatus.LAPSED if lapsed else SubsidyStatus.ELIGIBLE_PENDING_INSPECTION,
        )

    if inspection.result == InspectionResult.FAIL:
        return InspectionEvaluationResult(
            inspection_date=inspection.inspection_date,
            inspection_result=InspectionResult.FAIL,
            days_to_inspection=elapsed_days,
            is_lapsed=lapsed,
            penalty_deduction_rs=zero,
            final_subsidy_rs=zero,
            scheduled_disbursement_date=None,
            status=SubsidyStatus.REJECTED,
        )

    # Inspection PASS branch (EC-04: Day 90 allowed 100%; Day 91+ lapsed -> must re-file at 10% penalty).
    try:
        disbursement_date = inspection.inspection_date + timedelta(
            days=config.subsidy.disbursement_delay_days
        )
    except OverflowError as exc:
        from shared.exceptions import ValidationError as _ValidationError

        raise _ValidationError(
            f"Disbursement date overflows supported calendar range from {inspection.inspection_date}.",
            code="DATE_OVERFLOW",
        ) from exc
    if lapsed:
        if not inspection.is_refiled:
            return InspectionEvaluationResult(
                inspection_date=inspection.inspection_date,
                inspection_result=InspectionResult.PASS,
                days_to_inspection=elapsed_days,
                is_lapsed=True,
                penalty_deduction_rs=zero,
                final_subsidy_rs=zero,
                scheduled_disbursement_date=None,
                status=SubsidyStatus.LAPSED,
            )
        penalty, final_amt = apply_lapse_penalty(base_subsidy_rs, config)
        return InspectionEvaluationResult(
            inspection_date=inspection.inspection_date,
            inspection_result=InspectionResult.PASS,
            days_to_inspection=elapsed_days,
            is_lapsed=True,
            penalty_deduction_rs=penalty,
            final_subsidy_rs=final_amt,
            scheduled_disbursement_date=disbursement_date,
            status=SubsidyStatus.REFILED_WITH_PENALTY,
        )

    return InspectionEvaluationResult(
        inspection_date=inspection.inspection_date,
        inspection_result=InspectionResult.PASS,
        days_to_inspection=elapsed_days,
        is_lapsed=False,
        penalty_deduction_rs=zero,
        final_subsidy_rs=quantize_currency(base_subsidy_rs, places=places, rounding_mode=mode),
        scheduled_disbursement_date=disbursement_date,
        status=SubsidyStatus.APPROVED_SCHEDULED,
    )

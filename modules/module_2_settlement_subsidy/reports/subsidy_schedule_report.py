"""Calculation-free formatter for BR-08 / BR-09 Subsidy Disbursement Schedules."""

from __future__ import annotations

from typing import Sequence

from shared.config import ZERO_CURRENCY, format_currency_inr, quantize_currency
from shared.exceptions import ValidationError
from shared.models import SubsidyRecord


def format_subsidy_disbursement_schedule(
    records: Sequence[SubsidyRecord],
    *,
    currency_places: int = 2,
    rounding_mode: str = "ROUND_HALF_UP",
) -> str:
    """Format Subsidy Disbursement Schedule and Decimal summary totals without recomputing rules."""
    lines = [
        "======================================================================================",
        "SUBSIDY DISBURSEMENT SCHEDULE (CS-050 · PS-081)",
        "--------------------------------------------------------------------------------------",
    ]
    if not records:
        zero_text = format_currency_inr(ZERO_CURRENCY, places=currency_places)
        lines.extend(
            [
                "No subsidy records available.",
                "--------------------------------------------------------------------------------------",
                f"Total Records: 0 | Base Total: {zero_text} | Penalty Total: {zero_text} | Final Disbursement: {zero_text}",
                "======================================================================================",
            ]
        )
        return "\n".join(lines)

    total_base = ZERO_CURRENCY
    total_penalty = ZERO_CURRENCY
    total_final = ZERO_CURRENCY

    for rec in records:
        if not isinstance(rec, SubsidyRecord):
            raise ValidationError(
                f"Expected SubsidyRecord in schedule, got {type(rec).__name__}.",
                code="INVALID_SUBSIDY_REPORT_INPUT",
            )
        total_base += rec.base_subsidy_rs
        total_penalty += rec.penalty_deduction_rs
        total_final += rec.final_subsidy_rs

        insp_dt = rec.inspection_date.isoformat() if rec.inspection_date else "N/A"
        disb_dt = rec.scheduled_disbursement_date.isoformat() if rec.scheduled_disbursement_date else "N/A"
        days_str = str(rec.days_to_inspection) if rec.days_to_inspection is not None else "N/A"
        lines.append(
            f"{rec.subsidy_id} | {rec.consumer_id} | {rec.installation_id} | "
            f"{rec.capacity_kwp} kWp | Comm: {rec.commissioning_date.isoformat()} | "
            f"Insp: {insp_dt} ({rec.inspection_result.value}, d={days_str}) | "
            f"Status: {rec.status.value} | "
            f"Base: {format_currency_inr(rec.base_subsidy_rs, places=currency_places)} | "
            f"Penalty: {format_currency_inr(rec.penalty_deduction_rs, places=currency_places)} | "
            f"Final: {format_currency_inr(rec.final_subsidy_rs, places=currency_places)} | "
            f"Payout: {disb_dt}"
        )

    q_base = quantize_currency(total_base, places=currency_places, rounding_mode=rounding_mode)
    q_penalty = quantize_currency(total_penalty, places=currency_places, rounding_mode=rounding_mode)
    q_final = quantize_currency(total_final, places=currency_places, rounding_mode=rounding_mode)
    lines.extend(
        [
            "--------------------------------------------------------------------------------------",
            f"Total Records: {len(records)} | "
            f"Base Total: {format_currency_inr(q_base, places=currency_places)} | "
            f"Penalty Total: {format_currency_inr(q_penalty, places=currency_places)} | "
            f"Final Disbursement: {format_currency_inr(q_final, places=currency_places)}",
            "======================================================================================",
        ]
    )
    return "\n".join(lines)

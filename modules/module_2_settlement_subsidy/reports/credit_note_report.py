"""Calculation-free formatter for BR-06 Annual Settlement Credit Notes (EC-07 aware)."""

from __future__ import annotations

from shared.config import ZERO_CURRENCY, format_currency_inr
from shared.exceptions import ValidationError
from shared.models import AnnualSettlementRecord


def format_annual_credit_note(
    settlement: AnnualSettlementRecord,
    *,
    currency_places: int = 2,
) -> str | None:
    """Format printable Annual Settlement Credit Note, or None when suppressed per EC-07."""
    if not isinstance(settlement, AnnualSettlementRecord):
        raise ValidationError(
            f"Expected AnnualSettlementRecord, got {type(settlement).__name__}.",
            code="INVALID_SETTLEMENT_REPORT_INPUT",
        )
    if not settlement.credit_note_issued or settlement.credit_note_amount_rs <= ZERO_CURRENCY:
        return None

    reset_text = "YES (Effective 1 April)" if settlement.bank_reset_confirmed else "NO"
    cash_text = "NON-CASH CREDIT NOTE (Future Bill Offset Only)" if settlement.is_non_cash else "CASH"
    return (
        f"==============================================================\n"
        f"ANNUAL SETTLEMENT CREDIT NOTE — {settlement.settlement_id}\n"
        f"Consumer           : {settlement.consumer_id}\n"
        f"Settlement Year    : {settlement.settlement_year}\n"
        f"Settlement Date    : {settlement.settlement_date.isoformat()}\n"
        f"March Bank Balance : {settlement.march_bank_kwh} kWh\n"
        f"Feed-in Tariff     : {format_currency_inr(settlement.feed_in_tariff_rate_rs, places=currency_places)}/kWh\n"
        f"Credit Note Amount : {format_currency_inr(settlement.credit_note_amount_rs, places=currency_places)}\n"
        f"Settlement Mode    : {cash_text}\n"
        f"April 1 Bank Reset : {reset_text}\n"
        f"=============================================================="
    )

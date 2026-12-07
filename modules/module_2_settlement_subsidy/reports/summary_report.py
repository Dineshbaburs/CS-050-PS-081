"""Calculation-free formatter for consumer settlement, credit, and payment summaries."""

from __future__ import annotations

from decimal import Decimal
from typing import Sequence

from shared.config import ZERO_CURRENCY, format_currency_inr, quantize_currency
from shared.models import AnnualSettlementRecord, CreditLedgerState, PaymentAdjustmentRecord


def format_consumer_settlement_summary(
    *,
    consumer_id: str,
    settlements: Sequence[AnnualSettlementRecord],
    credit_balance_rs: Decimal,
    credit_history: Sequence[CreditLedgerState],
    payments: Sequence[PaymentAdjustmentRecord],
    currency_places: int = 2,
    rounding_mode: str = "ROUND_HALF_UP",
) -> str:
    """Format Module 2 financial summary for one consumer using exact stored Decimal fields."""
    total_settled_credits = quantize_currency(
        sum((s.credit_note_amount_rs for s in settlements if s.credit_note_issued), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    total_gross = quantize_currency(
        sum((p.gross_bill_rs for p in payments), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    total_offsets = quantize_currency(
        sum((p.credit_offset_applied_rs for p in payments), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    total_interest = quantize_currency(
        sum((p.late_interest_rs for p in payments), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    total_payable = quantize_currency(
        sum((p.total_payable_rs for p in payments), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    total_paid = quantize_currency(
        sum((p.amount_paid_rs for p in payments), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    total_outstanding = quantize_currency(
        sum((p.outstanding_balance_rs for p in payments), ZERO_CURRENCY),
        places=currency_places,
        rounding_mode=rounding_mode,
    )
    cur_credit = quantize_currency(credit_balance_rs, places=currency_places, rounding_mode=rounding_mode)

    lines = [
        "==============================================================",
        f"MODULE 2 SETTLEMENT & PAYMENT SUMMARY — {consumer_id}",
        f"Annual Settlements : {len(settlements)} "
        f"(Credits Issued: {format_currency_inr(total_settled_credits, places=currency_places)})",
        f"Credit Ledger Rows : {len(credit_history)} | "
        f"Active Credit Balance: {format_currency_inr(cur_credit, places=currency_places)}",
        f"Bills Tracked      : {len(payments)}",
        f"  Gross Bills Sum  : {format_currency_inr(total_gross, places=currency_places)}",
        f"  Credit Offsets   : {format_currency_inr(total_offsets, places=currency_places)}",
        f"  Late Interest    : {format_currency_inr(total_interest, places=currency_places)}",
        f"  Total Payable    : {format_currency_inr(total_payable, places=currency_places)}",
        f"  Amount Paid      : {format_currency_inr(total_paid, places=currency_places)}",
        f"  Outstanding Bal. : {format_currency_inr(total_outstanding, places=currency_places)}",
        "==============================================================",
    ]
    return "\n".join(lines)

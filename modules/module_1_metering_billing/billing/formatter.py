"""Calculation-free output formatters for standalone Module 1 inspection and audit logs."""

from __future__ import annotations

from typing import Sequence

from shared.config import format_currency_inr
from shared.models import ConsumerRecord, MonthlyBillRecord, ValidatedReadingRecord


def format_monthly_billing_statement(
    *,
    consumer: ConsumerRecord,
    reading: ValidatedReadingRecord,
    bill: MonthlyBillRecord,
) -> str:
    """Format a single consumer's Module 1 monthly billing summary without any recalculation."""
    period = f"{bill.billing_year:04d}-{bill.billing_month:02d}"
    forfeited_line = (
        f"  Forfeited Export : {reading.forfeited_kwh} kWh [FORFEITED]\n"
        if reading.export_cap_status.value == "FORFEITED"
        else f"  Forfeited Export : {reading.forfeited_kwh} kWh ({reading.export_cap_status.value})\n"
    )
    return (
        f"==============================================================\n"
        f"MODULE 1 BILLING STATEMENT — {bill.bill_id} ({period})\n"
        f"Consumer         : {consumer.consumer_id} | {consumer.consumer_name} ({consumer.category.value})\n"
        f"Settlement Year  : {bill.settlement_year} | Billing Capacity: {bill.billing_capacity_kw} kW\n"
        f"Reading Status   : {reading.validation_status.value}\n"
        f"  Imported       : {reading.validated_import_kwh} kWh (raw: {reading.raw_import_kwh})\n"
        f"  Exported       : {reading.validated_export_kwh} kWh -> Effective: {reading.effective_export_kwh} kWh\n"
        f"{forfeited_line}"
        f"  Net Units      : {bill.net_units_kwh} kWh\n"
        f"  Energy Bank    : Open={bill.opening_bank_kwh} | Drawn={bill.bank_drawn_kwh} "
        f"| Added={bill.surplus_banked_kwh} | Close={bill.closing_bank_kwh} kWh\n"
        f"  Billed Units   : {bill.net_billed_units_kwh} kWh\n"
        f"  Fixed Charge   : {format_currency_inr(bill.fixed_charge_rs)}\n"
        f"  Energy Charge  : {format_currency_inr(bill.energy_charge_rs)}\n"
        f"  Elec. Duty     : {format_currency_inr(bill.electricity_duty_rs)} "
        f"(base: {format_currency_inr(bill.duty_base_rs)})\n"
        f"  Gross Bill     : {format_currency_inr(bill.gross_bill_rs)}\n"
        f"  Bill Date/Due  : {bill.bill_date.isoformat()} / {bill.due_date.isoformat()}\n"
        f"=============================================================="
    )


def format_audit_report(audit_events: Sequence[str]) -> str:
    """Format Module 1 validation, estimation, and FORFEITED audit events."""
    if not audit_events:
        return "MODULE 1 AUDIT LOG: No validation rejections, estimations, or forfeitures recorded."
    lines = ["MODULE 1 AUDIT LOG:"]
    lines.extend(f"- {event}" for event in audit_events)
    return "\n".join(lines)

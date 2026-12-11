"""Calculation-free unified ledger, report delegation, and file writer for CS-050 PS-081."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

from shared.config import format_currency_inr
from shared.interfaces import SettlementSubsidyProtocol
from shared.models import MonthlyConsumerLedger
from application.orchestrator import BatchExecutionResult


def format_monthly_consumer_ledger(ledger: MonthlyConsumerLedger) -> str:
    """Format a consolidated single-month MonthlyConsumerLedger without recalculating rules."""
    bill = ledger.bill
    reading = ledger.reading
    pay = ledger.payment_adjustment
    cred = ledger.credit_state
    consumer = ledger.consumer
    period = f"{bill.billing_year:04d}-{bill.billing_month:02d}"

    solar_text = f"{ledger.installation.capacity_kwp} kWp" if ledger.installation is not None else "Non-Solar Grid-Only"
    forfeited_line = (
        f"  Forfeited Export : {reading.forfeited_kwh} kWh [FORFEITED]"
        if reading.export_cap_status.value == "FORFEITED"
        else f"  Forfeited Export : {reading.forfeited_kwh} kWh ({reading.export_cap_status.value})"
    )

    lines = [
        "======================================================================",
        f"MONTHLY CONSUMER LEDGER — {consumer.consumer_id} | {consumer.consumer_name} | {period}",
        f"Category / Load  : {consumer.category.value} | Sanctioned: {consumer.sanctioned_load_kw} kW | Solar: {solar_text}",
        f"Settlement Year  : {bill.settlement_year} | Bill ID: {bill.bill_id}",
        f"Meter Validation : {reading.validation_status.value} "
        f"(Raw I/E: {reading.raw_import_kwh}/{reading.raw_export_kwh} kWh -> Valid I/E: {reading.validated_import_kwh}/{reading.validated_export_kwh} kWh)",
        f"Effective Export : {reading.effective_export_kwh} kWh",
        forfeited_line,
        f"Net Units        : {bill.net_units_kwh} kWh | Net Billed Units: {bill.net_billed_units_kwh} kWh",
        f"Energy Bank (kWh): Open={bill.opening_bank_kwh} | Drawn={bill.bank_drawn_kwh} | Added={bill.surplus_banked_kwh} | Close={bill.closing_bank_kwh}",
        f"Monthly Charges  : Fixed ({bill.billing_capacity_kw} kW) = {format_currency_inr(bill.fixed_charge_rs)} | "
        f"Energy = {format_currency_inr(bill.energy_charge_rs)} | Elec. Duty = {format_currency_inr(bill.electricity_duty_rs)}",
        f"Gross Bill       : {format_currency_inr(bill.gross_bill_rs)} | Bill Date/Due: {bill.bill_date.isoformat()} / {bill.due_date.isoformat()}",
        f"Credit Offset    : Applied={format_currency_inr(pay.credit_offset_applied_rs)} | "
        f"Credit Ledger (Open/Close)={format_currency_inr(cred.opening_credit_rs)}/{format_currency_inr(cred.closing_credit_rs)}",
        f"Late Interest    : {format_currency_inr(pay.late_interest_rs)} ({pay.days_late} day(s), Base: {format_currency_inr(pay.late_interest_base_rs)})",
        f"Payable / Paid   : Payable={format_currency_inr(pay.total_payable_rs)} | Paid={format_currency_inr(pay.amount_paid_rs)} | "
        f"Outstanding={format_currency_inr(pay.outstanding_balance_rs)} | Status: {pay.payment_status.value}",
        "======================================================================",
    ]
    return "\n".join(lines)


def format_all_ledgers(result: BatchExecutionResult) -> str:
    """Format every consolidated monthly consumer ledger in chronological key order."""
    if not result.ledgers:
        return "No monthly consumer ledgers generated."
    blocks = [
        format_monthly_consumer_ledger(result.ledgers[key])
        for key in sorted(result.ledgers, key=lambda k: (k[1], k[2], k[0]))
    ]
    return "\n\n".join(blocks)


def format_credit_notes_section(
    result: BatchExecutionResult, module2: SettlementSubsidyProtocol
) -> str:
    """Delegate Annual Settlement Credit Notes to Module 2 (omits zero-bank EC-07 notes)."""
    printed: list[str] = []
    for settlement in result.settlements:
        note = module2.format_credit_note_report(settlement)
        if note is not None:
            printed.append(note)
    if not printed:
        return "ANNUAL SETTLEMENT CREDIT NOTES: None issued (all March bank balances were zero or no March cycle run)."
    return "\n\n".join(printed)


def format_subsidy_section(
    result: BatchExecutionResult, module2: SettlementSubsidyProtocol
) -> str:
    """Delegate Subsidy Disbursement Schedule formatting to Module 2."""
    records = sorted(result.subsidies.values(), key=lambda r: (r.consumer_id, r.installation_id))
    return module2.format_subsidy_schedule_report(records)


def format_consumer_summaries_section(
    result: BatchExecutionResult, module2: SettlementSubsidyProtocol
) -> str:
    """Delegate per-consumer Module 2 settlement & payment totals formatting."""
    if not result.consumers:
        return "No consumers registered."
    blocks = [module2.format_settlement_summary_report(cid) for cid in sorted(result.consumers)]
    return "\n\n".join(blocks)


def format_audit_and_error_report(result: BatchExecutionResult) -> str:
    """Format consolidated validation, estimation, FORFEITED, missing-period, and error audit log."""
    lines = [
        "======================================================================",
        "CS-050 · PS-081 INTEGRATED AUDIT & ERROR REPORT",
        f"Consumers: {len(result.consumers)} | Installations: {len(result.installations)} | "
        f"Ledgers: {len(result.ledgers)} | Settlements: {len(result.settlements)} | Errors: {len(result.errors)}",
        "----------------------------------------------------------------------",
    ]
    if not result.audit_events and not result.errors:
        lines.append("Audit Events: None (all inputs validated cleanly).")
    else:
        for event in result.audit_events:
            lines.append(f"- {event}")
    lines.append("======================================================================")
    return "\n".join(lines)


def write_batch_outputs(
    output_dir: str | Path,
    result: BatchExecutionResult,
    module2: SettlementSubsidyProtocol,
    *,
    requested_ledgers: Sequence[MonthlyConsumerLedger] = (),
) -> tuple[Path, ...]:
    """Write structured integrated output reports to the configured output folder."""
    from shared.exceptions import ValidationError as _ValidationError

    out = Path(output_dir)
    if out.exists() and not out.is_dir():
        raise _ValidationError(
            f"Output directory path '{out}' exists and is not a directory.",
            code="INVALID_OUTPUT_DIR",
        )
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise _ValidationError(
            f"Cannot create output directory '{out}': {exc}",
            code="INVALID_OUTPUT_DIR",
        ) from exc

    files: dict[str, str] = {
        "monthly_ledgers.txt": format_all_ledgers(result),
        "credit_notes.txt": format_credit_notes_section(result, module2),
        "subsidy_schedule.txt": format_subsidy_section(result, module2),
        "settlement_summaries.txt": format_consumer_summaries_section(result, module2),
        "audit_and_errors.txt": format_audit_and_error_report(result),
        "batch_summary.json": json.dumps(
            {
                "consumers_registered": len(result.consumers),
                "installations_registered": len(result.installations),
                "ledgers_generated": len(result.ledgers),
                "settlements_processed": len(result.settlements),
                "subsidies_evaluated": len(result.subsidies),
                "error_count": len(result.errors),
                "errors": [
                    {
                        "stage": err.stage,
                        "record_ref": err.record_ref,
                        "error_type": err.error_type,
                        "code": err.code,
                        "message": err.message,
                    }
                    for err in result.errors
                ],
            },
            indent=2,
        ),
    }
    if requested_ledgers:
        files["requested_ledgers.txt"] = "\n\n".join(
            format_monthly_consumer_ledger(item) for item in requested_ledgers
        )

    written: list[Path] = []
    for filename, content in files.items():
        target = out / filename
        target.write_text(content + "\n", encoding="utf-8")
        written.append(target)
    return tuple(written)

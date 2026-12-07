"""Tests for Module 2 calculation-free Credit Note, Subsidy Schedule, and Summary reports."""

from __future__ import annotations

import ast
from datetime import date
from decimal import Decimal
from pathlib import Path

from shared.models import InspectionEventInput, InspectionResult, PaymentInput
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine
from modules.module_2_settlement_subsidy.tests.conftest import make_bill, make_consumer, make_installation


def test_credit_note_report_printing_and_ec07_zero_suppression(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    s_pos = configured_engine.process_march_settlement(
        make_bill("C201", year=2026, month=3, closing_bank_kwh="500")
    )
    text = configured_engine.format_credit_note_report(s_pos)
    assert text is not None
    assert "SET:C201:2025-2026" in text
    assert "Rs 1,500.00" in text
    assert "NON-CASH CREDIT NOTE" in text
    assert "April 1 Bank Reset : YES" in text

    # EC-07: zero March bank suppresses Credit Note printing
    s_zero = configured_engine.process_march_settlement(
        make_bill("C202", year=2026, month=3, closing_bank_kwh="0")
    )
    assert configured_engine.format_credit_note_report(s_zero) is None


def test_subsidy_schedule_and_settlement_summary_reports_exact_decimal_totals(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    c1 = make_consumer("C201")
    i1 = make_installation("SOL-201", consumer_id="C201", capacity_kwp="2.5", commissioning_date=date(2025, 4, 1))
    r1 = configured_engine.evaluate_subsidy(
        c1, i1, InspectionEventInput("C201", "SOL-201", date(2025, 5, 1), InspectionResult.PASS)
    )

    c2 = make_consumer("C202")
    i2 = make_installation("SOL-202", consumer_id="C202", capacity_kwp="3.0", commissioning_date=date(2025, 4, 1))
    r2 = configured_engine.evaluate_subsidy(
        c2, i2, InspectionEventInput("C202", "SOL-202", date(2025, 7, 1), InspectionResult.PASS, is_refiled=True)
    )

    sched = configured_engine.format_subsidy_schedule_report([r1, r2])
    # r1 base/final = 69,000; r2 base = 78,000, penalty = 7,800, final = 70,200 => Base 147k, Pen 7.8k, Final 139.2k
    assert "Total Records: 2" in sched
    assert "Base Total: Rs 147,000.00" in sched
    assert "Penalty Total: Rs 7,800.00" in sched
    assert "Final Disbursement: Rs 139,200.00" in sched

    empty_sched = configured_engine.format_subsidy_schedule_report([])
    assert "No subsidy records available." in empty_sched
    assert "Total Records: 0" in empty_sched

    # Financial summary across March settlement + April credit-offset bill + May late payment
    configured_engine.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="500"))  # 1500 credit
    apr = make_bill("C201", year=2026, month=4, closing_bank_kwh="0", fixed_charge_rs="150.00", energy_charge_rs="600.00", electricity_duty_rs="50.00")
    configured_engine.apply_bill_credit_offset(apr)  # gross=800, offset=800, rem=700
    may = make_bill("C201", year=2026, month=5, closing_bank_kwh="0", fixed_charge_rs="150.00", energy_charge_rs="850.00", electricity_duty_rs="90.00", bill_date=date(2026, 5, 1))  # gross=1090, offset=700 -> prin=390
    configured_engine.record_payment(
        may,
        PaymentInput("PAY-MAY", "C201", may.bill_id, date(2026, 5, 26), Decimal("395.00")),  # 10d late on 1000 = 5.00 -> total payable = 395.00
    )

    summary = configured_engine.format_settlement_summary_report("C201")
    assert "Active Credit Balance: Rs 0.00" in summary
    assert "Gross Bills Sum  : Rs 1,890.00" in summary
    assert "Credit Offsets   : Rs 1,500.00" in summary
    assert "Late Interest    : Rs 5.00" in summary
    assert "Total Payable    : Rs 395.00" in summary
    assert "Amount Paid      : Rs 395.00" in summary
    assert "Outstanding Bal. : Rs 0.00" in summary


def test_reports_package_contains_zero_business_calculation_logic() -> None:
    reports_dir = Path(__file__).resolve().parents[1] / "reports"
    forbidden = {"calculate_march_settlement", "calculate_base_subsidy", "calculate_late_interest"}
    for py_file in reports_dir.glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                assert node.id not in forbidden

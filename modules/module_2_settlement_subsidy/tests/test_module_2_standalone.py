"""Standalone end-to-end Module 2 integration-fixture & architecture purity tests."""

from __future__ import annotations

import ast
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from shared.config import get_settlement_year
from shared.interfaces import SettlementSubsidyProtocol
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    PaymentInput,
    PaymentStatus,
    SolarInstallationRecord,
    SubsidyStatus,
    make_bill_id,
    make_reading_id,
)
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine


def test_module_2_standalone_sample_batch_and_protocol_isolation(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    assert isinstance(configured_engine, SettlementSubsidyProtocol)

    sample_path = Path(__file__).with_name("sample_inputs.json")
    data = json.loads(sample_path.read_text(encoding="utf-8"))

    consumers = {
        row["consumer_id"]: ConsumerRecord(
            consumer_id=row["consumer_id"],
            consumer_name=row["consumer_name"],
            category=ConsumerCategory(row["category"]),
            sanctioned_load_kw=Decimal(row["sanctioned_load_kw"]),
            connection_date=date.fromisoformat(row["connection_date"]),
            has_solar=row["has_solar"],
        )
        for row in data["consumers"]
    }
    installations = {
        row["consumer_id"]: SolarInstallationRecord(
            installation_id=row["installation_id"],
            consumer_id=row["consumer_id"],
            capacity_kwp=Decimal(row["capacity_kwp"]),
            commissioning_date=date.fromisoformat(row["commissioning_date"]),
            subsidy_eligible=row["subsidy_eligible"],
        )
        for row in data["installations"]
    }
    inspections = {
        row["consumer_id"]: InspectionEventInput(
            consumer_id=row["consumer_id"],
            installation_id=row["installation_id"],
            inspection_date=date.fromisoformat(row["inspection_date"]),
            result=InspectionResult(row["result"]),
            is_refiled=row["is_refiled"],
        )
        for row in data["inspections"]
    }

    subsidy_records = [
        configured_engine.evaluate_subsidy(
            consumer,
            installations.get(cid),
            inspections.get(cid),
        )
        for cid, consumer in consumers.items()
    ]
    by_cid = {rec.consumer_id: rec for rec in subsidy_records}
    assert by_cid["C201"].status == SubsidyStatus.APPROVED_SCHEDULED
    assert by_cid["C201"].final_subsidy_rs == Decimal("69000.00")
    assert by_cid["C201"].scheduled_disbursement_date == date(2025, 7, 30)
    assert by_cid["C202"].status == SubsidyStatus.INELIGIBLE_COMMERCIAL
    assert by_cid["C202"].final_subsidy_rs == Decimal("0.00")
    assert by_cid["C203"].status == SubsidyStatus.INELIGIBLE_NO_SOLAR
    assert by_cid["C203"].final_subsidy_rs == Decimal("0.00")

    bills_by_id: dict[str, MonthlyBillRecord] = {}
    for row in data["bills"]:
        fixed = Decimal(row["fixed_charge_rs"])
        energy = Decimal(row["energy_charge_rs"])
        duty = Decimal(row["electricity_duty_rs"])
        b_date = date.fromisoformat(row["bill_date"])
        bill = MonthlyBillRecord(
            bill_id=make_bill_id(row["consumer_id"], row["year"], row["month"]),
            consumer_id=row["consumer_id"],
            reading_id=make_reading_id(row["consumer_id"], row["year"], row["month"]),
            billing_year=row["year"],
            billing_month=row["month"],
            settlement_year=get_settlement_year(row["year"], row["month"]),
            opening_bank_kwh=Decimal("0"),
            net_units_kwh=Decimal("0"),
            bank_drawn_kwh=Decimal("0"),
            surplus_banked_kwh=Decimal("0"),
            closing_bank_kwh=Decimal(row["closing_bank_kwh"]),
            net_billed_units_kwh=Decimal("0"),
            billing_capacity_kw=consumers[row["consumer_id"]].sanctioned_load_kw,
            fixed_charge_rs=fixed,
            energy_charge_rs=energy,
            duty_base_rs=energy,
            electricity_duty_rs=duty,
            gross_bill_rs=fixed + energy + duty,
            bill_date=b_date,
            due_date=b_date + timedelta(days=15),
            is_march_settlement_month=(row["month"] == 3),
        )
        bills_by_id[bill.bill_id] = bill

    payments_by_bill = {
        row["bill_id"]: PaymentInput(
            payment_id=row["payment_id"],
            consumer_id=row["consumer_id"],
            bill_id=row["bill_id"],
            payment_date=date.fromisoformat(row["payment_date"]),
            amount_paid_rs=Decimal(row["amount_paid_rs"]),
        )
        for row in data["payments"]
    }

    # Chronological cycle matching contract ordering: bill offset/payment before March annual settlement
    for bill_id, bill in bills_by_id.items():
        if bill_id in payments_by_bill:
            configured_engine.record_payment(bill, payments_by_bill[bill_id])
        else:
            configured_engine.apply_bill_credit_offset(bill)

        if bill.is_march_settlement_month:
            configured_engine.process_march_settlement(bill)

    # C201: March credit = 1500; Apr gross=913 fully offset (rem 587); May gross=1076.50 -> principal=489.50 + 10d late on 1000 (5.00) = 494.50 paid
    c201_payments = {p.bill_id: p for p in configured_engine.get_payment_history("C201")}
    assert c201_payments["BILL:C201:2026-04"].payment_status == PaymentStatus.OFFSET_BY_CREDIT
    assert c201_payments["BILL:C201:2026-05"].late_interest_rs == Decimal("5.00")
    assert c201_payments["BILL:C201:2026-05"].payment_status == PaymentStatus.PAID_LATE
    assert configured_engine.get_credit_balance("C201") == Decimal("0.00")

    # C202 commercial: fixed 1500 + energy 900 = 2400 interest base; due Mar 16 -> paid Mar 26 (10d) -> 2400*(0.015/30)*10 = 12.00 + gross 2454 = 2466.00
    c202_payments = configured_engine.get_payment_history("C202")
    assert len(c202_payments) == 1
    assert c202_payments[0].late_interest_rs == Decimal("12.00")
    assert c202_payments[0].payment_status == PaymentStatus.PAID_LATE
    assert configured_engine.format_credit_note_report(
        configured_engine.get_settlement("C202", "2025-2026")
    ) is None

    # C203 non-solar: paid exact Day 15 (2026-03-16) -> zero interest
    c203_payments = configured_engine.get_payment_history("C203")
    assert c203_payments[0].days_late == 0
    assert c203_payments[0].payment_status == PaymentStatus.PAID_ON_TIME

    schedule = configured_engine.format_subsidy_schedule_report(subsidy_records)
    assert "Final Disbursement: Rs 69,000.00" in schedule


def test_module_2_has_zero_module_1_or_application_imports_and_zero_floats() -> None:
    m2_dir = Path(__file__).resolve().parents[1]
    for py_file in m2_dir.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "module_1_metering_billing" not in alias.name
                    assert not alias.name.startswith("application")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                assert "module_1_metering_billing" not in mod
                assert not mod.startswith("application")
            elif isinstance(node, ast.Constant) and isinstance(node.value, float):
                raise AssertionError(f"Floating-point literal {node.value!r} forbidden in {py_file}")

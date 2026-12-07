"""Standalone end-to-end execution tests using Module 1 sample fixture data."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    ExportCapStatus,
    MonthlyReadingInput,
    ReadingValidationStatus,
    SolarInstallationInput,
)
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_1_metering_billing.tests.conftest import build_test_config


def test_module_1_standalone_sample_batch() -> None:
    sample_path = Path(__file__).resolve().with_name("sample_inputs.json")
    data = json.loads(sample_path.read_text(encoding="utf-8"))

    engine = Module1MeteringBillingEngine(config=build_test_config())
    for c in data["consumers"]:
        engine.register_consumer(
            ConsumerRegistrationInput(
                consumer_id=c["consumer_id"],
                consumer_name=c["consumer_name"],
                category=ConsumerCategory(c["category"]),
                sanctioned_load_kw=Decimal(c["sanctioned_load_kw"]),
                connection_date=date.fromisoformat(c["connection_date"]),
            )
        )
    for inst in data["installations"]:
        engine.register_solar_installation(
            SolarInstallationInput(
                installation_id=inst["installation_id"],
                consumer_id=inst["consumer_id"],
                capacity_kwp=Decimal(inst["capacity_kwp"]),
                commissioning_date=date.fromisoformat(inst["commissioning_date"]),
                subsidy_eligible=inst["subsidy_eligible"],
            )
        )
    for rd in data["readings"]:
        engine.process_monthly_reading(
            MonthlyReadingInput(
                consumer_id=rd["consumer_id"],
                billing_year=rd["year"],
                billing_month=rd["month"],
                import_kwh=Decimal(rd["import"]),
                export_kwh=Decimal(rd["export"]),
            )
        )

    # C101: Apr(+100), May(+60), Jun(+10) -> bank = 170;
    # Jul export=800 > 558 max -> ESTIMATED from Apr,May,Jun avg: import=166.6667, export=223.3333 -> surplus 56.6666 -> bank 226.6666
    # Aug: net = 300 - draw 226.6666 = 73.3334 billed -> Slab 1 @ 4.00 = 293.33
    c101_jul = [r for r in engine.get_reading_history("C101") if r.billing_month == 7][0]
    assert c101_jul.validation_status == ReadingValidationStatus.ESTIMATED
    c101_aug_bill = engine.get_bill("C101", 2025, 8)
    assert c101_aug_bill.closing_bank_kwh == Decimal("0")
    assert c101_aug_bill.net_billed_units_kwh == Decimal("73.3334")
    assert c101_aug_bill.energy_charge_rs == Decimal("293.33")

    # C102: 4 kWp > 2 kW load, export 350 > import 200 -> 150 FORFEITED, fixed = 4 * 50 = 200.00
    c102_apr_read = engine.get_reading_history("C102")[0]
    c102_apr_bill = engine.get_bill("C102", 2025, 4)
    assert c102_apr_read.export_cap_status == ExportCapStatus.FORFEITED
    assert c102_apr_read.forfeited_kwh == Decimal("150")
    assert c102_apr_bill.fixed_charge_rs == Decimal("200.00")
    assert c102_apr_bill.gross_bill_rs == Decimal("200.00")

    # C103: non-solar consumer, 150 kWh -> 100*4 + 50*5.5 = 675 energy + 60.75 duty + 100 fixed = 835.75
    c103_apr_bill = engine.get_bill("C103", 2025, 4)
    assert c103_apr_bill.gross_bill_rs == Decimal("835.75")

    stmt = engine.format_monthly_statement("C102", 2025, 4)
    assert "FORFEITED" in stmt
    audit = engine.format_audit_log()
    assert "REJECTED_IMPLAUSIBLE" in audit
    assert "FORFEITED" in audit

"""Unit tests for shared validators, Protocols, and clean importability without cycles."""

from __future__ import annotations

import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from shared.config import BillingPeriod
from shared.exceptions import ChronologyError, IntegrationContractError, ValidationError
from shared.interfaces import MeteringBillingProtocol, SettlementSubsidyProtocol
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    PaymentInput,
    SolarInstallationRecord,
)
from shared.validators import (
    require_non_empty_id,
    require_non_empty_text,
    require_non_negative_decimal,
    require_percentage_rate,
    require_positive_decimal,
    validate_billing_period,
    validate_chronological_period,
    validate_consumer_record,
    validate_date_order,
    validate_inspection_linkage,
    validate_installation_record,
    validate_march_bill_for_settlement,
    validate_monthly_bill_record,
    validate_payment_against_bill,
)


def _sample_consumer() -> ConsumerRecord:
    return ConsumerRecord(
        consumer_id="C101",
        consumer_name="Rohan Verma",
        category=ConsumerCategory.DOMESTIC,
        sanctioned_load_kw=Decimal("4.0"),
        connection_date=date(2024, 1, 10),
        has_solar=True,
    )


def _sample_installation() -> SolarInstallationRecord:
    return SolarInstallationRecord(
        installation_id="SOL-101",
        consumer_id="C101",
        capacity_kwp=Decimal("3.0"),
        commissioning_date=date(2025, 4, 1),
        subsidy_eligible=True,
    )


def _sample_bill(*, month: int = 3, year: int = 2026, gross_override: Decimal | None = None) -> MonthlyBillRecord:
    is_march = month == 3
    return MonthlyBillRecord(
        bill_id=f"BILL:C101:{year:04d}-{month:02d}",
        consumer_id="C101",
        reading_id=f"C101:{year:04d}-{month:02d}",
        billing_year=year,
        billing_month=month,
        settlement_year="2025-2026",
        opening_bank_kwh=Decimal("100"),
        net_units_kwh=Decimal("50"),
        bank_drawn_kwh=Decimal("50"),
        surplus_banked_kwh=Decimal("0"),
        closing_bank_kwh=Decimal("50"),
        net_billed_units_kwh=Decimal("0"),
        billing_capacity_kw=Decimal("4.0"),
        fixed_charge_rs=Decimal("200.00"),
        energy_charge_rs=Decimal("0.00"),
        duty_base_rs=Decimal("0.00"),
        electricity_duty_rs=Decimal("0.00"),
        gross_bill_rs=gross_override if gross_override is not None else Decimal("200.00"),
        bill_date=date(year, month, 1),
        due_date=date(year, month, 16),
        is_march_settlement_month=is_march,
    )


def test_primitive_validators() -> None:
    assert require_non_empty_id(" C101 ") == "C101"
    assert require_non_empty_text(" Priya ") == "Priya"
    assert require_positive_decimal("1.5", "load") == Decimal("1.5")
    assert require_non_negative_decimal("0", "import") == Decimal("0")
    assert require_percentage_rate("0.09", "duty") == Decimal("0.09")
    assert validate_billing_period(2025, 4) == BillingPeriod(2025, 4)
    validate_date_order("2025-04-01", "2025-04-15")
    validate_chronological_period(BillingPeriod(2025, 4), BillingPeriod(2025, 5))

    with pytest.raises(ValidationError):
        require_non_empty_text("   ", "name")
    with pytest.raises(ValidationError):
        require_positive_decimal(0, "load")
    with pytest.raises(ValidationError):
        require_non_negative_decimal("-1", "export")
    with pytest.raises(ValidationError):
        require_percentage_rate("1.05", "duty")
    with pytest.raises(ChronologyError):
        validate_date_order(date(2025, 5, 1), date(2025, 4, 1))
    with pytest.raises(ChronologyError):
        validate_chronological_period(BillingPeriod(2025, 5), BillingPeriod(2025, 5))


def test_contract_validators_enforce_boundary_invariants() -> None:
    consumer = _sample_consumer()
    installation = _sample_installation()
    march_bill = _sample_bill(month=3, year=2026)

    validate_consumer_record(consumer)
    validate_installation_record(installation, consumer)
    validate_monthly_bill_record(march_bill)
    validate_march_bill_for_settlement(march_bill)

    inspection = InspectionEventInput(
        consumer_id="C101",
        installation_id="SOL-101",
        inspection_date=date(2025, 6, 15),
        result=InspectionResult.PASS,
    )
    validate_inspection_linkage(inspection, consumer, installation)

    payment = PaymentInput(
        payment_id="PAY:1",
        consumer_id="C101",
        bill_id=march_bill.bill_id,
        payment_date=date(2026, 3, 10),
        amount_paid_rs=Decimal("200.00"),
    )
    validate_payment_against_bill(payment, march_bill)

    # Corrupt sum invariant fails contract
    with pytest.raises(IntegrationContractError):
        validate_monthly_bill_record(_sample_bill(gross_override=Decimal("999.00")))

    # Non-March bill fails March settlement check
    with pytest.raises(IntegrationContractError):
        validate_march_bill_for_settlement(_sample_bill(month=2, year=2026))

    # Payment consumer mismatch fails contract
    with pytest.raises(IntegrationContractError):
        validate_payment_against_bill(
            PaymentInput(
                payment_id="PAY:2",
                consumer_id="C999",
                bill_id=march_bill.bill_id,
                payment_date=date(2026, 3, 10),
                amount_paid_rs=Decimal("200.00"),
            ),
            march_bill,
        )

    # Installation linkage mismatches & invalid date chronology
    with pytest.raises(IntegrationContractError):
        validate_installation_record(
            SolarInstallationRecord(
                installation_id="SOL-102",
                consumer_id="C999",
                capacity_kwp=Decimal("2.0"),
                commissioning_date=date(2025, 4, 1),
                subsidy_eligible=True,
            ),
            consumer,
        )
    with pytest.raises(ChronologyError):
        validate_installation_record(
            SolarInstallationRecord(
                installation_id="SOL-103",
                consumer_id="C101",
                capacity_kwp=Decimal("2.0"),
                commissioning_date=date(2023, 12, 31),
                subsidy_eligible=True,
            ),
            consumer,
        )
    with pytest.raises(ChronologyError):
        validate_inspection_linkage(
            InspectionEventInput(
                consumer_id="C101",
                installation_id="SOL-101",
                inspection_date=date(2025, 3, 31),
                result=InspectionResult.PASS,
            ),
            consumer,
            installation,
        )

    # Settlement year, due date, and march flag mismatches fail bill contract
    bad_year_bill = MonthlyBillRecord(**{**march_bill.__dict__, "settlement_year": "2024-2025"})
    with pytest.raises(IntegrationContractError):
        validate_monthly_bill_record(bad_year_bill)

    bad_due_bill = MonthlyBillRecord(**{**march_bill.__dict__, "due_date": date(2026, 3, 20)})
    with pytest.raises(IntegrationContractError):
        validate_monthly_bill_record(bad_due_bill)


class _StubModule1:
    def register_consumer(self, data): ...
    def register_solar_installation(self, data): ...
    def get_consumer(self, consumer_id): ...
    def get_installation(self, consumer_id): ...
    def list_consumers(self): ...
    def process_monthly_reading(self, reading): ...
    def detect_missing_readings(self, consumer_id, expected_periods): ...
    def get_bill(self, consumer_id, billing_year, billing_month): ...
    def get_bill_history(self, consumer_id): ...
    def get_reading_history(self, consumer_id): ...
    def get_current_bank_balance(self, consumer_id): ...
    def get_audit_events(self): ...


class _StubModule2:
    def evaluate_subsidy(self, consumer, installation, inspection=None): ...
    def apply_bill_credit_offset(self, bill): ...
    def record_payment(self, bill, payment): ...
    def process_march_settlement(self, bill, settlement_date=None): ...
    def get_settlement(self, consumer_id, settlement_year): ...
    def get_settlement_history(self, consumer_id): ...
    def get_subsidy_record(self, installation_id): ...
    def get_credit_balance(self, consumer_id): ...
    def get_credit_history(self, consumer_id): ...
    def get_payment_history(self, consumer_id): ...
    def format_credit_note_report(self, settlement): ...
    def format_subsidy_schedule_report(self, records): ...
    def format_settlement_summary_report(self, consumer_id): ...


def test_protocols_are_runtime_checkable_for_module_facades() -> None:
    assert isinstance(MeteringBillingProtocol, type)
    assert isinstance(SettlementSubsidyProtocol, type)
    assert isinstance(_StubModule1(), MeteringBillingProtocol)
    assert isinstance(_StubModule2(), SettlementSubsidyProtocol)
    assert not isinstance(object(), MeteringBillingProtocol)
    assert not isinstance(object(), SettlementSubsidyProtocol)


def test_shared_subpackages_import_independently_and_from_module_contexts(tmp_path: Path) -> None:
    repo_root = str(Path(__file__).resolve().parents[2])
    modules_to_test = (
        "shared",
        "shared.exceptions",
        "shared.config",
        "shared.models",
        "shared.validators",
        "shared.interfaces",
    )
    for mod in modules_to_test:
        proc = subprocess.run(
            [sys.executable, "-c", f"import {mod}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"Importing {mod} failed: {proc.stderr}"

    # Verify both module packages can import shared using pyproject root path from simulated module subdirs
    env = {"PYTHONPATH": repo_root}
    script = (
        "from shared.config import load_engine_config, BillingPeriod, to_decimal; "
        "from shared.models import ConsumerCategory, MonthlyBillRecord; "
        "from shared.interfaces import MeteringBillingProtocol, SettlementSubsidyProtocol; "
        "from shared.validators import validate_monthly_bill_record; "
        "from shared.exceptions import SolarEngineError; "
        "cfg = load_engine_config(); "
        "assert cfg.settlement.feed_in_tariff_rs == to_decimal('3.00', 'fit')"
    )
    for sim_dir in ("modules/module_1_metering_billing", "modules/module_2_settlement_subsidy"):
        workdir = tmp_path / sim_dir
        workdir.mkdir(parents=True)
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(workdir),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"Module context import failed ({sim_dir}): {proc.stderr}"

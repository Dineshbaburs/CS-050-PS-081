"""Tests for Module 1 historical preservation, atomicity, contract DTOs & Module 2 independence."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import date
from decimal import Decimal
import ast
from pathlib import Path

import pytest

from shared.exceptions import ChronologyError, DuplicateRecordError, UnresolvedRuleError
from shared.interfaces import MeteringBillingProtocol
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    MonthlyReadingInput,
    SolarInstallationInput,
)
from shared.validators import validate_monthly_bill_record
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_1_metering_billing.tests.conftest import build_test_config


def test_history_preservation_chronology_and_atomic_rollback_on_error() -> None:
    engine = Module1MeteringBillingEngine(config=build_test_config({"tariff": {"ec02_zero_billed_duty_policy": None}}))
    engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C101",
            consumer_name="Asha Nair",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("3.0"),
            connection_date=date(2024, 1, 1),
        )
    )
    engine.register_solar_installation(
        SolarInstallationInput(
            installation_id="SOL-101",
            consumer_id="C101",
            capacity_kwp=Decimal("3.0"),
            commissioning_date=date(2025, 4, 1),
            subsidy_eligible=True,
        )
    )

    engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 4, Decimal("100"), Decimal("200"))  # bank = 100
    )

    # Trigger UnresolvedRuleError inside billing during EC-02; state must remain completely untouched
    with pytest.raises(UnresolvedRuleError):
        engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 5, Decimal("200"), Decimal("100"))
        )

    assert engine.get_current_bank_balance("C101") == Decimal("100")
    assert len(engine.get_reading_history("C101")) == 1
    assert len(engine.get_bill_history("C101")) == 1

    # Out-of-order earlier month rejected
    with pytest.raises(ChronologyError):
        engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 3, Decimal("100"), Decimal("50"))
        )

    # Duplicate month rejected (prevents duplicate billing)
    with pytest.raises(DuplicateRecordError):
        engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 4, Decimal("100"), Decimal("200"))
        )


def test_output_contract_and_module_1_zero_module_2_dependency(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    assert isinstance(configured_engine, MeteringBillingProtocol)

    configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C101",
            consumer_name="Asha Nair",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("3.0"),
            connection_date=date(2024, 1, 1),
        )
    )
    configured_engine.register_solar_installation(
        SolarInstallationInput(
            installation_id="SOL-101",
            consumer_id="C101",
            capacity_kwp=Decimal("3.0"),
            commissioning_date=date(2025, 4, 1),
            subsidy_eligible=True,
        )
    )

    reading, bill = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 4, Decimal("320"), Decimal("100"))
    )

    # Passes shared Module 2 boundary contract validator directly
    validate_monthly_bill_record(bill)
    assert isinstance(bill.fixed_charge_rs, Decimal)
    assert isinstance(bill.energy_charge_rs, Decimal)
    assert isinstance(bill.electricity_duty_rs, Decimal)
    assert isinstance(bill.gross_bill_rs, Decimal)
    assert isinstance(bill.closing_bank_kwh, Decimal)
    assert bill.due_date == date(2025, 5, 15)

    with pytest.raises(FrozenInstanceError):
        bill.gross_bill_rs = Decimal("1.00")  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        reading.forfeited_kwh = Decimal("1.0")  # type: ignore[misc]

    # AST import check: Module 1 never imports module_2_settlement_subsidy or application
    m1_dir = Path(__file__).resolve().parents[1]
    for py_file in m1_dir.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "module_2_settlement_subsidy" not in alias.name
                    assert not alias.name.startswith("application")
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert "module_2_settlement_subsidy" not in node.module
                assert not node.module.startswith("application")

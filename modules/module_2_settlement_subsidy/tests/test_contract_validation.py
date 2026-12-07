"""Tests verifying Module 2 boundary contract validation against corrupted Module 1 inputs."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from shared.exceptions import ChronologyError, IntegrationContractError, ValidationError
from shared.models import InspectionEventInput, InspectionResult, MonthlyBillRecord, PaymentInput
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine
from modules.module_2_settlement_subsidy.tests.conftest import make_bill, make_consumer, make_installation


def test_reject_corrupted_bill_sum_invariant_without_recalculation(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    corrupt_bill = make_bill("C201", gross_override_rs=Decimal("999.99"))

    with pytest.raises(IntegrationContractError, match="gross invariant"):
        configured_engine.apply_bill_credit_offset(corrupt_bill)

    with pytest.raises(IntegrationContractError, match="gross invariant"):
        configured_engine.process_march_settlement(corrupt_bill)


def test_reject_invalid_bill_fields_dates_and_bank_drawdown(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    base = make_bill("C201", year=2026, month=4, net_units_kwh="50", bank_drawn_kwh="60")
    with pytest.raises(IntegrationContractError, match="bank_drawn_kwh"):
        configured_engine.apply_bill_credit_offset(base)

    wrong_due = MonthlyBillRecord(**{**make_bill("C201").__dict__, "due_date": date(2026, 3, 25)})
    with pytest.raises(IntegrationContractError, match="due_date"):
        configured_engine.apply_bill_credit_offset(wrong_due)

    bad_settlement_year = MonthlyBillRecord(**{**make_bill("C201").__dict__, "settlement_year": "2024-2025"})
    with pytest.raises(IntegrationContractError, match="settlement_year"):
        configured_engine.apply_bill_credit_offset(bad_settlement_year)

    non_dto_bill: MonthlyBillRecord = {"bill_id": "X"}  # type: ignore[assignment]
    with pytest.raises(IntegrationContractError):
        configured_engine.apply_bill_credit_offset(non_dto_bill)


def test_reject_missing_solar_installation_and_id_or_date_mismatches(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    solar_consumer = make_consumer("C201", has_solar=True)
    with pytest.raises(IntegrationContractError, match="has_solar=True"):
        configured_engine.evaluate_subsidy(solar_consumer, None, None)

    non_solar = make_consumer("C203", has_solar=False)
    orphan_insp = InspectionEventInput("C203", "SOL-X", date(2025, 6, 1), InspectionResult.PASS)
    with pytest.raises(IntegrationContractError, match="without a SolarInstallationRecord"):
        configured_engine.evaluate_subsidy(non_solar, None, orphan_insp)

    wrong_inst = make_installation("SOL-999", consumer_id="C999")
    with pytest.raises(IntegrationContractError, match="does not match"):
        configured_engine.evaluate_subsidy(solar_consumer, wrong_inst, None)

    inst = make_installation("SOL-201", consumer_id="C201", commissioning_date=date(2025, 5, 1))
    early_insp = InspectionEventInput("C201", "SOL-201", date(2025, 4, 30), InspectionResult.PASS)
    with pytest.raises(ChronologyError):
        configured_engine.evaluate_subsidy(solar_consumer, inst, early_insp)


def test_reject_mismatched_payment_link_and_invalid_payment_date(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    bill = make_bill("C201", year=2026, month=4, bill_date=date(2026, 4, 1))

    with pytest.raises(IntegrationContractError, match="consumer_id"):
        configured_engine.record_payment(
            bill,
            PaymentInput("PAY-1", "C999", bill.bill_id, date(2026, 4, 5), bill.gross_bill_rs),
        )

    with pytest.raises(IntegrationContractError, match="bill_id"):
        configured_engine.record_payment(
            bill,
            PaymentInput("PAY-2", "C201", "BILL:OTHER:2026-04", date(2026, 4, 5), bill.gross_bill_rs),
        )

    with pytest.raises(ChronologyError):
        configured_engine.record_payment(
            bill,
            PaymentInput("PAY-3", "C201", bill.bill_id, bill.bill_date - timedelta(days=1), bill.gross_bill_rs),
        )

    with pytest.raises(ValidationError):
        configured_engine.record_payment(
            bill,
            PaymentInput("PAY-4", "C201", bill.bill_id, date(2026, 4, 5), Decimal("-10.00")),
        )

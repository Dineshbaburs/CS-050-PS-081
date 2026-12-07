"""Tests for BR-06 March annual settlement, EC-07 zero bank, duplicate & boundary guards."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import date
from decimal import Decimal

import pytest

from shared.exceptions import DuplicateRecordError, EntityNotFoundError, IntegrationContractError, ValidationError
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine
from modules.module_2_settlement_subsidy.tests.conftest import make_bill


def test_march_settlement_positive_bank_issues_non_cash_credit_note_tc_r06_01(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    march_bill = make_bill("C201", year=2026, month=3, closing_bank_kwh="500")
    settlement = default_engine.process_march_settlement(march_bill)

    assert settlement.settlement_id == "SET:C201:2025-2026"
    assert settlement.march_bank_kwh == Decimal("500")
    assert settlement.feed_in_tariff_rate_rs == Decimal("3.00")
    assert settlement.credit_note_amount_rs == Decimal("1500.00")
    assert settlement.credit_note_issued is True
    assert settlement.bank_reset_confirmed is True
    assert settlement.is_non_cash is True
    assert settlement.settlement_date == date(2026, 3, 31)
    assert default_engine.get_credit_balance("C201") == Decimal("1500.00")
    assert default_engine.get_settlement("C201", "2025-2026") == settlement

    with pytest.raises(FrozenInstanceError):
        settlement.credit_note_amount_rs = Decimal("0.00")  # type: ignore[misc]


def test_march_settlement_zero_bank_suppresses_credit_note_ec07_tc_r06_02(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    march_bill = make_bill("C202", year=2026, month=3, closing_bank_kwh="0")
    settlement = default_engine.process_march_settlement(march_bill, settlement_date=date(2026, 3, 31))

    assert settlement.march_bank_kwh == Decimal("0")
    assert settlement.credit_note_amount_rs == Decimal("0.00")
    assert settlement.credit_note_issued is False
    assert settlement.bank_reset_confirmed is True
    assert default_engine.get_credit_balance("C202") == Decimal("0.00")
    assert default_engine.get_credit_history("C202") == ()


def test_non_march_bill_duplicate_settlement_and_invalid_date_rejected(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    feb_bill = make_bill("C201", year=2026, month=2, closing_bank_kwh="200")
    with pytest.raises(IntegrationContractError, match="March billing record"):
        configured_engine.process_march_settlement(feb_bill)

    march_bill = make_bill("C201", year=2026, month=3, closing_bank_kwh="100")
    with pytest.raises(ValidationError, match="cannot precede March"):
        configured_engine.process_march_settlement(march_bill, settlement_date=date(2026, 2, 28))

    configured_engine.process_march_settlement(march_bill)
    with pytest.raises(DuplicateRecordError, match="already processed"):
        configured_engine.process_march_settlement(march_bill)

    with pytest.raises(EntityNotFoundError):
        configured_engine.get_settlement("C201", "2024-2025")


def test_multi_year_settlement_history_preserved_chronologically(
    configured_engine: Module2SettlementSubsidyEngine,
) -> None:
    s1 = configured_engine.process_march_settlement(make_bill("C201", year=2026, month=3, closing_bank_kwh="100"))
    s2 = configured_engine.process_march_settlement(make_bill("C201", year=2027, month=3, closing_bank_kwh="200"))

    history = configured_engine.get_settlement_history("C201")
    assert history == (s1, s2)
    assert configured_engine.get_credit_balance("C201") == Decimal("900.00")

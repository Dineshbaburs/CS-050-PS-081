"""Tests for BR-08 / BR-09 central subsidy tiers, eligibility exclusions, 90d window & hooks."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from shared.exceptions import ChronologyError, DuplicateRecordError, UnresolvedRuleError
from shared.models import (
    ConsumerCategory,
    InspectionEventInput,
    InspectionResult,
    SubsidyStatus,
)
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine
from modules.module_2_settlement_subsidy.tests.conftest import (
    build_test_config,
    make_consumer,
    make_installation,
)


def test_tiered_subsidy_calculations_and_cap_br08_ec03(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    cases = (
        ("C1", "SOL-1", "1.5", date(2025, 5, 15), Decimal("45000.00")),  # TC-R08-01
        ("C2", "SOL-2", "2.0", date(2025, 4, 1), Decimal("60000.00")),   # Exact 1 April & tier 1 cap
        ("C3", "SOL-3", "2.5", date(2025, 6, 10), Decimal("69000.00")),  # EC-03 / TC-R08-02
        ("C4", "SOL-4", "3.0", date(2025, 7, 1), Decimal("78000.00")),
        ("C5", "SOL-5", "5.0", date(2025, 7, 1), Decimal("78000.00")),   # TC-R08-03 cap
    )
    for cid, iid, kwp, comm_dt, expected_base in cases:
        consumer = make_consumer(cid, connection_date=date(2024, 1, 1))
        inst = make_installation(iid, consumer_id=cid, capacity_kwp=kwp, commissioning_date=comm_dt)
        insp = InspectionEventInput(cid, iid, comm_dt + timedelta(days=30), InspectionResult.PASS)
        rec = default_engine.evaluate_subsidy(consumer, inst, insp)
        assert rec.base_subsidy_rs == expected_base
        assert rec.final_subsidy_rs == expected_base
        assert rec.status == SubsidyStatus.APPROVED_SCHEDULED
        assert rec.scheduled_disbursement_date == insp.inspection_date + timedelta(days=30)


def test_commercial_and_non_solar_exclusions_ec14_tc_r08_04(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    comm_consumer = make_consumer("C202", category=ConsumerCategory.COMMERCIAL, has_solar=True)
    comm_inst = make_installation("SOL-202", consumer_id="C202", capacity_kwp="10.0")
    comm_insp = InspectionEventInput("C202", "SOL-202", date(2025, 6, 20), InspectionResult.PASS)
    comm_sub = default_engine.evaluate_subsidy(comm_consumer, comm_inst, comm_insp)
    assert comm_sub.status == SubsidyStatus.INELIGIBLE_COMMERCIAL
    assert comm_sub.base_subsidy_rs == Decimal("0.00")
    assert comm_sub.final_subsidy_rs == Decimal("0.00")
    assert comm_sub.scheduled_disbursement_date is None

    no_solar = make_consumer("C203", has_solar=False)
    no_solar_sub = default_engine.evaluate_subsidy(no_solar, None, None)
    assert no_solar_sub.status == SubsidyStatus.INELIGIBLE_NO_SOLAR
    assert no_solar_sub.final_subsidy_rs == Decimal("0.00")
    assert default_engine.get_consumer_subsidy_records("C203") == (no_solar_sub,)


def test_inspection_day90_vs_day91_lapse_refiling_penalty_and_fail_ec04(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    comm = date(2025, 4, 1)

    # Day 90 (2025-06-30): allowed at 100%, disburse +30 days (2025-07-30) -> TC-R09-01
    c90 = make_consumer("C90")
    s90 = make_installation("SOL-90", consumer_id="C90", capacity_kwp="3.0", commissioning_date=comm)
    rec90 = default_engine.evaluate_subsidy(
        c90, s90, InspectionEventInput("C90", "SOL-90", date(2025, 6, 30), InspectionResult.PASS)
    )
    assert rec90.days_to_inspection == 90
    assert rec90.is_lapsed is False
    assert rec90.penalty_deduction_rs == Decimal("0.00")
    assert rec90.final_subsidy_rs == Decimal("78000.00")
    assert rec90.scheduled_disbursement_date == date(2025, 7, 30)
    assert rec90.status == SubsidyStatus.APPROVED_SCHEDULED

    # Day 91 (2025-07-01): lapses first, then re-filed -> 10% deduction, +30 days -> TC-R09-02
    c91 = make_consumer("C91")
    s91 = make_installation("SOL-91", consumer_id="C91", capacity_kwp="3.0", commissioning_date=comm)
    lapsed = default_engine.evaluate_subsidy(
        c91, s91, InspectionEventInput("C91", "SOL-91", date(2025, 7, 1), InspectionResult.PASS, is_refiled=False)
    )
    assert lapsed.days_to_inspection == 91
    assert lapsed.is_lapsed is True
    assert lapsed.status == SubsidyStatus.LAPSED
    assert lapsed.final_subsidy_rs == Decimal("0.00")
    assert lapsed.scheduled_disbursement_date is None

    refiled = default_engine.evaluate_subsidy(
        c91, s91, InspectionEventInput("C91", "SOL-91", date(2025, 7, 10), InspectionResult.PASS, is_refiled=True)
    )
    assert refiled.status == SubsidyStatus.REFILED_WITH_PENALTY
    assert refiled.penalty_deduction_rs == Decimal("7800.00")
    assert refiled.final_subsidy_rs == Decimal("70200.00")
    assert refiled.scheduled_disbursement_date == date(2025, 8, 9)
    assert len(refiled.inspection_history) == 2

    # FAIL -> REJECTED with zero payout -> TC-R09-03; PENDING -> ELIGIBLE_PENDING_INSPECTION
    cfail = make_consumer("CF")
    sfail = make_installation("SOL-F", consumer_id="CF", capacity_kwp="2.0", commissioning_date=comm)
    pending = default_engine.evaluate_subsidy(cfail, sfail, None)
    assert pending.status == SubsidyStatus.ELIGIBLE_PENDING_INSPECTION
    assert pending.base_subsidy_rs == Decimal("60000.00")
    assert pending.final_subsidy_rs == Decimal("0.00")

    rejected = default_engine.evaluate_subsidy(
        cfail, sfail, InspectionEventInput("CF", "SOL-F", date(2025, 5, 1), InspectionResult.FAIL)
    )
    assert rejected.status == SubsidyStatus.REJECTED
    assert rejected.final_subsidy_rs == Decimal("0.00")
    assert rejected.scheduled_disbursement_date is None


def test_subsidy_unresolved_hooks_for_march31_and_eligibility_flag_and_guards(
    default_engine: Module2SettlementSubsidyEngine,
) -> None:
    # Unresolved EC-05 (31 March commissioning) when policy=None
    c_mar31 = make_consumer("CM31", connection_date=date(2024, 1, 1))
    s_mar31 = make_installation("SOL-M31", consumer_id="CM31", commissioning_date=date(2025, 3, 31))
    with pytest.raises(UnresolvedRuleError):
        default_engine.evaluate_subsidy(c_mar31, s_mar31, None)

    # Configured pending_manual_rate handles 31 March explicitly
    manual_engine = Module2SettlementSubsidyEngine(
        config=build_test_config({"subsidy": {"prior_year_subsidy_policy": "pending_manual_rate"}})
    )
    prior_rec = manual_engine.evaluate_subsidy(c_mar31, s_mar31, None)
    assert prior_rec.status == SubsidyStatus.PRIOR_YEAR_PENDING_RATE
    assert prior_rec.final_subsidy_rs == Decimal("0.00")

    # Unresolved UQ-10 (subsidy_eligible=False on domestic plant) when require_eligible_flag=None
    c_flag = make_consumer("CFLAG")
    s_flag = make_installation("SOL-FLAG", consumer_id="CFLAG", subsidy_eligible=False)
    with pytest.raises(UnresolvedRuleError):
        default_engine.evaluate_subsidy(c_flag, s_flag, None)

    flag_engine = Module2SettlementSubsidyEngine(config=build_test_config({"subsidy": {"require_eligible_flag": True}}))
    inelig = flag_engine.evaluate_subsidy(c_flag, s_flag, None)
    assert inelig.status == SubsidyStatus.INELIGIBLE_FLAG
    assert inelig.final_subsidy_rs == Decimal("0.00")

    # Duplicate approval and out-of-order inspection dates blocked cleanly
    c_ok = make_consumer("COK")
    s_ok = make_installation("SOL-OK", consumer_id="COK", commissioning_date=date(2025, 4, 1))
    manual_engine.evaluate_subsidy(
        c_ok, s_ok, InspectionEventInput("COK", "SOL-OK", date(2025, 7, 1), InspectionResult.PENDING)
    )
    with pytest.raises(ChronologyError):
        manual_engine.evaluate_subsidy(
            c_ok, s_ok, InspectionEventInput("COK", "SOL-OK", date(2025, 6, 15), InspectionResult.PASS)
        )
    manual_engine.evaluate_subsidy(
        c_ok, s_ok, InspectionEventInput("COK", "SOL-OK", date(2025, 7, 2), InspectionResult.PASS, is_refiled=True)
    )
    with pytest.raises(DuplicateRecordError, match="already approved"):
        manual_engine.evaluate_subsidy(
            c_ok, s_ok, InspectionEventInput("COK", "SOL-OK", date(2025, 7, 5), InspectionResult.PASS)
        )

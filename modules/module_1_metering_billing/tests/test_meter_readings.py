"""Unit tests for Module 1 meter readings: validation, duplicates, missing & BR-10 plausibility."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from shared.config import BillingPeriod, expected_settlement_periods
from shared.exceptions import (
    ChronologyError,
    DuplicateRecordError,
    EntityNotFoundError,
    UnresolvedRuleError,
    ValidationError,
)
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    MonthlyReadingInput,
    ReadingValidationStatus,
    SolarInstallationInput,
)
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_1_metering_billing.tests.conftest import build_test_config


def _setup_solar_consumer(
    engine: Module1MeteringBillingEngine, *, cid: str = "C101", kwp: str = "4.0"
) -> None:
    engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id=cid,
            consumer_name="Prosumer",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("5.0"),
            connection_date=date(2024, 1, 1),
        )
    )
    engine.register_solar_installation(
        SolarInstallationInput(
            installation_id=f"SOL-{cid}",
            consumer_id=cid,
            capacity_kwp=Decimal(kwp),
            commissioning_date=date(2025, 4, 1),
            subsidy_eligible=True,
        )
    )


def test_plausibility_check_and_february_28_vs_29_thresholds(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    _setup_solar_consumer(configured_engine, cid="C101", kwp="4.0")
    # Apr 2025 (30d): max export = 4 * 24 * 30 * 0.25 = 720
    r1, _ = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 4, Decimal("200"), Decimal("400"))
    )
    assert r1.validation_status == ReadingValidationStatus.ACCEPTED
    assert r1.max_plausible_export_kwh == Decimal("720.00")

    # Fill chronological months through Jan 2026
    for y, m in (
        (2025, 5), (2025, 6), (2025, 7), (2025, 8), (2025, 9),
        (2025, 10), (2025, 11), (2025, 12), (2026, 1),
    ):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C101", y, m, Decimal("210"), Decimal("420"))
        )

    # Feb 2026 (28d): max export = 4 * 24 * 28 * 0.25 = 672.00; 700 > 672 -> REJECTED -> ESTIMATED (EC-06)
    r_feb, _ = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2026, 2, Decimal("300"), Decimal("700"))
    )
    assert r_feb.max_plausible_export_kwh == Decimal("672.00")
    assert r_feb.validation_status == ReadingValidationStatus.ESTIMATED
    assert r_feb.validated_import_kwh == Decimal("210.0000")
    assert r_feb.validated_export_kwh == Decimal("420.0000")
    assert any("REJECTED_IMPLAUSIBLE" in note for note in r_feb.audit_notes)


def test_three_month_estimation_excludes_prior_estimated_months() -> None:
    cfg = build_test_config()
    engine = Module1MeteringBillingEngine(config=cfg)
    _setup_solar_consumer(engine, cid="C101", kwp="3.0")
    # 30-day max for 3 kWp = 540 kWh; 31-day = 558 kWh
    # Months Apr, May, Jun accepted: (100/200), (200/300), (300/400) -> avg (200, 300)
    engine.process_monthly_reading(MonthlyReadingInput("C101", 2025, 4, Decimal("100"), Decimal("200")))
    engine.process_monthly_reading(MonthlyReadingInput("C101", 2025, 5, Decimal("200"), Decimal("300")))
    engine.process_monthly_reading(MonthlyReadingInput("C101", 2025, 6, Decimal("300"), Decimal("400")))

    # Jul implausible (900 > 558) -> ESTIMATED from Apr, May, Jun = (200, 300)
    r_jul, _ = engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 7, Decimal("999"), Decimal("900"))
    )
    assert r_jul.validation_status == ReadingValidationStatus.ESTIMATED
    assert r_jul.validated_import_kwh == Decimal("200.0000")
    assert r_jul.validated_export_kwh == Decimal("300.0000")

    # Aug implausible again -> still averages last 3 strictly ACCEPTED months (Apr, May, Jun), NOT Jul!
    r_aug, _ = engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 8, Decimal("50"), Decimal("900"))
    )
    assert r_aug.validation_status == ReadingValidationStatus.ESTIMATED
    assert r_aug.validated_import_kwh == Decimal("200.0000")
    assert r_aug.validated_export_kwh == Decimal("300.0000")


def test_invalid_duplicate_and_missing_readings_handling(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    _setup_solar_consumer(configured_engine, cid="C101", kwp="3.0")

    # Negative import
    with pytest.raises(ValidationError):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 4, Decimal("-10"), Decimal("50"))
        )

    # Unregistered consumer
    with pytest.raises(EntityNotFoundError):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C999", 2025, 4, Decimal("100"), Decimal("50"))
        )

    configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 4, Decimal("150"), Decimal("100"))
    )

    # Duplicate reading rejected
    with pytest.raises(DuplicateRecordError):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 4, Decimal("160"), Decimal("100"))
        )

    # Missing period gap (skipping May, submitting June) raises ChronologyError when configured raise_error
    with pytest.raises(ChronologyError):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 6, Decimal("160"), Decimal("100"))
        )

    # Missing reading detection lists May..Mar as missing
    missing = configured_engine.detect_missing_readings("C101", expected_settlement_periods(2025))
    assert len(missing) == 11
    assert missing[0] == BillingPeriod(2025, 5)


def test_explicit_missing_reading_policies_and_unresolved_guards(
    strict_default_engine: Module1MeteringBillingEngine,
) -> None:
    # Unconfigured strict engine raises UnresolvedRuleError on ambiguous policies
    _setup_solar_consumer(strict_default_engine, cid="C101", kwp="3.0")
    with pytest.raises(UnresolvedRuleError):
        strict_default_engine.process_monthly_reading(
            MonthlyReadingInput("C101", 2025, 4, Decimal("100"), Decimal("900"), bill_date=date(2025, 4, 30))
        )

    # Configured missing_reading_policy = estimate_from_history works after 3 accepted months
    est_engine = Module1MeteringBillingEngine(
        config=build_test_config({"validation": {"missing_reading_policy": "estimate_from_history"}})
    )
    _setup_solar_consumer(est_engine, cid="C101", kwp="3.0")
    est_engine.process_monthly_reading(MonthlyReadingInput("C101", 2025, 4, Decimal("120"), Decimal("150")))
    est_engine.process_monthly_reading(MonthlyReadingInput("C101", 2025, 5, Decimal("150"), Decimal("180")))
    est_engine.process_monthly_reading(MonthlyReadingInput("C101", 2025, 6, Decimal("180"), Decimal("210")))

    r_miss, b_miss = est_engine.process_missing_reading(
        consumer_id="C101",
        billing_year=2025,
        billing_month=7,
    )
    assert r_miss.validation_status == ReadingValidationStatus.ESTIMATED
    assert r_miss.validated_import_kwh == Decimal("150.0000")
    assert r_miss.validated_export_kwh == Decimal("180.0000")
    assert b_miss.billing_month == 7


def test_nonsolar_consumer_positive_export_rejected(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    configured_engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id="C501",
            consumer_name="Grid Only Consumer",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal("2.0"),
            connection_date=date(2024, 1, 1),
        )
    )
    with pytest.raises(ValidationError):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C501", 2025, 4, Decimal("100"), Decimal("10"))
        )

"""Phase 2, 6, and 7 comprehensive unit tests for shared foundation components."""

from __future__ import annotations

import copy
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from shared.config import (
    DEFAULT_RULES_CONFIG_PATH,
    BillingPeriod,
    EngineConfig,
    TariffConfig,
    TariffSlab,
    compute_due_date,
    days_elapsed,
    days_in_month,
    expected_settlement_periods,
    format_currency_inr,
    get_settlement_year,
    load_engine_config,
    parse_iso_date,
    parse_period_key,
    quantize_currency,
    quantize_kwh,
    require_resolved_policy,
    to_decimal,
)
from shared.exceptions import (
    ChronologyError,
    ConfigurationError,
    DuplicateRecordError,
    EntityNotFoundError,
    IntegrationContractError,
    SolarEngineError,
    UnresolvedRuleError,
    ValidationError,
)
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    ExportCapStatus,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    PaymentInput,
    PaymentStatus,
    ReadingValidationStatus,
    SolarInstallationRecord,
    SubsidyStatus,
    format_period_id,
    make_bill_id,
    make_payment_id,
    make_reading_id,
    make_settlement_id,
    make_subsidy_id,
    normalize_identifier,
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


def _base_config_dict() -> dict:
    return json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))


def test_config_rejects_missing_keys_bad_slab_shapes_and_negative_rates() -> None:
    """DEF-06 regression probe: malformed or negative config keys must raise ConfigurationError."""
    # Missing key inside section must raise ConfigurationError, not raw KeyError
    missing_key = _base_config_dict()
    del missing_key["tariff"]["commercial_flat_rate_rs"]
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(missing_key)

    # Non-mapping item in domestic_slabs must raise ConfigurationError, not AttributeError
    bad_slab = _base_config_dict()
    bad_slab["tariff"]["domestic_slabs"] = ["invalid_entry"]
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(bad_slab)

    # Negative fixed rate, duty > 1, or negative interest rate must fail at config load
    neg_fixed = _base_config_dict()
    neg_fixed["tariff"]["domestic_fixed_rate_rs"] = "-50.00"
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(neg_fixed)

    bad_duty = _base_config_dict()
    bad_duty["tariff"]["commercial_duty_rate"] = "1.50"
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(bad_duty)

    bad_month = _base_config_dict()
    bad_month["settlement"]["settlement_month"] = 15
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(bad_month)

    neg_grace = _base_config_dict()
    neg_grace["payment"]["grace_period_days"] = -5
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(neg_grace)


def test_precision_rejects_extreme_exponent_overflow_cleanly() -> None:
    """DEF-08 / Phase 6: extreme finite Decimal values must raise ValidationError, not InvalidOperation."""
    extreme = Decimal("1e40")
    with pytest.raises(ValidationError):
        quantize_currency(extreme)
    with pytest.raises(ValidationError):
        quantize_kwh(extreme)


def test_decimal_and_inr_formatting_edge_cases() -> None:
    assert to_decimal(" 123.4500 ", "x") == Decimal("123.4500")
    assert format_currency_inr(Decimal("12345.678")) == "Rs 12,345.68"
    assert format_currency_inr(Decimal("-10.50")) == "Rs -10.50"
    with pytest.raises(ValidationError):
        to_decimal("Infinity", "x")
    with pytest.raises(ValidationError):
        quantize_currency(Decimal("1"), places=-1)
    with pytest.raises(ValidationError):
        quantize_currency(Decimal("1"), rounding_mode="BAD_MODE")


def test_period_and_identifier_boundaries() -> None:
    assert get_settlement_year(2025, 4) == "2025-2026"
    assert get_settlement_year(2026, 3) == "2025-2026"
    assert days_in_month(2000, 2) == 29  # century leap year divisible by 400
    assert days_in_month(2026, 2) == 28
    assert parse_period_key("2025-11") == BillingPeriod(2025, 11)
    assert compute_due_date(date(2026, 3, 31), 15) == date(2026, 4, 15)
    assert days_elapsed(date(2026, 4, 1), date(2026, 4, 16)) == 15

    periods = expected_settlement_periods(2025)
    assert len(periods) == 12
    assert periods[0] == BillingPeriod(2025, 4)
    assert periods[-1] == BillingPeriod(2026, 3)

    with pytest.raises(ValidationError):
        BillingPeriod(1999, 12)
    with pytest.raises(ValidationError):
        parse_iso_date(datetime(2026, 4, 1, 10, 0), "dt")  # type: ignore[arg-type]
    with pytest.raises(ChronologyError):
        days_elapsed(date(2026, 4, 10), date(2026, 4, 5))

    assert normalize_identifier(" C101 ", "cid") == "C101"
    with pytest.raises(ValidationError):
        normalize_identifier("-bad", "cid")
    with pytest.raises(ValidationError):
        normalize_identifier("C101;DROP", "cid")
    assert format_period_id(2025, 4) == "2025-04"
    assert make_payment_id("BILL:C1:2025-04", 2) == "PAY:BILL:C1:2025-04:2"
    with pytest.raises(ValidationError):
        make_payment_id("BILL:C1:2025-04", 0)


def test_validators_and_boundary_contracts() -> None:
    assert require_non_empty_id(" A_1.0 ", "id") == "A_1.0"
    assert require_non_empty_text("  Asha  ", "name") == "Asha"
    assert require_positive_decimal("0.0001", "val") == Decimal("0.0001")
    assert require_non_negative_decimal("0", "val") == Decimal("0")
    assert require_percentage_rate("0.09", "duty") == Decimal("0.09")

    with pytest.raises(ValidationError):
        require_percentage_rate("1.01", "duty")

    consumer = ConsumerRecord("C1", "Asha", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 4, 1), has_solar=True)
    inst = SolarInstallationRecord("SOL-1", "C1", Decimal("2.5"), date(2025, 4, 1), True)
    validate_installation_record(inst, consumer)

    insp = InspectionEventInput("C1", "SOL-1", date(2025, 3, 31), InspectionResult.PASS)
    with pytest.raises(ChronologyError):
        validate_inspection_linkage(insp, consumer, inst)

    with pytest.raises(ChronologyError):
        validate_chronological_period(BillingPeriod(2025, 5), BillingPeriod(2025, 5))

    bill = MonthlyBillRecord(
        bill_id=make_bill_id("C1", 2026, 3),
        consumer_id="C1",
        reading_id=make_reading_id("C1", 2026, 3),
        billing_year=2026,
        billing_month=3,
        settlement_year="2025-2026",
        opening_bank_kwh=Decimal("0"),
        net_units_kwh=Decimal("-100"),
        bank_drawn_kwh=Decimal("0"),
        surplus_banked_kwh=Decimal("100"),
        closing_bank_kwh=Decimal("100"),
        net_billed_units_kwh=Decimal("0"),
        billing_capacity_kw=Decimal("3.0"),
        fixed_charge_rs=Decimal("150.00"),
        energy_charge_rs=Decimal("0.00"),
        duty_base_rs=Decimal("0.00"),
        electricity_duty_rs=Decimal("0.00"),
        gross_bill_rs=Decimal("150.00"),
        bill_date=date(2026, 3, 31),
        due_date=date(2026, 4, 15),
        is_march_settlement_month=True,
    )
    validate_march_bill_for_settlement(bill)

    pay = PaymentInput("PAY-1", "C1", bill.bill_id, date(2026, 3, 31), Decimal("150.00"))
    validate_payment_against_bill(pay, bill)
    with pytest.raises(IntegrationContractError):
        validate_monthly_bill_record(
            MonthlyBillRecord(**{**bill.__dict__, "settlement_year": "2024-2025"})
        )

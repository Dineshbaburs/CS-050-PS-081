"""Edwin Sam Liju — Targeted regression tests for defects found during end-to-end audit."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from shared.config import (
    DEFAULT_RULES_CONFIG_PATH,
    EngineConfig,
    compute_due_date,
    load_engine_config,
    parse_period_key,
)
from shared.exceptions import ConfigurationError, ValidationError
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    MonthlyReadingInput,
    SolarInstallationInput,
)
from application.main import main
from modules.module_1_metering_billing import Module1MeteringBillingEngine


def test_load_engine_config_rejects_corrupt_bytes_directory_and_supports_bom(tmp_path: Path) -> None:
    """Audit regression: corrupt binary or directory --config raises ConfigurationError cleanly (CLI exit 1)."""
    with pytest.raises(ConfigurationError):
        load_engine_config(tmp_path)

    corrupt = tmp_path / "corrupt_config.json"
    corrupt.write_bytes(b"\xff\xfe\x00\xfaINVALID")
    with pytest.raises(ConfigurationError):
        load_engine_config(corrupt)

    dummy_input = tmp_path / "in.txt"
    dummy_input.write_text("# empty\n", encoding="utf-8")
    assert main(["--input", str(dummy_input), "--config", str(corrupt)]) == 1

    bom_cfg = tmp_path / "bom_rules.json"
    bom_cfg.write_text("\ufeff" + DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    loaded = load_engine_config(bom_cfg)
    assert loaded.tariff.commercial_flat_rate_rs == Decimal("9.00")


def test_subsidy_config_rejects_invalid_calendar_month_day_at_load() -> None:
    """Audit regression: impossible scheme cutoff date (e.g., Feb 30 / Apr 31) fails at config load."""
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["subsidy"]["scheme_effective_month"] = 2
    raw["subsidy"]["scheme_effective_day"] = 30
    with pytest.raises(ConfigurationError):
        EngineConfig.from_mapping(raw)


def test_compute_due_date_and_parse_period_key_reject_bool_and_non_ascii_digits() -> None:
    """Audit regression: bool grace_days and Unicode superscript digits raise ValidationError."""
    with pytest.raises(ValidationError):
        compute_due_date(date(2025, 4, 1), True)  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        parse_period_key("202\u00b2-04")


def test_process_missing_reading_parses_iso_string_bill_date_cleanly() -> None:
    """Audit regression: process_missing_reading with string bill_date stores datetime.date, not raw str."""
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["validation"]["missing_reading_policy"] = "zero_consumption"
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    cfg = EngineConfig.from_mapping(raw)

    m1 = Module1MeteringBillingEngine(config=cfg)
    m1.register_consumer(
        ConsumerRegistrationInput("MISS1", "Missing Bill Date", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    _, bill = m1.process_missing_reading(
        consumer_id="MISS1",
        billing_year=2025,
        billing_month=5,
        bill_date="2025-05-31",  # type: ignore[arg-type]
    )
    assert type(bill.bill_date) is date
    assert bill.bill_date == date(2025, 5, 31)
    assert "2025-05-31" in m1.format_monthly_statement("MISS1", 2025, 5)


def test_plausibility_audit_note_reports_configured_capacity_factor() -> None:
    """Audit regression: REJECTED_IMPLAUSIBLE log formats actual configured PF, not hardcoded 0.25."""
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["validation"]["plant_capacity_factor"] = "0.20"
    raw["validation"]["estimation_target_fields"] = "import_and_export"
    raw["validation"]["early_month_fallback_policy"] = "average_available"
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    m1 = Module1MeteringBillingEngine(config=EngineConfig.from_mapping(raw))

    m1.register_consumer(
        ConsumerRegistrationInput("PF20", "Custom PF", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    m1.register_solar_installation(
        SolarInstallationInput("SOL-PF20", "PF20", Decimal("2.0"), date(2025, 4, 1), True)
    )
    m1.process_monthly_reading(MonthlyReadingInput("PF20", 2025, 4, Decimal("100"), Decimal("150")))
    # May (31d) at 0.20 PF = 2 * 24 * 31 * 0.20 = 297.60 kWh (under default 0.25 this would be 372!)
    r_may, _ = m1.process_monthly_reading(MonthlyReadingInput("PF20", 2025, 5, Decimal("100"), Decimal("310")))
    assert any("0.20 PF cap" in note for note in r_may.audit_notes)


def test_cli_ledger_arg_handles_whitespace_and_rejects_unicode_digits(tmp_path: Path) -> None:
    """Audit regression: CLI --ledger trims period whitespace cleanly and exits 1 on non-ASCII digits."""
    input_file = tmp_path / "c.txt"
    input_file.write_text(
        "\n".join(
            [
                "REGISTER_CONSUMER|C1|Test|domestic|2.0|2024-01-01",
                "READING|C1|2026|4|100|0||2026-04-30",
            ]
        ),
        encoding="utf-8",
    )
    assert main(["--input", str(input_file), "--output-dir", str(tmp_path / "out"), "--ledger", "C1: 2026-04 ", "--strict"]) == 0
    assert main(["--input", str(input_file), "--output-dir", str(tmp_path / "out"), "--ledger", "C1:202\u00b2-04"]) == 1


def test_duplicate_payment_id_with_whitespace_is_rejected() -> None:
    """Surrounding whitespace in payment_id must normalize and block duplicates."""
    from datetime import date
    from decimal import Decimal

    from modules.module_1_metering_billing.engine import Module1MeteringBillingEngine
    from modules.module_2_settlement_subsidy.engine import Module2SettlementSubsidyEngine
    from shared.config.settings import load_engine_config
    from shared.exceptions import DuplicateRecordError
    from shared.models.enums import ConsumerCategory
    from shared.models.inputs import (
        ConsumerRegistrationInput,
        MonthlyReadingInput,
        PaymentInput,
    )

    cfg = load_engine_config()
    m1 = Module1MeteringBillingEngine(cfg)
    m1.register_consumer(
        ConsumerRegistrationInput(
            "C-WS-PAY",
            "Whitespace Payment Test",
            ConsumerCategory.DOMESTIC,
            Decimal("3.00"),
            date(2024, 1, 1),
        )
    )
    b1 = m1.process_monthly_reading(
        MonthlyReadingInput(
            "C-WS-PAY",
            2025,
            4,
            Decimal("100.00"),
            Decimal("0.00"),
            date(2025, 4, 30),
            bill_date=date(2025, 5, 1),
        )
    )[-1]
    b2 = m1.process_monthly_reading(
        MonthlyReadingInput(
            "C-WS-PAY",
            2025,
            5,
            Decimal("100.00"),
            Decimal("0.00"),
            date(2025, 5, 31),
            bill_date=date(2025, 6, 1),
        )
    )[-1]

    m2a = Module2SettlementSubsidyEngine(cfg)
    p1 = m2a.record_payment(
        b1,
        PaymentInput(" PAY-DUP ", "C-WS-PAY", b1.bill_id, b1.bill_date, b1.gross_bill_rs),
    )
    assert p1.payment_id == "PAY-DUP"
    try:
        m2a.record_payment(
            b2,
            PaymentInput("PAY-DUP", "C-WS-PAY", b2.bill_id, b2.bill_date, b2.gross_bill_rs),
        )
    except DuplicateRecordError as exc:
        assert exc.code == "DUPLICATE_PAYMENT_ID"
    else:
        raise AssertionError("Expected DuplicateRecordError for normalized payment_id")

    m2b = Module2SettlementSubsidyEngine(cfg)
    m2b.record_payment(
        b1,
        PaymentInput("PAY-DUP", "C-WS-PAY", b1.bill_id, b1.bill_date, b1.gross_bill_rs),
    )
    try:
        m2b.record_payment(
            b2,
            PaymentInput(" PAY-DUP ", "C-WS-PAY", b2.bill_id, b2.bill_date, b2.gross_bill_rs),
        )
    except DuplicateRecordError as exc:
        assert exc.code == "DUPLICATE_PAYMENT_ID"
    else:
        raise AssertionError("Expected DuplicateRecordError for padded duplicate payment_id")


def test_cli_output_dir_pointing_to_existing_file_exits_1(tmp_path, capsys) -> None:
    """CLI must return exit code 1 with clear error when --output-dir is an existing file."""
    from application.main import main

    bad_out = tmp_path / "regular_file.txt"
    bad_out.write_text("not a directory", encoding="utf-8")

    rc = main(
        [
            "--input",
            "data/input/sample_discom_commands.txt",
            "--output-dir",
            str(bad_out),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 1
    assert "FATAL ERROR:" in captured.err
    assert "not a directory" in captured.err


def test_invalid_scheme_effective_year_and_nonleap_feb29_raise_configuration_error() -> None:
    """Invalid scheme_effective_year or non-leap Feb 29 cutoff must raise ConfigurationError."""
    import dataclasses

    from modules.module_2_settlement_subsidy.engine import Module2SettlementSubsidyEngine
    from shared.config.settings import load_engine_config
    from shared.exceptions import ConfigurationError

    cfg = load_engine_config()
    for bad_year in (-5, 0, 1999, 2100, True):
        try:
            Module2SettlementSubsidyEngine(cfg, scheme_effective_year=bad_year)  # type: ignore[arg-type]
        except ConfigurationError as exc:
            assert exc.code == "INVALID_SCHEME_EFFECTIVE_YEAR"
        else:
            raise AssertionError(f"Expected ConfigurationError for year {bad_year!r}")

    cfg_feb29 = dataclasses.replace(
        cfg,
        subsidy=dataclasses.replace(
            cfg.subsidy,
            scheme_effective_month=2,
            scheme_effective_day=29,
        ),
    )
    try:
        Module2SettlementSubsidyEngine(cfg_feb29, scheme_effective_year=2025)
    except ConfigurationError as exc:
        assert exc.code == "INVALID_SCHEME_EFFECTIVE_YEAR"
    else:
        raise AssertionError("Expected ConfigurationError for 2025-02-29 cutoff")

    leap_engine = Module2SettlementSubsidyEngine(cfg_feb29, scheme_effective_year=2024)
    assert leap_engine.config.subsidy.scheme_effective_day == 29


def test_compute_due_date_and_subsidy_disbursement_date_overflow_raise_validation_error() -> None:
    """Calendar overflow in due-date or subsidy disbursement calculation raises ValidationError."""
    from datetime import date
    from decimal import Decimal

    from modules.module_2_settlement_subsidy.subsidy.inspection import (
        evaluate_inspection_outcome,
    )
    from shared.config.periods import compute_due_date
    from shared.config.settings import load_engine_config
    from shared.exceptions import ValidationError
    from shared.models.enums import InspectionResult
    from shared.models.inputs import InspectionEventInput

    try:
        compute_due_date(date(9999, 12, 25), 15)
    except ValidationError as exc:
        assert exc.code == "DATE_OVERFLOW"
    else:
        raise AssertionError("Expected ValidationError for due-date overflow")

    cfg = load_engine_config()
    try:
        evaluate_inspection_outcome(
            commissioning_date=date(9999, 12, 1),
            base_subsidy_rs=Decimal("30000.00"),
            inspection=InspectionEventInput(
                "C-OVF",
                "INS-OVF",
                date(9999, 12, 20),
                InspectionResult.PASS,
            ),
            was_previously_lapsed=False,
            config=cfg,
        )
    except ValidationError as exc:
        assert exc.code == "DATE_OVERFLOW"
    else:
        raise AssertionError("Expected ValidationError for disbursement-date overflow")


def test_subsidy_jan_to_mar_subsequent_years_not_treated_as_prior_scheme() -> None:
    """Fix #4: With default scheme_effective_year=None, Jan-Mar 2026+ plants qualify under >= 2025-04-01."""
    from datetime import date
    from decimal import Decimal

    from modules.module_2_settlement_subsidy.engine import Module2SettlementSubsidyEngine
    from shared.config.settings import load_engine_config
    from shared.models.enums import ConsumerCategory, InspectionResult, SubsidyStatus
    from shared.models.inputs import InspectionEventInput
    from shared.models.records import ConsumerRecord, SolarInstallationRecord

    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["subsidy"]["prior_year_subsidy_policy"] = "pending_manual_rate"
    raw["subsidy"]["require_eligible_flag"] = True
    m2 = Module2SettlementSubsidyEngine(EngineConfig.from_mapping(raw))

    consumer = ConsumerRecord("C-JAN26", "Jan 2026", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), True)
    inst_jan26 = SolarInstallationRecord("SOL-JAN26", "C-JAN26", Decimal("3.0"), date(2026, 1, 15), True)
    sub_jan26 = m2.evaluate_subsidy(
        consumer,
        inst_jan26,
        InspectionEventInput("C-JAN26", "SOL-JAN26", date(2026, 2, 10), InspectionResult.PASS),
    )
    assert sub_jan26.status == SubsidyStatus.APPROVED_SCHEDULED
    assert sub_jan26.final_subsidy_rs == Decimal("78000.00")

    consumer_mar31 = ConsumerRecord("C-MAR31", "Mar 2025", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1), True)
    inst_mar31 = SolarInstallationRecord("SOL-MAR31", "C-MAR31", Decimal("3.0"), date(2025, 3, 31), True)
    sub_mar31 = m2.evaluate_subsidy(consumer_mar31, inst_mar31, None)
    assert sub_mar31.status == SubsidyStatus.PRIOR_YEAR_PENDING_RATE
    assert sub_mar31.final_subsidy_rs == Decimal("0.00")


def test_pre_commissioning_period_skips_solar_fixed_override_and_capacity_cap() -> None:
    """Fix #5: Pre-commissioning months use sanctioned_load_kw and do not trigger BR-05 FORFEITED."""
    from datetime import date
    from decimal import Decimal

    from application.command_parser import ParsedBatchInput
    from application.orchestrator import SolarApplicationRunner
    from shared.models.enums import ConsumerCategory, ExportCapStatus
    from shared.models.inputs import ConsumerRegistrationInput, MonthlyReadingInput, SolarInstallationInput

    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["tariff"]["ec02_zero_billed_duty_policy"] = "pre_drawdown_slab_charge"
    raw["validation"]["estimation_target_fields"] = "import_and_export"
    raw["validation"]["early_month_fallback_policy"] = "average_available"
    raw["validation"]["missing_reading_policy"] = "allow_gap"
    raw["validation"]["non_solar_nonzero_export_policy"] = "reject"
    raw["net_metering"]["apply_cap_to_estimated_readings"] = True
    raw["settlement"]["multi_year_credit_rollover"] = True
    raw["subsidy"]["prior_year_subsidy_policy"] = "pending_manual_rate"
    raw["subsidy"]["require_eligible_flag"] = True
    raw["payment"]["proration_denominator_policy"] = "30_days"
    raw["payment"]["late_day_count_start_policy"] = "from_due_date"
    raw["precision"]["bill_date_derivation_policy"] = "month_end"

    runner = SolarApplicationRunner(config=EngineConfig.from_mapping(raw))
    res = runner.run_batch(
        ParsedBatchInput(
            consumers=(
                ConsumerRegistrationInput("PRE-C", "Pre Comm", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)),
            ),
            installations=(
                SolarInstallationInput("SOL-PRE", "PRE-C", Decimal("5.0"), date(2025, 10, 1), True),
            ),
            readings=(
                MonthlyReadingInput("PRE-C", 2025, 5, Decimal("100"), Decimal("300")),
                MonthlyReadingInput("PRE-C", 2025, 10, Decimal("100"), Decimal("300")),
            ),
            inspections=(),
            payments=(),
        )
    )
    assert not res.errors

    may_ledger = res.get_ledger("PRE-C", 2025, 5)
    assert may_ledger.bill.billing_capacity_kw == Decimal("2.0")
    assert may_ledger.bill.fixed_charge_rs == Decimal("100.00")
    assert may_ledger.reading.export_cap_status == ExportCapStatus.NOT_APPLICABLE
    assert may_ledger.reading.forfeited_kwh == Decimal("0")

    oct_ledger = res.get_ledger("PRE-C", 2025, 10)
    assert oct_ledger.bill.billing_capacity_kw == Decimal("5.0")
    assert oct_ledger.bill.fixed_charge_rs == Decimal("250.00")
    assert oct_ledger.reading.export_cap_status == ExportCapStatus.FORFEITED
    assert oct_ledger.reading.forfeited_kwh == Decimal("200")


def test_detect_missing_readings_excludes_pre_connection_periods() -> None:
    """Fix #6: detect_missing_readings ignores periods strictly earlier than consumer.connection_date."""
    from datetime import date
    from decimal import Decimal

    from shared.config.periods import BillingPeriod, expected_settlement_periods
    from shared.models.enums import ConsumerCategory
    from shared.models.inputs import ConsumerRegistrationInput, MonthlyReadingInput

    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    m1 = Module1MeteringBillingEngine(config=EngineConfig.from_mapping(raw))
    m1.register_consumer(
        ConsumerRegistrationInput("MID-YR", "Mid Year", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2025, 6, 15))
    )
    m1.process_monthly_reading(MonthlyReadingInput("MID-YR", 2025, 6, Decimal("100"), Decimal("0")))

    missing = m1.detect_missing_readings("MID-YR", expected_settlement_periods(2025))
    assert BillingPeriod(2025, 4) not in missing
    assert BillingPeriod(2025, 5) not in missing
    assert missing[0] == BillingPeriod(2025, 7)
    assert len(missing) == 9


def test_reading_date_and_bill_date_cannot_precede_metered_billing_month() -> None:
    """Fix #7: reading_date and bill_date earlier than the billing month raise ChronologyError."""
    from datetime import date
    from decimal import Decimal

    from shared.exceptions import ChronologyError
    from shared.models.enums import ConsumerCategory
    from shared.models.inputs import ConsumerRegistrationInput, MonthlyReadingInput

    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    m1 = Module1MeteringBillingEngine(config=EngineConfig.from_mapping(raw))
    m1.register_consumer(
        ConsumerRegistrationInput("DT-CHK", "Date Order", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )

    with pytest.raises(ChronologyError) as exc_read:
        m1.process_monthly_reading(
            MonthlyReadingInput(
                "DT-CHK",
                2026,
                5,
                Decimal("100"),
                Decimal("0"),
                reading_date=date(2026, 4, 30),
                bill_date=date(2026, 5, 1),
            )
        )
    assert exc_read.value.code == "DATE_ORDER_ERROR"

    with pytest.raises(ChronologyError) as exc_bill:
        m1.process_monthly_reading(
            MonthlyReadingInput(
                "DT-CHK",
                2026,
                5,
                Decimal("100"),
                Decimal("0"),
                reading_date=date(2026, 5, 31),
                bill_date=date(2026, 4, 30),
            )
        )
    assert exc_bill.value.code == "DATE_ORDER_ERROR"

    _, ok_bill = m1.process_monthly_reading(
        MonthlyReadingInput(
            "DT-CHK",
            2026,
            5,
            Decimal("100"),
            Decimal("0"),
            reading_date=date(2026, 5, 31),
            bill_date=date(2026, 5, 1),
        )
    )
    assert ok_bill.bill_date == date(2026, 5, 1)


def test_partially_paid_bill_accepts_followup_installment_and_blocks_after_settled() -> None:
    """Fix #8: PARTIALLY_PAID bills accept remaining balance installments; settled bills block extra payments."""
    from datetime import date
    from decimal import Decimal

    from modules.module_2_settlement_subsidy.engine import Module2SettlementSubsidyEngine
    from shared.exceptions import ChronologyError, DuplicateRecordError
    from shared.models.enums import ConsumerCategory, PaymentStatus
    from shared.models.inputs import ConsumerRegistrationInput, MonthlyReadingInput, PaymentInput

    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["payment"]["proration_denominator_policy"] = "30_days"
    raw["payment"]["late_day_count_start_policy"] = "from_due_date"
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    cfg = EngineConfig.from_mapping(raw)

    m1 = Module1MeteringBillingEngine(cfg)
    m2 = Module2SettlementSubsidyEngine(cfg)
    m1.register_consumer(
        ConsumerRegistrationInput("C-INST", "Installments", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    _, bill = m1.process_monthly_reading(MonthlyReadingInput("C-INST", 2026, 4, Decimal("100"), Decimal("0")))
    assert bill.gross_bill_rs == Decimal("536.00")

    part1 = m2.record_payment(bill, PaymentInput("PAY-I1", "C-INST", bill.bill_id, date(2026, 5, 5), Decimal("200.00")))
    assert part1.payment_status == PaymentStatus.PARTIALLY_PAID
    assert part1.amount_paid_rs == Decimal("200.00")
    assert part1.outstanding_balance_rs == Decimal("336.00")

    with pytest.raises(ValidationError, match="exceeds total payable"):
        m2.record_payment(bill, PaymentInput("PAY-OVER", "C-INST", bill.bill_id, date(2026, 5, 6), Decimal("337.00")))

    with pytest.raises(ChronologyError) as exc_ord:
        m2.record_payment(bill, PaymentInput("PAY-EARLY", "C-INST", bill.bill_id, date(2026, 5, 4), Decimal("100.00")))
    assert exc_ord.value.code == "PAYMENT_CHRONOLOGY_ERROR"

    part2 = m2.record_payment(bill, PaymentInput("PAY-I2", "C-INST", bill.bill_id, date(2026, 5, 10), Decimal("336.00")))
    assert part2.payment_status == PaymentStatus.PAID_ON_TIME
    assert part2.amount_paid_rs == Decimal("536.00")
    assert part2.outstanding_balance_rs == Decimal("0.00")

    with pytest.raises(DuplicateRecordError) as exc_dup:
        m2.record_payment(bill, PaymentInput("PAY-I3", "C-INST", bill.bill_id, date(2026, 5, 11), Decimal("1.00")))
    assert exc_dup.value.code == "DUPLICATE_BILL_PAYMENT"


def test_validate_march_bill_for_settlement_supports_custom_grace_days() -> None:
    """Fix #11: validate_march_bill_for_settlement accepts configured expected_grace_days != 15."""
    from datetime import date
    from decimal import Decimal

    from shared.exceptions import IntegrationContractError
    from shared.models.enums import ConsumerCategory
    from shared.models.inputs import ConsumerRegistrationInput, MonthlyReadingInput
    from shared.validators.contract import validate_march_bill_for_settlement

    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["payment"]["grace_period_days"] = 20
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    cfg = EngineConfig.from_mapping(raw)

    m1 = Module1MeteringBillingEngine(cfg)
    m1.register_consumer(
        ConsumerRegistrationInput("C-GR20", "Grace 20", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1))
    )
    _, march_bill = m1.process_monthly_reading(MonthlyReadingInput("C-GR20", 2026, 3, Decimal("100"), Decimal("0")))

    with pytest.raises(IntegrationContractError) as exc_def:
        validate_march_bill_for_settlement(march_bill)
    assert exc_def.value.code == "DUE_DATE_INVARIANT_FAILED"

    validate_march_bill_for_settlement(march_bill, expected_grace_days=20)

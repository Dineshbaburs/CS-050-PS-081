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

"""Integration error handling tests: missing, invalid, duplicate, orphan & unresolved data."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from shared.config import BillingPeriod, load_engine_config
from application.command_parser import parse_command_file
from application.orchestrator import SolarApplicationRunner

_SAMPLE_CONFIG = Path(__file__).resolve().parents[2] / "data" / "sample" / "sample_runtime_config.json"


def test_resilient_error_handling_never_discards_errors_or_corrupts_valid_consumers(
    tmp_path: Path,
) -> None:
    bad_batch = tmp_path / "mixed_errors.json"
    bad_batch.write_text(
        """{
  "consumers": [
    { "consumer_id": "C_OK", "consumer_name": "Valid User", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-01-01" },
    { "consumer_id": "C_BAD", "consumer_name": "Bad Cat", "category": "industrial", "sanctioned_load_kw": "2.0", "connection_date": "2024-01-01" },
    { "consumer_id": "C_OK", "consumer_name": "Dup User", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-01-01" }
  ],
  "installations": [
    { "installation_id": "SOL-OK", "consumer_id": "C_OK", "capacity_kwp": "2.0", "commissioning_date": "2025-04-01", "subsidy_eligible": true },
    { "installation_id": "SOL-ORPHAN", "consumer_id": "C_MISSING", "capacity_kwp": "2.0", "commissioning_date": "2025-04-01", "subsidy_eligible": true }
  ],
  "inspections": [
    { "consumer_id": "C_ORPH", "installation_id": "SOL-NONE", "inspection_date": "2025-05-01", "result": "PASS" }
  ],
  "readings": [
    { "consumer_id": "C_OK", "year": 2026, "month": 2, "import_kwh": "100", "export_kwh": "50" },
    { "consumer_id": "C_OK", "year": 2026, "month": 2, "import_kwh": "100", "export_kwh": "50" },
    { "consumer_id": "C_OK", "year": 2026, "month": 3, "import_kwh": "-10", "export_kwh": "0" },
    { "consumer_id": "C_OK", "year": 2026, "month": 4, "import_kwh": "not_a_number", "export_kwh": "0" },
    { "consumer_id": "C_GHOST", "year": 2026, "month": 2, "import_kwh": "100", "export_kwh": "0" }
  ],
  "payments": [
    { "payment_id": "PAY-OK", "consumer_id": "C_OK", "bill_id": "BILL:C_OK:2026-02", "payment_date": "2026-03-10", "amount_paid_rs": "318.00" },
    { "payment_id": "PAY-DUP", "consumer_id": "C_OK", "bill_id": "BILL:C_OK:2026-02", "payment_date": "2026-03-11", "amount_paid_rs": "10.00" },
    { "payment_id": "PAY-ORPHAN", "consumer_id": "C_OK", "bill_id": "BILL:C_OK:2099-01", "payment_date": "2099-01-10", "amount_paid_rs": "100.00" }
  ],
  "expected_periods": [
    { "year": 2026, "month": 2 },
    { "year": 2026, "month": 3 }
  ]
}
""",
        encoding="utf-8",
    )

    parsed = parse_command_file(bad_batch)
    runner = SolarApplicationRunner(config=load_engine_config(_SAMPLE_CONFIG))
    result = runner.run_batch(parsed)

    # Valid C_OK 2026-02 bill & payment completed cleanly without corruption
    assert "C_OK" in result.consumers
    feb_ledger = result.get_ledger("C_OK", 2026, 2)
    assert feb_ledger.bill.gross_bill_rs == Decimal("318.00")  # fixed 100 + energy (50*4=200) + duty 18
    assert feb_ledger.payment_adjustment.amount_paid_rs == Decimal("318.00")

    # Every error condition surfaced explicitly — zero silent drops!
    error_codes = {err.code for err in result.errors}
    error_stages = {err.stage for err in result.errors}
    assert "INVALID_CATEGORY" in error_codes
    assert "DUPLICATE_CONSUMER" in error_codes
    assert "CONSUMER_NOT_FOUND" in error_codes
    assert "ORPHAN_INSPECTION" in error_codes
    assert "DUPLICATE_BILLING" in error_codes
    assert "NEGATIVE_VALUE" in error_codes
    assert "INVALID_DECIMAL" in error_codes
    assert "DUPLICATE_BILL_PAYMENT" in error_codes
    assert "ORPHAN_PAYMENT" in error_codes
    assert "MISSING_MONTHLY_READING" in error_codes
    assert result.missing_periods_by_consumer["C_OK"] == (BillingPeriod(2026, 3),)
    assert "parse:consumer" in error_stages
    assert "parse:reading" in error_stages


def test_default_unresolved_config_raises_explicit_error_code_never_invents_rules(
    tmp_path: Path,
) -> None:
    batch = tmp_path / "unset_policy.json"
    batch.write_text(
        """{
  "consumers": [
    { "consumer_id": "C1", "consumer_name": "Asha", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-01-01" }
  ],
  "readings": [
    { "consumer_id": "C1", "year": 2026, "month": 3, "import_kwh": "100", "export_kwh": "0" }
  ]
}
""",
        encoding="utf-8",
    )
    # Using unconfigured default ps081_rules.json cleanly logs UnresolvedRuleError for omitted bill_date
    runner = SolarApplicationRunner(config=load_engine_config())
    result = runner.run_batch(parse_command_file(batch))
    assert any(err.error_type == "UnresolvedRuleError" and err.code == "UNRESOLVED_RULE" for err in result.errors)
    assert len(result.ledgers) == 0

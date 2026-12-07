"""Phase 2, 6, and 7 unit tests for Application layer: parser, orchestrator, formatter & CLI."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from shared.config import load_engine_config
from shared.exceptions import ValidationError
from application.command_parser import LedgerQuery, ParsedBatchInput, parse_command_file
from application.main import execute_pipeline, main
from application.orchestrator import SolarApplicationRunner
from application.report_formatter import write_batch_outputs

_SAMPLE_CFG = Path(__file__).resolve().parents[2] / "data" / "sample" / "sample_runtime_config.json"


def test_command_parser_rejects_non_string_json_types_and_bad_ints(tmp_path: Path) -> None:
    """DEF-05 / Phase 6: non-string JSON IDs/names and '+-2025' ints must yield ValidationError rows, not silent str()."""
    bad_types = tmp_path / "bad_types.json"
    bad_types.write_text(
        json.dumps(
            {
                "consumers": [
                    {
                        "consumer_id": 101,
                        "consumer_name": "Valid Name",
                        "category": "domestic",
                        "sanctioned_load_kw": "2.0",
                        "connection_date": "2024-01-01",
                    },
                    {
                        "consumer_id": "C102",
                        "consumer_name": False,
                        "category": "domestic",
                        "sanctioned_load_kw": "2.0",
                        "connection_date": "2024-01-01",
                    },
                ],
                "installations": [
                    {
                        "installation_id": 999,
                        "consumer_id": "C101",
                        "capacity_kwp": "3.0",
                        "commissioning_date": "2025-04-01",
                        "subsidy_eligible": True,
                    }
                ],
                "readings": [
                    {
                        "consumer_id": "C101",
                        "billing_year": "+-2025",
                        "billing_month": 4,
                        "import_kwh": "100",
                        "export_kwh": "50",
                    }
                ],
                "payments": [
                    {
                        "payment_id": "P1",
                        "consumer_id": "C101",
                        "bill_id": 12345,
                        "payment_date": "2025-05-05",
                        "amount_paid_rs": "100",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    parsed = parse_command_file(bad_types)
    assert len(parsed.consumers) == 0
    assert len(parsed.installations) == 0
    assert len(parsed.readings) == 0
    assert len(parsed.payments) == 0
    assert len(parsed.parse_errors) == 5
    codes = {e.code for e in parsed.parse_errors}
    assert "INVALID_STRING_TYPE" in codes
    assert "INVALID_INT" in codes


def test_command_parser_handles_corrupt_bytes_directories_and_utf8_bom(tmp_path: Path) -> None:
    """DEF-06 regression probe: binary corrupt file and directory inputs raise ValidationError; BOM JSON loads cleanly."""
    # Directory passed as input file -> ValidationError (caught by CLI with exit 1), never IsADirectoryError
    with pytest.raises(ValidationError):
        parse_command_file(tmp_path)

    assert main(["--input", str(tmp_path)]) == 1

    # Corrupt non-UTF-8 bytes -> ValidationError, CLI exit 1
    corrupt = tmp_path / "corrupt.txt"
    corrupt.write_bytes(b"\xff\xfe\x00\xfaINVALID")
    with pytest.raises(ValidationError):
        parse_command_file(corrupt)
    assert main(["--input", str(corrupt)]) == 1

    # UTF-8 BOM JSON file parses cleanly without failing root detection
    bom_json = tmp_path / "bom_batch.txt"
    bom_json.write_text(
        "\ufeff"
        + json.dumps(
            {
                "consumers": [
                    {
                        "consumer_id": "CBOM",
                        "consumer_name": "BOM User",
                        "category": "domestic",
                        "sanctioned_load_kw": "2.0",
                        "connection_date": "2024-01-01",
                    }
                ],
                "readings": [
                    {
                        "consumer_id": "CBOM",
                        "year": 2025,
                        "month": 4,
                        "import_kwh": "50",
                        "export_kwh": "0",
                        "bill_date": "2025-04-30",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    parsed = parse_command_file(bom_json)
    assert len(parsed.consumers) == 1
    assert parsed.consumers[0].consumer_id == "CBOM"
    assert len(parsed.parse_errors) == 0


def test_empty_batch_execution_and_file_exports(tmp_path: Path) -> None:
    cfg = load_engine_config(_SAMPLE_CFG)
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("# empty comment-only command file\n\n", encoding="utf-8")
    out_dir = tmp_path / "out_empty"

    runner, res = execute_pipeline(input_path=empty_file, config_path=_SAMPLE_CFG, output_dir=out_dir)
    assert len(res.consumers) == 0
    assert len(res.ledgers) == 0
    assert len(res.errors) == 0
    assert (out_dir / "monthly_ledgers.txt").read_text(encoding="utf-8").strip() == "No monthly consumer ledgers generated."
    summary = json.loads((out_dir / "batch_summary.json").read_text(encoding="utf-8"))
    assert summary["consumers_registered"] == 0
    assert summary["error_count"] == 0
    assert main(["--input", str(empty_file), "--output-dir", str(out_dir), "--strict"]) == 0


def test_cli_ledger_query_missing_record_sets_strict_exit_2(tmp_path: Path) -> None:
    empty_json = tmp_path / "only_consumer.json"
    empty_json.write_text(
        json.dumps(
            {
                "consumers": [
                    {
                        "consumer_id": "C1",
                        "consumer_name": "Solo",
                        "category": "domestic",
                        "sanctioned_load_kw": "1.0",
                        "connection_date": "2025-01-01",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    rc = main(["--input", str(empty_json), "--ledger", "C1:2025-04", "--output-dir", str(tmp_path / "o"), "--strict"])
    assert rc == 2
    assert main(["--input", str(empty_json), "--ledger", "BAD_ARG"]) == 1

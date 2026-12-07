"""End-to-end tests running application/main.py on JSON and command-line batch files."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

from application.main import execute_pipeline, main

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SAMPLE_JSON = _REPO_ROOT / "data" / "sample" / "sample_discom_batch.json"
_SAMPLE_CONFIG = _REPO_ROOT / "data" / "sample" / "sample_runtime_config.json"
_SAMPLE_CMD = _REPO_ROOT / "data" / "input" / "sample_discom_commands.txt"


def test_e2e_sample_discom_batch_generates_exact_ledgers_and_reports(tmp_path: Path) -> None:
    out_dir = tmp_path / "output_json"
    exit_code = main(
        [
            "--input",
            str(_SAMPLE_JSON),
            "--config",
            str(_SAMPLE_CONFIG),
            "--output-dir",
            str(out_dir),
            "--ledger",
            "C101:2026-04",
            "--strict",
        ]
    )
    assert exit_code == 0

    summary = json.loads((out_dir / "batch_summary.json").read_text(encoding="utf-8"))
    assert summary["consumers_registered"] == 4
    assert summary["installations_registered"] == 3
    assert summary["ledgers_generated"] == 24
    assert summary["settlements_processed"] == 4
    assert summary["error_count"] == 0

    credit_notes = (out_dir / "credit_notes.txt").read_text(encoding="utf-8")
    assert "SET:C101:2025-2026" in credit_notes
    # C101 accumulates 100+150+100+0-60+50+50-50-20+50+100+100 = 570 kWh in 2025-2026 -> Rs 1,710.00!
    assert "Rs 1,710.00" in credit_notes
    # Zero March bank accounts suppressed (EC-07)
    assert "SET:C102:2025-2026" not in credit_notes
    assert "SET:C103:2025-2026" not in credit_notes

    subsidy_schedule = (out_dir / "subsidy_schedule.txt").read_text(encoding="utf-8")
    # C101 = 69,000 (2.5 kW Day 90), C102 = 70,200 (4 kW -> 78k cap minus 10% refile), C103 = 0 (commercial), C104 = 0 (non-solar)
    assert "Final Disbursement: Rs 139,200.00" in subsidy_schedule

    requested = (out_dir / "requested_ledgers.txt").read_text(encoding="utf-8")
    assert "MONTHLY CONSUMER LEDGER — C101 | Asha Nair | 2026-03" in requested
    assert "MONTHLY CONSUMER LEDGER — C101 | Asha Nair | 2026-04" in requested
    assert "MONTHLY CONSUMER LEDGER — C102 | Vikram Rao | 2026-02" in requested
    assert "[FORFEITED]" in requested
    assert "Meter Validation : ESTIMATED" in requested

    audit_log = (out_dir / "audit_and_errors.txt").read_text(encoding="utf-8")
    assert "REJECTED_IMPLAUSIBLE" in audit_log
    assert "APRIL_BANK_RESET" in audit_log


def test_e2e_cli_entry_points_both_module_and_script_and_pipe_commands(
    tmp_path: Path,
    capsys,
) -> None:
    out_pipe = tmp_path / "output_pipe"
    # Runs pipe-delimited command file using default ps081_rules.json directly (all bill_dates explicit!)
    exit_code = main(
        [
            "--input",
            str(_SAMPLE_CMD),
            "--output-dir",
            str(out_pipe),
            "--strict",
        ]
    )
    assert exit_code == 0
    captured = capsys.readouterr().out
    assert "ANNUAL SETTLEMENT CREDIT NOTE — SET:C301:2025-2026" in captured
    assert "MONTHLY CONSUMER LEDGER — C301 | Rohan Verma | 2026-03" in captured
    assert "MONTHLY CONSUMER LEDGER — C301 | Rohan Verma | 2026-04" in captured

    # Direct subprocess invocation via script path `application/main.py` works out of the box
    sub_out = tmp_path / "sub_out"
    proc = subprocess.run(
        [
            sys.executable,
            str(_REPO_ROOT / "application" / "main.py"),
            "--input",
            str(_SAMPLE_CMD),
            "--output-dir",
            str(sub_out),
            "--ledger",
            "C301:2026-04",
        ],
        cwd=str(_REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "SET:C301:2025-2026" in proc.stdout

    # Strict mode returns exit code 2 when batch errors exist
    bad_file = tmp_path / "bad_strict.json"
    bad_file.write_text('{"consumers": [], "payments": [{"payment_id": "P1", "consumer_id": "X", "bill_id": "BILL:X:2026-01", "payment_date": "2026-01-05", "amount_paid_rs": "10"}]}', encoding="utf-8")
    strict_code = main(["--input", str(bad_file), "--output-dir", str(tmp_path / "bad_out"), "--strict"])
    assert strict_code == 2

    # Missing file returns exit code 1 cleanly
    assert main(["--input", str(tmp_path / "missing.json")]) == 1


def test_application_package_has_no_module_internals_or_hardcoded_floats() -> None:
    app_dir = _REPO_ROOT / "application"
    for py_file in app_dir.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, float):
                raise AssertionError(f"Floating-point literal {node.value!r} forbidden in {py_file}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                # Application must integrate strictly via top-level module engines & shared/, never private subpackages
                assert not mod.startswith("modules.module_1_metering_billing."), (
                    f"Application imports private Module 1 subpackage '{mod}'"
                )
                assert not mod.startswith("modules.module_2_settlement_subsidy."), (
                    f"Application imports private Module 2 subpackage '{mod}'"
                )

    _, res = execute_pipeline(input_path=_SAMPLE_JSON, config_path=_SAMPLE_CONFIG)
    assert isinstance(res.get_ledger("C103", 2026, 3).payment_adjustment.late_interest_rs, Decimal)

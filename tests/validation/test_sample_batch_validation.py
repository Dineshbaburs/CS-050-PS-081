"""Edwin Sam Liju — End-to-end 15-consumer / 10-installation / 180-reading batch & report validation."""

from __future__ import annotations

import json
from pathlib import Path

from shared.config import expected_settlement_periods
from shared.models import SubsidyStatus
from application.main import main

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RUNTIME_CFG = _REPO_ROOT / "data" / "sample" / "sample_runtime_config.json"


def test_sample_batch_15_consumers_10_solar_180_readings_6_implausible_end_to_end(tmp_path: Path) -> None:
    """Validate 15 consumers, 10 solar installations, 180 readings (6 implausible), and output reports."""
    periods = expected_settlement_periods(2025)  # Apr 2025 .. Mar 2026 (12 months)

    consumers = [
        {"consumer_id": f"C{i:02d}", "consumer_name": f"Consumer {i:02d}", "category": "commercial" if i in (4, 5, 14, 15) else "domestic", "sanctioned_load_kw": "5.0" if i in (4, 14, 15) else ("2.0" if i in (2, 9, 12) else "3.0"), "connection_date": "2024-01-15"}
        for i in range(1, 16)
    ]
    installations = [
        {"installation_id": "SOL-01", "consumer_id": "C01", "capacity_kwp": "2.5", "commissioning_date": "2025-04-01", "subsidy_eligible": True},
        {"installation_id": "SOL-02", "consumer_id": "C02", "capacity_kwp": "4.0", "commissioning_date": "2025-04-01", "subsidy_eligible": True},
        {"installation_id": "SOL-03", "consumer_id": "C03", "capacity_kwp": "3.0", "commissioning_date": "2025-04-01", "subsidy_eligible": True},
        {"installation_id": "SOL-04", "consumer_id": "C04", "capacity_kwp": "5.0", "commissioning_date": "2025-05-01", "subsidy_eligible": True},
        {"installation_id": "SOL-05", "consumer_id": "C05", "capacity_kwp": "4.0", "commissioning_date": "2025-05-01", "subsidy_eligible": True},
        {"installation_id": "SOL-06", "consumer_id": "C06", "capacity_kwp": "1.5", "commissioning_date": "2025-06-01", "subsidy_eligible": True},
        {"installation_id": "SOL-07", "consumer_id": "C07", "capacity_kwp": "2.0", "commissioning_date": "2025-06-01", "subsidy_eligible": True},
        {"installation_id": "SOL-08", "consumer_id": "C08", "capacity_kwp": "3.5", "commissioning_date": "2025-07-01", "subsidy_eligible": True},
        {"installation_id": "SOL-09", "consumer_id": "C09", "capacity_kwp": "2.0", "commissioning_date": "2025-03-31", "subsidy_eligible": True},
        {"installation_id": "SOL-10", "consumer_id": "C10", "capacity_kwp": "3.0", "commissioning_date": "2025-07-01", "subsidy_eligible": False},
    ]
    inspections = [
        {"consumer_id": "C01", "installation_id": "SOL-01", "inspection_date": "2025-06-30", "result": "PASS", "is_refiled": False},  # Day 90 -> Rs 69,000
        {"consumer_id": "C03", "installation_id": "SOL-03", "inspection_date": "2025-07-01", "result": "PASS", "is_refiled": False},  # Day 91 lapse
        {"consumer_id": "C03", "installation_id": "SOL-03", "inspection_date": "2025-07-10", "result": "PASS", "is_refiled": True},   # Re-filed -> Rs 70,200
        {"consumer_id": "C04", "installation_id": "SOL-04", "inspection_date": "2025-05-20", "result": "PASS", "is_refiled": False},  # Commercial -> Rs 0
        {"consumer_id": "C06", "consumer_id_check": "ok", "installation_id": "SOL-06", "inspection_date": "2025-07-01", "result": "PASS", "is_refiled": False},  # Rs 45,000
        {"consumer_id": "C07", "installation_id": "SOL-07", "inspection_date": "2025-07-15", "result": "FAIL", "is_refiled": False},  # Rejected -> Rs 0
        {"consumer_id": "C08", "installation_id": "SOL-08", "inspection_date": "2025-08-01", "result": "PASS", "is_refiled": False},  # Cap -> Rs 78,000
    ]
    # Remove helper key cleanly
    for item in inspections:
        item.pop("consumer_id_check", None)

    implausible = {
        ("C02", 2025, 11): "1000",  # 4 kWp Nov(30d) max = 720
        ("C03", 2026, 2): "600",    # 3 kWp Feb(28d) max = 504
        ("C04", 2025, 7): "1200",   # 5 kWp Jul(31d) max = 930
        ("C05", 2025, 8): "1100",   # 4 kWp Aug(31d) max = 744
        ("C06", 2025, 9): "500",    # 1.5 kWp Sep(30d) max = 270
        ("C07", 2025, 10): "600",   # 2.0 kWp Oct(31d) max = 372
    }

    readings = []
    for idx in range(1, 16):
        cid = f"C{idx:02d}"
        has_solar = idx <= 10
        for p in periods:
            if not has_solar:
                imp, exp = "150", "0"
            elif (cid, p.year, p.month) in implausible:
                imp, exp = "200", implausible[(cid, p.year, p.month)]
            elif cid == "C01":
                imp, exp = "100", "200"  # 100 surplus/mo -> 1200 March bank -> Rs 3,600 credit note
            elif cid in {"C02", "C05"}:
                imp, exp = ("200", "320") if p.month in (5, 6) else ("200", "200")
            else:
                imp, exp = "180", "150"
            readings.append({"consumer_id": cid, "year": p.year, "month": p.month, "import_kwh": imp, "export_kwh": exp})

    batch_path = tmp_path / "validation_15c_180r.json"
    out_dir = tmp_path / "out"
    batch_path.write_text(
        json.dumps(
            {
                "consumers": consumers,
                "installations": installations,
                "inspections": inspections,
                "readings": readings,
                "expected_periods": [{"year": p.year, "month": p.month} for p in periods],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    exit_code = main(["--input", str(batch_path), "--config", str(_RUNTIME_CFG), "--output-dir", str(out_dir), "--strict"])
    assert exit_code == 0

    summary = json.loads((out_dir / "batch_summary.json").read_text(encoding="utf-8"))
    assert summary == {
        "consumers_registered": 15,
        "installations_registered": 10,
        "ledgers_generated": 180,
        "settlements_processed": 15,
        "subsidies_evaluated": 15,
        "error_count": 0,
        "errors": [],
    }

    subsidy_txt = (out_dir / "subsidy_schedule.txt").read_text(encoding="utf-8")
    # Approved subsidies: C01 (69,000) + C03 (70,200) + C06 (45,000) + C08 (78,000) = Rs 262,200.00
    assert "Final Disbursement: Rs 262,200.00" in subsidy_txt
    assert subsidy_txt.count(SubsidyStatus.INELIGIBLE_NO_SOLAR.value) == 5

    credit_notes_txt = (out_dir / "credit_notes.txt").read_text(encoding="utf-8")
    assert "SET:C01:2025-2026" in credit_notes_txt
    assert "Rs 3,600.00" in credit_notes_txt
    assert "SET:C02:2025-2026" not in credit_notes_txt  # EC-07 zero bank omitted

    audit_txt = (out_dir / "audit_and_errors.txt").read_text(encoding="utf-8")
    assert audit_txt.count("REJECTED_IMPLAUSIBLE:") == 6
    assert audit_txt.count("ESTIMATED:") == 6
    assert "FORFEITED" in audit_txt

    monthly_txt = (out_dir / "monthly_ledgers.txt").read_text(encoding="utf-8")
    assert monthly_txt.count("MONTHLY CONSUMER LEDGER —") == 180
    assert "Estimated" in monthly_txt or "ESTIMATED" in monthly_txt


def test_repository_sample_json_and_command_txt_batches_run_cleanly(tmp_path: Path) -> None:
    """Verify both checked-in sample datasets execute via CLI cleanly."""
    json_out = tmp_path / "json_out"
    txt_out = tmp_path / "txt_out"

    rc_json = main(
        [
            "--input",
            str(_REPO_ROOT / "data" / "sample" / "sample_discom_batch.json"),
            "--config",
            str(_RUNTIME_CFG),
            "--output-dir",
            str(json_out),
            "--ledger",
            "C101:2026-04",
            "--strict",
        ]
    )
    rc_txt = main(
        [
            "--input",
            str(_REPO_ROOT / "data" / "input" / "sample_discom_commands.txt"),
            "--output-dir",
            str(txt_out),
            "--ledger",
            "C301:2026-04",
            "--strict",
        ]
    )
    assert rc_json == 0
    assert rc_txt == 0
    assert (json_out / "batch_summary.json").exists()
    assert (txt_out / "monthly_ledgers.txt").exists()

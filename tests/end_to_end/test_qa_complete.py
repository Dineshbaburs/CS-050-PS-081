"""Comprehensive 10-area QA verification suite incl. 15-consumer / 180-reading simulation."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig, expected_settlement_periods, load_engine_config
from shared.exceptions import DuplicateRecordError, ValidationError
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    InspectionEventInput,
    InspectionResult,
    MonthlyReadingInput,
    PaymentInput,
    PaymentStatus,
    ReadingValidationStatus,
    SolarInstallationInput,
    SubsidyStatus,
    make_bill_id,
)
from application.command_parser import ParsedBatchInput, parse_command_file
from application.main import execute_pipeline, main
from application.orchestrator import SolarApplicationRunner
from application.report_formatter import (
    format_audit_and_error_report,
    format_credit_notes_section,
    format_subsidy_section,
)
from modules.module_1_metering_billing import Module1MeteringBillingEngine

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SAMPLE_CONFIG = _REPO_ROOT / "data" / "sample" / "sample_runtime_config.json"


def test_qa01_all_billing_and_plausibility_boundaries_including_leap_feb_and_ec02() -> None:
    cfg = load_engine_config(_SAMPLE_CONFIG)
    runner = SolarApplicationRunner(config=cfg)

    # EC-01 (net 0) + EC-02 (bank == positive net -> billed 0, duty base nonzero) + leap Feb (2024-02, 29 days)
    parsed = ParsedBatchInput(
        consumers=(
            ConsumerRegistrationInput("EC_USER", "Edge Prosumer", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2023, 1, 1)),
            ConsumerRegistrationInput("LEAP_USER", "Leap Feb Check", ConsumerCategory.DOMESTIC, Decimal("5.0"), date(2023, 1, 1)),
        ),
        installations=(
            SolarInstallationInput("SOL-EC", "EC_USER", Decimal("3.0"), date(2023, 4, 1), True),  # override fixed=3*50=150
            SolarInstallationInput("SOL-LEAP", "LEAP_USER", Decimal("4.0"), date(2023, 4, 1), True),
        ),
        readings=(
            MonthlyReadingInput("EC_USER", 2025, 4, Decimal("100"), Decimal("100")),  # EC-01: net 0 -> gross = 150.00
            MonthlyReadingInput("EC_USER", 2025, 5, Decimal("100"), Decimal("200")),  # surplus capped? C>L -> WAIT: C=3 > L=2 caps export! Let's use EC_NORM for bank!
            MonthlyReadingInput("LEAP_USER", 2024, 2, Decimal("200"), Decimal("690")),  # 29d leap Feb max = 4*24*29*0.25 = 696.0 -> ACCEPTED!
        ),
        inspections=(),
        payments=(),
    )
    res = runner.run_batch(parsed)
    assert not res.errors

    ec1 = res.get_ledger("EC_USER", 2025, 4)
    assert ec1.bill.fixed_charge_rs == Decimal("150.00")  # BR-04 override 3 * 50
    assert ec1.bill.energy_charge_rs == Decimal("0.00")
    assert ec1.bill.electricity_duty_rs == Decimal("0.00")
    assert ec1.bill.gross_bill_rs == Decimal("150.00")

    leap_feb = res.get_ledger("LEAP_USER", 2024, 2)
    assert leap_feb.reading.max_plausible_export_kwh == Decimal("696.00")
    assert leap_feb.reading.validation_status == ReadingValidationStatus.ACCEPTED

    # Explicit EC-02 bank == net positive check end-to-end (bank 150 == net 150 -> billed 0, duty base = 675, duty = 60.75)
    runner2 = SolarApplicationRunner(config=cfg)
    ec2_res = runner2.run_batch(
        ParsedBatchInput(
            consumers=(ConsumerRegistrationInput("E2", "Duty Base", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)),),
            installations=(SolarInstallationInput("S-E2", "E2", Decimal("2.0"), date(2025, 4, 1), True),),
            readings=(
                MonthlyReadingInput("E2", 2025, 4, Decimal("100"), Decimal("250")),  # bank=150
                MonthlyReadingInput("E2", 2025, 5, Decimal("250"), Decimal("100")),  # net=+150, draw=150 -> billed 0
            ),
            inspections=(),
            payments=(),
        )
    )
    ec2_may = ec2_res.get_ledger("E2", 2025, 5)
    assert ec2_may.bill.net_billed_units_kwh == Decimal("0")
    assert ec2_may.bill.energy_charge_rs == Decimal("0.00")
    assert ec2_may.bill.duty_base_rs == Decimal("675.00")
    assert ec2_may.bill.electricity_duty_rs == Decimal("60.75")
    assert ec2_may.bill.gross_bill_rs == Decimal("160.75")  # 100 fixed + 0 energy + 60.75 duty


def test_qa02_15_consumer_10_solar_180_reading_6_implausible_realistic_benchmark(
    tmp_path: Path,
) -> None:
    """Team QA 15-consumer / 10-solar / 180-reading benchmark covering BR-01..BR-12 & all outputs."""
    periods = expected_settlement_periods(2025)  # Apr 2025 .. Mar 2026 (12 months)

    consumers = [
        # 10 Solar prosumers (8 domestic, 2 commercial)
        {"consumer_id": "C01", "consumer_name": "Dom Surplus Rollover", "category": "domestic", "sanctioned_load_kw": "3.0", "connection_date": "2024-01-10"},
        {"consumer_id": "C02", "consumer_name": "Dom Capped Nov-Imp", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-02-01"},
        {"consumer_id": "C03", "consumer_name": "Dom Lapse Feb-Imp", "category": "domestic", "sanctioned_load_kw": "5.0", "connection_date": "2024-03-01"},
        {"consumer_id": "C04", "consumer_name": "Comm Solar Jul-Imp", "category": "commercial", "sanctioned_load_kw": "10.0", "connection_date": "2024-01-15"},
        {"consumer_id": "C05", "consumer_name": "Comm Cap Aug-Imp", "category": "commercial", "sanctioned_load_kw": "4.0", "connection_date": "2024-04-01"},
        {"consumer_id": "C06", "consumer_name": "Dom 1.5kW Sep-Imp", "category": "domestic", "sanctioned_load_kw": "3.0", "connection_date": "2024-05-01"},
        {"consumer_id": "C07", "consumer_name": "Dom Fail Oct-Imp", "category": "domestic", "sanctioned_load_kw": "4.0", "connection_date": "2024-05-10"},
        {"consumer_id": "C08", "consumer_name": "Dom LatePay Credit", "category": "domestic", "sanctioned_load_kw": "4.0", "connection_date": "2024-06-01"},
        {"consumer_id": "C09", "consumer_name": "Dom Mar31 PriorYr", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-06-15"},
        {"consumer_id": "C10", "consumer_name": "Dom FlagFalse Reset", "category": "domestic", "sanctioned_load_kw": "3.0", "connection_date": "2024-07-01"},
        # 5 Non-solar grid-only consumers
        {"consumer_id": "C11", "consumer_name": "GridOnly Dom 1kW", "category": "domestic", "sanctioned_load_kw": "1.0", "connection_date": "2024-01-01"},
        {"consumer_id": "C12", "consumer_name": "GridOnly Dom 2kW", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-02-01"},
        {"consumer_id": "C13", "consumer_name": "GridOnly Dom 3kW", "category": "domestic", "sanctioned_load_kw": "3.0", "connection_date": "2024-03-01"},
        {"consumer_id": "C14", "consumer_name": "GridOnly Comm 5kW", "category": "commercial", "sanctioned_load_kw": "5.0", "connection_date": "2024-04-01"},
        {"consumer_id": "C15", "consumer_name": "GridOnly Comm 8kW", "category": "commercial", "sanctioned_load_kw": "8.0", "connection_date": "2024-05-01"},
    ]

    installations = [
        {"installation_id": "SOL-01", "consumer_id": "C01", "capacity_kwp": "2.5", "commissioning_date": "2025-04-01", "subsidy_eligible": True},
        {"installation_id": "SOL-02", "consumer_id": "C02", "capacity_kwp": "4.0", "commissioning_date": "2025-04-01", "subsidy_eligible": True},
        {"installation_id": "SOL-03", "consumer_id": "C03", "capacity_kwp": "3.0", "commissioning_date": "2025-04-01", "subsidy_eligible": True},
        {"installation_id": "SOL-04", "consumer_id": "C04", "capacity_kwp": "5.0", "commissioning_date": "2025-05-01", "subsidy_eligible": True},
        {"installation_id": "SOL-05", "consumer_id": "C05", "capacity_kwp": "6.0", "commissioning_date": "2025-05-01", "subsidy_eligible": True},
        {"installation_id": "SOL-06", "consumer_id": "C06", "capacity_kwp": "1.5", "commissioning_date": "2025-06-01", "subsidy_eligible": True},
        {"installation_id": "SOL-07", "consumer_id": "C07", "capacity_kwp": "2.0", "commissioning_date": "2025-06-01", "subsidy_eligible": True},
        {"installation_id": "SOL-08", "consumer_id": "C08", "capacity_kwp": "3.5", "commissioning_date": "2025-07-01", "subsidy_eligible": True},
        {"installation_id": "SOL-09", "consumer_id": "C09", "capacity_kwp": "2.0", "commissioning_date": "2025-03-31", "subsidy_eligible": True},
        {"installation_id": "SOL-10", "consumer_id": "C10", "capacity_kwp": "3.0", "commissioning_date": "2025-07-01", "subsidy_eligible": False},
    ]

    inspections = [
        {"consumer_id": "C01", "installation_id": "SOL-01", "inspection_date": "2025-06-30", "result": "PASS", "is_refiled": False},  # Day 90 exact -> 69,000
        {"consumer_id": "C02", "installation_id": "SOL-02", "inspection_date": "2025-06-01", "result": "PENDING", "is_refiled": False},  # Pending -> final 0
        {"consumer_id": "C03", "installation_id": "SOL-03", "inspection_date": "2025-07-01", "result": "PASS", "is_refiled": False},     # Day 91 lapse
        {"consumer_id": "C03", "installation_id": "SOL-03", "inspection_date": "2025-07-10", "result": "PASS", "is_refiled": True},      # Refiled -> 70,200
        {"consumer_id": "C04", "installation_id": "SOL-04", "inspection_date": "2025-05-20", "result": "PASS", "is_refiled": False},     # Commercial -> 0
        {"consumer_id": "C06", "installation_id": "SOL-06", "inspection_date": "2025-07-01", "result": "PASS", "is_refiled": False},     # 1.5kW -> 45,000
        {"consumer_id": "C07", "installation_id": "SOL-07", "inspection_date": "2025-07-15", "result": "FAIL", "is_refiled": False},     # FAIL -> 0
        {"consumer_id": "C08", "installation_id": "SOL-08", "inspection_date": "2025-08-01", "result": "PASS", "is_refiled": False},     # 3.5kW cap -> 78,000
    ]

    # 6 implausible readings injected (always in month >= 4 of series so 3 prior ACCEPTED months exist cleanly)
    implausible_targets = {
        ("C02", 2025, 11): "1000",  # 4 kWp Nov(30d) max = 720 -> implausible #1
        ("C03", 2026, 2): "600",    # 3 kWp Feb(28d) max = 504 -> implausible #2
        ("C04", 2025, 7): "1200",   # 5 kWp Jul(31d) max = 930 -> implausible #3
        ("C05", 2025, 8): "1500",   # 6 kWp Aug(31d) max = 1116 -> implausible #4
        ("C06", 2025, 9): "500",    # 1.5 kWp Sep(30d) max = 270 -> implausible #5
        ("C07", 2025, 10): "600",   # 2.0 kWp Oct(31d) max = 372 -> implausible #6
    }

    readings = []
    for c in consumers:
        cid = c["consumer_id"]
        idx = int(cid[1:])
        has_solar = idx <= 10
        for p in periods:
            if not has_solar:
                imp, exp = str(120 + idx * 10), "0"
            elif (cid, p.year, p.month) in implausible_targets:
                imp, exp = "200", implausible_targets[(cid, p.year, p.month)]
            elif cid == "C01":
                # C01 builds surplus 100 kWh/mo * 12 = 1200 kWh -> Rs 3,600 credit in March!
                imp, exp = "100", "200"
            elif cid in {"C02", "C05"}:
                # C>L capped accounts: higher export in May/Jun tests FORFEITED, rest balanced -> March closing bank 0
                imp, exp = ("200", "320") if p.month in (5, 6) else ("200", "180")
            elif cid == "C09":
                # EC-01 zero net months throughout year
                imp, exp = "150", "150"
            else:
                # Plausible export within 0.25 PF for 1.5..5 kWp
                imp, exp = "180", "150"
            readings.append({"consumer_id": cid, "year": p.year, "month": p.month, "import_kwh": imp, "export_kwh": exp})

    # Post-March follow-up bills to verify BR-06 April 1 bank reset + EC-08 rollover + BR-11/EC-12 payments
    readings.extend(
        [
            {"consumer_id": "C01", "year": 2026, "month": 4, "import_kwh": "300", "export_kwh": "100"},  # net=200 -> fixed 150 + energy 950 + duty 85.50 = 1185.50 (offset by 3600 -> rem 2414.50)
            {"consumer_id": "C01", "year": 2026, "month": 5, "import_kwh": "400", "export_kwh": "50"},   # net=350 -> fixed 150 + energy 2050 + duty 184.50 = 2384.50 (offset by rem 2414.50 -> rem 30.00!)
            {"consumer_id": "C10", "year": 2026, "month": 4, "import_kwh": "200", "export_kwh": "200"},
        ]
    )

    payments = [
        # C11 (Dom 1kW, Mar import=230): fixed 50, slabs 100*4 + 100*5.5 + 30*7 = 1160, duty 104.40 => gross 1314.40. Pay Day 15 exact (2026-04-15) -> 0 interest!
        {"payment_id": "PAY-C11-MAR", "consumer_id": "C11", "year": 2026, "month": 3, "payment_date": "2026-04-15", "amount_paid_rs": "1314.40"},
        # C14 (Comm 5kW, Mar import=260): fixed 750, energy 260*9=2340, duty 140.40 => gross 3230.40. Pay Day 25 (10d late on 750+2340=3090 -> interest=3090*0.005=15.45) => total 3245.85!
        {"payment_id": "PAY-C14-MAR", "consumer_id": "C14", "year": 2026, "month": 3, "payment_date": "2026-04-25", "amount_paid_rs": "3245.85"},
    ]

    dataset_file = tmp_path / "benchmark_15c_180r.json"
    dataset_file.write_text(
        json.dumps(
            {
                "consumers": consumers,
                "installations": installations,
                "inspections": inspections,
                "readings": readings,
                "payments": payments,
                "expected_periods": [{"year": p.year, "month": p.month} for p in periods],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    out_1 = tmp_path / "out_1"
    out_2 = tmp_path / "out_2"
    runner1, res1 = execute_pipeline(input_path=dataset_file, config_path=_SAMPLE_CONFIG, output_dir=out_1)
    runner2, res2 = execute_pipeline(input_path=dataset_file, config_path=_SAMPLE_CONFIG, output_dir=out_2)

    assert len(res1.consumers) == 15
    assert len(res1.installations) == 10
    assert len(res1.ledgers) == 183  # 15 * 12 (180) + 3 April 2026 rollover checks
    assert len(res1.errors) == 0
    assert res1.missing_periods_by_consumer == {}

    # Exact count of 6 implausible -> ESTIMATED readings
    estimated = [l for l in res1.ledgers.values() if l.reading.validation_status == ReadingValidationStatus.ESTIMATED]
    assert len(estimated) == 6
    assert sum(1 for e in res1.audit_events if e.startswith("REJECTED_IMPLAUSIBLE:")) == 6

    # C01: March credit = 1200 * 3 = 3600 -> Apr offsets 1185.50 (rem 2414.50) -> May offsets 2384.50 (rem 30.00)
    assert res1.get_ledger("C01", 2026, 4).bill.opening_bank_kwh == Decimal("0")
    assert res1.get_ledger("C01", 2026, 5).credit_state.closing_credit_rs == Decimal("30.00")
    assert runner1.module2.get_credit_balance("C01") == Decimal("30.00")

    # C11 & C14 grace vs late payment interest (excl. duty) verified
    assert res1.get_ledger("C11", 2026, 3).payment_adjustment.late_interest_rs == Decimal("0.00")
    assert res1.get_ledger("C11", 2026, 3).payment_adjustment.payment_status == PaymentStatus.PAID_ON_TIME
    assert res1.get_ledger("C14", 2026, 3).payment_adjustment.late_interest_rs == Decimal("15.45")
    assert res1.get_ledger("C14", 2026, 3).payment_adjustment.payment_status == PaymentStatus.PAID_LATE

    # Subsidy totals & EC-05 / UQ-10 / EC-14 statuses across all 15 accounts
    sub_schedule = (out_1 / "subsidy_schedule.txt").read_text(encoding="utf-8")
    assert "Base Total: Rs 408,000.00 | Penalty Total: Rs 7,800.00 | Final Disbursement: Rs 262,200.00" in sub_schedule
    assert "SUB:C09:SOL-09" in sub_schedule and SubsidyStatus.PRIOR_YEAR_PENDING_RATE.value in sub_schedule
    assert "SUB:C10:SOL-10" in sub_schedule and SubsidyStatus.INELIGIBLE_FLAG.value in sub_schedule
    assert sub_schedule.count(SubsidyStatus.INELIGIBLE_NO_SOLAR.value) == 5

    # Credit notes omit zero-bank March consumers (EC-07)
    credit_notes_txt = (out_1 / "credit_notes.txt").read_text(encoding="utf-8")
    assert "SET:C01:2025-2026" in credit_notes_txt
    assert "Rs 3,600.00" in credit_notes_txt
    assert "SET:C02:2025-2026" not in credit_notes_txt

    # Byte-identical determinism across repeated runs (AC-NF-04)
    for fname in ("monthly_ledgers.txt", "credit_notes.txt", "subsidy_schedule.txt", "settlement_summaries.txt", "audit_and_errors.txt"):
        assert (out_1 / fname).read_text(encoding="utf-8") == (out_2 / fname).read_text(encoding="utf-8")


def test_qa03_defect_regressions_nonlist_sections_padded_bill_id_and_policy_guard(
    tmp_path: Path,
    capsys,
) -> None:
    # 1. Malformed non-array JSON sections never raise uncaught TypeError in parser
    malformed = tmp_path / "bad_sections.json"
    malformed.write_text(
        json.dumps(
            {
                "consumers": "not_an_array",
                "installations": 123,
                "readings": {"wrong": "dict"},
                "inspections": True,
                "payments": "bad",
            }
        ),
        encoding="utf-8",
    )
    parsed = parse_command_file(malformed)
    assert len(parsed.parse_errors) == 5
    assert all(err.code == "INVALID_SECTION_TYPE" for err in parsed.parse_errors)

    # 2. Padded bill_id + payment year/month alias both resolve to target bill cleanly
    clean = tmp_path / "padded_payment.json"
    clean.write_text(
        json.dumps(
            {
                "consumers": [{"consumer_id": "C1", "consumer_name": "Padded Pay", "category": "domestic", "sanctioned_load_kw": "2.0", "connection_date": "2024-01-01"}],
                "readings": [{"consumer_id": "C1", "year": 2026, "month": 3, "import_kwh": "100", "export_kwh": "0"}],
                "payments": [{"payment_id": "PAY-1", "consumer_id": "C1", "bill_id": " BILL:C1:2026-03 ", "payment_date": "2026-04-10", "amount_paid_rs": "536.00"}],
                "ledger_queries": [{"consumer_id": "C1", "year": 2026, "month": 3}],
            }
        ),
        encoding="utf-8",
    )
    code = main(["--input", str(clean), "--config", str(_SAMPLE_CONFIG), "--output-dir", str(tmp_path / "pad_out"), "--ledger", "C1:2026-03", "--strict"])
    assert code == 0
    # Verify deduplicated printout: C1:2026-03 appears exactly once even though passed in both JSON and --ledger!
    stdout = capsys.readouterr().out
    assert stdout.count("MONTHLY CONSUMER LEDGER — C1 | Padded Pay | 2026-03") == 1

    # 3. Unsupported missing_reading_policy rejected explicitly instead of silent pass-through
    raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
    raw["validation"]["missing_reading_policy"] = "invalid_typo_policy"
    raw["precision"]["bill_date_derivation_policy"] = "month_end"
    m1 = Module1MeteringBillingEngine(config=EngineConfig.from_mapping(raw))
    m1.register_consumer(ConsumerRegistrationInput("C1", "Test", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)))
    m1.process_monthly_reading(MonthlyReadingInput("C1", 2025, 4, Decimal("100"), Decimal("0")))
    with pytest.raises(ValidationError, match="Unsupported missing_reading_policy"):
        m1.process_monthly_reading(MonthlyReadingInput("C1", 2025, 6, Decimal("100"), Decimal("0")))

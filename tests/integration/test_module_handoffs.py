"""Integration verification tests IT-01..IT-07 across Module 1, shared, and Module 2."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from shared.config import load_engine_config
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    ExportCapStatus,
    InspectionEventInput,
    InspectionResult,
    MonthlyReadingInput,
    PaymentInput,
    PaymentStatus,
    ReadingValidationStatus,
    SolarInstallationInput,
    SubsidyStatus,
)
from application.command_parser import ParsedBatchInput, parse_command_file
from application.orchestrator import SolarApplicationRunner
from application.report_formatter import format_credit_notes_section

_SAMPLE_CONFIG = Path(__file__).resolve().parents[2] / "data" / "sample" / "sample_runtime_config.json"


def _sample_runner() -> SolarApplicationRunner:
    return SolarApplicationRunner(config=load_engine_config(_SAMPLE_CONFIG))


def test_it01_it02_subsidy_transfer_and_nonsolar_continuity() -> None:
    runner = _sample_runner()
    parsed = ParsedBatchInput(
        consumers=(
            ConsumerRegistrationInput("C1", "Asha", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)),
            ConsumerRegistrationInput("C2", "NoSolar", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)),
            ConsumerRegistrationInput("C3", "Comm", ConsumerCategory.COMMERCIAL, Decimal("5.0"), date(2024, 1, 1)),
        ),
        installations=(
            SolarInstallationInput("SOL-1", "C1", Decimal("2.5"), date(2025, 4, 1), True),
            SolarInstallationInput("SOL-3", "C3", Decimal("5.0"), date(2025, 5, 1), True),
        ),
        inspections=(
            InspectionEventInput("C1", "SOL-1", date(2025, 6, 30), InspectionResult.PASS),  # Day 90
            InspectionEventInput("C3", "SOL-3", date(2025, 5, 20), InspectionResult.PASS),
        ),
        readings=(
            MonthlyReadingInput("C2", 2026, 3, Decimal("140"), Decimal("0")),
        ),
        payments=(
            PaymentInput("PAY-C2", "C2", "BILL:C2:2026-03", date(2026, 4, 25), Decimal("779.40")),
        ),
    )
    res = runner.run_batch(parsed)
    assert not res.errors

    # IT-01: M1 DTO feeds M2 Day 90 2.5 kWp subsidy -> Rs 69,000 + payout +30d
    s1 = runner.module2.get_subsidy_record("SOL-1")
    assert s1.final_subsidy_rs == Decimal("69000.00")
    assert s1.status == SubsidyStatus.APPROVED_SCHEDULED
    assert s1.scheduled_disbursement_date == date(2025, 7, 30)

    s3 = runner.module2.get_subsidy_record("SOL-3")
    assert s3.status == SubsidyStatus.INELIGIBLE_COMMERCIAL
    assert s3.final_subsidy_rs == Decimal("0.00")

    # IT-02: Non-solar billed in M1 & paid late in M2 (base = 100 + 620 = 720; duty 55.80; 10d int = 3.60 -> total 779.40)
    c2_ledger = res.get_ledger("C2", 2026, 3)
    assert c2_ledger.consumer.has_solar is False
    assert c2_ledger.installation is None
    assert runner.module2.get_consumer_subsidy_records("C2")[0].status == SubsidyStatus.INELIGIBLE_NO_SOLAR
    assert c2_ledger.bill.gross_bill_rs == Decimal("775.80")
    assert c2_ledger.payment_adjustment.late_interest_base_rs == Decimal("720.00")
    assert c2_ledger.payment_adjustment.late_interest_rs == Decimal("3.60")
    assert c2_ledger.payment_adjustment.payment_status == PaymentStatus.PAID_LATE
    assert c2_ledger.payment_adjustment.outstanding_balance_rs == Decimal("0.00")


def test_it03_it04_annual_banking_march_settlement_reset_and_zero_bank() -> None:
    runner = _sample_runner()
    # C_SUR accumulates banked kWh Apr 2025..Mar 2026; C_ZERO drains bank to 0 before March settlement
    readings = [
        MonthlyReadingInput("C_SUR", 2025, m, Decimal("100"), Decimal("200")) for m in range(4, 13)
    ] + [
        MonthlyReadingInput("C_SUR", 2026, m, Decimal("100"), Decimal("200")) for m in (1, 2, 3)
    ] + [
        MonthlyReadingInput("C_SUR", 2026, 4, Decimal("600"), Decimal("0")),  # Apr 2026: bank reset=0, billed=600 -> energy=4050+150 fixed+364.50 duty=4564.50 vs Rs 3600 credit!
        MonthlyReadingInput("C_ZERO", 2026, 3, Decimal("200"), Decimal("200")),  # March bank = 0 -> EC-07 omitted
    ]
    parsed = ParsedBatchInput(
        consumers=(
            ConsumerRegistrationInput("C_SUR", "Surplus Prosumer", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)),
            ConsumerRegistrationInput("C_ZERO", "Zero Bank", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 1, 1)),
        ),
        installations=(
            SolarInstallationInput("SOL-SUR", "C_SUR", Decimal("3.0"), date(2025, 4, 1), True),
            SolarInstallationInput("SOL-ZERO", "C_ZERO", Decimal("3.0"), date(2025, 4, 1), True),
        ),
        readings=tuple(readings),
        inspections=(),
        payments=(),
    )
    res = runner.run_batch(parsed)
    assert not res.errors

    # IT-03: 12 months * 100 surplus = 1200 kWh banked in March 2026 -> Rs 3600 credit note
    mar_sur = res.get_ledger("C_SUR", 2026, 3)
    assert mar_sur.bill.closing_bank_kwh == Decimal("1200")
    s_sur = runner.module2.get_settlement("C_SUR", "2025-2026")
    assert s_sur.credit_note_amount_rs == Decimal("3600.00")
    assert s_sur.credit_note_issued is True
    assert s_sur.bank_reset_confirmed is True

    # April 2026 opening bank MUST be 0 (BR-06 reset) and credit offsets April bill cleanly
    apr_sur = res.get_ledger("C_SUR", 2026, 4)
    assert apr_sur.bill.opening_bank_kwh == Decimal("0")
    assert apr_sur.payment_adjustment.credit_offset_applied_rs == Decimal("3600.00")
    assert apr_sur.credit_state.closing_credit_rs == Decimal("0.00")

    # IT-04: March closing bank = 0 -> credit_note_issued=False, omitted in Credit Notes section
    s_zero = runner.module2.get_settlement("C_ZERO", "2025-2026")
    assert s_zero.credit_note_issued is False
    assert runner.module2.format_credit_note_report(s_zero) is None
    cn_text = format_credit_notes_section(res, runner.module2)
    assert "SET:C_SUR:2025-2026" in cn_text
    assert "SET:C_ZERO:2025-2026" not in cn_text


def test_it05_it06_it07_late_interest_cap_forfeiture_and_estimation_handoff() -> None:
    runner = _sample_runner()
    # C_CAP has 4 kWp on 2 kW load -> C > L triggers BR-05 forfeiture & BR-10 Feb 28 estimation -> March 0 bank
    # C_CREDIT pays April late while holding credit note -> EC-12 verifies credit cannot offset late interest
    parsed = ParsedBatchInput(
        consumers=(
            ConsumerRegistrationInput("C_CAP", "Capped User", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)),
            ConsumerRegistrationInput("C_CRED", "Late Credit User", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 1, 1)),
        ),
        installations=(
            SolarInstallationInput("SOL-CAP", "C_CAP", Decimal("4.0"), date(2025, 4, 1), True),
            SolarInstallationInput("SOL-CRED", "C_CRED", Decimal("2.0"), date(2025, 4, 1), True),
        ),
        readings=(
            # C_CAP: 3 accepted months (Nov, Dec, Jan), implausible Feb 2026 (700 > 672)
            MonthlyReadingInput("C_CAP", 2025, 11, Decimal("200"), Decimal("330")),  # FORFEITED 130
            MonthlyReadingInput("C_CAP", 2025, 12, Decimal("220"), Decimal("220")),
            MonthlyReadingInput("C_CAP", 2026, 1, Decimal("240"), Decimal("200")),
            MonthlyReadingInput("C_CAP", 2026, 2, Decimal("150"), Decimal("700")),  # IT-07 implausible -> est I=220, E=250 -> FORFEITED 30
            # C_CRED: March surplus=200 (Rs 600 credit), April net > 0 paid late with credit offset
            MonthlyReadingInput("C_CRED", 2026, 3, Decimal("100"), Decimal("300")),  # bank 200 -> Rs 600 credit
            MonthlyReadingInput("C_CRED", 2026, 4, Decimal("200"), Decimal("100")),  # net=100 -> fixed 100 + energy 400 + duty 36 = 536; credit offsets 536 (rem=64), 20d late on 500 = 5.00
        ),
        inspections=(),
        payments=(
            PaymentInput("PAY-EC12", "C_CRED", "BILL:C_CRED:2026-04", date(2026, 6, 4), Decimal("5.00")),  # Apr 30 + 15d grace = May 15; Jun 4 = 20d late!
        ),
    )
    res = runner.run_batch(parsed)
    assert not res.errors

    # IT-06 + IT-07 check
    feb_cap = res.get_ledger("C_CAP", 2026, 2)
    assert feb_cap.reading.validation_status == ReadingValidationStatus.ESTIMATED
    assert feb_cap.reading.validated_import_kwh == Decimal("220")
    assert feb_cap.reading.validated_export_kwh == Decimal("250")
    assert feb_cap.reading.forfeited_kwh == Decimal("30")
    assert feb_cap.reading.export_cap_status == ExportCapStatus.FORFEITED
    assert feb_cap.bill.fixed_charge_rs == Decimal("200.00")  # BR-04 override on 4 kW

    # IT-05 check: EC-12 credit paid bill principal 536.00 (rem=64.00), cash 5.00 settled 20d late interest on (100+400=500)!
    apr_cred = res.get_ledger("C_CRED", 2026, 4)
    assert apr_cred.payment_adjustment.credit_offset_applied_rs == Decimal("536.00")
    assert apr_cred.payment_adjustment.late_interest_base_rs == Decimal("500.00")  # excludes 36 duty
    assert apr_cred.payment_adjustment.late_interest_rs == Decimal("5.00")
    assert apr_cred.payment_adjustment.payment_status == PaymentStatus.PAID_LATE
    assert runner.module2.get_credit_balance("C_CRED") == Decimal("64.00")

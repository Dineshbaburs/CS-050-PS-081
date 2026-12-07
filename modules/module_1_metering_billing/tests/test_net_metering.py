"""Unit tests for Module 1 net-metering, capacity cap, banking & April 1 reset."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    ExportCapStatus,
    MonthlyReadingInput,
    SolarInstallationInput,
)
from modules.module_1_metering_billing import Module1MeteringBillingEngine


def _register_pair(
    engine: Module1MeteringBillingEngine,
    *,
    cid: str,
    load_kw: str,
    solar_kwp: str | None,
) -> None:
    engine.register_consumer(
        ConsumerRegistrationInput(
            consumer_id=cid,
            consumer_name=f"Consumer {cid}",
            category=ConsumerCategory.DOMESTIC,
            sanctioned_load_kw=Decimal(load_kw),
            connection_date=date(2024, 1, 1),
        )
    )
    if solar_kwp is not None:
        engine.register_solar_installation(
            SolarInstallationInput(
                installation_id=f"SOL-{cid}",
                consumer_id=cid,
                capacity_kwp=Decimal(solar_kwp),
                commissioning_date=date(2025, 4, 1),
                subsidy_eligible=True,
            )
        )


def test_surplus_banking_and_priority_drawdown(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    _register_pair(configured_engine, cid="C101", load_kw="5.0", solar_kwp="4.0")

    # Apr: Import 150, Export 250 -> Net = -100 -> Bank = 100, Billed = 0
    _, b_apr = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 4, Decimal("150"), Decimal("250"))
    )
    assert b_apr.net_units_kwh == Decimal("-100")
    assert b_apr.surplus_banked_kwh == Decimal("100")
    assert b_apr.closing_bank_kwh == Decimal("100")
    assert b_apr.net_billed_units_kwh == Decimal("0")

    # May: Import 300, Export 100 -> Net = 200 -> Draw 100, Billed = 100, Closing Bank = 0 (BR-03)
    _, b_may = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 5, Decimal("300"), Decimal("100"))
    )
    assert b_may.opening_bank_kwh == Decimal("100")
    assert b_may.bank_drawn_kwh == Decimal("100")
    assert b_may.net_billed_units_kwh == Decimal("100")
    assert b_may.closing_bank_kwh == Decimal("0")

    # Jun: Surplus 200 again -> Bank = 200
    configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 6, Decimal("100"), Decimal("300"))
    )
    # Jul: Net 150 < Bank 200 -> Draw 150, Billed = 0, Closing = 50
    _, b_jul = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C101", 2025, 7, Decimal("250"), Decimal("100"))
    )
    assert b_jul.bank_drawn_kwh == Decimal("150")
    assert b_jul.net_billed_units_kwh == Decimal("0")
    assert b_jul.closing_bank_kwh == Decimal("50")


def test_capacity_cap_forfeiture_when_solar_exceeds_load(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    _register_pair(configured_engine, cid="C201", load_kw="3.0", solar_kwp="5.0")

    # BR-05 / EC-10: Import 200, Export 350 -> Effective Export = 200, FORFEITED = 150, Net = 0, Bank = 0
    r_apr, b_apr = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C201", 2025, 4, Decimal("200"), Decimal("350"))
    )
    assert r_apr.export_cap_status == ExportCapStatus.FORFEITED
    assert r_apr.effective_export_kwh == Decimal("200")
    assert r_apr.forfeited_kwh == Decimal("150")
    assert any("FORFEITED" in n for n in r_apr.audit_notes)
    assert b_apr.net_units_kwh == Decimal("0")
    assert b_apr.closing_bank_kwh == Decimal("0")

    # C > L but Export <= Import -> no forfeiture
    r_may, b_may = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C201", 2025, 5, Decimal("300"), Decimal("250"))
    )
    assert r_may.export_cap_status == ExportCapStatus.WITHIN_CAP
    assert r_may.forfeited_kwh == Decimal("0")
    assert b_may.net_units_kwh == Decimal("50")
    assert b_may.net_billed_units_kwh == Decimal("50")


def test_net_zero_and_march_preservation_to_april_1_reset(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    _register_pair(configured_engine, cid="C301", load_kw="5.0", solar_kwp="5.0")

    # Build bank across Apr..Feb and verify Net == 0 month keeps bank unchanged
    configured_engine.process_monthly_reading(
        MonthlyReadingInput("C301", 2025, 4, Decimal("100"), Decimal("300"))  # bank = 200
    )
    _, b_may = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C301", 2025, 5, Decimal("200"), Decimal("200"))  # EC-01 net=0, bank=200
    )
    assert b_may.net_units_kwh == Decimal("0")
    assert b_may.closing_bank_kwh == Decimal("200")

    for y, m in (
        (2025, 6), (2025, 7), (2025, 8), (2025, 9), (2025, 10),
        (2025, 11), (2025, 12), (2026, 1), (2026, 2),
    ):
        configured_engine.process_monthly_reading(
            MonthlyReadingInput("C301", y, m, Decimal("200"), Decimal("200"))
        )

    # March 2026 preserves closing bank = 200 for Module 2 settlement
    _, b_mar = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C301", 2026, 3, Decimal("200"), Decimal("200"))
    )
    assert b_mar.is_march_settlement_month is True
    assert b_mar.closing_bank_kwh == Decimal("200")

    # April 2026 opens new settlement year with opening_bank_kwh strictly reset to 0 (BR-06)
    r_apr_next, b_apr_next = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C301", 2026, 4, Decimal("250"), Decimal("100"))
    )
    assert b_apr_next.opening_bank_kwh == Decimal("0")
    assert b_apr_next.bank_drawn_kwh == Decimal("0")
    assert b_apr_next.net_billed_units_kwh == Decimal("150")
    assert any("APRIL_BANK_RESET" in n for n in r_apr_next.audit_notes)


def test_nonsolar_consumer_bypasses_banking_and_cap(
    configured_engine: Module1MeteringBillingEngine,
) -> None:
    _register_pair(configured_engine, cid="C401", load_kw="3.0", solar_kwp=None)
    r, b = configured_engine.process_monthly_reading(
        MonthlyReadingInput("C401", 2025, 4, Decimal("180"), Decimal("0"))
    )
    assert r.export_cap_status == ExportCapStatus.NOT_APPLICABLE
    assert b.net_billed_units_kwh == Decimal("180")
    assert b.closing_bank_kwh == Decimal("0")

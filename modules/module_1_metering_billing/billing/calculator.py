"""Pure monthly billing assembler producing MonthlyBillRecord for Module 2."""

from __future__ import annotations

from datetime import date

from shared.config import (
    BillingPeriod,
    EngineConfig,
    compute_due_date,
    quantize_currency,
    require_resolved_policy,
)
from shared.exceptions import ValidationError
from shared.models import (
    ConsumerRecord,
    MonthlyBillRecord,
    SolarInstallationRecord,
    make_bill_id,
)
from shared.validators import validate_date_order, validate_monthly_bill_record
from modules.module_1_metering_billing.billing.electricity_duty import calculate_electricity_duty
from modules.module_1_metering_billing.billing.fixed_charge import calculate_fixed_charge
from modules.module_1_metering_billing.billing.tariff_slabs import calculate_energy_charge
from modules.module_1_metering_billing.meter_readings.manager import PreparedMeterReading
from modules.module_1_metering_billing.net_metering.manager import NetMeteringOutcome


def resolve_bill_date(
    *,
    period: BillingPeriod,
    reading_date: date | None,
    bill_date_override: date | None,
    config: EngineConfig,
) -> date:
    """Resolve bill generation date from input override or explicit configuration policy."""
    if bill_date_override is not None:
        return bill_date_override

    policy = require_resolved_policy(
        config.precision.bill_date_derivation_policy,
        "BR-11-BILL-DATE",
        "derivation of bill_date when omitted on MonthlyReadingInput",
    )
    if policy == "month_end":
        return period.month_end_date
    if policy == "next_month_first":
        nxt = period.next_period()
        return date(nxt.year, nxt.month, 1)
    if policy == "reading_date":
        if reading_date is None:
            raise ValidationError(
                f"Cannot derive bill_date from reading_date for {period.period_key}: reading_date is None.",
                code="MISSING_READING_DATE",
            )
        return reading_date
    raise ValidationError(
        f"Unsupported bill_date_derivation_policy: {policy!r}.",
        code="INVALID_POLICY",
    )


def compute_monthly_bill(
    *,
    consumer: ConsumerRecord,
    installation: SolarInstallationRecord | None,
    prepared_reading: PreparedMeterReading,
    net_metering_outcome: NetMeteringOutcome,
    config: EngineConfig,
) -> MonthlyBillRecord:
    """Assemble verified MonthlyBillRecord strictly from shared configuration and pure formulas."""
    banking = net_metering_outcome.banking_result
    fixed = calculate_fixed_charge(
        consumer=consumer,
        installation=installation,
        config=config,
        billing_year=prepared_reading.period.year,
        billing_month=prepared_reading.period.month,
    )
    energy_charge_rs = calculate_energy_charge(
        category=consumer.category,
        net_billed_units_kwh=banking.net_billed_units_kwh,
        config=config,
    )
    duty = calculate_electricity_duty(
        category=consumer.category,
        net_units_kwh=banking.net_units_kwh,
        net_billed_units_kwh=banking.net_billed_units_kwh,
        billed_energy_charge_rs=energy_charge_rs,
        config=config,
    )
    gross_bill_rs = quantize_currency(
        fixed.fixed_charge_rs + energy_charge_rs + duty.electricity_duty_rs,
        places=config.precision.currency_decimal_places,
        rounding_mode=config.precision.rounding_mode,
    )

    bill_date = resolve_bill_date(
        period=prepared_reading.period,
        reading_date=prepared_reading.reading_date,
        bill_date_override=prepared_reading.bill_date_override,
        config=config,
    )
    validate_date_order(consumer.connection_date, bill_date, "connection_date", "bill_date")
    validate_date_order(
        date(prepared_reading.period.year, prepared_reading.period.month, 1),
        bill_date,
        "billing_period_start",
        "bill_date",
    )
    due_date = compute_due_date(bill_date, config.payment.grace_period_days)

    bill = MonthlyBillRecord(
        bill_id=make_bill_id(
            consumer.consumer_id,
            prepared_reading.period.year,
            prepared_reading.period.month,
        ),
        consumer_id=consumer.consumer_id,
        reading_id=prepared_reading.reading_id,
        billing_year=prepared_reading.period.year,
        billing_month=prepared_reading.period.month,
        settlement_year=prepared_reading.period.settlement_year,
        opening_bank_kwh=banking.opening_bank_kwh,
        net_units_kwh=banking.net_units_kwh,
        bank_drawn_kwh=banking.bank_drawn_kwh,
        surplus_banked_kwh=banking.surplus_banked_kwh,
        closing_bank_kwh=banking.closing_bank_kwh,
        net_billed_units_kwh=banking.net_billed_units_kwh,
        billing_capacity_kw=fixed.billing_capacity_kw,
        fixed_charge_rs=fixed.fixed_charge_rs,
        energy_charge_rs=energy_charge_rs,
        duty_base_rs=duty.duty_base_rs,
        electricity_duty_rs=duty.electricity_duty_rs,
        gross_bill_rs=gross_bill_rs,
        bill_date=bill_date,
        due_date=due_date,
        is_march_settlement_month=prepared_reading.period.is_march_settlement,
    )
    validate_monthly_bill_record(bill, expected_grace_days=config.payment.grace_period_days)
    return bill

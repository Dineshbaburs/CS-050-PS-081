"""Strict Module 2 boundary validation helpers for incoming Module 1 and command DTOs."""

from __future__ import annotations

from datetime import date, timedelta

from shared.config import ZERO, BillingPeriod, EngineConfig, parse_iso_date
from shared.exceptions import IntegrationContractError, ValidationError
from shared.models import (
    ConsumerRecord,
    InspectionEventInput,
    MonthlyBillRecord,
    PaymentInput,
    SolarInstallationRecord,
)
from shared.validators import (
    require_non_empty_id,
    validate_consumer_record,
    validate_installation_record,
    validate_inspection_linkage,
    validate_monthly_bill_record,
    validate_payment_against_bill,
)


def validate_incoming_bill(bill: MonthlyBillRecord, config: EngineConfig) -> MonthlyBillRecord:
    """Validate an incoming Module 1 MonthlyBillRecord strictly without recalculating charges."""
    validate_monthly_bill_record(
        bill,
        expected_grace_days=config.payment.grace_period_days,
    )
    max_drawable = bill.net_units_kwh if bill.net_units_kwh > ZERO else ZERO
    if bill.bank_drawn_kwh > max_drawable:
        raise IntegrationContractError(
            f"MonthlyBillRecord '{bill.bill_id}' bank_drawn_kwh ({bill.bank_drawn_kwh}) "
            f"exceeds positive net_units_kwh ({max_drawable}).",
            code="INVALID_BANK_DRAWDOWN_INVARIANT",
        )
    return bill


def validate_incoming_march_bill(
    bill: MonthlyBillRecord,
    config: EngineConfig,
    settlement_date: date | None = None,
) -> tuple[MonthlyBillRecord, date]:
    """Validate a March MonthlyBillRecord and resolve/check settlement_date."""
    validate_incoming_bill(bill, config)
    expected_month = config.settlement.settlement_month
    if bill.billing_month != expected_month or not bill.is_march_settlement_month:
        raise IntegrationContractError(
            f"Annual settlement requires a March billing record (month {expected_month}), got {bill.billing_month}.",
            code="NON_MARCH_SETTLEMENT_BILL",
        )

    month_start = date(bill.billing_year, bill.billing_month, 1)
    month_end = BillingPeriod(bill.billing_year, bill.billing_month).month_end_date
    resolved_date = month_end if settlement_date is None else parse_iso_date(settlement_date, "settlement_date")
    if resolved_date < month_start:
        raise ValidationError(
            f"settlement_date {resolved_date.isoformat()} cannot precede March {month_start.isoformat()}.",
            code="INVALID_SETTLEMENT_DATE",
        )
    return bill, resolved_date


def validate_subsidy_inputs(
    consumer: ConsumerRecord,
    installation: SolarInstallationRecord | None,
    inspection: InspectionEventInput | None,
) -> tuple[ConsumerRecord, SolarInstallationRecord | None, InspectionEventInput | None]:
    """Validate ConsumerRecord, SolarInstallationRecord, and optional InspectionEventInput."""
    validate_consumer_record(consumer)
    if consumer.has_solar and installation is None:
        raise IntegrationContractError(
            f"Consumer '{consumer.consumer_id}' has has_solar=True but SolarInstallationRecord is missing.",
            code="MISSING_SOLAR_INSTALLATION",
        )
    if installation is None:
        if inspection is not None:
            raise IntegrationContractError(
                "InspectionEventInput supplied without a SolarInstallationRecord.",
                code="ORPHAN_INSPECTION",
            )
        return consumer, None, None

    validate_installation_record(installation, consumer)
    if inspection is not None:
        validate_inspection_linkage(inspection, consumer, installation)
    return consumer, installation, inspection


def validate_incoming_payment(
    payment: PaymentInput,
    bill: MonthlyBillRecord,
    config: EngineConfig,
) -> tuple[PaymentInput, MonthlyBillRecord]:
    """Validate PaymentInput against MonthlyBillRecord without inventing missing fields."""
    if not isinstance(payment, PaymentInput):
        raise ValidationError(
            f"Expected PaymentInput DTO, got {type(payment).__name__}.",
            code="INVALID_PAYMENT_DTO",
        )
    validate_incoming_bill(bill, config)
    validate_payment_against_bill(payment, bill)
    expected_due = bill.bill_date + timedelta(days=config.payment.grace_period_days)
    if bill.due_date != expected_due:
        raise IntegrationContractError(
            f"MonthlyBillRecord '{bill.bill_id}' due_date mismatch.",
            code="DUE_DATE_INVARIANT_FAILED",
        )
    normalized_payment_id = require_non_empty_id(payment.payment_id, "payment_id")
    if normalized_payment_id != payment.payment_id:
        from dataclasses import replace as _replace

        payment = _replace(payment, payment_id=normalized_payment_id)
    return payment, bill

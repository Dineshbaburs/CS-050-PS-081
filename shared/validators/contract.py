"""Cross-module integration contract validators (Module 1 <-> Module 2 boundary checks)."""

from __future__ import annotations

from datetime import timedelta

from shared.config.periods import get_settlement_year, parse_iso_date
from shared.config.precision import to_decimal
from shared.exceptions.errors import IntegrationContractError
from shared.models.enums import ConsumerCategory
from shared.models.inputs import InspectionEventInput, PaymentInput
from shared.models.records import (
    ConsumerRecord,
    MonthlyBillRecord,
    SolarInstallationRecord,
)
from shared.validators.primitives import (
    require_non_empty_id,
    require_non_empty_text,
    require_non_negative_decimal,
    require_positive_decimal,
    validate_billing_period,
    validate_date_order,
)


def validate_consumer_record(consumer: ConsumerRecord) -> None:
    """Validate a ConsumerRecord conforms to the agreed contract."""
    if not isinstance(consumer, ConsumerRecord):
        raise IntegrationContractError("Expected ConsumerRecord DTO.")
    require_non_empty_id(consumer.consumer_id, "consumer_id")
    require_non_empty_text(consumer.consumer_name, "consumer_name")
    if not isinstance(consumer.category, ConsumerCategory):
        raise IntegrationContractError(
            f"Invalid consumer category on record: {consumer.category!r}.",
            code="CONTRACT_INVALID_CATEGORY",
        )
    require_positive_decimal(consumer.sanctioned_load_kw, "sanctioned_load_kw")
    parse_iso_date(consumer.connection_date, "connection_date")


def validate_installation_record(
    installation: SolarInstallationRecord,
    consumer: ConsumerRecord,
) -> None:
    """Validate a SolarInstallationRecord and its consumer linkage."""
    validate_consumer_record(consumer)
    if not isinstance(installation, SolarInstallationRecord):
        raise IntegrationContractError("Expected SolarInstallationRecord DTO.")
    require_non_empty_id(installation.installation_id, "installation_id")
    cid = require_non_empty_id(installation.consumer_id, "consumer_id")
    if cid != consumer.consumer_id:
        raise IntegrationContractError(
            f"Installation consumer_id '{cid}' does not match consumer '{consumer.consumer_id}'.",
            code="CONSUMER_ID_MISMATCH",
        )
    require_positive_decimal(installation.capacity_kwp, "capacity_kwp")
    validate_date_order(
        consumer.connection_date,
        installation.commissioning_date,
        "connection_date",
        "commissioning_date",
    )


def validate_monthly_bill_record(
    bill: MonthlyBillRecord,
    *,
    expected_grace_days: int = 15,
) -> None:
    """Verify MonthlyBillRecord completeness, Decimal types, and accounting invariants."""
    if not isinstance(bill, MonthlyBillRecord):
        raise IntegrationContractError("Expected MonthlyBillRecord DTO.")

    require_non_empty_id(bill.bill_id, "bill_id")
    require_non_empty_id(bill.consumer_id, "consumer_id")
    require_non_empty_id(bill.reading_id, "reading_id")

    period = validate_billing_period(bill.billing_year, bill.billing_month)
    expected_settlement_year = get_settlement_year(period.year, period.month)
    if bill.settlement_year != expected_settlement_year:
        raise IntegrationContractError(
            f"settlement_year '{bill.settlement_year}' mismatches period {period.period_key} "
            f"(expected '{expected_settlement_year}').",
            code="SETTLEMENT_YEAR_MISMATCH",
        )
    if bill.is_march_settlement_month != period.is_march_settlement:
        raise IntegrationContractError(
            "is_march_settlement_month does not match billing_month == 3.",
            code="MARCH_FLAG_MISMATCH",
        )

    require_non_negative_decimal(bill.opening_bank_kwh, "opening_bank_kwh")
    to_decimal(bill.net_units_kwh, "net_units_kwh")
    require_non_negative_decimal(bill.bank_drawn_kwh, "bank_drawn_kwh")
    require_non_negative_decimal(bill.surplus_banked_kwh, "surplus_banked_kwh")
    require_non_negative_decimal(bill.closing_bank_kwh, "closing_bank_kwh")
    require_non_negative_decimal(bill.net_billed_units_kwh, "net_billed_units_kwh")
    require_positive_decimal(bill.billing_capacity_kw, "billing_capacity_kw")

    fixed = require_non_negative_decimal(bill.fixed_charge_rs, "fixed_charge_rs")
    energy = require_non_negative_decimal(bill.energy_charge_rs, "energy_charge_rs")
    require_non_negative_decimal(bill.duty_base_rs, "duty_base_rs")
    duty = require_non_negative_decimal(bill.electricity_duty_rs, "electricity_duty_rs")
    gross = require_non_negative_decimal(bill.gross_bill_rs, "gross_bill_rs")

    if fixed + energy + duty != gross:
        raise IntegrationContractError(
            f"MonthlyBillRecord '{bill.bill_id}' violates gross invariant: "
            f"{fixed} + {energy} + {duty} != {gross}.",
            code="BILL_SUM_INVARIANT_FAILED",
        )

    bill_dt = parse_iso_date(bill.bill_date, "bill_date")
    due_dt = parse_iso_date(bill.due_date, "due_date")
    if due_dt != bill_dt + timedelta(days=expected_grace_days):
        raise IntegrationContractError(
            f"MonthlyBillRecord '{bill.bill_id}' due_date {due_dt.isoformat()} "
            f"must equal bill_date + {expected_grace_days} days.",
            code="DUE_DATE_INVARIANT_FAILED",
        )


def validate_march_bill_for_settlement(
    bill: MonthlyBillRecord,
    *,
    expected_grace_days: int = 15,
) -> None:
    """Validate that a MonthlyBillRecord is valid and represents a March cycle for BR-06."""
    validate_monthly_bill_record(bill, expected_grace_days=expected_grace_days)
    if bill.billing_month != 3 or not bill.is_march_settlement_month:
        raise IntegrationContractError(
            f"Annual settlement requires a March billing record (month 3), got {bill.billing_month}.",
            code="NON_MARCH_SETTLEMENT_BILL",
        )


def validate_inspection_linkage(
    inspection: InspectionEventInput,
    consumer: ConsumerRecord,
    installation: SolarInstallationRecord,
) -> None:
    """Verify technical inspection belongs to the given consumer and installation."""
    validate_installation_record(installation, consumer)
    cid = require_non_empty_id(inspection.consumer_id, "inspection.consumer_id")
    iid = require_non_empty_id(inspection.installation_id, "inspection.installation_id")
    if cid != consumer.consumer_id or iid != installation.installation_id:
        raise IntegrationContractError(
            "Inspection event consumer/installation IDs do not match target installation.",
            code="INSPECTION_LINKAGE_MISMATCH",
        )
    validate_date_order(
        installation.commissioning_date,
        inspection.inspection_date,
        "commissioning_date",
        "inspection_date",
    )


def validate_payment_against_bill(payment: PaymentInput, bill: MonthlyBillRecord) -> None:
    """Verify PaymentInput links validly to MonthlyBillRecord without violating date or sign."""
    validate_monthly_bill_record(bill)
    require_non_empty_id(payment.payment_id, "payment_id")
    cid = require_non_empty_id(payment.consumer_id, "payment.consumer_id")
    bid = require_non_empty_id(payment.bill_id, "payment.bill_id")
    if cid != bill.consumer_id:
        raise IntegrationContractError(
            f"Payment consumer_id '{cid}' mismatches bill consumer_id '{bill.consumer_id}'.",
            code="PAYMENT_CONSUMER_MISMATCH",
        )
    if bid != bill.bill_id:
        raise IntegrationContractError(
            f"Payment bill_id '{bid}' mismatches bill '{bill.bill_id}'.",
            code="PAYMENT_BILL_MISMATCH",
        )
    require_non_negative_decimal(payment.amount_paid_rs, "amount_paid_rs")
    validate_date_order(bill.bill_date, payment.payment_date, "bill_date", "payment_date")

"""Payment validation, credit-offset integration, and late interest manager (BR-11, BR-12)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import ZERO_CURRENCY, EngineConfig, quantize_currency
from shared.exceptions import ChronologyError, DuplicateRecordError, ValidationError
from shared.models import (
    MonthlyBillRecord,
    PaymentAdjustmentRecord,
    PaymentInput,
    PaymentStatus,
)
from shared.validators import require_non_empty_id
from modules.module_2_settlement_subsidy.boundary_validator import (
    validate_incoming_bill,
    validate_incoming_payment,
)
from modules.module_2_settlement_subsidy.credits import PreparedBillCreditOffset
from modules.module_2_settlement_subsidy.payments.interest import calculate_late_interest
from modules.module_2_settlement_subsidy.payments.repository import PaymentsRepository


@dataclass(frozen=True)
class PreparedPaymentTransaction:
    """Validated payment adjustment paired with optional pre-commit bill credit offset."""

    adjustment: PaymentAdjustmentRecord
    pending_credit_offset: PreparedBillCreditOffset | None


class PaymentsManager:
    """Validates payment transactions, enforces duplicate guards, and links settlements."""

    def __init__(self, config: EngineConfig) -> None:
        self._config = config
        self._repo = PaymentsRepository()

    def _quantize(self, amount: Decimal) -> Decimal:
        return quantize_currency(
            amount,
            places=self._config.precision.currency_decimal_places,
            rounding_mode=self._config.precision.rounding_mode,
        )

    def create_initial_offset_adjustment(
        self,
        *,
        prepared_offset: PreparedBillCreditOffset,
        fallback_settlement_id: str | None,
    ) -> PaymentAdjustmentRecord:
        """Build initial pre-payment PaymentAdjustmentRecord after credit offset."""
        bill = validate_incoming_bill(prepared_offset.bill, self._config)
        zero = self._quantize(ZERO_CURRENCY)
        interest_base = self._quantize(bill.fixed_charge_rs + bill.energy_charge_rs)
        principal_after = prepared_offset.bill_principal_after_credit_rs
        credit_used = prepared_offset.credit_offset_rs

        if principal_after == zero and (credit_used > zero or bill.gross_bill_rs == zero):
            status = PaymentStatus.OFFSET_BY_CREDIT if credit_used > zero else PaymentStatus.UNPAID
        else:
            status = PaymentStatus.UNPAID

        settlement_link = prepared_offset.primary_settlement_id or fallback_settlement_id
        record = PaymentAdjustmentRecord(
            payment_id=None,
            bill_id=bill.bill_id,
            consumer_id=bill.consumer_id,
            settlement_year=bill.settlement_year,
            settlement_id=settlement_link,
            billing_year=bill.billing_year,
            billing_month=bill.billing_month,
            gross_bill_rs=self._quantize(bill.gross_bill_rs),
            credit_offset_applied_rs=credit_used,
            bill_principal_after_credit_rs=principal_after,
            payment_date=None,
            days_late=0,
            late_interest_base_rs=interest_base,
            late_interest_rs=zero,
            total_payable_rs=principal_after,
            amount_paid_rs=zero,
            outstanding_balance_rs=principal_after,
            payment_status=status,
        )
        return self._repo.save_or_update(record)

    def prepare_payment(
        self,
        *,
        bill: MonthlyBillRecord,
        payment: PaymentInput,
        pending_offset: PreparedBillCreditOffset | None,
        fallback_settlement_id: str | None,
    ) -> PreparedPaymentTransaction:
        """Validate payment and compute interest & final status cleanly without mutating state."""
        payment, bill = validate_incoming_payment(payment, bill, self._config)
        self._repo.ensure_payment_id_unique(payment.payment_id)

        existing = self._repo.get_by_bill_id(bill.bill_id)
        zero = self._quantize(ZERO_CURRENCY)
        if existing is not None and existing.payment_id is not None:
            can_pay_remaining = (
                existing.payment_status == PaymentStatus.PARTIALLY_PAID
                and existing.outstanding_balance_rs > zero
            )
            if not can_pay_remaining:
                raise DuplicateRecordError(
                    f"Bill '{bill.bill_id}' already has recorded payment '{existing.payment_id}'.",
                    code="DUPLICATE_BILL_PAYMENT",
                    details={"bill_id": bill.bill_id, "existing_payment_id": existing.payment_id},
                )
            if existing.payment_date is not None and payment.payment_date < existing.payment_date:
                raise ChronologyError(
                    f"Follow-up payment date {payment.payment_date.isoformat()} precedes prior "
                    f"payment date {existing.payment_date.isoformat()}.",
                    code="PAYMENT_CHRONOLOGY_ERROR",
                )

        if existing is not None:
            credit_offset = existing.credit_offset_applied_rs
            principal_after = existing.bill_principal_after_credit_rs
            settlement_link = existing.settlement_id or fallback_settlement_id
            prior_paid = self._quantize(existing.amount_paid_rs)
        else:
            assert pending_offset is not None, "pending_offset required when bill has no prior offset"
            credit_offset = pending_offset.credit_offset_rs
            principal_after = pending_offset.bill_principal_after_credit_rs
            settlement_link = pending_offset.primary_settlement_id or fallback_settlement_id
            prior_paid = zero

        interest_res = calculate_late_interest(
            bill=bill,
            payment_date=payment.payment_date,
            config=self._config,
        )
        effective_interest = (
            self._quantize(max(existing.late_interest_rs, interest_res.late_interest_rs))
            if existing is not None
            else interest_res.late_interest_rs
        )
        effective_days_late = (
            max(existing.days_late, interest_res.days_late)
            if existing is not None
            else interest_res.days_late
        )
        effective_is_late = (
            (existing.days_late > 0 or interest_res.is_late)
            if existing is not None
            else interest_res.is_late
        )

        # EC-12: credit notes offset principal ONLY, never late_interest_rs.
        total_payable = self._quantize(principal_after + effective_interest)
        remaining_payable = self._quantize(total_payable - prior_paid)
        paid = self._quantize(payment.amount_paid_rs)

        if paid <= zero:
            raise ValidationError(
                f"Cash payment amount must be > 0, got {paid} for bill '{bill.bill_id}'.",
                code="NON_POSITIVE_PAYMENT",
                details={"bill_id": bill.bill_id, "amount_paid": str(paid)},
            )

        if (
            existing is not None
            and existing.payment_status == PaymentStatus.OFFSET_BY_CREDIT
            and total_payable == zero
            and paid > zero
        ):
            raise DuplicateRecordError(
                f"Bill '{bill.bill_id}' is already fully settled by credit note (total payable Rs 0.00).",
                code="BILL_ALREADY_SETTLED_BY_CREDIT",
                details={"bill_id": bill.bill_id},
            )

        if paid > remaining_payable:
            raise ValidationError(
                f"Payment amount {paid} exceeds total payable {total_payable} "
                f"(remaining {remaining_payable}) for bill '{bill.bill_id}'.",
                code="PAYMENT_EXCEEDS_PAYABLE",
                details={
                    "bill_id": bill.bill_id,
                    "amount_paid": str(paid),
                    "total_payable": str(total_payable),
                    "remaining_payable": str(remaining_payable),
                },
            )

        cumulative_paid = self._quantize(prior_paid + paid)
        outstanding = self._quantize(total_payable - cumulative_paid)
        if outstanding > zero:
            status = PaymentStatus.PARTIALLY_PAID if cumulative_paid > zero else PaymentStatus.UNPAID
        else:
            if effective_is_late:
                status = PaymentStatus.PAID_LATE
            elif principal_after == zero and credit_offset > zero:
                status = PaymentStatus.OFFSET_BY_CREDIT
            else:
                status = PaymentStatus.PAID_ON_TIME

        adjustment = PaymentAdjustmentRecord(
            payment_id=payment.payment_id,
            bill_id=bill.bill_id,
            consumer_id=bill.consumer_id,
            settlement_year=bill.settlement_year,
            settlement_id=settlement_link,
            billing_year=bill.billing_year,
            billing_month=bill.billing_month,
            gross_bill_rs=self._quantize(bill.gross_bill_rs),
            credit_offset_applied_rs=credit_offset,
            bill_principal_after_credit_rs=principal_after,
            payment_date=payment.payment_date,
            days_late=effective_days_late,
            late_interest_base_rs=interest_res.late_interest_base_rs,
            late_interest_rs=effective_interest,
            total_payable_rs=total_payable,
            amount_paid_rs=cumulative_paid,
            outstanding_balance_rs=outstanding,
            payment_status=status,
        )
        return PreparedPaymentTransaction(
            adjustment=adjustment,
            pending_credit_offset=None if existing is not None else pending_offset,
        )

    def commit_payment(self, prepared: PreparedPaymentTransaction) -> PaymentAdjustmentRecord:
        """Persist a prepared PaymentAdjustmentRecord."""
        return self._repo.save_or_update(prepared.adjustment)

    def get_by_bill_id(self, bill_id: str) -> PaymentAdjustmentRecord | None:
        return self._repo.get_by_bill_id(bill_id)

    def get_history(self, consumer_id: str) -> tuple[PaymentAdjustmentRecord, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.history(cid)

"""Canonical domain status and category Enums shared across CS-050 PS-081."""

from __future__ import annotations

from enum import Enum


class ConsumerCategory(str, Enum):
    """Electricity tariff category defined in PS-081."""

    DOMESTIC = "domestic"
    COMMERCIAL = "commercial"


class ReadingValidationStatus(str, Enum):
    """Validation outcome for a monthly bidirectional meter reading (BR-10)."""

    ACCEPTED = "ACCEPTED"
    REJECTED_IMPLAUSIBLE = "REJECTED_IMPLAUSIBLE"
    ESTIMATED = "ESTIMATED"
    INVALID_INPUT = "INVALID_INPUT"


class ExportCapStatus(str, Enum):
    """Solar capacity cap evaluation status (BR-05)."""

    WITHIN_CAP = "WITHIN_CAP"
    FORFEITED = "FORFEITED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class InspectionResult(str, Enum):
    """Technical inspection outcomes for capital subsidy eligibility (BR-09)."""

    PASS = "PASS"
    FAIL = "FAIL"
    PENDING = "PENDING"


class SubsidyStatus(str, Enum):
    """Lifecycle states of a solar installation subsidy application (BR-08, BR-09)."""

    ELIGIBLE_PENDING_INSPECTION = "ELIGIBLE_PENDING_INSPECTION"
    APPROVED_SCHEDULED = "APPROVED_SCHEDULED"
    DISBURSED = "DISBURSED"
    LAPSED = "LAPSED"
    REFILED_WITH_PENALTY = "REFILED_WITH_PENALTY"
    REJECTED = "REJECTED"
    INELIGIBLE_COMMERCIAL = "INELIGIBLE_COMMERCIAL"
    INELIGIBLE_NO_SOLAR = "INELIGIBLE_NO_SOLAR"
    INELIGIBLE_FLAG = "INELIGIBLE_FLAG"
    PRIOR_YEAR_PENDING_RATE = "PRIOR_YEAR_PENDING_RATE"


class PaymentStatus(str, Enum):
    """Billing settlement and payment statuses (BR-11, BR-12)."""

    UNPAID = "UNPAID"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    OFFSET_BY_CREDIT = "OFFSET_BY_CREDIT"
    PAID_ON_TIME = "PAID_ON_TIME"
    PAID_LATE = "PAID_LATE"

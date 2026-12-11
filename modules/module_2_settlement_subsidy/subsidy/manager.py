"""Central subsidy lifecycle manager (BR-08, BR-09, EC-03, EC-04, EC-05, EC-14)."""

from __future__ import annotations

from decimal import Decimal

from shared.config import ZERO, ZERO_CURRENCY, EngineConfig, quantize_currency
from shared.exceptions import ChronologyError, DuplicateRecordError
from shared.models import (
    ConsumerRecord,
    InspectionEventInput,
    InspectionResult,
    SolarInstallationRecord,
    SubsidyRecord,
    SubsidyStatus,
    make_subsidy_id,
)
from shared.validators import require_non_empty_id
from modules.module_2_settlement_subsidy.boundary_validator import validate_subsidy_inputs
from modules.module_2_settlement_subsidy.subsidy.calculator import calculate_base_subsidy
from modules.module_2_settlement_subsidy.subsidy.eligibility import evaluate_subsidy_eligibility
from modules.module_2_settlement_subsidy.subsidy.inspection import evaluate_inspection_outcome
from modules.module_2_settlement_subsidy.subsidy.repository import SubsidyRepository

_FINAL_APPROVED_STATUSES = {
    SubsidyStatus.APPROVED_SCHEDULED,
    SubsidyStatus.REFILED_WITH_PENALTY,
    SubsidyStatus.DISBURSED,
}


class SubsidyManager:
    """Evaluates eligibility, computes tiered subsidies, tracks inspections & tranche schedules."""

    def __init__(
        self,
        config: EngineConfig,
        *,
        scheme_effective_year: int | None = None,
    ) -> None:
        from .eligibility import validate_scheme_effective_year

        validate_scheme_effective_year(scheme_effective_year, config)
        self._config = config
        self._scheme_effective_year = scheme_effective_year
        self._repo = SubsidyRepository()

    def _zero_rs(self) -> Decimal:
        return quantize_currency(
            ZERO_CURRENCY,
            places=self._config.precision.currency_decimal_places,
            rounding_mode=self._config.precision.rounding_mode,
        )

    def evaluate_subsidy(
        self,
        consumer: ConsumerRecord,
        installation: SolarInstallationRecord | None,
        inspection: InspectionEventInput | None = None,
    ) -> SubsidyRecord:
        """Evaluate subsidy application and persist immutable SubsidyRecord snapshot."""
        consumer, installation, inspection = validate_subsidy_inputs(consumer, installation, inspection)
        zero = self._zero_rs()

        eligibility = evaluate_subsidy_eligibility(
            consumer=consumer,
            installation=installation,
            config=self._config,
            scheme_effective_year=self._scheme_effective_year,
        )

        # Non-solar consumer path (no SolarInstallationRecord; excluded at Rs 0.00).
        if installation is None:
            record = SubsidyRecord(
                subsidy_id=make_subsidy_id(consumer.consumer_id, "NONE"),
                consumer_id=consumer.consumer_id,
                installation_id="NONE",
                capacity_kwp=ZERO,
                base_subsidy_rs=zero,
                commissioning_date=consumer.connection_date,
                inspection_date=None,
                inspection_result=InspectionResult.PENDING,
                days_to_inspection=None,
                is_lapsed=False,
                penalty_deduction_rs=zero,
                final_subsidy_rs=zero,
                scheduled_disbursement_date=None,
                status=eligibility.rejection_status or SubsidyStatus.INELIGIBLE_NO_SOLAR,
                inspection_history=(),
            )
            return self._repo.save(record, has_installation=False)

        existing = self._repo.get_optional_by_installation(installation.installation_id)
        prior_history = existing.inspection_history if existing is not None else ()

        if existing is not None:
            if existing.status in _FINAL_APPROVED_STATUSES and inspection is not None:
                raise DuplicateRecordError(
                    f"Subsidy already approved for installation '{installation.installation_id}'.",
                    code="DUPLICATE_SUBSIDY_APPROVAL",
                    details={"installation_id": installation.installation_id},
                )
            if inspection is None and prior_history:
                raise DuplicateRecordError(
                    f"Installation '{installation.installation_id}' already has inspection events; "
                    "cannot revert to empty inspection.",
                    code="INVALID_SUBSIDY_REGRESSION",
                )
            if inspection is not None and inspection in prior_history:
                raise DuplicateRecordError(
                    f"Duplicate inspection event submitted for installation '{installation.installation_id}'.",
                    code="DUPLICATE_INSPECTION_EVENT",
                )
            if (
                inspection is not None
                and existing.inspection_date is not None
                and inspection.inspection_date < existing.inspection_date
            ):
                raise ChronologyError(
                    f"Inspection date {inspection.inspection_date.isoformat()} precedes prior inspection "
                    f"{existing.inspection_date.isoformat()}.",
                    code="INSPECTION_CHRONOLOGY_ERROR",
                )

        updated_history = (*prior_history, inspection) if inspection is not None else prior_history
        days_insp = (
            (inspection.inspection_date - installation.commissioning_date).days
            if inspection is not None
            else (existing.days_to_inspection if existing is not None else None)
        )
        was_lapsed = existing.is_lapsed if existing is not None else False
        is_lapsed_meta = was_lapsed or (
            days_insp is not None and days_insp > self._config.subsidy.inspection_window_days
        )

        # Statutory/policy exclusions return Rs 0.00 cleanly while retaining inspection metadata.
        if not eligibility.is_eligible_for_current_scheme:
            record = SubsidyRecord(
                subsidy_id=make_subsidy_id(consumer.consumer_id, installation.installation_id),
                consumer_id=consumer.consumer_id,
                installation_id=installation.installation_id,
                capacity_kwp=installation.capacity_kwp,
                base_subsidy_rs=zero,
                commissioning_date=installation.commissioning_date,
                inspection_date=inspection.inspection_date if inspection is not None else None,
                inspection_result=(
                    inspection.result if inspection is not None else InspectionResult.PENDING
                ),
                days_to_inspection=days_insp,
                is_lapsed=is_lapsed_meta,
                penalty_deduction_rs=zero,
                final_subsidy_rs=zero,
                scheduled_disbursement_date=None,
                status=eligibility.rejection_status or SubsidyStatus.INELIGIBLE_FLAG,
                inspection_history=updated_history,
            )
            return self._repo.save(record, has_installation=True)

        base_subsidy = calculate_base_subsidy(installation.capacity_kwp, self._config)
        outcome = evaluate_inspection_outcome(
            commissioning_date=installation.commissioning_date,
            base_subsidy_rs=base_subsidy,
            inspection=inspection,
            was_previously_lapsed=was_lapsed,
            config=self._config,
        )
        record = SubsidyRecord(
            subsidy_id=make_subsidy_id(consumer.consumer_id, installation.installation_id),
            consumer_id=consumer.consumer_id,
            installation_id=installation.installation_id,
            capacity_kwp=installation.capacity_kwp,
            base_subsidy_rs=base_subsidy,
            commissioning_date=installation.commissioning_date,
            inspection_date=outcome.inspection_date,
            inspection_result=outcome.inspection_result,
            days_to_inspection=outcome.days_to_inspection,
            is_lapsed=outcome.is_lapsed,
            penalty_deduction_rs=outcome.penalty_deduction_rs,
            final_subsidy_rs=outcome.final_subsidy_rs,
            scheduled_disbursement_date=outcome.scheduled_disbursement_date,
            status=outcome.status,
            inspection_history=updated_history,
        )
        return self._repo.save(record, has_installation=True)

    def get_by_installation(self, installation_id: str) -> SubsidyRecord:
        iid = require_non_empty_id(installation_id, "installation_id")
        return self._repo.get_by_installation(iid)

    def get_by_consumer(self, consumer_id: str) -> tuple[SubsidyRecord, ...]:
        cid = require_non_empty_id(consumer_id, "consumer_id")
        return self._repo.get_by_consumer(cid)

"""Subsidy eligibility verification rules for Module 2 (BR-08, EC-05, EC-14)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from shared.config import EngineConfig, require_resolved_policy
from shared.exceptions import ValidationError
from shared.models import ConsumerCategory, ConsumerRecord, SolarInstallationRecord, SubsidyStatus


@dataclass(frozen=True)
class SubsidyEligibilityResult:
    """Outcome of statutory and policy-level subsidy eligibility screening."""

    is_eligible_for_current_scheme: bool
    use_current_tier_formula: bool
    rejection_status: SubsidyStatus | None = None
    reason: str = ""


def _is_prior_to_scheme_start(
    commissioning_date: date,
    config: EngineConfig,
    scheme_effective_year: int | None,
) -> bool:
    eff_month = config.subsidy.scheme_effective_month
    eff_day = config.subsidy.scheme_effective_day
    if scheme_effective_year is not None:
        return commissioning_date < date(scheme_effective_year, eff_month, eff_day)
    return (commissioning_date.month, commissioning_date.day) < (eff_month, eff_day)


def evaluate_subsidy_eligibility(
    *,
    consumer: ConsumerRecord,
    installation: SolarInstallationRecord | None,
    config: EngineConfig,
    scheme_effective_year: int | None = None,
) -> SubsidyEligibilityResult:
    """Evaluate BR-08 / EC-05 / EC-14 eligibility rules without mutating state."""
    if installation is None:
        return SubsidyEligibilityResult(
            is_eligible_for_current_scheme=False,
            use_current_tier_formula=False,
            rejection_status=SubsidyStatus.INELIGIBLE_NO_SOLAR,
            reason="Consumer has no registered solar installation.",
        )

    if consumer.category == ConsumerCategory.COMMERCIAL:
        return SubsidyEligibilityResult(
            is_eligible_for_current_scheme=False,
            use_current_tier_formula=False,
            rejection_status=SubsidyStatus.INELIGIBLE_COMMERCIAL,
            reason="Commercial consumers are excluded from residential capital subsidy (BR-08).",
        )

    if not installation.subsidy_eligible:
        require_flag = require_resolved_policy(
            config.subsidy.require_eligible_flag,
            "UQ-10",
            "precedence of SolarInstallationRecord.subsidy_eligible=False for domestic installations",
        )
        if require_flag:
            return SubsidyEligibilityResult(
                is_eligible_for_current_scheme=False,
                use_current_tier_formula=False,
                rejection_status=SubsidyStatus.INELIGIBLE_FLAG,
                reason="Installation marked subsidy_eligible=False.",
            )

    if _is_prior_to_scheme_start(installation.commissioning_date, config, scheme_effective_year):
        policy = require_resolved_policy(
            config.subsidy.prior_year_subsidy_policy,
            "EC-05",
            "prior-year subsidy rate/schedule for installations commissioned before 1 April",
        )
        if policy in {"pending_manual_rate", "zero"}:
            return SubsidyEligibilityResult(
                is_eligible_for_current_scheme=False,
                use_current_tier_formula=False,
                rejection_status=SubsidyStatus.PRIOR_YEAR_PENDING_RATE,
                reason="Commissioned prior to 1 April; awaiting configured prior-year schedule (EC-05).",
            )
        if policy == "same_as_current":
            return SubsidyEligibilityResult(
                is_eligible_for_current_scheme=True,
                use_current_tier_formula=True,
                reason="Configured to evaluate prior-year commissioning under current tier table.",
            )
        raise ValidationError(
            f"Unsupported prior_year_subsidy_policy: {policy!r}.",
            code="INVALID_POLICY",
        )

    return SubsidyEligibilityResult(
        is_eligible_for_current_scheme=True,
        use_current_tier_formula=True,
        reason="Domestic solar installation meets BR-08 statutory eligibility.",
    )

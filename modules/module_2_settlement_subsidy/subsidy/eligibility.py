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


def validate_scheme_effective_year(
    scheme_effective_year: int | None,
    config: EngineConfig,
) -> date | None:
    """Validate optional scheme_effective_year and return its concrete cutoff date."""
    if scheme_effective_year is None:
        return None
    from shared.exceptions import ConfigurationError

    if isinstance(scheme_effective_year, bool) or not isinstance(
        scheme_effective_year, int
    ) or not (2000 <= scheme_effective_year <= 2099):
        raise ConfigurationError(
            "scheme_effective_year must be an integer between 2000 and 2099 "
            f"(got {scheme_effective_year!r}).",
            code="INVALID_SCHEME_EFFECTIVE_YEAR",
        )
    eff_month = config.subsidy.scheme_effective_month
    eff_day = config.subsidy.scheme_effective_day
    try:
        return date(scheme_effective_year, eff_month, eff_day)
    except ValueError as exc:
        raise ConfigurationError(
            f"Configured scheme cutoff date {scheme_effective_year}-{eff_month:02d}-{eff_day:02d} "
            "is not a valid calendar date.",
            code="INVALID_SCHEME_EFFECTIVE_YEAR",
        ) from exc


_DEFAULT_INITIAL_SCHEME_YEAR = 2025


def _is_prior_to_scheme_start(
    commissioning_date: date,
    config: EngineConfig,
    scheme_effective_year: int | None,
) -> bool:
    cutoff_date = validate_scheme_effective_year(scheme_effective_year, config)
    if cutoff_date is not None:
        return commissioning_date < cutoff_date
    eff_month = config.subsidy.scheme_effective_month
    eff_day = config.subsidy.scheme_effective_day
    try:
        default_cutoff = date(_DEFAULT_INITIAL_SCHEME_YEAR, eff_month, eff_day)
    except ValueError:
        default_cutoff = date(_DEFAULT_INITIAL_SCHEME_YEAR, 3, 1)
    return commissioning_date < default_cutoff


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

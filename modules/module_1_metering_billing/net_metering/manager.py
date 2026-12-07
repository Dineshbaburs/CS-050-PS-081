"""Energy bank state manager tracking per-consumer balances across billing cycles."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import ZERO, BillingPeriod, EngineConfig
from shared.models import ConsumerRecord, SolarInstallationRecord
from modules.module_1_metering_billing.meter_readings.manager import PreparedMeterReading
from modules.module_1_metering_billing.net_metering.banking import (
    BankingComputationResult,
    compute_net_and_bank_movement,
)
from modules.module_1_metering_billing.net_metering.capacity_cap import (
    CapacityCapResult,
    evaluate_capacity_cap,
)


@dataclass(frozen=True)
class NetMeteringOutcome:
    """Combined output of capacity cap evaluation and energy banking for a month."""

    cap_result: CapacityCapResult
    banking_result: BankingComputationResult


class NetMeteringManager:
    """Coordinates capacity-cap forfeiture and running energy bank state per consumer."""

    def __init__(self, config: EngineConfig) -> None:
        self._config = config
        self._balances: dict[str, tuple[BillingPeriod, Decimal]] = {}

    def get_current_balance(self, consumer_id: str) -> Decimal:
        state = self._balances.get(consumer_id)
        return ZERO if state is None else state[1]

    def evaluate_month(
        self,
        *,
        consumer: ConsumerRecord,
        installation: SolarInstallationRecord | None,
        prepared_reading: PreparedMeterReading,
    ) -> NetMeteringOutcome:
        """Evaluate capacity cap & bank balance movement WITHOUT mutating state until commit."""
        cap = evaluate_capacity_cap(
            consumer=consumer,
            installation=installation,
            billing_year=prepared_reading.period.year,
            billing_month=prepared_reading.period.month,
            validated_import_kwh=prepared_reading.validated_import_kwh,
            validated_export_kwh=prepared_reading.validated_export_kwh,
            validation_status=prepared_reading.validation_status,
            config=self._config,
        )

        prev_state = self._balances.get(consumer.consumer_id)
        prev_period = None if prev_state is None else prev_state[0]
        prev_balance = ZERO if prev_state is None else prev_state[1]

        banking = compute_net_and_bank_movement(
            validated_import_kwh=prepared_reading.validated_import_kwh,
            effective_export_kwh=cap.effective_export_kwh,
            previous_period=prev_period,
            current_period=prepared_reading.period,
            previous_closing_bank_kwh=prev_balance,
            has_solar=installation is not None,
        )
        return NetMeteringOutcome(cap_result=cap, banking_result=banking)

    def commit_balance(
        self,
        consumer_id: str,
        period: BillingPeriod,
        closing_bank_kwh: Decimal,
    ) -> None:
        """Persist updated closing energy bank balance after billing validation passes."""
        self._balances[consumer_id] = (period, closing_bank_kwh)

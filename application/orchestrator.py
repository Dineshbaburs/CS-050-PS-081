"""Integrated end-to-end orchestrator connecting Module 1 and Module 2 via shared contracts."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from shared.config import BillingPeriod, EngineConfig, load_engine_config
from shared.exceptions import EntityNotFoundError, SolarEngineError
from shared.interfaces import MeteringBillingProtocol, SettlementSubsidyProtocol
from shared.models import (
    AnnualSettlementRecord,
    ConsumerRecord,
    MonthlyConsumerLedger,
    PaymentInput,
    SolarInstallationRecord,
    SubsidyRecord,
)
from shared.validators import require_non_empty_id, validate_billing_period
from application.command_parser import BatchErrorRecord, LedgerQuery, ParsedBatchInput
from modules.module_1_metering_billing import Module1MeteringBillingEngine
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine


@dataclass(frozen=True)
class BatchExecutionResult:
    """Complete integrated execution outputs, ledgers, reports, and explicit error audit trail."""

    consumers: dict[str, ConsumerRecord]
    installations: dict[str, SolarInstallationRecord]
    ledgers: dict[tuple[str, int, int], MonthlyConsumerLedger]
    settlements: tuple[AnnualSettlementRecord, ...]
    subsidies: dict[str, SubsidyRecord]
    missing_periods_by_consumer: dict[str, tuple[BillingPeriod, ...]]
    audit_events: tuple[str, ...]
    errors: tuple[BatchErrorRecord, ...]
    ledger_queries: tuple[LedgerQuery, ...] = ()

    def get_ledger(
        self, consumer_id: str, billing_year: int, billing_month: int
    ) -> MonthlyConsumerLedger:
        """Fetch consolidated MonthlyConsumerLedger for any consumer and billing month."""
        cid = require_non_empty_id(consumer_id, "consumer_id")
        period = validate_billing_period(billing_year, billing_month)
        key = (cid, period.year, period.month)
        if key not in self.ledgers:
            raise EntityNotFoundError(
                f"No consolidated ledger recorded for consumer '{cid}' in {period.period_key}.",
                code="LEDGER_NOT_FOUND",
                details={"consumer_id": cid, "period": period.period_key},
            )
        return self.ledgers[key]


class SolarApplicationRunner:
    """Single workflow coordinator routing Module 1 DTOs cleanly into Module 2."""

    def __init__(
        self,
        config: EngineConfig | None = None,
        *,
        scheme_effective_year: int | None = None,
    ) -> None:
        self._config = config if config is not None else load_engine_config()
        self.module1: MeteringBillingProtocol = Module1MeteringBillingEngine(config=self._config)
        self.module2: SettlementSubsidyProtocol = Module2SettlementSubsidyEngine(
            config=self._config,
            scheme_effective_year=scheme_effective_year,
        )

    @property
    def config(self) -> EngineConfig:
        return self._config

    def run_batch(self, parsed: ParsedBatchInput) -> BatchExecutionResult:
        """Execute validated batch sequentially across Module 1 -> shared -> Module 2."""
        errors: list[BatchErrorRecord] = list(parsed.parse_errors)
        consumers: dict[str, ConsumerRecord] = {}
        installations: dict[str, SolarInstallationRecord] = {}
        ledgers: dict[tuple[str, int, int], MonthlyConsumerLedger] = {}
        settlements: list[AnnualSettlementRecord] = []
        subsidies: dict[str, SubsidyRecord] = {}
        app_audit_events: list[str] = []

        # Preserve failed parser items inside audit trail so nothing disappears silently.
        for err in parsed.parse_errors:
            app_audit_events.append(f"ERROR [{err.stage}] ({err.record_ref}): {err.message}")

        # Stage 1a: Register consumers in Module 1.
        for item in parsed.consumers:
            try:
                rec = self.module1.register_consumer(item)
                consumers[rec.consumer_id] = rec
            except SolarEngineError as exc:
                errors.append(
                    BatchErrorRecord("module_1:consumer", item.consumer_id, type(exc).__name__, exc.code, str(exc))
                )
                app_audit_events.append(f"ERROR [module_1:consumer] ({item.consumer_id}): {exc}")

        # Stage 1b: Link rooftop solar installations in Module 1 and refresh consumer.has_solar state.
        for inst_in in parsed.installations:
            try:
                inst_rec = self.module1.register_solar_installation(inst_in)
                installations[inst_rec.consumer_id] = inst_rec
                consumers[inst_rec.consumer_id] = self.module1.get_consumer(inst_rec.consumer_id)
            except SolarEngineError as exc:
                errors.append(
                    BatchErrorRecord(
                        "module_1:installation",
                        inst_in.installation_id,
                        type(exc).__name__,
                        exc.code,
                        str(exc),
                    )
                )
                app_audit_events.append(f"ERROR [module_1:installation] ({inst_in.installation_id}): {exc}")

        # Stage 2: Evaluate capital subsidy eligibility & chronological inspection events in Module 2.
        inspections_by_inst: dict[str, list] = defaultdict(list)
        unmatched_inspections = []
        registered_inst_by_id = {inst.installation_id: inst for inst in installations.values()}

        for insp in sorted(parsed.inspections, key=lambda e: e.inspection_date):
            iid = insp.installation_id.strip()
            if iid in registered_inst_by_id:
                inspections_by_inst[iid].append(insp)
            else:
                unmatched_inspections.append(insp)

        for insp in unmatched_inspections:
            msg = (
                f"Orphan inspection event for unregistered installation '{insp.installation_id}' "
                f"(consumer '{insp.consumer_id}')."
            )
            errors.append(
                BatchErrorRecord("module_2:subsidy", insp.installation_id, "EntityNotFoundError", "ORPHAN_INSPECTION", msg)
            )
            app_audit_events.append(f"ERROR [module_2:subsidy] ({insp.installation_id}): {msg}")

        for cid, consumer in consumers.items():
            inst = installations.get(cid)
            if inst is None:
                # Non-solar consumer (e.g., 5 grid-only accounts) cleanly evaluated at Rs 0.00.
                try:
                    sub = self.module2.evaluate_subsidy(consumer, None, None)
                    subsidies[sub.subsidy_id] = sub
                except SolarEngineError as exc:
                    errors.append(BatchErrorRecord("module_2:subsidy", cid, type(exc).__name__, exc.code, str(exc)))
                    app_audit_events.append(f"ERROR [module_2:subsidy] ({cid}): {exc}")
                continue

            events = inspections_by_inst.get(inst.installation_id, [])
            if not events:
                try:
                    sub = self.module2.evaluate_subsidy(consumer, inst, None)
                    subsidies[sub.subsidy_id] = sub
                except SolarEngineError as exc:
                    errors.append(
                        BatchErrorRecord("module_2:subsidy", inst.installation_id, type(exc).__name__, exc.code, str(exc))
                    )
                    app_audit_events.append(f"ERROR [module_2:subsidy] ({inst.installation_id}): {exc}")
            else:
                for insp in events:
                    try:
                        sub = self.module2.evaluate_subsidy(consumer, inst, insp)
                        subsidies[sub.subsidy_id] = sub
                    except SolarEngineError as exc:
                        errors.append(
                            BatchErrorRecord(
                                "module_2:subsidy", inst.installation_id, type(exc).__name__, exc.code, str(exc)
                            )
                        )
                        app_audit_events.append(f"ERROR [module_2:subsidy] ({inst.installation_id}): {exc}")

        # Index payments by stripped bill_id while preserving order to detect duplicates & orphans cleanly.
        payments_by_bill: dict[str, list[PaymentInput]] = defaultdict(list)
        for pay in sorted(parsed.payments, key=lambda p: (p.payment_date, p.payment_id)):
            payments_by_bill[pay.bill_id.strip()].append(pay)

        # Stage 3: Chronological period-by-period execution:
        # Month readings -> MonthlyBillRecord -> Credit Offset -> Payment -> (March) Annual Settlement.
        periods_grouped: dict[tuple[int, int], list] = defaultdict(list)
        for reading_in in sorted(
            parsed.readings,
            key=lambda r: (r.billing_year, r.billing_month, r.consumer_id),
        ):
            periods_grouped[(reading_in.billing_year, reading_in.billing_month)].append(reading_in)

        for (year, month) in sorted(periods_grouped):
            march_bills = []
            for reading_in in periods_grouped[(year, month)]:
                ref = f"{reading_in.consumer_id}:{year:04d}-{month:02d}"
                try:
                    val_reading, bill = self.module1.process_monthly_reading(reading_in)
                except SolarEngineError as exc:
                    errors.append(
                        BatchErrorRecord("module_1:reading_billing", ref, type(exc).__name__, exc.code, str(exc))
                    )
                    app_audit_events.append(f"ERROR [module_1:reading_billing] ({ref}): {exc}")
                    continue

                consumer = self.module1.get_consumer(bill.consumer_id)
                inst = self.module1.get_installation(bill.consumer_id)

                try:
                    adjustment, credit_state = self.module2.apply_bill_credit_offset(bill)
                except SolarEngineError as exc:
                    errors.append(
                        BatchErrorRecord("module_2:credit_offset", bill.bill_id, type(exc).__name__, exc.code, str(exc))
                    )
                    app_audit_events.append(f"ERROR [module_2:credit_offset] ({bill.bill_id}): {exc}")
                    continue

                for pay_in in payments_by_bill.pop(bill.bill_id, []):
                    try:
                        adjustment = self.module2.record_payment(bill, pay_in)
                    except SolarEngineError as exc:
                        errors.append(
                            BatchErrorRecord("module_2:payment", pay_in.payment_id, type(exc).__name__, exc.code, str(exc))
                        )
                        app_audit_events.append(f"ERROR [module_2:payment] ({pay_in.payment_id}): {exc}")

                ledger = MonthlyConsumerLedger(
                    consumer=consumer,
                    installation=inst,
                    reading=val_reading,
                    bill=bill,
                    payment_adjustment=adjustment,
                    credit_state=credit_state,
                )
                ledgers[(bill.consumer_id, bill.billing_year, bill.billing_month)] = ledger
                if bill.is_march_settlement_month:
                    march_bills.append(bill)

            # March annual settlement executes AFTER March bills/offsets/payments lock pre-settlement state.
            for march_bill in march_bills:
                try:
                    settlement = self.module2.process_march_settlement(march_bill)
                    settlements.append(settlement)
                except SolarEngineError as exc:
                    errors.append(
                        BatchErrorRecord(
                            "module_2:annual_settlement",
                            march_bill.bill_id,
                            type(exc).__name__,
                            exc.code,
                            str(exc),
                        )
                    )
                    app_audit_events.append(f"ERROR [module_2:annual_settlement] ({march_bill.bill_id}): {exc}")

        # Stage 4: Flag any remaining orphan payments whose bill was never generated.
        for orphan_bill_id, orphan_list in payments_by_bill.items():
            for pay_in in orphan_list:
                msg = (
                    f"Orphan payment '{pay_in.payment_id}' for consumer '{pay_in.consumer_id}' "
                    f"references missing or unbilled bill_id '{orphan_bill_id}'."
                )
                errors.append(
                    BatchErrorRecord("module_2:payment", pay_in.payment_id, "EntityNotFoundError", "ORPHAN_PAYMENT", msg)
                )
                app_audit_events.append(f"ERROR [module_2:payment] ({pay_in.payment_id}): {msg}")

        # Stage 5: Detect missing readings against explicit expected_periods (if supplied).
        missing_by_consumer: dict[str, tuple[BillingPeriod, ...]] = {}
        if parsed.expected_periods:
            for cid in consumers:
                missing = self.module1.detect_missing_readings(cid, parsed.expected_periods)
                if missing:
                    missing_by_consumer[cid] = missing
                    period_list = ", ".join(p.period_key for p in missing)
                    msg = f"Consumer '{cid}' is missing expected monthly reading(s): {period_list}."
                    errors.append(
                        BatchErrorRecord("module_1:missing_readings", cid, "ValidationError", "MISSING_MONTHLY_READING", msg)
                    )
                    app_audit_events.append(f"ERROR [module_1:missing_readings] ({cid}): {msg}")

        combined_audit = (*self.module1.get_audit_events(), *app_audit_events)
        return BatchExecutionResult(
            consumers=consumers,
            installations=installations,
            ledgers=ledgers,
            settlements=tuple(settlements),
            subsidies=subsidies,
            missing_periods_by_consumer=missing_by_consumer,
            audit_events=combined_audit,
            errors=tuple(errors),
            ledger_queries=parsed.ledger_queries,
        )

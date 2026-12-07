"""In-memory credit tranche and chronological CreditLedgerState repository (BR-06, BR-12)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import ZERO_CURRENCY
from shared.exceptions import DuplicateRecordError
from shared.models import CreditLedgerState


@dataclass(frozen=True)
class CreditTranche:
    """Remaining non-cash credit balance originating from a specific AnnualSettlementRecord."""

    settlement_id: str
    origin_settlement_year: str
    origin_start_year: int
    remaining_rs: Decimal


class CreditsRepository:
    """Stores non-cash credit tranches, per-bill offset markers, and monthly ledger snapshots."""

    def __init__(self) -> None:
        self._tranches_by_consumer: dict[str, list[CreditTranche]] = {}
        self._history_by_consumer: dict[str, list[CreditLedgerState]] = {}
        self._offset_bill_ids: set[str] = set()

    def ensure_bill_not_offset(self, bill_id: str) -> None:
        """Raise DuplicateRecordError if credit offset has already run for bill_id."""
        if bill_id in self._offset_bill_ids:
            raise DuplicateRecordError(
                f"Credit offset has already been evaluated for bill '{bill_id}'.",
                code="DUPLICATE_CREDIT_OFFSET",
                details={"bill_id": bill_id},
            )

    def has_bill_offset(self, bill_id: str) -> bool:
        """Return True if apply_bill_credit_offset has already executed for bill_id."""
        return bill_id in self._offset_bill_ids

    def get_tranches(self, consumer_id: str) -> tuple[CreditTranche, ...]:
        """Return remaining active credit tranches in chronological FIFO order."""
        return tuple(self._tranches_by_consumer.get(consumer_id, ()))

    def replace_tranches(self, consumer_id: str, tranches: list[CreditTranche]) -> None:
        """Atomically update a consumer's active credit tranches (dropping zero-balance tranches)."""
        self._tranches_by_consumer[consumer_id] = [t for t in tranches if t.remaining_rs > ZERO_CURRENCY]

    def add_tranche(self, consumer_id: str, tranche: CreditTranche) -> None:
        """Append a newly issued settlement credit tranche."""
        if tranche.remaining_rs > ZERO_CURRENCY:
            self._tranches_by_consumer.setdefault(consumer_id, []).append(tranche)

    def append_ledger_state(
        self,
        state: CreditLedgerState,
        *,
        bill_id: str | None = None,
    ) -> CreditLedgerState:
        """Record a chronological CreditLedgerState snapshot and optional bill offset marker."""
        self._history_by_consumer.setdefault(state.consumer_id, []).append(state)
        if bill_id is not None:
            self._offset_bill_ids.add(bill_id)
        return state

    def get_balance(self, consumer_id: str) -> Decimal:
        """Return total remaining unexhausted credit across active tranches."""
        tranches = self._tranches_by_consumer.get(consumer_id, ())
        return sum((t.remaining_rs for t in tranches), ZERO_CURRENCY)

    def get_history(self, consumer_id: str) -> tuple[CreditLedgerState, ...]:
        """Return chronological CreditLedgerState snapshots for a consumer."""
        return tuple(self._history_by_consumer.get(consumer_id, ()))

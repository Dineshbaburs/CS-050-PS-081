"""Pure BR-06 March annual banked-energy settlement formulas."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from shared.config import ZERO, EngineConfig, quantize_currency


@dataclass(frozen=True)
class SettlementCalculationResult:
    """Computed March settlement credit note value and suppression decision."""

    march_bank_kwh: Decimal
    feed_in_tariff_rate_rs: Decimal
    credit_note_amount_rs: Decimal
    credit_note_issued: bool


def calculate_march_settlement(
    *,
    march_bank_kwh: Decimal,
    config: EngineConfig,
) -> SettlementCalculationResult:
    """Calculate March banked-energy credit value using configured feed-in tariff (BR-06, EC-07)."""
    rate = config.settlement.feed_in_tariff_rs
    places = config.precision.currency_decimal_places
    mode = config.precision.rounding_mode

    amount = quantize_currency(
        march_bank_kwh * rate,
        places=places,
        rounding_mode=mode,
    )
    if config.settlement.suppress_zero_credit_note:
        issued = march_bank_kwh > ZERO and amount > ZERO
    else:
        issued = march_bank_kwh >= ZERO

    return SettlementCalculationResult(
        march_bank_kwh=march_bank_kwh,
        feed_in_tariff_rate_rs=rate,
        credit_note_amount_rs=amount,
        credit_note_issued=issued,
    )

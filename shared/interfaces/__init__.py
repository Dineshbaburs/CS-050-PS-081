"""Shared module interface Protocols for CS-050 PS-081."""

from shared.interfaces.metering_billing import MeteringBillingProtocol
from shared.interfaces.settlement_subsidy import SettlementSubsidyProtocol

__all__ = [
    "MeteringBillingProtocol",
    "SettlementSubsidyProtocol",
]

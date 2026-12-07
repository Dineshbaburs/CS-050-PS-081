"""Shared exception types exported for Module 1, Module 2, and Application."""

from shared.exceptions.errors import (
    ChronologyError,
    ConfigurationError,
    DuplicateRecordError,
    EntityNotFoundError,
    IntegrationContractError,
    SolarEngineError,
    UnresolvedRuleError,
    ValidationError,
)

__all__ = [
    "ChronologyError",
    "ConfigurationError",
    "DuplicateRecordError",
    "EntityNotFoundError",
    "IntegrationContractError",
    "SolarEngineError",
    "UnresolvedRuleError",
    "ValidationError",
]

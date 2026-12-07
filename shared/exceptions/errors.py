"""Domain and integration contract exceptions for CS-050 PS-081."""

from __future__ import annotations

from typing import Any


class SolarEngineError(Exception):
    """Base exception for all Rooftop Solar Net-Metering Engine errors."""

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details: dict[str, Any] = dict(details) if details else {}


class ValidationError(SolarEngineError):
    """Raised when input data fails schema, range, type, or regulatory checks."""


class DuplicateRecordError(SolarEngineError):
    """Raised when registering or processing a duplicate consumer, reading, bill, settlement, credit offset, or payment."""


class EntityNotFoundError(SolarEngineError):
    """Raised when referencing an unregistered consumer, installation, reading, bill, or settlement."""


class ChronologyError(SolarEngineError):
    """Raised when billing periods or dates violate chronological or causal ordering."""


class IntegrationContractError(SolarEngineError):
    """Raised when DTO data crossing module boundaries violates the integration contract."""


class UnresolvedRuleError(SolarEngineError):
    """Raised when runtime execution hits an unconfirmed brief rule without configured policy."""


class ConfigurationError(SolarEngineError):
    """Raised when external configuration values are invalid or unreadable."""

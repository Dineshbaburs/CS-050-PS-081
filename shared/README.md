# `shared/` — Shared Foundation & Contract Package (`CS-050 · PS-081`)

**Milestone:** `M1 — Shared Foundation & Interface Implementation`  
**Owners:** Dinesh Babu R S – `2460360` (Lead Architect) & Edwin Sam Liju – `2460362` (Module 2 Reviewer)

The `shared/` package is the single source of truth used by both **Module 1 (`modules/module_1_metering_billing/`)** and **Module 2 (`modules/module_2_settlement_subsidy/`)**, as well as `application/main.py`. It contains **zero billing, net-metering, settlement, or subsidy calculation formulas** — strictly shared models, identifiers, date/period utilities, `Decimal` precision helpers, common validators, structured exceptions, interface Protocols, and externalized configuration.

---

## Package Structure & Dependency Layering

Imports follow a strict one-way directed acyclic graph (DAG) so circular imports are structurally impossible:

```text
shared/exceptions/   (stdlib only)
       │
       ▼
shared/config/       (stdlib + shared.exceptions)
       │
       ▼
shared/models/       (stdlib + shared.exceptions + shared.config.periods)
       │
       ▼
shared/validators/   (stdlib + shared.exceptions + shared.config + shared.models)
       │
       ▼
shared/interfaces/   (stdlib + shared.config.periods + shared.models)
```

---

## Subpackage Responsibilities

1. **`shared/exceptions/` (`errors.py`):**
   - Base `SolarEngineError` carrying `message`, optional `code`, and structured `details`.
   - Subclasses: `ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError`, `ConfigurationError`.
2. **`shared/config/` (`precision.py`, `periods.py`, `settings.py`, `ps081_rules.json`):**
   - `precision.py`: `ZERO`, `ZERO_CURRENCY`, strict `to_decimal()` (rejects `bool` and binary `float`), `quantize_currency()`, `quantize_kwh()`, `format_currency_inr()`.
   - `periods.py`: `BillingPeriod`, `parse_iso_date()`, `parse_period_key()`, `days_in_month()` (28/29-day February support), `get_settlement_year()` (April–March), `compute_due_date()`, `days_elapsed()`, `expected_settlement_periods()`.
   - `settings.py` + `ps081_rules.json`: Externalized JSON configuration mapped into frozen dataclasses (`EngineConfig`, `TariffConfig`, `MeterValidationConfig`, `NetMeteringConfig`, `SettlementConfig`, `SubsidyConfig`, `PaymentConfig`, `PrecisionConfig`). Unconfirmed PS-081 rules stay `None` and trigger `require_resolved_policy(...) -> UnresolvedRuleError` rather than inventing assumptions.
3. **`shared/models/` (`enums.py`, `identifiers.py`, `inputs.py`, `records.py`):**
   - `enums.py`: `ConsumerCategory`, `ReadingValidationStatus`, `ExportCapStatus`, `InspectionResult`, `SubsidyStatus`, `PaymentStatus`.
   - `identifiers.py`: Canonical formatters (`normalize_identifier`, `format_period_id`, `make_reading_id`, `make_bill_id`, `make_settlement_id`, `make_subsidy_id`, `make_payment_id`).
   - `inputs.py` & `records.py`: Frozen `@dataclass(frozen=True)` input commands and integration boundary DTOs matching `docs/data-dictionary.md` and `docs/integration-contract.md` (with `Decimal` precision throughout; `SubsidyRecord` standardizes capacity under `capacity_kwp` to align cleanly with `SolarInstallationRecord`).
4. **`shared/validators/` (`primitives.py`, `contract.py`):**
   - Primitive checks (`require_non_empty_id`, `require_positive_decimal`, `require_non_negative_decimal`, `validate_billing_period`, `validate_date_order`, `validate_chronological_period`).
   - Boundary contract checks (`validate_consumer_record`, `validate_installation_record`, `validate_monthly_bill_record`, `validate_march_bill_for_settlement`, `validate_inspection_linkage`, `validate_payment_against_bill`).
5. **`shared/interfaces/` (`metering_billing.py`, `settlement_subsidy.py`):**
   - `@runtime_checkable` Protocols `MeteringBillingProtocol` and `SettlementSubsidyProtocol`.

---

## Example Usage

```python
from datetime import date
from decimal import Decimal

from shared.config import BillingPeriod, load_engine_config, to_decimal
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    make_bill_id,
    make_reading_id,
)
from shared.validators import require_positive_decimal

# 1. Load externalized brief rules configuration
config = load_engine_config()
assert config.tariff.commercial_flat_rate_rs == Decimal("9.00")

# 2. Construct exact Decimal & BillingPeriod objects
load_kw = require_positive_decimal(to_decimal("3.5", "sanctioned_load_kw"), "sanctioned_load_kw")
period = BillingPeriod(year=2025, month=4)
assert period.settlement_year == "2025-2026"
assert period.is_april_reset is True

# 3. Build immutable input DTO & canonical IDs
consumer_cmd = ConsumerRegistrationInput(
    consumer_id="C101",
    consumer_name="Asha Nair",
    category=ConsumerCategory.DOMESTIC,
    sanctioned_load_kw=load_kw,
    connection_date=date(2024, 5, 10),
)
reading_id = make_reading_id(consumer_cmd.consumer_id, period.year, period.month)
bill_id = make_bill_id(consumer_cmd.consumer_id, period.year, period.month)
```

---

## Running Shared Foundation Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/shared -v
```

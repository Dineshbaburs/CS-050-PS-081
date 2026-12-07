# Module 1 Design Specification — Solar Metering and Billing Engine

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Module Folder:** `modules/module_1_metering_billing/`  
**Module Name:** Solar Metering and Billing Engine  
**Module Owner:** **Dinesh Babu R S – 2460360** (`dinesh.babu@btech.christuniversity.in`)  
**Current Phase:** **Week 1 Design & Refinement Only** — *(No implementation code permitted until explicitly authorized after review of unclear requirements)*  
**Primary Source of Truth:** Official PS-081 Assignment Brief (`Capstone Project Assignment – Team CS-050 – PS-081_ Rooftop Solar Net-Metering and Subsidy Settlement Engine.pdf`), [module-division.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md), and [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md).

> [!IMPORTANT]
> **Team Notice:** Evan Devanand P A (`2460365`) has been officially removed from Team CS-050. No work inside Module 1 is assigned to him.

---

## 1. Module Purpose, Scope & Boundaries

**Module 1 (`module_1_metering_billing`)** acts as an independent, deterministic, fully testable back-end engine responsible for consumer onboarding, solar plant registration, bidirectional meter-reading ingestion & validation, capacity-cap & energy banking, and monthly electricity billing.

### In Scope (Strict Module 1 Ownership)
1. **Consumer Management:** Consumer creation, lookup by unique ID, validation of category (`domestic` / `commercial`), sanctioned load (`kW`), and connection date (`BR-04`).
2. **Solar Installation Management:** Registration of rooftop solar plants (`0` or `1` per consumer; explicitly supports non-solar consumers such as the 5 grid-only consumers in the 15-consumer sample dataset), validation of consumer-to-installation links, peak capacity (`kWp`), commissioning date, and subsidy eligibility metadata.
3. **Meter Reading Management:** Monthly bidirectional import (`kWh`) & export (`kWh`) ingestion, chronological period validation, duplicate & invalid reading rejection, missing reading detection, physical plausibility verification (`BR-10`: $C \times 24 \times \text{days} \times 0.25$), `REJECTED_IMPLAUSIBLE` flagging, and 3-month accepted rolling estimation (`ESTIMATED`).
4. **Net-Metering Processing:** Capacity-cap export limit enforcement when solar capacity exceeds 100% of sanctioned load (`BR-05`: `FORFEITED` logging), net unit computation (`BR-01`: `import - effective_export`), April–March energy banking carry-forward, April 1 settlement-year opening reset (`BR-06` boundary prep), and priority bank drawdown prior to slab computation (`BR-03`).
5. **Monthly Billing:** Fixed charges on $\max(\text{sanctioned load}, \text{solar capacity})$ (`BR-04`), progressive domestic slabs & flat commercial tariff on net billed units (`BR-02`), statutory electricity duty on energy charges only (`BR-07`, plus `EC-02` isolation), exact `Decimal` precision, itemized `MonthlyBillRecord` output.
6. **Historical Consumer Billing Records:** Chronological preservation of validated readings, bank balance history, audit events, and generated monthly bills with duplicate-billing prevention and query interfaces for Module 2 (`settlement_subsidy`) and `application/`.

### Explicitly Out of Scope (Owned Elsewhere)
- Annual March banked-energy monetary settlement @ `Rs 3.00/kWh`, non-cash Credit Note issuance, and multi-month Credit Note bill offsets (`BR-06`, `BR-12`) → **Module 2**.
- Central capital subsidy calculations, 90-day inspection tracking, 10% lapse penalty, and 30-day tranche schedules (`BR-08`, `BR-09`) → **Module 2**.
- Payment receipts, 15-day grace period, 1.5%/month late interest, and prohibition of credit offsets on interest (`BR-11`) → **Module 2**.
- Batch command-file CLI parsing, cross-module execution loop, and final DISCOM report formatting/printing → **`application/`**.
- Duplicate shared dataclasses/enums/rates/exceptions inside Module 1 → strictly imported from root **`shared/`**.
- Stretch goals (*virtual net metering across 3 flats*, *time-of-day export rates*) → out of scope unless authorized post-core.

---

## 2. Official Business Rules & Edge Cases Owned by Module 1

| Rule / Edge Case | Summary Specification (From Official PS-081 Brief) | Responsible Subpackage | Configuration Parameterization (`shared/config.py`) |
|---|---|---|---|
| **`BR-01`** | $\text{net} = \text{import} - \text{effective\_export}$. Positive net billed on slabs; negative net (surplus) added to energy bank; bank carries forward monthly within April–March. | `net_metering/` | Settlement year start month (`4` = April) |
| **`BR-02`** | Domestic net billed units: `0–100` @ `Rs 4.00`, `101–200` @ `Rs 5.50`, `201–300` @ `Rs 7.00`, `>300` @ `Rs 8.00`. Commercial: flat `Rs 9.00/kWh`. Never applied to gross import. | `billing/` | `TariffConfig` (slab bounds, slab rates, commercial rate) |
| **`BR-03`** | Positive-net month draws banked units first to reduce net billed units **before** slabs are calculated; drawdown capped at net positive units. | `net_metering/` | Executed before `billing/` |
| **`BR-04`** | Fixed charge: `Rs 50/kW/mo` domestic, `Rs 150/kW/mo` commercial regardless of net; if `solar_kwp > sanctioned_load_kw`, billed on `solar_kwp` instead. | `billing/` | `TariffConfig.fixed_rates` |
| **`BR-05`** | If `solar_kwp > sanctioned_load_kw`, monthly export above `100%` of monthly import is not banked (`FORFEITED`); export up to import banks normally. | `net_metering/` | `NetMeteringConfig.cap_ratio` (`1.00`) |
| **`BR-06` (Boundary)** | Module 1 preserves pre-reset March closing bank inside March's `MonthlyBillRecord` for Module 2 settlement, and starts April (`month == 4`) with `opening_bank_kwh = 0`. | `net_metering/` + `services/` | Settlement boundary month (`3` = March -> `4` = April) |
| **`BR-07`** | Electricity duty: `9%` domestic, `6%` commercial on energy charge only (not fixed charge); minimum bill is fixed charge + duty on zero energy. | `billing/` | `TariffConfig.duty_rates` |
| **`BR-10`** | Export $> \text{kWp} \times 24 \times \text{days} \times 0.25$ is `REJECTED` as implausible; month estimated as average of last `3` accepted months. | `meter_readings/` | `ValidationConfig` (`plant_factor=0.25`, `hours_per_day=24`, `estimation_window=3`) |
| **`EC-01`** | Net exactly `0` in a month → bill = fixed charge + zero duty. | `net_metering/` + `billing/` | Tested explicitly |
| **`EC-02`** | Banked units equal net positive units → billed units `0`, *"slab base nonzero for duty"* (isolated duty-base policy hook pending clarification `M1-UQ-01`). | `billing/` | `DutyPolicyConfig` |
| **`EC-06`** | 28-day February plausibility threshold (`kWp * 24 * 28 * 0.25`). | `meter_readings/` | Calendar exact days (`calendar.monthrange`) |
| **`EC-09`** | Fixed charge override when `solar_kwp > sanctioned_load_kw`. | `billing/` | Handled in `max(load, solar)` |
| **`EC-10`** | `C > L` and `Export > Import` → excess logged & printed as `FORFEITED`. | `net_metering/` | Audit record emission |
| **`EC-15` / `EC-16`** | Negative / malformed readings, missing readings, and duplicate `(consumer_id, year, month)` entries rejected explicitly (no silent ignoring). | `consumer/`, `installation/`, `meter_readings/` | Shared validators & exceptions |

---

## 3. Planned Internal Directory & Component Structure

Module 1 resides cleanly at `modules/module_1_metering_billing/` and follows the exact subpackage separation required:

```text
modules/module_1_metering_billing/
├── __init__.py                         # Exports public Module1Engine & facade API
├── README.md                           # Standalone Module 1 documentation, rules & CLI usage examples
├── consumer/                           # Component 1: Consumer Management
│   ├── __init__.py
│   ├── repository.py                   # In-memory Consumer store keyed by consumer_id (prevents duplicates)
│   └── manager.py                      # Registers, validates & queries ConsumerRecord objects
├── installation/                       # Component 2: Solar Installation Management
│   ├── __init__.py
│   ├── repository.py                   # In-memory SolarInstallation store (1:0..1 consumer-to-plant mapping)
│   └── manager.py                      # Validates consumer existence, commissioning date >= connection date, kWp > 0
├── meter_readings/                     # Component 3: Meter Reading Ingestion, Plausibility & Estimation
│   ├── __init__.py
│   ├── repository.py                   # Chronological per-consumer reading store; detects duplicates & missing months
│   ├── plausibility.py                 # Pure BR-10 capacity-factor threshold & plausibility evaluator
│   ├── estimator.py                    # 3-month rolling accepted average estimation engine (with early-month policy hook)
│   └── manager.py                      # Coordinates ingestion -> validation -> plausibility -> estimation -> ValidatedReadingRecord
├── net_metering/                       # Component 4: Capacity Cap, Net Energy & Banking
│   ├── __init__.py
│   ├── capacity_cap.py                 # Pure BR-05 capacity cap & FORFEITED unit calculation
│   ├── banking.py                      # Pure BR-01/BR-03/BR-06 net calculation, surplus deposit, priority drawdown, April reset
│   └── bank_ledger.py                  # Tracks running closing bank balances & historical banking snapshots per consumer
├── billing/                            # Component 5: Monthly Tariff, Fixed Charges, Duty & Bill Assembly
│   ├── __init__.py
│   ├── fixed_charge.py                 # Pure BR-04 max(load, solar) fixed charge calculator
│   ├── tariff_slabs.py                 # Pure BR-02 progressive domestic slabs & commercial flat rate functions
│   ├── electricity_duty.py             # Pure BR-07 duty calculator + isolated EC-02 pre-drawdown slab hook
│   └── calculator.py                   # Pure monthly gross bill assembler -> MonthlyBillRecord (Decimal)
├── services/                           # Component 6: Public Facade, Historical Store & Module Integration API
│   ├── __init__.py
│   ├── history_store.py                # Preserves validated readings, MonthlyBillRecord ledger history, audit logs; blocks duplicate billing
│   └── engine.py                       # Module1MeteringBillingService implementing shared.interfaces.MeteringBillingProtocol
└── tests/                              # Component 7: Independent Module 1 Unit Tests (Zero Module 2 dependency)
    ├── __init__.py
    ├── conftest.py                     # Shared Module 1 pytest fixtures & injectable configs
    ├── test_consumer.py                # Valid & invalid consumer registration tests
    ├── test_installation.py            # Solar installation validation, consumer link & non-solar handling
    ├── test_meter_readings.py          # Valid, invalid, missing, duplicate, Feb 28 PF & 3-mo estimation tests
    ├── test_net_metering.py            # Netting, priority bank drawdown, FORFEITED capacity cap, April reset
    ├── test_billing.py                 # Progressive slabs, commercial flat, max(load, solar) fixed, duty & EC-01/02
    ├── test_historical_and_contract.py # History preservation, duplicate-billing guard & exact integration DTO assertions
    └── test_module_1_standalone.py     # End-to-end 12-month single-consumer & sample-input execution inside Module 1 alone
```

---

## 4. Shared Dependencies (`shared/`) & Strict No-Duplication Design

Module 1 imports **exclusively** from the root `shared/` package and Python's standard library (`decimal`, `datetime`, `calendar`, `dataclasses`, `typing`).

| Shared Component (`shared/`) | What Module 1 Consumes | Why Centralized in `shared/` |
|---|---|---|
| **`shared/models.py`** | Inputs: `ConsumerRegistrationInput`, `SolarInstallationInput`, `MonthlyReadingInput`<br>Outputs: `ConsumerRecord`, `SolarInstallationRecord`, `ValidatedReadingRecord`, `MonthlyBillRecord` | Zero duplicate DTO definitions; immutable contract guarantees compatibility with Module 2 and `application/`. |
| **`shared/enums.py`** | `ConsumerCategory`, `ReadingValidationStatus`, `ExportCapStatus` | Identical status constants across Module 1, Module 2, and report formatters. |
| **`shared/validators.py`** | Reusable primitive validators (`require_non_empty_id`, `require_positive_decimal`, `require_non_negative_decimal`, `validate_billing_period`, `validate_date_order`) | Prevents diverging ID, date, or numeric checks between Module 1 and Module 2. |
| **`shared/exceptions.py`** | `ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `UnresolvedRuleError` | Ensures errors are never silently ignored and surface consistently to `application/` and tests. |
| **`shared/precision.py`** | `to_decimal()`, `ZERO`, `quantize_currency()`, `quantize_kwh()` | Enforces `Decimal` everywhere and centralizes rounding strategy (`M1-UQ-07`). |
| **`shared/config.py`** + **`shared/rates.py`** | Injects `Module1Config` (`TariffConfig`, `ValidationConfig`, `NetMeteringConfig`, `BillingPolicyConfig`) pre-populated strictly with verified brief rules | Eliminates hardcoded business rules inside calculation functions; allows explicit policy configuration without inventing rates. |
| **`shared/interfaces.py`** | `MeteringBillingProtocol` | Formal API implemented by `services/engine.py`. |

---

## 5. Processing Pipeline & Purity Guarantees Inside Module 1

### Step-by-Step Execution Within `services/engine.py`
1. **Consumer Registration (`register_consumer`):**
   - Validates fields using `shared.validators` (`consumer_id` non-empty, `category` valid enum, `sanctioned_load_kw > 0`, valid `connection_date`).
   - Raises `DuplicateRecordError` if `consumer_id` already exists.
   - Emits immutable `ConsumerRecord` with `has_solar = False` initially.
2. **Solar Installation Registration (`register_solar_installation`):**
   - Verifies referenced `consumer_id` exists in `consumer/repository.py` (`EntityNotFoundError` otherwise).
   - Enforces at most one solar plant per consumer (`DuplicateRecordError` on second installation; see `Data Dictionary` Assumption 1).
   - Validates `capacity_kwp > 0` and `commissioning_date >= consumer.connection_date` (`ValidationError` otherwise).
   - Updates consumer metadata (`has_solar = True`) and stores immutable `SolarInstallationRecord`.
3. **Monthly Reading Ingestion & Billing (`process_monthly_reading`):**
   - **Pre-Check Guards (No Silent Skipping):**
     - Verifies `consumer_id` is registered (`EntityNotFoundError`).
     - Rejects duplicate `(consumer_id, billing_year, billing_month)` readings or duplicate billed periods (`DuplicateRecordError`) — guaranteeing repeatability and **preventing duplicate billing**.
     - Validates chronological sequence against prior billed periods (`ChronologyError`) and missing-month detection (`check_missing_months` diagnostic / hook per `M1-UQ-02`).
     - Rejects negative `import_kwh`, negative `export_kwh`, or out-of-range month/year (`ValidationError`).
   - **Stage A — Plausibility & Estimation (`meter_readings/`):**
     - If `has_solar == False`: checks `export_kwh` against non-solar export policy (`M1-UQ-03`); computes no plant-factor estimate needed for solar.
     - If `has_solar == True`: computes $\text{max\_export} = \text{capacity\_kwp} \times 24 \times \text{days\_in\_month} \times 0.25$.
     - If $\text{export\_kwh} \le \text{max\_export}$: status = `ACCEPTED`, records reading in accepted history.
     - If $\text{export\_kwh} > \text{max\_export}$: flags `REJECTED_IMPLAUSIBLE` (logged in audit log), delegates to `estimator.py` for 3-month accepted rolling average (`ESTIMATED`) — using configured policy hook when `< 3` accepted months exist (`M1-UQ-02`).
   - **Stage B — Capacity Cap & Banking (`net_metering/`):**
     - Applies `BR-05`: if `has_solar` and `capacity_kwp > sanctioned_load_kw` and `validated_export > validated_import`, caps `effective_export = validated_import`, sets `forfeited_kwh = validated_export - validated_import`, status = `FORFEITED`, logs explicit `FORFEITED` audit note.
     - Handles Settlement-Year Reset boundary: if entering `April` (`billing_month == 4`) after a prior cycle, sets `opening_bank_kwh = Decimal("0")` (`BR-06`).
     - Computes `net_units_kwh = validated_import_kwh - effective_export_kwh`.
     - Computes `bank_drawn_kwh`, `surplus_banked_kwh`, `closing_bank_kwh`, and `net_billed_units_kwh` (`BR-01`, `BR-03` — **drawdown strictly before slabs**).
   - **Stage C — Tariff, Fixed Charge & Duty (`billing/`):**
     - Computes `billing_capacity_kw = max(sanctioned_load_kw, solar_capacity_kwp)` (or `sanctioned_load_kw` if non-solar) → `fixed_charge_rs` (`BR-04`).
     - Computes `energy_charge_rs` on `net_billed_units_kwh` (`BR-02` progressive domestic slabs / commercial flat `Rs 9.00`).
     - Computes `duty_base_rs` & `electricity_duty_rs` (`9%` / `6%` via `electricity_duty.py`, isolating `EC-02` nonzero slab base rule).
     - Computes `gross_bill_rs = fixed_charge_rs + energy_charge_rs + electricity_duty_rs`.
     - Derives `bill_date` and `due_date = bill_date + 15 days` (`BR-11` contract alignment).
   - **Stage D — Historical Preservation (`services/history_store.py`):**
     - Stores immutable `ValidatedReadingRecord`, `MonthlyBillRecord`, updated bank snapshot, and any audit notes, returning `(ValidatedReadingRecord, MonthlyBillRecord)`.

---

## 6. Interface Contract Exported to Module 2 & `application/`

Per [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md), Module 1 exposes `MeteringBillingProtocol` containing:

- **Registration & Lookup Methods:**
  - `register_consumer(data: ConsumerRegistrationInput) -> ConsumerRecord`
  - `register_solar_installation(data: SolarInstallationInput) -> SolarInstallationRecord`
  - `get_consumer(consumer_id: str) -> ConsumerRecord`
  - `get_installation(consumer_id: str) -> Optional[SolarInstallationRecord]`
  - `list_consumers() -> tuple[ConsumerRecord, ...]`
- **Monthly Processing & Reconciliation Methods:**
  - `process_monthly_reading(reading: MonthlyReadingInput) -> tuple[ValidatedReadingRecord, MonthlyBillRecord]`
  - `detect_missing_readings(consumer_id: str, expected_periods: Sequence[tuple[int, int]]) -> tuple[tuple[int, int], ...]`
- **Historical & Module 2 Handoff Query Methods:**
  - `get_bill_history(consumer_id: str) -> tuple[MonthlyBillRecord, ...]`
  - `get_bill(consumer_id: str, billing_year: int, billing_month: int) -> MonthlyBillRecord`
  - `get_reading_history(consumer_id: str) -> tuple[ValidatedReadingRecord, ...]`
  - `get_current_bank_balance(consumer_id: str) -> Decimal`
  - `get_audit_events() -> tuple[str, ...]`

**Guarantees for Module 2 (`module_2_settlement_subsidy`):**
- Every `MonthlyBillRecord` contains `energy_charge_rs`, `fixed_charge_rs`, `electricity_duty_rs`, `gross_bill_rs`, `bill_date`, `due_date`, `closing_bank_kwh`, and `is_march_settlement_month` in exact `Decimal` precision so Module 2 computes March settlement (`BR-06`), Credit offsets (`BR-12`), and 1.5%/mo simple late interest on `(energy_charge_rs + fixed_charge_rs)` (`BR-11`) without ever duplicating Module 1 logic.
- All IDs (`consumer_id`, `installation_id`, `reading_id`, `bill_id`) and billing period keys `(billing_year, billing_month, settlement_year)` strictly match `docs/integration-contract.md`.

---

## 7. Independent Unit Testing Plan (`modules/module_1_metering_billing/tests/`)

Module 1's test suite executes via `pytest modules/module_1_metering_billing/tests/` completely independently of Module 2, covering all 12 required areas:

| Required Test Category | Test File | Specific Cases Covered (Cross-Ref `docs/test-matrix.md`) |
|---|---|---|
| **1. Valid consumer records** | `test_consumer.py` | Domestic & commercial registration, valid load `> 0`, lookup by `consumer_id` (`TC-VAL-01`, `TC-VAL-02`). |
| **2. Invalid consumer records** | `test_consumer.py` | Empty/whitespace ID, unknown category (`'industrial'`), zero/negative sanctioned load (`TC-INV-01`, `TC-INV-02`), duplicate `consumer_id`. |
| **3. Installation validation** | `test_installation.py` | Valid solar link (`TC-VAL-03`), unknown `consumer_id` (`EntityNotFoundError`), duplicate plant for same consumer, negative/zero `capacity_kwp`, `commissioning_date < connection_date`, non-solar consumer path (`has_solar=False`). |
| **4. Valid meter readings** | `test_meter_readings.py` | Plausible domestic/commercial readings within 0.25 PF (`TC-R10-01`), Feb 28 exact threshold boundary (`EC-06` / `TC-R10-03`), 29-day leap Feb, 30/31-day months. |
| **5. Missing meter readings** | `test_meter_readings.py` | Gap detection in April–March chronological sequence (`detect_missing_readings` + configured handling per `M1-UQ-02`). |
| **6. Duplicate readings** | `test_meter_readings.py` | Submitting two readings for same `(consumer_id, year, month)` raises `DuplicateRecordError` (`TC-DUP-01`) without double billing. |
| **7. Invalid readings** | `test_meter_readings.py` | Negative import/export (`TC-INV-03`), unregistered consumer (`TC-MIS-01`), implausible export `> kWp * 24 * days * 0.25` triggering `REJECTED_IMPLAUSIBLE`, 3-month rolling `ACCEPTED` estimation (`TC-R10-02`), exclusion of prior `ESTIMATED` months from 3-mo window. |
| **8. Net-metering calculation cases** | `test_net_metering.py` | Surplus banking (`TC-R01-01`), deficit bank drawdown before slabs (`TC-R03-01`), bank larger than positive net (`TC-R03-02`), capacity cap `C > L` & `E > I -> FORFEITED` (`TC-R05-01`), `C > L` & `E <= I` (`TC-R05-02`), `C <= L` (`TC-R05-03`), non-solar bypass. |
| **9. Monthly billing cases** | `test_billing.py` | Domestic slabs 1/2/3/4 (`TC-R02-01..04`), commercial flat `Rs 9.00` (`TC-R02-05`), fixed charge normal & `C > L` override (`TC-R04-01..02`), 9%/6% electricity duty (`TC-R07-01..02`), minimum bill verification. |
| **10. Boundary conditions** | `test_net_metering.py`, `test_billing.py` | Exact slab boundaries (`100.00`, `100.01`, `200.00`, `300.00` kWh), Net `= 0` (`EC-01` / `TC-BND-01`), Bank `==` Net (`EC-02` / `TC-BND-02`), March closing bank preservation -> 1 April bank reset `= 0`. |
| **11. Historical record handling** | `test_historical_and_contract.py` | Multi-month April–March continuity, preserved reading & bill history queries, duplicate billing prevention, bank balance snapshots, chronological out-of-order guard. |
| **12. Module output contract** | `test_historical_and_contract.py`, `test_module_1_standalone.py` | Exact `shared` DTO types, immutability (`FrozenInstanceError`), `Decimal` check (zero `float` values), itemized `energy_charge_rs` + `fixed_charge_rs` + `duty_rs == gross_bill_rs`, exact `settlement_year` / `bill_id` / `due_date` invariants. |

---

## 8. Unclear Requirements Requiring Approval Before Implementation

Per project rules (*never invent rules, tariffs, dates, or validation behaviors; report unclear requirements and wait for approval before implementation*), the following Module 1 specification ambiguities are flagged for explicit resolution or policy approval:

| ID | Unclear Requirement / Rule Ambiguity | Official Brief Text / Gap | Proposed Safe Pre-Implementation Handling (Pending Your Approval / Week 2 Data) | Cross-Ref |
|---|---|---|---|---|
| **`M1-UQ-01`** | **`EC-02` Duty Base When Bank Equals Positive Net Units** | Edge Case 2 states: *"Banked units exactly equal to net positive units - billed units zero but slab base nonzero for duty"*, whereas `BR-03` states bank is drawn before slabs are computed. Brief does not state the formula for *"slab base nonzero for duty"*. | Isolate duty base in `billing/electricity_duty.py` behind an explicit configurable `BillingPolicyConfig` mode; confirm against Week 2 expected ledgers before locking formula. | `UQ-07` |
| **`M1-UQ-02`** | **3-Month Estimation Details & Missing Readings (`BR-10`)** | (a) Does *"the month is estimated as the average of the last 3 accepted months"* replace **both** `import_kwh` and `export_kwh` or `export_kwh` only? (b) What if implausible reading occurs in Month 1, 2, or 3 (`< 3` accepted prior months)? (c) How should **missing readings** (explicitly requested in Module 1 testing requirements) be handled — treat as validation error, estimate from 3 months, or fixed-charge-only bill? | Keep an explicit `EstimationPolicy` hook (`UnresolvedRuleError` / configured rule once approved) rather than guessing; confirm from Week 2 samples/email. | `UQ-04`, `UQ-05` |
| **`M1-UQ-03`** | **Non-Solar Consumer Export Handling (`5` of `15` Sample Consumers)** | Brief specifies `15 consumers with 10 solar installations`. It does not state whether a non-solar consumer's reading omits export, passes `0`, or raises an error if `export_kwh > 0`. | Allow `0` export cleanly (`ExportCapStatus.NOT_APPLICABLE`); raise `ValidationError` if a consumer without a `SolarInstallationRecord` submits `export_kwh > 0` (awaiting approval). | `UQ-14` |
| **`M1-UQ-04`** | **Bill Date Derivation & Chronological Month Year Span** | Brief requires `due_date = bill_date + 15 days` (`BR-11`), `28-day February` (`EC-06`), and `12 months` of readings, without stating how `bill_date` is assigned or the dataset's exact calendar years. | Accept optional `bill_date` in `MonthlyReadingInput`; if not provided in input files, confirm derivation rule (e.g., last day of billing month vs 1st of next month) from Week 2 sample files. | `UQ-02`, `UQ-03` |
| **`M1-UQ-05`** | **Capacity Cap on Estimated Readings (`BR-05` + `BR-10`)** | When an implausible reading is replaced by 3-month average (`ESTIMATED`) for a consumer with `solar_kwp > sanctioned_load_kw`, does `BR-05` capacity cap (`FORFEITED`) still apply to the estimated export? | Pass validated/estimated readings sequentially into `net_metering/` (`BR-05`), awaiting Week 2 sample verification if any `6` implausible readings also trigger capacity cap. | `UQ-06` |
| **`M1-UQ-06`** | **Mid-Month Connection Fixed Charge & Rejection Mode** | (a) If a consumer connects mid-month, is `BR-04` fixed charge always full monthly rate (`Rs 50`/`150 per kW`)? (b) On batch ingestion errors (negative units, duplicate reading, unknown consumer), should Module 1 raise immediately (fail-fast) or quarantine faulty records cleanly? | Fail explicitly via structured exceptions per record/command; let orchestrator decide batch stop vs audit-log quarantine once Week 2 command structure (`UQ-01`) is known. | `UQ-01`, `UQ-14` |
| **`M1-UQ-07`** | **`Decimal` Precision & Rounding Mode** | Official brief does not specify rounding precision (`0.01` paise vs integer Rupees; kWh decimals on `/ 3` estimation averages) or mode (`ROUND_HALF_UP` vs `ROUND_HALF_EVEN`). | Centralize quantization in `shared/precision.py` so exact precision matches Week 2 DISCOM expected ledgers once supplied. | `UQ-13` |
| **`M1-UQ-08`** | **April 1 Bank Reset Ownership Boundary (`BR-06`)** | Module 1 owns banking; Module 2 owns annual settlement. Should Module 1 automatically set `opening_bank_kwh = 0` upon receiving an `April` (`month == 4`) reading (preserving March's closing balance in March's `MonthlyBillRecord`), OR require an explicit reset call from the orchestrator? | Design chronological April-start auto-reset inside `net_metering/banking.py` **and** expose `confirm_april_reset()` for standalone/orchestrated verification (confirm preferred behavior). | Section 5.1 of Integration Contract |

---

**Phase Stop Point:** Module 1 design specification is complete. **No code or source directories have been created.** Please review the unclear items (`M1-UQ-01`..`M1-UQ-08`) and authorize Phase 1 (`shared/` + directory scaffolding) when ready.

# Inter-Module Integration Contract — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Contract Parties:**
- **Producer (Module 1):** `modules/module_1_metering_billing` — **Dinesh Babu R S (`2460360`)**
- **Consumer / Settler (Module 2):** `modules/module_2_settlement_subsidy` — **Edwin Sam Liju (`2460362`)**
- **Coordinator:** `application/` — Shared (`Dinesh Babu R S` & `Edwin Sam Liju`)
- **Removed Member:** Evan Devanand P A (`2460365`) has zero contract role or deliverables.

**Phase Status:** Reconciled to Implemented Two-Module Architecture (`M1`–`M6` Verified — `73/73` Tests Passing)

---

## 1. Contract Architecture & Dependency Law

To guarantee that both modules are **independently testable**, have **zero duplicated business logic**, and **never drift out of sync**:

1. **Acyclic Dependency Graph:**
   - `shared/` depends **only** on the Python Standard Library (`decimal`, `dataclasses`, `datetime`, `enum`, `typing`, `calendar`).
   - `modules/module_1_metering_billing/` imports **only** `shared/`. It must **never** import `modules/module_2_settlement_subsidy/` or `application/`.
   - `modules/module_2_settlement_subsidy/` imports **only** `shared/`. It must **never** import `modules/module_1_metering_billing/` or `application/`.
   - `application/` imports `shared/`, `modules/module_1_metering_billing`, and `modules/module_2_settlement_subsidy`, executing the end-to-end pipeline via the `Protocol` interfaces defined in `shared/interfaces.py`.
2. **Immutability at Boundaries:** All DTOs exchanged across module boundaries must be frozen `@dataclass(frozen=True)` instances. Module 2 never mutates Module 1 objects.
3. **No Logic Duplication:** Module 2 must accept `MonthlyBillRecord` fields as computed truth from Module 1 and never recompute net units, capacity caps, tariff slabs, fixed charges, or electricity duty.
4. **Identical Precision & Canonical Standards:** Both modules share the exact ID formats, `datetime.date` handling, `Decimal` precision helpers, Enum definitions, and custom exceptions located in `shared/`.

---

## 2. Canonical Shared Standards (`shared/`)

### 2.1 Financial & Energy Numeric Precision (`shared/precision.py`)

Replaces earlier `Float` usage in `docs/data-dictionary.md` to eliminate IEEE-754 floating-point drift:

| Domain Quantity | Python Type | Constraint / Usage Rule | Precision Status |
|---|---|---|---|
| Currency (`*_rs`, tariff rates, subsidy, interest, credit) | `decimal.Decimal` | Constructed from strings/ints (e.g., `Decimal("4.00")`), **never** from Python `float`. | Mandatory (`Decimal`); rounding scale & mode (`0.01` vs integer Rs, `ROUND_HALF_UP`) isolated in `shared/precision.py` pending Week 2 samples (**UQ-13**). |
| Energy (`*_kwh`) & Capacity (`*_kw`, `*_kwp`) | `decimal.Decimal` | Used for slab comparisons (`100`, `200`, `300`), tier thresholds (`2`, `3`), capacity ratio checks (`C > L`), and 3-month rolling averages. | Mandatory (`Decimal`); display/average decimal places pending Week 2 samples (**UQ-13**). |
| Calendar Counts (`billing_year`, `billing_month`, `days_*`) | `int` | Standard integer; month strictly `1..12`, year `4`-digit integer. | Exact `int`. |

### 2.2 Canonical Identifier Formats

| Entity | Field Name | Format / Rule | Assigned / Validated By |
|---|---|---|---|
| Consumer | `consumer_id` | Non-empty trimmed string (must preserve exact ID from DISCOM command files, e.g., `C101`) | `Module 1 (registry)` |
| Solar Installation | `installation_id` | Non-empty trimmed string unique across installations | `Module 1 (registry)` |
| Meter Reading | `reading_id` | Canonical deterministic key `f"{consumer_id}:{billing_year:04d}-{billing_month:02d}"` (or input ID if supplied) | `Module 1 (meter_validator)` |
| Monthly Bill | `bill_id` | Canonical deterministic key `f"BILL:{consumer_id}:{billing_year:04d}-{billing_month:02d}"` | `Module 1 (billing_engine)` |
| Annual Settlement | `settlement_id` | Canonical key `f"SET:{consumer_id}:{settlement_year_label}"` (e.g., `2026-2027`) | `Module 2 (annual_settlement)` |
| Subsidy Record | `subsidy_id` | Canonical key `f"SUB:{consumer_id}:{installation_id}"` | `Module 2 (subsidy_engine)` |
| Payment Record | `payment_id` | Unique transaction key per payment event (`PAY:{bill_id}:{seq}`) | `Module 2 (payment_engine)` |

> **Foreign-Key Referential Integrity:** Module 2 relies strictly on `consumer_id`, `installation_id`, `bill_id`, and `(billing_year, billing_month)` keys emitted by Module 1.

### 2.3 Canonical Date, Month & Settlement-Year Rules

- **Dates:** `datetime.date` objects inside all modules (ISO 8601 `YYYY-MM-DD` for internal serialization; input parsing adapter in `application/` converts command-file date strings cleanly once sample date format `UQ-01` is seen).
- **Billing Period Key:** Tuple `(billing_year: int, billing_month: int)` where `billing_month` is `1..12`.
- **Financial Settlement Year Label (`settlement_year`):** `April` (`month >= 4`) of year $Y$ through `March` (`month <= 3`) of year $Y + 1$ maps to `f"{Y}-{Y+1}"` (e.g., April 2025 – March 2026 -> `"2025-2026"`).
- **Reset Boundary (`BR-06`):** March (`billing_month == 3`) is the final month of a settlement year; on 1 April (`billing_month == 4`), opening banked energy starts strictly at `Decimal("0")`.

### 2.4 Canonical Status Enums (`shared/enums.py`)

```python
class ConsumerCategory(str, Enum):
    DOMESTIC = "domestic"
    COMMERCIAL = "commercial"

class ReadingValidationStatus(str, Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED_IMPLAUSIBLE = "REJECTED_IMPLAUSIBLE"
    ESTIMATED = "ESTIMATED"                  # Substituted from last 3 accepted months
    INVALID_INPUT = "INVALID_INPUT"          # Negative/corrupt/duplicate/orphan

class ExportCapStatus(str, Enum):
    WITHIN_CAP = "WITHIN_CAP"                # C <= L or Export <= Import
    FORFEITED = "FORFEITED"                  # C > L and Export > Import (BR-05)
    NOT_APPLICABLE = "NOT_APPLICABLE"        # Non-solar consumer (5 of 15 consumers)

class InspectionResult(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    PENDING = "PENDING"

class SubsidyStatus(str, Enum):
    ELIGIBLE_PENDING_INSPECTION = "ELIGIBLE_PENDING_INSPECTION"
    APPROVED_SCHEDULED = "APPROVED_SCHEDULED"
    LAPSED = "LAPSED"                        # Inspection > 90 days after commissioning
    REFILED_WITH_PENALTY = "REFILED_WITH_PENALTY"  # 10% reduction applied
    REJECTED = "REJECTED"                    # Inspection FAIL
    INELIGIBLE_COMMERCIAL = "INELIGIBLE_COMMERCIAL"
    INELIGIBLE_NO_SOLAR = "INELIGIBLE_NO_SOLAR"
    INELIGIBLE_FLAG = "INELIGIBLE_FLAG"      # subsidy_eligible == False
    PRIOR_YEAR_PENDING_RATE = "PRIOR_YEAR_PENDING_RATE"  # Commissioned < 1 April (EC-05)

class PaymentStatus(str, Enum):
    UNPAID = "UNPAID"
    OFFSET_BY_CREDIT = "OFFSET_BY_CREDIT"    # Fully settled by Credit Note
    PAID_ON_TIME = "PAID_ON_TIME"            # Paid <= Due Date (Bill Date + 15d)
    PAID_LATE = "PAID_LATE"                  # Paid > Due Date; late interest applied
```

### 2.5 Official Configuration & Constants Contract (`shared/config/ps081_rules.json`, `shared/config/settings.py`, `shared/validators/`)

To avoid hardcoded business rules inside calculation functions while strictly refusing to invent unstated rates:

1. **`shared/config/ps081_rules.json`** stores exact official constants stated verbatim in the PS-081 PDF brief:
   - **Plant Factor (`BR-10`):** `Decimal("0.25")`, `Decimal("24")` hours/day, last `3` accepted months.
   - **Domestic Slabs (`BR-02`):** `0–100` @ `Decimal("4.00")`, `101–200` @ `Decimal("5.50")`, `201–300` @ `Decimal("7.00")`, `>300` @ `Decimal("8.00")`.
   - **Commercial Flat (`BR-02`):** `Decimal("9.00")` / kWh.
   - **Fixed Charges (`BR-04`):** Domestic `Decimal("50.00")` / kW; Commercial `Decimal("150.00")` / kW.
   - **Electricity Duty (`BR-07`):** Domestic `Decimal("0.09")`; Commercial `Decimal("0.06")`.
   - **Feed-in Tariff (`BR-06`):** `Decimal("3.00")` / kWh.
   - **Central Subsidy (`BR-08`, `BR-09`):** First 2 kW @ `Decimal("30000.00")`, 3rd kW @ `Decimal("18000.00")`, cap `Decimal("78000.00")`; `90` days inspection limit; `Decimal("0.10")` re-filing penalty; `30` days tranche disbursement delay.
   - **Late Payment (`BR-11`):** `15` days grace period; `Decimal("0.015")` per month simple interest.
2. **`shared/config/settings.py`** loads these values via `load_engine_config()` into frozen dataclasses (`EngineConfig`, `TariffConfig`, `MeterValidationConfig`, `NetMeteringConfig`, `SettlementConfig`, `SubsidyConfig`, `PaymentConfig`, `PrecisionConfig`), keeping unconfirmed policy fields (`UQ-01`..`UQ-16`) as `None` so `require_resolved_policy(...) -> UnresolvedRuleError` triggers instead of guessing.
3. **`shared/validators/`** provides primitive (`primitives.py`) and cross-module boundary (`contract.py`) validators (`validate_consumer_record`, `validate_installation_record`, `validate_monthly_bill_record`, `validate_march_bill_for_settlement`, `validate_inspection_linkage`, `validate_payment_against_bill`).

### 2.6 Shared Exception Hierarchy (`shared/exceptions.py`)

- `SolarEngineError(Exception)` — base error for all modules.
- `ValidationError(SolarEngineError)` — invalid category, negative load/capacity/units, malformed dates, inspection date before commissioning date.
- `DuplicateRecordError(SolarEngineError)` — duplicate `consumer_id`, duplicate `installation_id`, or duplicate `(consumer_id, billing_year, billing_month)` reading.
- `EntityNotFoundError(SolarEngineError)` — meter reading, inspection, or payment referencing unknown `consumer_id`, `installation_id`, or `bill_id`.
- `ChronologyError(SolarEngineError)` — out-of-order monthly readings breaking bank carry-forward or March settlement timing.
- `IntegrationContractError(SolarEngineError)` — violation of invariant between Module 1 and Module 2 (e.g., negative bank balance or missing itemized charge component).
- `UnresolvedRuleError(SolarEngineError)` — triggered explicitly if an open brief ambiguity without configured rule data (e.g., `31 March` prior-year commissioning rate `UQ-08`) is reached at runtime rather than silently inventing a number.

---

## 3. Shared Data Contracts (DTO Schemas)

### 3.1 Input DTOs (Command Parser -> Modules)

| DTO Name | Consumed By | Fields (Exact Types) |
|---|---|---|
| `ConsumerRegistrationInput` | Module 1 | `consumer_id: str`, `consumer_name: str`, `category: ConsumerCategory`, `sanctioned_load_kw: Decimal`, `connection_date: date` |
| `SolarInstallationInput` | Module 1 | `installation_id: str`, `consumer_id: str`, `capacity_kwp: Decimal`, `commissioning_date: date`, `subsidy_eligible: bool` |
| `MonthlyReadingInput` | Module 1 | `consumer_id: str`, `billing_year: int`, `billing_month: int`, `import_kwh: Decimal`, `export_kwh: Decimal`, `reading_date: Optional[date]`, `bill_date: Optional[date]` |
| `InspectionEventInput` | Module 2 | `consumer_id: str`, `installation_id: str`, `inspection_date: date`, `result: InspectionResult`, `is_refiled: bool` |
| `PaymentInput` | Module 2 | `payment_id: str`, `consumer_id: str`, `bill_id: str`, `payment_date: date`, `amount_paid_rs: Decimal` |

### 3.2 Module 1 Output DTOs (Module 1 -> `shared` Contract -> Module 2 / Application)

#### A. `ConsumerRecord`
- `consumer_id: str`
- `consumer_name: str`
- `category: ConsumerCategory`
- `sanctioned_load_kw: Decimal`
- `connection_date: date`
- `has_solar: bool`

#### B. `SolarInstallationRecord`
- `installation_id: str`
- `consumer_id: str`
- `capacity_kwp: Decimal`
- `commissioning_date: date`
- `subsidy_eligible: bool`

#### C. `ValidatedReadingRecord`
- `reading_id: str`
- `consumer_id: str`
- `billing_year: int`
- `billing_month: int`
- `raw_import_kwh: Decimal`
- `raw_export_kwh: Decimal`
- `validated_import_kwh: Decimal`
- `validated_export_kwh: Decimal`
- `max_plausible_export_kwh: Optional[Decimal]` *(None if non-solar)*
- `validation_status: ReadingValidationStatus`
- `effective_export_kwh: Decimal`
- `forfeited_kwh: Decimal`
- `export_cap_status: ExportCapStatus`
- `audit_notes: tuple[str, ...]`

#### D. `MonthlyBillRecord` *(Critical Billing-to-Settlement Contract)*
- `bill_id: str`
- `consumer_id: str`
- `reading_id: str`
- `billing_year: int`
- `billing_month: int`
- `settlement_year: str` *(e.g. `"2026-2027"`)*
- `opening_bank_kwh: Decimal`
- `net_units_kwh: Decimal` *(validated import minus effective export)*
- `bank_drawn_kwh: Decimal`
- `surplus_banked_kwh: Decimal`
- `closing_bank_kwh: Decimal`
- `net_billed_units_kwh: Decimal`
- `billing_capacity_kw: Decimal` *(`max(load, capacity)` or `load`)*
- `fixed_charge_rs: Decimal`
- `energy_charge_rs: Decimal`
- `duty_base_rs: Decimal` *(equals `energy_charge_rs` normally; isolated for `EC-02` nonzero duty base when `bank_drawn == net > 0`)*
- `electricity_duty_rs: Decimal`
- `gross_bill_rs: Decimal` *(`fixed_charge_rs + energy_charge_rs + electricity_duty_rs`)*
- `bill_date: date`
- `due_date: date` *(`bill_date + timedelta(days=15)`)*
- `is_march_settlement_month: bool` *(`billing_month == 3`)*

> [!NOTE]
> **Why itemized charges (`fixed_charge_rs`, `energy_charge_rs`, `electricity_duty_rs`) MUST cross the contract:**
> `BR-11` requires late-payment interest to accrue on **energy and fixed charges only** (excluding electricity duty). If Module 1 passed only `gross_bill_rs`, Module 2 would have to subtract or recompute duty (duplicating Module 1 logic). Exporting the exact `Decimal` breakdown guarantees Module 2 computes `late_interest_base_rs = fixed_charge_rs + energy_charge_rs` with **zero** billing math duplication!

---

### 3.3 Module 2 Output DTOs (Module 2 -> `shared` Contract -> Application)

#### A. `AnnualSettlementRecord`
- `settlement_id: str`
- `consumer_id: str`
- `settlement_year: str`
- `march_bank_kwh: Decimal` *(consumed directly from March `MonthlyBillRecord.closing_bank_kwh`)*
- `feed_in_tariff_rate_rs: Decimal` *(`Decimal("3.00")`)*
- `credit_note_amount_rs: Decimal`
- `credit_note_issued: bool` *(`False` if `march_bank_kwh == 0` per `EC-07`)*
- `bank_reset_confirmed: bool` *(`True` effective 1 April)*
- `is_non_cash: bool` *(Always `True`)*
- `settlement_date: date` *(31 March of settlement year)*

#### B. `CreditLedgerState`
- `consumer_id: str`
- `billing_year: int`
- `billing_month: int`
- `opening_credit_rs: Decimal`
- `credit_added_rs: Decimal` *(if March credit issued)*
- `credit_applied_to_bill_rs: Decimal`
- `closing_credit_rs: Decimal` *(carried forward to next month per `BR-12`)*

#### C. `SubsidyRecord`
- `subsidy_id: str`
- `consumer_id: str`
- `installation_id: str`
- `capacity_kwp: Decimal`
- `commissioning_date: date`
- `base_subsidy_rs: Decimal`
- `inspection_date: Optional[date]`
- `inspection_result: InspectionResult`
- `days_to_inspection: Optional[int]`
- `is_lapsed: bool`
- `penalty_deduction_rs: Decimal`
- `final_subsidy_rs: Decimal`
- `scheduled_disbursement_date: Optional[date]` *(`inspection_date + 30 days` if `PASS`)*
- `status: SubsidyStatus`

#### D. `PaymentAdjustmentRecord`
- `payment_id: Optional[str]` *(None if unpaid yet; unique per recorded payment to block duplicates)*
- `bill_id: str`
- `consumer_id: str`
- `settlement_year: str` *(links payment to the relevant financial settlement cycle)*
- `settlement_id: Optional[str]` *(linked AnnualSettlementRecord ID when credit offset derives from settlement)*
- `billing_year: int`
- `billing_month: int`
- `gross_bill_rs: Decimal` *(copied from `MonthlyBillRecord`)*
- `credit_offset_applied_rs: Decimal` *(`<= gross_bill_rs`; never exceeds bill, never offsets interest)*
- `bill_principal_after_credit_rs: Decimal` *(`gross_bill_rs - credit_offset_applied_rs`)*
- `days_late: int` *(`0` if paid on/before `due_date` or Day 15)*
- `late_interest_base_rs: Decimal` *(`fixed_charge_rs + energy_charge_rs`)*
- `late_interest_rs: Decimal`
- `total_payable_rs: Decimal` *(`bill_principal_after_credit_rs + late_interest_rs`)*
- `amount_paid_rs: Decimal`
- `outstanding_balance_rs: Decimal`
- `payment_status: PaymentStatus`

---

### 3.4 Consolidated Application Output DTO (`application/report_formatter.py`)

`MonthlyConsumerLedger` joins records solely by ID & month:
- `ConsumerRecord` (`consumer_id`, `consumer_name`, `category`, `sanctioned_load_kw`)
- `SolarInstallationRecord` (optional)
- `ValidatedReadingRecord` (`validated_import_kwh`, `validated_export_kwh`, `forfeited_kwh`, `validation_status`, `export_cap_status`)
- `MonthlyBillRecord` (`opening_bank_kwh`, `net_units_kwh`, `bank_drawn_kwh`, `surplus_banked_kwh`, `closing_bank_kwh`, `net_billed_units_kwh`, `fixed_charge_rs`, `energy_charge_rs`, `electricity_duty_rs`, `gross_bill_rs`)
- `PaymentAdjustmentRecord` (`credit_offset_applied_rs`, `late_interest_rs`, `total_payable_rs`, `amount_paid_rs`, `payment_status`)
- `CreditLedgerState` (`closing_credit_rs`)

---

## 4. Module Interface Protocols (`shared/interfaces/`)

```python
class MeteringBillingProtocol(Protocol):
    def register_consumer(self, data: ConsumerRegistrationInput) -> ConsumerRecord: ...
    def register_solar_installation(self, data: SolarInstallationInput) -> SolarInstallationRecord: ...
    def get_consumer(self, consumer_id: str) -> ConsumerRecord: ...
    def get_installation(self, consumer_id: str) -> Optional[SolarInstallationRecord]: ...
    def list_consumers(self) -> tuple[ConsumerRecord, ...]: ...
    def process_monthly_reading(self, reading: MonthlyReadingInput) -> tuple[ValidatedReadingRecord, MonthlyBillRecord]: ...
    def detect_missing_readings(self, consumer_id: str, expected_periods: Sequence[BillingPeriod]) -> tuple[BillingPeriod, ...]: ...
    def get_bill(self, consumer_id: str, billing_year: int, billing_month: int) -> MonthlyBillRecord: ...
    def get_bill_history(self, consumer_id: str) -> tuple[MonthlyBillRecord, ...]: ...
    def get_reading_history(self, consumer_id: str) -> tuple[ValidatedReadingRecord, ...]: ...
    def get_current_bank_balance(self, consumer_id: str) -> Decimal: ...
    def get_audit_events(self) -> tuple[str, ...]: ...

class SettlementSubsidyProtocol(Protocol):
    def evaluate_subsidy(
        self,
        consumer: ConsumerRecord,
        installation: Optional[SolarInstallationRecord],
        inspection: Optional[InspectionEventInput] = None,
    ) -> SubsidyRecord: ...
    def apply_bill_credit_offset(
        self,
        bill: MonthlyBillRecord,
    ) -> tuple[PaymentAdjustmentRecord, CreditLedgerState]: ...
    def record_payment(
        self,
        bill: MonthlyBillRecord,
        payment: PaymentInput,
    ) -> PaymentAdjustmentRecord: ...
    def process_march_settlement(
        self,
        bill: MonthlyBillRecord,
        settlement_date: Optional[date] = None,
    ) -> AnnualSettlementRecord: ...
    def get_settlement(self, consumer_id: str, settlement_year: str) -> AnnualSettlementRecord: ...
    def get_settlement_history(self, consumer_id: str) -> tuple[AnnualSettlementRecord, ...]: ...
    def get_subsidy_record(self, installation_id: str) -> SubsidyRecord: ...
    def get_credit_balance(self, consumer_id: str) -> Decimal: ...
    def get_credit_history(self, consumer_id: str) -> tuple[CreditLedgerState, ...]: ...
    def get_payment_history(self, consumer_id: str) -> tuple[PaymentAdjustmentRecord, ...]: ...
    def format_credit_note_report(self, settlement: AnnualSettlementRecord) -> Optional[str]: ...
    def format_subsidy_schedule_report(self, records: Sequence[SubsidyRecord]) -> str: ...
    def format_settlement_summary_report(self, consumer_id: str) -> str: ...
```

---

## 5. End-to-End Integration & Coordination Rules

### 5.1 Chronological Monthly Cycle & Bank Reset Coordination
1. **Month-by-Month Sequencing:** `application/` sorts readings chronologically (`(billing_year, billing_month)`) and invokes `module_1.process_monthly_reading(reading)`.
2. **April 1 Bank Reset Invariant (`BR-01`, `BR-06`):**
   - Within a settlement year (`month = 4..12`, then `1..3`), `module_1` carries forward `closing_bank_kwh` into the next month's `opening_bank_kwh`.
   - At the end of `March` (`billing_month == 3`), `module_1` emits `MonthlyBillRecord` with `closing_bank_kwh` (the pre-reset March balance!) and `is_march_settlement_month = True`.
   - `application/` passes this March `MonthlyBillRecord` to `module_2.process_march_settlement(bill, settlement_date)`, which computes `credit_note_amount_rs = closing_bank_kwh * Decimal("3.00")`, suppresses printing if zero (`EC-07`), adds the credit to `CreditLedgerState`, and returns `bank_reset_confirmed = True`.
   - When `module_1` receives the next `April` (`billing_month == 4`) reading, `module_1` initializes `opening_bank_kwh = Decimal("0")` for the new settlement year.
   - **Why this works cleanly:** Module 1 handles energy units and settlement-year bank boundaries without importing Module 2; Module 2 handles monetary conversion and credit-note rollover without touching kWh banking logic.

### 5.2 Credit Note Offset & Late Interest Order (`BR-11`, `BR-12`, `EC-08`, `EC-12`)
1. Module 1 issues `MonthlyBillRecord` with `fixed_charge_rs`, `energy_charge_rs`, `electricity_duty_rs`, `gross_bill_rs`, `bill_date`, `due_date`.
2. Module 2 computes:
   - `credit_offset = min(available_credit_rs, gross_bill_rs)`
   - `bill_principal_after_credit = gross_bill_rs - credit_offset`
   - Remaining credit = `available_credit_rs - credit_offset` (carried forward to future months!).
3. If `payment` occurs after `due_date`:
   - `late_interest = (fixed_charge_rs + energy_charge_rs) * (0.015 / proration_days) * days_late`
   - **Contract Check (`EC-12`):** `credit_offset` MUST NOT reduce `late_interest_rs`. Even if `closing_credit_rs > 0` after bill offset, `late_interest_rs` remains payable by the consumer in cash!

### 5.3 Cross-Module Validation Invariants (Checked at Integration Boundaries)
- If required Module 1 DTO fields (`closing_bank_kwh`, `energy_charge_rs`, `fixed_charge_rs`, `electricity_duty_rs`, `gross_bill_rs`, `bill_date`, `due_date`, `settlement_year`) are missing or invalid, Module 2 raises `ValidationError` / `IntegrationContractError` immediately rather than inventing fallback values.
- `bill.gross_bill_rs == bill.fixed_charge_rs + bill.energy_charge_rs + bill.electricity_duty_rs`
- `bill.closing_bank_kwh >= Decimal("0")` and `bill.bank_drawn_kwh <= max(Decimal("0"), bill.net_units_kwh)`
- For March `MonthlyBillRecord`, `settlement.march_bank_kwh == bill.closing_bank_kwh`; duplicate settlements for `(consumer_id, settlement_year)` raise `DuplicateRecordError`.
- `adjustment.credit_offset_applied_rs <= bill.gross_bill_rs` (Credit note cannot exceed gross bill charges or absorb late interest); duplicate `payment_id` or duplicate settled `bill_id` raises `DuplicateRecordError`.
- `payment.consumer_id == bill.consumer_id` enforced on all linked payments.
- For commercial consumers or non-solar consumers, `subsidy.final_subsidy_rs == Decimal("0")`.

---

## 6. Integration Verification Test Contract (`tests/integration/`)

| Integration Test ID | Modules Exercised | Contract Invariant Verified |
|---|---|---|
| **`IT-01`** | `M1 -> shared -> M2` | Registered domestic solar consumer & installation DTOs transfer intact; Module 2 computes exact subsidy (including `2.5 kW -> Rs 69,000` and `>= 3 kW -> Rs 78,000` cap) and Day 90 vs Day 91 lapse. |
| **`IT-02`** | `M1 -> shared -> M2` | Non-solar consumer (no `SolarInstallationRecord`) bills accurately in M1 (`effective_export = 0`, fixed charge on load) and yields `INELIGIBLE_NO_SOLAR` (`Rs 0`) in M2. |
| **`IT-03`** | `M1 -> shared -> M2 -> app` | 12-month cycle (`Apr`–`Mar`) accumulates surplus bank in M1, settles remaining March balance at `Rs 3.00/kWh` in M2, resets April opening bank to `0` in M1, and carries unexhausted credit forward (`Apr` -> `May`). |
| **`IT-04`** | `M1 -> shared -> M2` | March closing bank `= 0 kWh` produces `credit_note_issued = False` in M2 (`EC-07`). |
| **`IT-05`** | `M1 -> shared -> M2` | Late payment after Day 15 triggers `1.5%/mo` simple interest on `(energy_charge_rs + fixed_charge_rs)` **excluding duty**; active credit note offsets principal bill charges ONLY and leaves `late_interest_rs` payable (`EC-12`). |
| **`IT-06`** | `M1 -> shared -> M2` | Capacity cap breach (`C > L` and `Export > Import`) marks `FORFEITED` in M1 and prevents inflated surplus from reaching March settlement in M2. |
| **`IT-07`** | `M1 -> shared -> M2` | `BR-10` implausible reading rejection & 3-month rolling estimation in M1 seamlessly produces consistent `MonthlyBillRecord` accepted by M2 without pipeline crash. |
| **`IT-08`** | `app + M1 + M2` | Full Week 2 DISCOM batch run (`15` consumers, `180` readings, `6` implausible) reproduces all `10` supplied expected consumer ledgers to exact `Decimal` equality. |

---

## 7. Complete Unresolved Questions Register (Zero Assumptions Made)

Because **never inventing rules, rates, dates, or formats** is mandatory, all unverified items discovered during brief & Week 1 inspection are locked below pending Week 2 sample files / evaluator confirmation:

| ID | Category | Unspecified Item / Ambiguity | Source Reference | Affected Module(s) |
|---|---|---|---|---|
| **`UQ-01`** | Input/Output Format | Exact command-file format (CSV vs JSON vs verb command lines) and exact CLI/output ledger layout. | Brief ("Command-file driven; no UI", Week 2 sample share) | `application` |
| **`UQ-02`** | Dates / Deadlines | How `bill_date` is determined for each monthly bill (provided in input file, end of month, or 1st of next month). | Brief `BR-11` ("15 days after the bill date") | `Module 1`, `Module 2` |
| **`UQ-03`** | Dataset Dates | Exact financial/calendar year(s) covered by the 12-month sample dataset (including leap-year check for February). | Brief (`EC-06` 28-day Feb, 12-month files) | `shared`, `Module 1`, `Module 2` |
| **`UQ-04`** | Plausibility (`BR-10`) | (a) Fallback rule if an implausible reading occurs in Month 1, 2, or 3 (`< 3` accepted prior months); (b) whether *"the month is estimated"* replaces **both** `import` & `export` or `export` only. | Brief `BR-10` | `Module 1` (`meter_validator`) |
| **`UQ-05`** | Estimation Window | Confirmation that an `ESTIMATED` month is excluded from subsequent `"last 3 accepted months"` windows (only `ACCEPTED` months qualify). | Brief `BR-10` | `Module 1` (`meter_validator`) |
| **`UQ-06`** | Rule Ordering | Whether `BR-05` export capacity cap (`FORFEITED`) still executes on an `ESTIMATED` export value when `C > L`. | Brief `BR-05` + `BR-10` | `Module 1` (`net_metering`) |
| **`UQ-07`** | Duty Base (`EC-02`) | Exact formula for *"Banked units exactly equal to net positive units - billed units zero but slab base nonzero for duty"* (e.g., whether duty applies to theoretical slab charge of pre-drawdown `net_units`). | Brief Edge Case 2 + `BR-07` | `Module 1` (`billing_engine`) |
| **`UQ-08`** | Prior-Year Subsidy | Exact prior-year subsidy rate/cap applied when commissioning date is `31 March` (or before `1 April`). | Brief Edge Case 5 (`EC-05`) | `Module 2` (`subsidy_engine`) |
| **`UQ-09`** | Subsidy Re-filing | Deadline rules for re-filing after Day 90 lapse, and handling if an initial inspection returns `FAIL` (can it be re-inspected within or after 90 days?). | Brief `BR-09` | `Module 2` (`subsidy_engine`) |
| **`UQ-10`** | Eligibility Precedence | Precedence between registration attribute `subsidy_eligible` flag vs statutory rules (`domestic` + `commissioning >= 1 April`), and fractional subsidy rounding. | Brief Requirement 1 + `BR-08` | `Module 2` (`subsidy_engine`) |
| **`UQ-11`** | Late Interest (`BR-11`) | (a) Daily proration denominator (`30` days vs actual calendar days in month vs `365/12`); (b) Day 16 accrued days (`1` day late past due date vs `16` days from bill date); (c) handling of partial/missing payments. | Brief `BR-11` | `Module 2` (`payment_engine`) |
| **`UQ-12`** | Credit Rollover & Payments | Whether unused credit notes roll over indefinitely across multiple financial years, and exact payment-allocation priority if a single payment covers bill principal + late interest. | Brief `BR-06`, `EC-08`, `BR-11` | `Module 2` (`annual_settlement`, `payment_engine`) |
| **`UQ-13`** | `Decimal` Rounding | Exact decimal places and rounding mode (`ROUND_HALF_UP` vs `ROUND_HALF_EVEN` to paise `0.01` vs whole Rupees/kWh) expected by DISCOM reference ledgers. | Brief ("must match expected output exactly") | `shared/precision.py` |
| **`UQ-14`** | Data Exceptions | System behavior for duplicate `(consumer, month)` readings (`EC-16`), missing month gaps, or non-zero export on non-solar consumers (5 non-solar consumers). | Brief ("15 consumers with 10 solar installations") | `Module 1` |
| **`UQ-15`** | Printing Semantics | Exact textual format of `"FORFEITED"` flag and how `"Print the consumer ledger for any month"` selects a month/consumer in CLI commands. | Brief Requirement 6 & `BR-05` | `application` |
| **`UQ-16`** | Stretch Goals | Confirmation whether optional stretch goals (virtual net metering across 3 flats, time-of-day export rates) remain excluded from core implementation phase. | Brief ("Stretch goals (optional)") | Out of Core Scope |

# Data Dictionary & Data Model Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Reconciled to Implemented Application (`M1`–`M6`)  
**Source of Truth:** [shared/models/records.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/models/records.py), [shared/models/inputs.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/models/inputs.py), [shared/models/enums.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/models/enums.py)  
**Persistence Model:** In-Memory Python Repository Stores (No Relational DB / No ORM)

---

## 1. Overview & Evolution From Week 1 Conceptual Model

The implemented data model replaces earlier conceptual `Float` types and the single coupled `MonthlyBillLedger` entity with:
1. **Strict `decimal.Decimal` precision** (`to_decimal()` in [shared/config/precision.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/precision.py)) rejecting binary `float` and `bool` values across every Rupee (`_rs`), energy (`_kwh`), and capacity (`_kw`, `_kwp`) attribute.
2. **Immutable Boundary DTOs (`@dataclass(frozen=True)`):** Command inputs ([inputs.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/models/inputs.py)) enter the pipeline; domain outputs ([records.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/models/records.py)) cross module boundaries without mutation.
3. **Clean Module Boundary Separation:** Module 1 emits `MonthlyBillRecord` (gross tariff, fixed charge, duty, closing bank); Module 2 tracks `CreditLedgerState`, `AnnualSettlementRecord`, `SubsidyRecord`, and `PaymentAdjustmentRecord`. The `application/` layer joins them read-only into `MonthlyConsumerLedger` solely for reporting.

---

## 2. Canonical Storage & Persistence Model

No external SQL/NoSQL database or ORM is used in PS-081 (per project scope). State is maintained deterministically inside encapsulated **in-memory Python dictionary repositories**:
- **Module 1 Repositories (`modules/module_1_metering_billing/`):**
  - `consumer/repository.py` — keyed by normalized `consumer_id`
  - `installation/repository.py` — keyed by `installation_id` and indexed `1:0..1` by `consumer_id`
  - `meter_readings/repository.py` — keyed by `(consumer_id, billing_year, billing_month)` with duplicate & chronological guards
  - `billing/repository.py` — stores generated `MonthlyBillRecord` history and audit trail events
- **Module 2 Repositories (`modules/module_2_settlement_subsidy/`):**
  - `annual_settlement/repository.py` — keyed by `(consumer_id, settlement_year)` preventing duplicate March settlements
  - `credits/repository.py` — tracks opening/added/applied/closing credit ledger states per consumer and month
  - `subsidy/repository.py` — stores latest `SubsidyRecord` and full chronological `inspection_history` per `installation_id`
  - `payments/repository.py` — stores `PaymentAdjustmentRecord` states keyed by `bill_id` and tracks seen `payment_id` keys

---

## 3. Canonical Enumerations (`shared/models/enums.py`)

| Enum Class | Exact Values | Domain Usage |
|---|---|---|
| `ConsumerCategory` | `"domestic"`, `"commercial"` | Tariff slabs, fixed rate, electricity duty, subsidy eligibility |
| `ReadingValidationStatus` | `"ACCEPTED"`, `"REJECTED_IMPLAUSIBLE"`, `"ESTIMATED"`, `"INVALID_INPUT"` | `BR-10` plausibility check & 3-month rolling estimation |
| `ExportCapStatus` | `"WITHIN_CAP"`, `"FORFEITED"`, `"NOT_APPLICABLE"` | `BR-05` capacity cap (`C > L`) & non-solar handling |
| `InspectionResult` | `"PASS"`, `"FAIL"`, `"PENDING"` | Technical inspection outcomes for capital subsidy (`BR-09`) |
| `SubsidyStatus` | `"ELIGIBLE_PENDING_INSPECTION"`, `"APPROVED_SCHEDULED"`, `"DISBURSED"`, `"LAPSED"`, `"REFILED_WITH_PENALTY"`, `"REJECTED"`, `"INELIGIBLE_COMMERCIAL"`, `"INELIGIBLE_NO_SOLAR"`, `"INELIGIBLE_FLAG"`, `"PRIOR_YEAR_PENDING_RATE"` | Complete subsidy compliance & tranche lifecycle (`BR-08`, `BR-09`, `EC-05`, `EC-14`) |
| `PaymentStatus` | `"UNPAID"`, `"PARTIALLY_PAID"`, `"OFFSET_BY_CREDIT"`, `"PAID_ON_TIME"`, `"PAID_LATE"` | Bill payment & credit-offset settlement state (`BR-11`, `BR-12`) |

---

## 4. Input Command DTOs (`shared/models/inputs.py`)

| DTO Class | Fields & Exact Python Types | Producer / Consumer |
|---|---|---|
| `ConsumerRegistrationInput` | `consumer_id: str`, `consumer_name: str`, `category: ConsumerCategory`, `sanctioned_load_kw: Decimal`, `connection_date: date` | `application/` -> Module 1 |
| `SolarInstallationInput` | `installation_id: str`, `consumer_id: str`, `capacity_kwp: Decimal`, `commissioning_date: date`, `subsidy_eligible: bool` | `application/` -> Module 1 |
| `MonthlyReadingInput` | `consumer_id: str`, `billing_year: int`, `billing_month: int`, `import_kwh: Decimal`, `export_kwh: Decimal`, `reading_date: date \| None = None`, `bill_date: date \| None = None`, `reading_id: str \| None = None` | `application/` -> Module 1 |
| `InspectionEventInput` | `consumer_id: str`, `installation_id: str`, `inspection_date: date`, `result: InspectionResult`, `is_refiled: bool = False` | `application/` -> Module 2 |
| `PaymentInput` | `payment_id: str`, `consumer_id: str`, `bill_id: str`, `payment_date: date`, `amount_paid_rs: Decimal` | `application/` -> Module 2 |

---

## 5. Domain & Integration Record Definitions (`shared/models/records.py`)

### 5.1 `ConsumerRecord` (Owned by Module 1)
- **Primary Key:** `consumer_id`

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `consumer_id` | `str` | PK, Unique, non-empty normalized | Unique DISCOM consumer identifier (e.g., `C101`) |
| `consumer_name` | `str` | Non-empty | Consumer or commercial establishment name |
| `category` | `ConsumerCategory` | `"domestic"` or `"commercial"` | Tariff & subsidy category |
| `sanctioned_load_kw` | `Decimal` | `> 0` | Approved grid connection load in kW |
| `connection_date` | `date` | Valid ISO date | Grid connection date |
| `has_solar` | `bool` | Default `False`, becomes `True` on solar link | Tracks grid-only vs solar prosumer |

### 5.2 `SolarInstallationRecord` (Owned by Module 1)
- **Primary Key:** `installation_id` | **Foreign Key:** `consumer_id` (`1:0..1` per consumer)

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `installation_id` | `str` | PK, Unique | Solar plant identifier (e.g., `SOL-101`) |
| `consumer_id` | `str` | FK -> `ConsumerRecord`, Unique | Linked consumer (`1` plant max per consumer) |
| `capacity_kwp` | `Decimal` | `> 0` | Peak DC plant capacity in kWp |
| `commissioning_date` | `date` | `>= consumer.connection_date` | Solar commissioning date |
| `subsidy_eligible` | `bool` | Required | Applicant subsidy eligibility declaration |

### 5.3 `ValidatedReadingRecord` (Owned by Module 1)
- **Primary Key:** `reading_id` (`READ:{consumer_id}:{YYYY}-{MM}` unless explicit) | **Foreign Key:** `consumer_id`

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `reading_id` | `str` | PK, Unique | Canonical deterministic reading ID |
| `consumer_id` | `str` | FK -> `ConsumerRecord` | Consumer ID |
| `billing_year` | `int` | `2000..2099` | Calendar year |
| `billing_month` | `int` | `1..12` | Calendar month |
| `raw_import_kwh` | `Decimal` | `>= 0` | Raw meter grid import |
| `raw_export_kwh` | `Decimal` | `>= 0` | Raw meter solar export |
| `validated_import_kwh` | `Decimal` | `>= 0` | Final import used for billing (or 3-mo estimate) |
| `validated_export_kwh` | `Decimal` | `>= 0` | Final export after plausibility / 3-mo estimation |
| `max_plausible_export_kwh` | `Decimal \| None` | `capacity_kwp * 24 * days * 0.25` (or `None` non-solar) | `BR-10` monthly plausibility ceiling |
| `validation_status` | `ReadingValidationStatus` | Enum | `ACCEPTED`, `REJECTED_IMPLAUSIBLE`, `ESTIMATED`, or `INVALID_INPUT` |
| `effective_export_kwh` | `Decimal` | Derived (`BR-05`) | Export admitted to netting after capacity cap |
| `forfeited_kwh` | `Decimal` | Derived (`BR-05`), `>= 0` | Export forfeited when `C > L` and `export > import` |
| `export_cap_status` | `ExportCapStatus` | Enum | `WITHIN_CAP`, `FORFEITED`, or `NOT_APPLICABLE` |
| `reading_date` | `date \| None` | Optional ISO date | Optional meter read date |
| `audit_notes` | `tuple[str, ...]` | Tuple of strings | Recorded `BR-10` estimation or `FORFEITED` audit entries |

### 5.4 `MonthlyBillRecord` (Module 1 Output Contract -> Consumed by Module 2)
- **Primary Key:** `bill_id` (`BILL:{consumer_id}:{YYYY}-{MM}`) | **Foreign Keys:** `consumer_id`, `reading_id`

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `bill_id` | `str` | PK, Unique | Canonical deterministic bill identifier |
| `consumer_id` | `str` | FK -> `ConsumerRecord` | Consumer ID |
| `reading_id` | `str` | FK -> `ValidatedReadingRecord` | Linked validated reading |
| `billing_year` | `int` | `2000..2099` | Billing calendar year |
| `billing_month` | `int` | `1..12` | Billing calendar month |
| `settlement_year` | `str` | `"YYYY-(YYYY+1)"` | Financial settlement cycle (April–March) |
| `opening_bank_kwh` | `Decimal` | `>= 0` (`0` on April reset) | Energy bank at start of month |
| `net_units_kwh` | `Decimal` | `validated_import_kwh - effective_export_kwh` | Net units (negative = surplus, positive = deficit) |
| `bank_drawn_kwh` | `Decimal` | `>= 0` | Banked kWh drawn prior to slab billing (`BR-03`) |
| `surplus_banked_kwh` | `Decimal` | `>= 0` | Negative net surplus added to bank (`BR-01`) |
| `closing_bank_kwh` | `Decimal` | `>= 0` | Pre-reset bank at end of month (preserved on March bill) |
| `net_billed_units_kwh` | `Decimal` | `>= 0` | Final kWh billed on slabs (`max(0, net_units - bank_drawn)`) |
| `billing_capacity_kw` | `Decimal` | `max(sanctioned_load_kw, capacity_kwp)` | Effective kW base for fixed charge (`BR-04`) |
| `fixed_charge_rs` | `Decimal` | `>= 0` | Monthly fixed charge |
| `energy_charge_rs` | `Decimal` | `>= 0` | Slab/flat energy charge on `net_billed_units_kwh` |
| `duty_base_rs` | `Decimal` | `>= 0` | Base amount used for statutory duty (`BR-07` / `EC-02`) |
| `electricity_duty_rs` | `Decimal` | `9%` domestic / `6%` commercial of `duty_base_rs` | Statutory electricity duty |
| `gross_bill_rs` | `Decimal` | `fixed_charge_rs + energy_charge_rs + electricity_duty_rs` | Total Module 1 gross bill |
| `bill_date` | `date` | ISO date | Bill issue date (`MonthlyReadingInput.bill_date` or resolved policy) |
| `due_date` | `date` | `bill_date + 15 days` | Interest-free grace due date (`BR-11`) |
| `is_march_settlement_month` | `bool` | `billing_month == 3` | Triggers Module 2 March annual settlement (`BR-06`) |

### 5.5 `AnnualSettlementRecord` (Owned by Module 2)
- **Primary Key:** `settlement_id` (`SET:{consumer_id}:{settlement_year}`) | **Foreign Key:** `consumer_id`

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `settlement_id` | `str` | PK, Unique | Canonical settlement identifier |
| `consumer_id` | `str` | FK -> `ConsumerRecord` | Consumer ID |
| `settlement_year` | `str` | e.g. `"2025-2026"` | Financial cycle settled |
| `march_bank_kwh` | `Decimal` | `== march_bill.closing_bank_kwh` | March closing banked units |
| `feed_in_tariff_rate_rs` | `Decimal` | `Decimal("3.00")` | Official settlement feed-in rate (`BR-06`) |
| `credit_note_amount_rs` | `Decimal` | `march_bank_kwh * feed_in_tariff_rate_rs` | Monetary value of non-cash credit note |
| `credit_note_issued` | `bool` | `credit_note_amount_rs > 0` | False when March bank is zero (`EC-07`) |
| `bank_reset_confirmed` | `bool` | `True` | Confirms settlement closure ahead of 1 April reset |
| `is_non_cash` | `bool` | `True` | Enforces non-cash statutory rule (`BR-06`) |
| `settlement_date` | `date` | Valid date (`<= 31 March` end of cycle) | Settlement processing date |

### 5.6 `CreditLedgerState` (Owned by Module 2)
- **Key:** `(consumer_id, billing_year, billing_month)` | **Foreign Key:** `consumer_id`

| Field Name | Python Type | Description |
|---|---|---|
| `consumer_id` | `str` | Consumer ID |
| `billing_year` | `int` | Calendar year of ledger state |
| `billing_month` | `int` | Calendar month of ledger state |
| `opening_credit_rs` | `Decimal` | Available non-cash credit carried into month |
| `credit_added_rs` | `Decimal` | Credit note deposited during March settlement |
| `credit_applied_to_bill_rs` | `Decimal` | Credit offset deducted against month's `gross_bill_rs` |
| `closing_credit_rs` | `Decimal` | Unexhausted credit carried forward (`EC-08`) |
| `source_settlement_ids` | `tuple[str, ...]` | Linked March settlement IDs backing balance |

### 5.7 `SubsidyRecord` (Owned by Module 2)
- **Primary Key:** `subsidy_id` (`SUB:{consumer_id}:{installation_id}`) | **Foreign Keys:** `consumer_id`, `installation_id`

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `subsidy_id` | `str` | PK, Unique | Canonical subsidy identifier |
| `consumer_id` | `str` | FK -> `ConsumerRecord` | Consumer ID |
| `installation_id` | `str` | FK -> `SolarInstallationRecord` (`NO_SOLAR` if absent) | Solar plant identifier |
| `capacity_kwp` | `Decimal` | `>= 0` (`0` if non-solar) | Standardized plant capacity matching `SolarInstallationRecord` |
| `base_subsidy_rs` | `Decimal` | Tiered (`0..78000`) | Pre-penalty subsidy from `BR-08` |
| `commissioning_date` | `date` | Valid date | Plant commissioning date (or connection date for non-solar) |
| `inspection_date` | `date \| None` | Optional | Latest inspection date |
| `inspection_result` | `InspectionResult` | `PASS \| FAIL \| PENDING` | Inspection outcome |
| `days_to_inspection` | `int \| None` | `inspection_date - commissioning_date` | Days elapsed to inspection (`90` vs `91` boundary) |
| `is_lapsed` | `bool` | True when `days > 90` | Application lapse flag (`BR-09`) |
| `penalty_deduction_rs` | `Decimal` | `10%` of `base_subsidy_rs` when lapsed + re-filed | Penalty deducted on late re-filing |
| `final_subsidy_rs` | `Decimal` | `>= 0` | Net approved subsidy (`base - penalty`, `0` if ineligible/rejected) |
| `scheduled_disbursement_date` | `date \| None` | `inspection_date + 30 days` on `PASS` | Scheduled single-tranche disbursement date (`BR-09`) |
| `status` | `SubsidyStatus` | Enum | Current subsidy lifecycle state |
| `inspection_history` | `tuple[InspectionEventInput, ...]` | Tuple | Ordered audit history of inspection/re-filing events |

### 5.8 `PaymentAdjustmentRecord` (Owned by Module 2)
- **Key:** `bill_id` (plus unique `payment_id` when paid) | **Foreign Keys:** `consumer_id`, `bill_id`, `settlement_id`

| Field Name | Python Type | Constraint / Rule | Description |
|---|---|---|---|
| `payment_id` | `str \| None` | Unique when settled | Payment transaction identifier |
| `bill_id` | `str` | FK -> `MonthlyBillRecord`, Unique | Linked Module 1 monthly bill |
| `consumer_id` | `str` | FK -> `ConsumerRecord` | Consumer ID |
| `settlement_year` | `str` | e.g. `"2025-2026"` | Financial cycle |
| `settlement_id` | `str \| None` | FK -> `AnnualSettlementRecord` | Linked annual settlement if active |
| `billing_year` | `int` | Calendar year | Bill calendar year |
| `billing_month` | `int` | Calendar month | Bill calendar month |
| `gross_bill_rs` | `Decimal` | Copied from `MonthlyBillRecord` | Gross bill before credit offset |
| `credit_offset_applied_rs` | `Decimal` | `<= gross_bill_rs` | Non-cash credit applied to bill principal (`BR-12`) |
| `bill_principal_after_credit_rs` | `Decimal` | `gross_bill_rs - credit_offset_applied_rs` | Cash principal remaining after credit offset |
| `payment_date` | `date \| None` | `>= bill_date` when paid | Payment receipt date |
| `days_late` | `int` | `>= 0` | Accrual days past grace (`> 15` days) |
| `late_interest_base_rs` | `Decimal` | `fixed_charge_rs + energy_charge_rs` | Excludes electricity duty & excludes credit offset (`BR-11`) |
| `late_interest_rs` | `Decimal` | `1.5%/mo` simple interest prorated | Late fee payable strictly in cash (`EC-12`) |
| `total_payable_rs` | `Decimal` | `bill_principal_after_credit_rs + late_interest_rs` | Total cash due |
| `amount_paid_rs` | `Decimal` | `>= 0` | Cash paid by consumer |
| `outstanding_balance_rs` | `Decimal` | `max(0, total_payable_rs - amount_paid_rs)` | Remaining unpaid balance |
| `payment_status` | `PaymentStatus` | Enum | `UNPAID`, `PARTIALLY_PAID`, `OFFSET_BY_CREDIT`, `PAID_ON_TIME`, or `PAID_LATE` |

### 5.9 `MonthlyConsumerLedger` (Read-Only Presentation DTO in `application/`)
Aggregates `consumer: ConsumerRecord`, `installation: SolarInstallationRecord | None`, `reading: ValidatedReadingRecord`, `bill: MonthlyBillRecord`, `payment_adjustment: PaymentAdjustmentRecord`, and `credit_state: CreditLedgerState` without recalculating any Module 1 or Module 2 figures.

---

## 6. Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    CONSUMER_RECORD ||--o| SOLAR_INSTALLATION_RECORD : owns
    CONSUMER_RECORD ||--o{ VALIDATED_READING_RECORD : generates
    CONSUMER_RECORD ||--o{ MONTHLY_BILL_RECORD : billed_to
    CONSUMER_RECORD ||--o{ ANNUAL_SETTLEMENT_RECORD : receives
    CONSUMER_RECORD ||--o{ CREDIT_LEDGER_STATE : tracks
    CONSUMER_RECORD ||--o{ SUBSIDY_RECORD : claims
    CONSUMER_RECORD ||--o{ PAYMENT_ADJUSTMENT_RECORD : settles

    SOLAR_INSTALLATION_RECORD ||--o| SUBSIDY_RECORD : qualifies_for
    VALIDATED_READING_RECORD ||--|| MONTHLY_BILL_RECORD : produces
    MONTHLY_BILL_RECORD ||--|| PAYMENT_ADJUSTMENT_RECORD : adjusted_by
    ANNUAL_SETTLEMENT_RECORD ||--o{ CREDIT_LEDGER_STATE : funds
```

---

## 7. Core Data Invariants
1. **At Most One Solar Plant per Consumer:** Validated in `installation/manager.py` (supports 5 non-solar consumers out of 15 cleanly).
2. **April–March Settlement Cycle:** Year key `"YYYY-(YYYY+1)"` runs from Month `4` to Month `3`; April (`month == 4`) resets energy bank to `Decimal("0")`.
3. **Immutable Handoff & No Float Drift:** Every monetary/unit attribute crosses module boundaries as `decimal.Decimal` inside frozen dataclasses.

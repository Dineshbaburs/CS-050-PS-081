# Module 2 Design Specification — Annual Settlement, Subsidy and Payment Engine

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Module Folder:** `modules/module_2_settlement_subsidy/`  
**Module Name:** Annual Settlement, Subsidy and Payment Engine  
**Module Owner:** **Edwin Sam Liju – 2460362** (`edwin.sam@btech.christuniversity.in`)  
**Current Phase:** **Reconciled to Implemented Module 2 (`M3` & `M6` Verified — `24/24` Module 2 Tests Passing)**  
**Primary Source of Truth:** Official PS-081 Assignment Brief (`Capstone Project Assignment – Team CS-050 – PS-081_ Rooftop Solar Net-Metering and Subsidy Settlement Engine.pdf`), [module-division.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md), and [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md).

> [!IMPORTANT]
> **Team Notice:** Evan Devanand P A (`2460365`) has been officially removed from Team CS-050. No work inside Module 2 is assigned to him.

---

## 1. Module Purpose, Scope & Boundaries

**Module 2 (`module_2_settlement_subsidy`)** is an independent, deterministic, fully testable back-end engine responsible for annual energy-bank settlement, non-cash credit note management, central capital subsidy evaluation and disbursement scheduling, payment tracking with late interest, and settlement/subsidy report generation.

### In Scope (Strict Module 2 Ownership)
1. **Annual Settlement (`BR-06`, `EC-07`):**
   - Consumes validated monthly billing records (`MonthlyBillRecord`) produced by Module 1 — specifically identifying the end-of-year March cycle (`billing_month == 3`) and settlement year (`April`–`March`).
   - Computes annual banked-unit settlement (`closing_bank_kwh * Rs 3.00/kWh`) without recalculating net energy or banking.
   - Issues non-cash Annual Settlement Credit Notes (suppressed if March bank balance is zero per `EC-07`), confirms `1 April` reset, prevents duplicate settlement per `(consumer_id, settlement_year)`, and preserves historical settlement records.
2. **Subsidy Processing (`BR-08`, `BR-09`, `EC-03`, `EC-04`, `EC-05`, `EC-14`):**
   - Evaluates statutory eligibility (`domestic`, commissioned `>= 1 April`, `has_solar == True`, `subsidy_eligible == True`) vs commercial (`Rs 0`) vs pre-1-April (`EC-05` unresolved hook).
   - Computes tiered central capital subsidy (`2 kW @ Rs 30,000`, `3rd kW @ Rs 18,000`, capped at `Rs 78,000`, fractional pro-rata e.g. `2.5 kW -> Rs 69,000`).
   - Enforces `90`-day technical inspection timeline (`Day 90 ALLOWED` vs `Day 91 LAPSED` with `10%` re-filing penalty), schedules single-tranche disbursement `30 days` after `PASS`, and maintains subsidy history & statuses.
3. **Payment Management (`BR-11`, `EC-11`, `EC-12`):**
   - Validates and records consumer payment events, linking them strictly to matching `consumer_id`, `bill_id`, and active `settlement_year` / credit settlement context.
   - Prevents duplicate payment records (`DuplicateRecordError`).
   - Evaluates `15`-day grace period from `bill_date`; calculates simple late interest at `1.5%` per month prorated by days exclusively on Module 1's `(energy_charge_rs + fixed_charge_rs)` (excluding electricity duty).
4. **Credit Management (`BR-06`, `BR-11`, `BR-12`, `EC-08`, `EC-12`):**
   - Maintains consumer credit balances (`CreditLedgerState`) in exact `Decimal`.
   - Applies available non-cash credits strictly to future bill principal (`gross_bill_rs`), carries unexhausted remainders forward month-to-month (`EC-08`), enforces non-cash rules, and prohibits credit notes from offsetting `late_interest_rs` (`EC-12`).
5. **Settlement Reports:**
   - Formats Module 2 domain reports clearly separated from calculation logic: Annual Settlement Credit Notes (suppressed when Rs `0`), Subsidy Disbursement Schedules, and Payment / Settlement Financial Summaries with accurate `Decimal` totals.

### Explicitly Out of Scope (Owned Elsewhere)
- Consumer registration, solar plant validation, meter reading plausibility (`0.25` PF) & 3-month rolling average (`BR-10`), capacity capping (`BR-05`), monthly netting/banking (`BR-01`, `BR-03`), fixed charges (`BR-04`), progressive slabs (`BR-02`), and electricity duty (`BR-07`) → **Module 1** (`module_1_metering_billing`).
- CLI command-file parsing, cross-module execution orchestration (`Module 1 -> Module 2`), or a competing standalone `main` application → **`application/`**.
- Duplicate dataclasses, validators, enums, exceptions, or rates inside Module 2 → strictly imported from root **`shared/`**.
- Unrequested stretch goals (*virtual net metering across 3 flats*, *time-of-day export rates*) → out of scope.

---

## 2. Official Business Rules & Edge Cases Owned by Module 2

| Rule / Edge Case | Summary Specification (From Official PS-081 Brief) | Responsible Subpackage | Configuration Parameterization (`shared/config.py`) |
|---|---|---|---|
| **`BR-06`** | March remaining banked units paid at feed-in tariff `Rs 3.00/kWh` as non-cash credit note adjustable against future bills only, never cash; bank resets to zero on `1 April`. | `annual_settlement/` + `credits/` | `SettlementConfig.feed_in_tariff_rs` (`Decimal("3.00")`), `settlement_month` (`3`) |
| **`BR-08`** | Domestic installations commissioned on/after `1 April`: `Rs 30,000/kW` for first `2 kW`, `Rs 18,000/kW` for `3rd kW`, `Rs 78,000` cap for `>= 3 kW`. Commercial gets no subsidy. | `subsidy/` | `SubsidyConfig` (tier limits, rates, cap, scheme start date) |
| **`BR-09`** | Subsidy released in `1` tranche `30` days after inspection `PASS`; inspection must occur within `90` days of commissioning else application lapses and must be re-filed (`10%` penalty reduction). | `subsidy/` | `SubsidyConfig` (`inspection_window_days=90`, `lapse_penalty_rate=0.10`, `disbursement_delay_days=30`) |
| **`BR-11`** | Bills unpaid `15` days after `bill_date` accrue `1.5%` per month simple interest on energy and fixed charges, prorated by days; credit notes cannot offset late-payment interest. | `payments/` + `credits/` | `PaymentConfig` (`grace_days=15`, `monthly_interest_rate=0.015`, proration hook) |
| **`BR-12` / `EC-08`** | Credit note larger than April bill pays bill to Rs `0` and carries forward remainder to May and future bills. | `credits/` | Non-expiring / configurable rollover policy (`M2-UQ-05`) |
| **`EC-03`** | `2.5 kW` installation → `2 * 30,000 + 0.5 * 18,000 = Rs 69,000`. | `subsidy/` | Exact `Decimal` tier arithmetic |
| **`EC-04`** | Inspection on `Day 90` (`ALLOWED`, `100%` subsidy) vs `Day 91` (`LAPSED`, `10%` reduction on re-file). | `subsidy/` | Boundary `days <= 90` |
| **`EC-05`** | Commissioning date `31 March` → prior-year subsidy rate applies *(no formula given in brief → isolated hook `M2-UQ-01`)* | `subsidy/` | Prior-year rate config / `UnresolvedRuleError` |
| **`EC-07`** | March settlement when banked units are `0` → no credit note generated or printed. | `annual_settlement/` + `reports/` | `credit_note_issued = False` guard |
| **`EC-11`** | Payment on `Day 15` (on time, Rs `0` interest) vs `Day 16` (late interest accrues). | `payments/` | Boundary `payment_date <= bill_date + 15d` |
| **`EC-12`** | Attempt to offset late interest with credit note → prohibited; interest must be settled directly. | `credits/` + `payments/` | Separate `bill_principal_after_credit_rs` vs `late_interest_rs` |
| **`EC-14`** | Commercial consumer or non-solar consumer → Rs `0` subsidy (`INELIGIBLE_*`). | `subsidy/` | Eligibility guard |

---

## 3. Planned Internal Directory & Component Structure

Module 2 resides at `modules/module_2_settlement_subsidy/` using the exact subpackage organization required:

```text
modules/module_2_settlement_subsidy/
├── __init__.py                         # Exports public Module2Engine & facade API
├── README.md                           # Standalone Module 2 docs, contract input format & usage instructions
├── annual_settlement/                  # Component 1: Annual Settlement Engine (BR-06, EC-07)
│   ├── __init__.py
│   ├── calculator.py                   # Pure settlement amount calculation (march_bank_kwh * feed_in_tariff)
│   ├── repository.py                   # Preserves AnnualSettlementRecord history & prevents duplicate year settlement
│   └── manager.py                      # Validates March MonthlyBillRecord completeness, settles & confirms 1 Apr reset
├── subsidy/                            # Component 2: Central Subsidy & Inspection Engine (BR-08, BR-09)
│   ├── __init__.py
│   ├── eligibility.py                  # Validates domestic, >= 1 Apr, solar installation, subsidy_eligible & pre-Apr hook
│   ├── calculator.py                   # Pure tiered subsidy (30k/18k/78k cap, pro-rata) & 10% re-file penalty
│   ├── inspection.py                   # Evaluates 90-day inspection window, lapse state & +30d disbursement date
│   ├── repository.py                   # Preserves SubsidyRecord lifecycle history
│   └── manager.py                      # Orchestrates subsidy evaluation from Module 1 records + InspectionEventInput
├── payments/                           # Component 3: Payment Validation & Late Interest Engine (BR-11, EC-11)
│   ├── __init__.py
│   ├── interest.py                     # Pure 1.5%/mo prorated simple interest on (energy_charge_rs + fixed_charge_rs)
│   ├── repository.py                   # Stores PaymentAdjustmentRecord linked to consumer, bill & settlement; blocks duplicates
│   └── manager.py                      # Validates payments, enforces 15d grace period & computes payable balance
├── credits/                            # Component 4: Non-Cash Credit Note Ledger (BR-06, BR-12, EC-08, EC-12)
│   ├── __init__.py
│   ├── repository.py                   # Preserves chronological CreditLedgerState history per consumer
│   └── manager.py                      # Deposits March credits, offsets bill principal only, enforces interest offset ban, carries remainder
├── reports/                            # Component 5: Module 2 Settlement & Subsidy Reports (Calculation-Free)
│   ├── __init__.py
│   ├── credit_note_report.py           # Formats Annual Settlement Credit Notes (suppresses zero-bank notes per EC-07)
│   ├── subsidy_schedule_report.py      # Formats Subsidy Disbursement Schedules with penalty & tranche status
│   └── summary_report.py               # Formats payment/credit adjustment totals & audit-verifiable Decimal summaries
├── boundary_validator.py               # Strict boundary validator for incoming Module 1 DTOs (never invents missing values)
├── engine.py                           # Module2SettlementSubsidyEngine implementing shared.interfaces.SettlementSubsidyProtocol
└── tests/                              # Component 7: Independent Module 2 Unit Tests (24 tests; Zero Module 1 dependency)
    ├── __init__.py
    ├── conftest.py                     # Validated contract-compliant MonthlyBillRecord & ConsumerRecord fixture builders
    ├── sample_inputs.json              # Standalone synthetic Module 2 contract fixture dataset
    ├── test_annual_settlement.py       # Valid settlement, missing data errors, zero-bank March (EC-07), duplicate settlement guard
    ├── test_subsidy.py                 # Commercial/non-solar exclusion, <=2/2.5/3+ kW tiers, Day 90 vs 91, 31 Mar hook, 30d tranche
    ├── test_payments.py                # Payment validation, Day 15 vs 16 grace, 1.5% interest (excl. duty), duplicate payment guard
    ├── test_credits.py                 # Credit rollover (EC-08), non-cash enforcement, ban on offsetting late interest (EC-12)
    ├── test_reports.py                 # Accuracy of Credit Note, Subsidy Schedule & Financial Totals (separated from math)
    ├── test_contract_validation.py     # Missing Module 1 field rejections, zero Module 1/application imports & zero-float audit
    └── test_module_2_standalone.py     # Standalone 12-month settlement, credit carryover & subsidy scenario verification
```

---

## 4. Shared Dependencies & Zero-Duplication Rules

Module 2 imports **only** from root `shared/` and Python standard library (`decimal`, `datetime`, `dataclasses`, `typing`). It must **never** import `modules/module_1_metering_billing/` or `application/`.

| Shared Component (`shared/`) | What Module 2 Consumes | Why Centralized |
|---|---|---|
| **`shared/models/`** | **Inputs from Module 1:** `ConsumerRecord`, `SolarInstallationRecord`, `MonthlyBillRecord`<br>**Command Inputs:** `InspectionEventInput`, `PaymentInput`<br>**Outputs:** `AnnualSettlementRecord`, `CreditLedgerState`, `SubsidyRecord`, `PaymentAdjustmentRecord` | Guarantees seamless Module 1 → Module 2 handoff with zero schema drift. |
| **`shared/models/enums.py`** | `ConsumerCategory`, `InspectionResult`, `SubsidyStatus`, `PaymentStatus` | Canonical statuses shared with reporting & integration tests. |
| **`shared/validators/`** | `require_non_empty_id`, `require_positive_decimal`, `require_non_negative_decimal`, `validate_date_order`, `validate_monthly_bill_record` | Consistent ID/date/amount/contract validation across both modules. |
| **`shared/exceptions/`** | `ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError` | Explicit failure reporting if Module 1 contract fields or inputs are missing/invalid. |
| **`shared/config/precision.py`** | `to_decimal()`, `ZERO`, `quantize_currency()` | Exact `Decimal` arithmetic matching `shared` precision rules. |
| **`shared/config/` (`settings.py`, `ps081_rules.json`)** | `EngineConfig` (`SettlementConfig`, `SubsidyConfig`, `PaymentConfig`) populated strictly from brief constants | Prevents hardcoded numbers inside formulas while protecting unresolved hooks (`M2-UQ-01`..`09`). |
| **`shared/interfaces/`** | `SettlementSubsidyProtocol` | Public contract implemented by `engine.py`. |

---

## 5. Consumption of Module 1 Inputs & Processing Pipeline

### 5.1 Contract Input Validation (`boundary_validator.py`)
Before running any calculation, Module 2 validates every incoming Module 1 record against `docs/integration-contract.md` and raises explicit errors rather than guessing missing fields:
- Checks `consumer_id` non-empty and matches between `ConsumerRecord`, `MonthlyBillRecord`, `SolarInstallationRecord`, `InspectionEventInput`, and `PaymentInput` (`ValidationError` / `IntegrationContractError` on mismatch).
- Checks `MonthlyBillRecord` provides non-null `Decimal` values (`energy_charge_rs >= 0`, `fixed_charge_rs >= 0`, `electricity_duty_rs >= 0`, `gross_bill_rs >= 0`, `closing_bank_kwh >= 0`), valid `(billing_year, billing_month)`, `settlement_year`, `bill_date`, and `due_date == bill_date + 15 days`.
- Verifies arithmetic invariant `gross_bill_rs == fixed_charge_rs + energy_charge_rs + electricity_duty_rs` (`IntegrationContractError` if violated — Module 2 **never recalculates** slabs or duty to "fix" bad upstream data).

### 5.2 Annual Settlement Execution (`process_march_settlement`)
1. Validates `bill.billing_month == 3` (`ValidationError` if non-March bill passed to March settlement).
2. Validates `(bill.consumer_id, bill.settlement_year)` has not already been settled (`DuplicateRecordError`).
3. Reads `march_bank_kwh = bill.closing_bank_kwh` directly from Module 1 output.
4. Computes `credit_note_amount_rs = march_bank_kwh * config.feed_in_tariff_rs` (`Rs 3.00/kWh`).
5. Sets `credit_note_issued = (march_bank_kwh > Decimal("0"))` (`EC-07`), `is_non_cash = True`, `bank_reset_confirmed = True`, and deposits any positive credit into `credits/manager.py` linked to `settlement_id`.
6. Persists immutable `AnnualSettlementRecord` in `annual_settlement/repository.py`.

### 5.3 Subsidy Evaluation (`evaluate_subsidy`)
1. Validates `consumer` and links `installation` (`if installation is None` → `INELIGIBLE_NO_SOLAR`, `Rs 0`).
2. Evaluates `consumer.category`: if `COMMERCIAL` → `INELIGIBLE_COMMERCIAL`, `Rs 0` (`EC-14`).
3. Evaluates `installation.subsidy_eligible` (`M2-UQ-03`): if `False` → `INELIGIBLE_FLAG`, `Rs 0`.
4. Checks `installation.commissioning_date`:
   - If `< April 1` (e.g., `31 March`, `EC-05`): consults `SubsidyConfig.prior_year_rate_policy` → raises `UnresolvedRuleError` until confirmed (`M2-UQ-01`).
   - If `>= April 1`: computes `base_subsidy_rs` across `2 kW @ 30k`, `2..3 kW @ 18k`, `>= 3 kW -> 78k` cap (`BR-08`).
5. If `inspection` is `None` (`PENDING`): status = `ELIGIBLE_PENDING_INSPECTION`.
6. Otherwise validates `inspection.inspection_date >= installation.commissioning_date` (`ValidationError`), computes `days_to_inspection`:
   - If `result == FAIL`: `status = REJECTED`, `final_subsidy_rs = 0`, `disbursement_date = None`.
   - If `days <= 90` and `result == PASS`: `is_lapsed = False`, `penalty = 0`, `final_subsidy_rs = base_subsidy_rs`, `disbursement_date = inspection_date + 30 days`, `status = APPROVED_SCHEDULED`.
   - If `days > 90`: `is_lapsed = True`; if not re-filed → `LAPSED`; if re-filed & `PASS` → `penalty = 0.10 * base_subsidy_rs`, `final_subsidy_rs = base_subsidy_rs - penalty`, `disbursement_date = inspection_date + 30 days`, `status = REFILED_WITH_PENALTY`.

### 5.4 Split Credit Offset & Payment Settlement (`apply_bill_credit_offset` + `record_payment`)
1. `apply_bill_credit_offset(bill)` consumes Module 1 `MonthlyBillRecord` once per `bill_id` (`DuplicateRecordError` if repeated), retrieving `opening_credit_rs` from `credits/manager.py`:
   - `credit_offset = min(opening_credit_rs, bill.gross_bill_rs)`
   - `bill_principal_after_credit = bill.gross_bill_rs - credit_offset`
   - `closing_credit_rs = opening_credit_rs - credit_offset`
   - Persists updated `CreditLedgerState` and initial `PaymentAdjustmentRecord` (`OFFSET_BY_CREDIT` or `UNPAID`).
2. `record_payment(bill, payment)` processes cash payments separately (with idempotent credit offset so delayed payments never deduct credit twice):
   - Validates `payment.consumer_id == bill.consumer_id`, `payment.bill_id == bill.bill_id`, `payment.payment_date >= bill.bill_date`, and `payment.amount_paid_rs >= 0`.
   - Checks `payment_id` uniqueness AND duplicate bill-settlement guard (`DuplicateRecordError` on repeat or over-settlement).
   - Computes `days_late` vs `bill.due_date` (`bill_date + 15 days`):
     - If `payment.payment_date <= bill.due_date`: `days_late = 0`, `late_interest_rs = Decimal("0.00")`.
     - If `payment.payment_date > bill.due_date`: `late_interest_base_rs = bill.fixed_charge_rs + bill.energy_charge_rs` (excludes `electricity_duty_rs`), applies `1.5%`/month simple interest prorated by days via `PaymentConfig` hooks (`M2-UQ-04`).
   - Enforces `EC-12` strict rule: `credit_offset` applies **never** to `late_interest_rs`! Total cash payable = `bill_principal_after_credit + late_interest_rs`.
   - Links `PaymentAdjustmentRecord` to `consumer_id`, `bill_id`, `settlement_year`, and active settlement ID.

---

## 6. Independent Unit Testing Plan (`modules/module_2_settlement_subsidy/tests/`)

All tests run via `pytest modules/module_2_settlement_subsidy/tests/` using synthetic `shared` DTO fixtures (`MonthlyBillRecord`, `ConsumerRecord`, `SolarInstallationRecord`) **with zero dependency on Module 1 runtime**:

| Required Test Category | Test File | Specific Cases Covered (Cross-Ref `docs/test-matrix.md` & `docs/integration-contract.md`) |
|---|---|---|
| **1. Valid annual settlement records** | `test_annual_settlement.py` | March settlement with positive banked kWh (`500 * 3.00 = Rs 1500` `TC-R06-01`), April 1 reset confirmation flag, settlement history retrieval by year. |
| **2. Missing settlement information** | `test_annual_settlement.py`, `test_contract_validation.py` | Missing March `closing_bank_kwh`, missing `settlement_year`, non-March record submitted to March settlement, empty IDs (`ValidationError` / `IntegrationContractError` — never inventing defaults). |
| **3. Settlement boundary conditions** | `test_annual_settlement.py`, `test_credits.py` | March closing bank `= 0` (`EC-07` / `TC-R06-02` -> no credit note printed), settlement rollover at April/March boundary, duplicate settlement for same `(consumer_id, settlement_year)` rejected. |
| **4. Subsidy eligibility** | `test_subsidy.py` | Commercial excluded (`EC-14` / `TC-R08-04`), non-solar consumer excluded (`INELIGIBLE_NO_SOLAR`), `subsidy_eligible=False` flag, commissioning `>= 1 April` vs `31 March` hook (`EC-05`), `PASS` vs `FAIL` vs `PENDING` (`TC-R09-03`). |
| **5. Subsidy calculation** | `test_subsidy.py` | `<= 2 kW` (`1.5 kW -> 45,000` `TC-R08-01`), fractional `2.5 kW` (`69,000` `EC-03` / `TC-R08-02`), `3 kW` & `>= 3 kW` cap (`5 kW -> 78,000` `TC-R08-03`), Day `90` (`100%`) vs Day `91` (`LAPSED` / `10%` penalty `EC-04` / `TC-R09-01..02`), tranche `+30` days. |
| **6. Payment validation** | `test_payments.py` | Valid payment linking to `consumer_id` & `bill_id`, mismatched `consumer_id`, negative `amount_paid_rs`, `payment_date < bill_date`, Day 15 (`0` interest) vs Day 16 (`1.5%/mo` simple interest on `energy + fixed` only `TC-R11-01..02`). |
| **7. Duplicate payments** | `test_payments.py` | Submitting duplicate `payment_id` or duplicate payment for an already-settled bill raises `DuplicateRecordError` without double-counting totals. |
| **8. Credit processing** | `test_credits.py` | Credit larger than April bill carries remainder to May (`EC-08` / `TC-R12-01`), smaller credit partial offset (`TC-R12-02`), non-cash check, prohibition on offsetting late interest (`EC-12` / `TC-R11-03`). |
| **9. Invalid financial records** | `test_contract_validation.py` | Rejecting `gross_bill_rs != fixed + energy + duty` (`IntegrationContractError`), negative charge values, missing `bill_date`/`due_date`, non-Decimal corruption guards. |
| **10. Settlement report accuracy** | `test_reports.py` | Verifying generated Credit Note statement (`EC-07` suppression), Subsidy Disbursement Schedule formatting, financial totals (`Decimal`) accuracy, and strict separation of `reports/` from math modules. |
| **11. Integration readiness with Module 1** | `test_contract_validation.py`, `test_module_2_standalone.py` | Consuming full 12-month contract fixture series matching Module 1's `MonthlyBillRecord` output specification (`IT-01..IT-07` shapes) with zero Module 1/application imports. |

---

## 7. Unclear Requirements Requiring Approval Before Implementation

Per project governance (*never invent tariff rates, subsidy values, formulas, settlement rules, eligibility conditions, interest rates, or dates/deadlines; report unclear requirements and wait for approval*), the following Module 2 ambiguities are flagged before coding:

| ID | Unclear Requirement / Rule Ambiguity | Official Brief Text / Gap | Proposed Safe Pre-Implementation Handling (Pending Approval / Week 2 Data) | Cross-Ref |
|---|---|---|---|---|
| **`M2-UQ-01`** | **Prior-Year Subsidy Rate for `31 March` Commissioning (`EC-05`)** | Edge Case 5 states: *"Commissioning date 31 March - subsidy rate of the prior year applies"*, without providing the prior-year subsidy rate, tiers, or cap. | Keep prior-year schedule in `SubsidyConfig.prior_year_rates` defaulting to `None`, raising `UnresolvedRuleError` if triggered until numerical formula is supplied. | `UQ-08` |
| **`M2-UQ-02`** | **Subsidy Re-Filing, Inspection `FAIL` & Timeline Semantics (`BR-09`)** | Brief requires inspection `<= 90` days (else lapse + re-file with `10%` reduction) and `30`-day tranche release after `PASS`. Unspecified: (a) max re-filing deadline after Day 90; (b) whether initial `FAIL` allows re-inspection (and whether a `PASS` crossing Day 90 incurs 10% penalty); (c) how re-filing is represented in input files. | Support explicit `is_refiled` flag in `InspectionEventInput`; isolate `FAIL`-retry rules behind configurable `SubsidyPolicy` hook pending Week 2 sample command structure. | `UQ-09` |
| **`M2-UQ-03`** | **`subsidy_eligible` Flag Precedence (`BR-08` + Req 1)** | Solar plant registration carries `subsidy_eligible` flag alongside `category` (`domestic`/`commercial`) and `commissioning_date`. Unclear whether an explicit `False` flag disqualifies an otherwise eligible domestic system. | Require BOTH statutory criteria (`domestic` + `commissioning >= 1 Apr`) AND `subsidy_eligible == True` to grant current-year subsidy; await confirmation. | `UQ-10` |
| **`M2-UQ-04`** | **Late Interest Daily Proration Denominator, Start Day & Partial Payments (`BR-11`)** | Brief mandates `1.5%` per month simple interest on energy + fixed charges, prorated by days, unpaid 15 days after bill date. Unspecified: (a) denominator (`30` days vs exact calendar days in month vs `365/12`); (b) Day 16 accrued days (`1` day overdue vs `16` days from bill date); (c) cutoff date for unpaid bills at end of run and partial vs duplicate payments. | Isolate proration denominator (`days_in_month` vs `30`) and day-count start (`due_date` vs `bill_date`) inside `PaymentConfig`; verify against Week 2 expected ledgers. | `UQ-11` |
| **`M2-UQ-05`** | **Credit Note Multi-Year Carry-Forward & Missing March Record (`BR-06`, `BR-12`)** | Unspecified: (a) whether unexhausted Credit Notes carry forward beyond one financial year or expire; (b) whether credit notes apply strictly to post-March bills (`April` onward) or can offset prior overdue principal; (c) behavior if a consumer's 12-month dataset lacks a March reading (`month == 3`) when settlement is triggered. | Allow carryover across future bills (`BR-12`), reject annual settlement explicitly if March `MonthlyBillRecord` is missing (never invent zero bank balance). | `UQ-12` |
| **`M2-UQ-06`** | **Payment Receipt Format & Cash Allocation Priority (`BR-11` + `BR-12`)** | Brief mentions *"Payment"* rules for late interest and credit offset prohibition (`EC-12`), without confirming whether Week 2 input files supply explicit payment event rows or payment status defaults, or partial payment allocation order (interest vs principal first). | Accept explicit `PaymentInput` DTOs in `payments/`; isolate allocation order in `PaymentPolicy` pending Week 2 sample files. | `UQ-01`, `UQ-12` |
| **`M2-UQ-07`** | **Module 2 `Decimal` Rounding Precision & Mode** | Unspecified exact scale (`0.01` paise vs integer Rupees) and rounding mode (`ROUND_HALF_UP` vs `ROUND_HALF_EVEN`) for settlement credit notes, `10%` penalized subsidies, and prorated simple interest. | Delegate all rounding exclusively to `shared/precision.py` so quantization matches Week 2 DISCOM expected outputs. | `UQ-13` |
| **`M2-UQ-08`** | **Settlement & Subsidy Report Layout (`Credit Notes`, `Subsidy Schedule`)** | Exact column headings, text vs CSV/JSON output structure, and whether aggregate batch totals are printed per file or per consumer (`EC-07` print suppression check). | Keep `reports/` isolated from calculation logic so output formatting adapts cleanly once Week 2 visible expected outputs are reviewed. | `UQ-01`, `UQ-15` |
| **`M2-UQ-09`** | **Missing Data Behavior in Batch Settlement Runs** | Confirmed rule: *"If required data is missing, report a clear validation error rather than inventing a value."* Unclear whether missing upstream data for 1 consumer should halt the entire batch or log a consumer-level `IntegrationContractError` and continue other valid consumers. | Raise structured exceptions from Module 2 (`ValidationError` / `IntegrationContractError`) cleanly; let `application/` orchestrator apply approved batch error-handling policy once defined. | `UQ-14` |

---

**Phase Stop Point:** Module 2 design specification is complete. **No code or source directories have been created.** Please review `M2-UQ-01`–`M2-UQ-09` (alongside `M1-UQ-01`–`M1-UQ-08`) and authorize Phase 1 (`shared/` + directory scaffolding) when ready.

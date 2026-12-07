# Final Evaluation & Viva Preparation Guide — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Active Team Members (Strictly 2):**
1. **Dinesh Babu R S (`2460360`)** — `dinesh.babu@btech.christuniversity.in` *(Lead Architect; Module 1 Owner)*
2. **Edwin Sam Liju (`2460362`)** — `edwin.sam@btech.christuniversity.in` *(Co-Architect; Module 2 Owner)*
*(Evan Devanand P A – `2460365` was officially removed during Week 1 and holds zero code, documentation, test, or viva ownership.)*

**Automated Verification Status:** **`73 Passed / 0 Failed / 0 Skipped`** (`.\.venv\Scripts\python.exe -m pytest -v`; see [docs/final-test-report.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md)).

---

## 1. Project Overview

**CS-050 · PS-081 (Rooftop Solar Net-Metering and Subsidy Settlement Engine)** is a pure Python 3.11+ command-file driven DISCOM back-end billing, net-metering, annual settlement, capital subsidy, and late-payment accounting engine. It operates strictly without a web UI or external database server and guarantees deterministic `decimal.Decimal` arithmetic across the April–March financial settlement year.

- **Input Modes Supported:** Dual-format batch input via `application/command_parser.py` (JSON batch files or pipe-delimited DISCOM command text files: `REGISTER_CONSUMER`, `REGISTER_SOLAR`, `INSPECTION`, `READING`, `PAYMENT`, `PRINT_LEDGER`).
- **Consumer Scope:** Handles both **solar prosumers** (bidirectional import/export meters, `0` or `1` installation per consumer) and **grid-only non-solar consumers** (such as the 5 grid-only accounts in the brief's 15-consumer / 10-solar design target).
- **Outputs Generated (`application/report_formatter.py`):**
  1. Monthly Consumer Ledgers (console + `monthly_ledgers.txt` & `requested_ledgers.txt`)
  2. Annual Settlement Credit Notes (console + `credit_notes.txt`, suppressed when March bank is `0`)
  3. Subsidy Disbursement Schedules (console + `subsidy_schedule.txt`)
  4. Consumer Financial & Credit Summaries (`settlement_summaries.txt`)
  5. Audit Trail & Non-Destructive Error Reports (console + `audit_and_errors.txt`) + `batch_summary.json`

---

## 2. Why This Project Is Needed

Manual spreadsheets or naïve grid-billing software fail rooftop solar DISCOM operations for five concrete regulatory reasons solved directly by this engine:

1. **Bidirectional Metering & Plausibility Fraud Prevention (`BR-10`):** Standard consumption billing only reads grid imports. Solar prosumers export surplus power back to the grid, requiring physical plausibility checks against plant capacity factor ($\text{kWp} \times 24 \times \text{days} \times 0.25$) and rolling 3-month `ACCEPTED` fallback estimation when a meter faults or reports impossible export spikes.
2. **Oversized Solar Anti-Arbitrage Protection (`BR-04`, `BR-05`):** Prosumers who install solar capacity exceeding their sanctioned load (`C > L`) must pay higher fixed charges ($\max(L, C)$) and forfeit monthly exports above `100%` of import instead of banking unlimited surplus.
3. **Exact Order of Bank Drawdown vs. Progressive Slabs (`BR-01`, `BR-03`, `BR-02`):** Drawing banked energy *before* progressive slab calculation changes which tariff tier (`Rs 4.00`..`Rs 8.00/kWh`) applies. Doing it in the wrong order yields wrong consumer bills.
4. **April–March Settlement Accounting & Credit Rules (`BR-06`, `BR-12`, `EC-07`, `EC-12`):** Unused kWh banked at 31 March monetizes at `Rs 3.00/kWh` into a **non-cash credit note** (never cash), resets energy banks to `0` on `1 April`, rolls unexhausted rupees across future bills (`EC-08`), and prohibits credit notes from paying late-payment interest (`EC-12`).
5. **Central Subsidy Compliance & Financial Precision (`BR-08`, `BR-09`, `BR-11`):** Subsidy disbursement depends on domestic status, commissioning date (`>= 1 April`), tiered capacity caps (`Rs 78,000`), a strict `90`-day inspection deadline (`10%` penalty on lapse/re-file), `+30`-day disbursement scheduling, `1.5%/mo` prorated late interest excluding electricity duty, and zero IEEE-754 floating-point drift (`Decimal`).

---

## 3. Architecture Explanation (4-Layer Acyclic Design)

The system obeys a strict **Directed Acyclic Dependency Graph (DAG)** with zero circular dependencies and zero cross-module imports:

```text
data/input/ & data/sample/  (Command files, JSON datasets & external rule overrides)
              │
              ▼
application/  (main.py · command_parser.py · orchestrator.py · report_formatter.py)
   │                                              │
   ├── calls MeteringBillingProtocol              └── passes frozen DTOs to SettlementSubsidyProtocol
   ▼                                              ▼
modules/module_1_metering_billing/             modules/module_2_settlement_subsidy/
  ├── consumer/        (registration & store)    ├── annual_settlement/  (March Rs 3/kWh settlement)
  ├── installation/    (1:0..1 solar plants)     ├── credits/            (non-cash rollover ledger)
  ├── meter_readings/  (0.25 PF & 3-mo avg)      ├── subsidy/            (tiers, 90d lapse, 30d payout)
  ├── net_metering/    (FORFEITED cap & bank)    ├── payments/           (15d grace & 1.5% simple int.)
  ├── billing/         (fixed, slabs, duty, repo)├── reports/            (Credit Note, Subsidy, Summary)
  └── engine.py        (Module1 facade)          ├── boundary_validator.py
                                                 └── engine.py           (Module2 facade)
   │                                              │
   └──────────────────► shared/ ◄─────────────────┘
        ├── exceptions/   (SolarEngineError & 7 semantic subclasses)
        ├── config/       (ps081_rules.json, settings.py, precision.py, periods.py)
        ├── models/       (enums.py, identifiers.py, inputs.py, records.py)
        ├── validators/   (primitives.py, contract.py)
        └── interfaces/   (MeteringBillingProtocol, SettlementSubsidyProtocol)
```

### Key Design Patterns Used
1. **Dependency Inversion via Protocols (`shared/interfaces/`):** Both `Module1MeteringBillingEngine` and `Module2SettlementSubsidyEngine` implement `@runtime_checkable` `Protocol` interfaces (`MeteringBillingProtocol` with 12 methods, `SettlementSubsidyProtocol` with 13 methods). `application/` depends on those contracts and engine entry classes rather than internal package calculators or repositories.
2. **Immutable Boundary DTOs (`shared/models/records.py`):** Every record passed across modules (`ConsumerRecord`, `SolarInstallationRecord`, `ValidatedReadingRecord`, `MonthlyBillRecord`, `AnnualSettlementRecord`, `CreditLedgerState`, `SubsidyRecord`, `PaymentAdjustmentRecord`) is `@dataclass(frozen=True)`. Neither module can mutate the other's objects.
3. **Splitting Calculation Logic From State & Reporting:** Formulas live in pure functions (zero I/O); repositories store dictionary snapshots in memory; `reports/` & `billing/formatter.py` & `application/report_formatter.py` format output strictly without recomputing tariffs, interest, or subsidies (verified statically by AST test `M2-22`).
4. **Externalized Configuration & Explicit Ambiguity Protection ([shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json)):** Brief rates load into frozen `EngineConfig` dataclasses via `load_engine_config()`. Ambiguous edge mechanics unspecified in the brief default to `null` and invoke `require_resolved_policy(...) -> UnresolvedRuleError` rather than silently guessing.
5. **In-Memory Repositories (No Relational DB):** Dictionary-backed repositories in each subpackage satisfy the command-file engine specification cleanly without SQLite/ORM setup overhead.

---

## 4. Detailed Explanation of Each Layer & Module

### 4.1 Foundation Layer (`shared/`)
- **`shared/exceptions/errors.py`:** `SolarEngineError` base class carrying `(message, code, details)` plus `ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError`, and `ConfigurationError`.
- **`shared/config/`:**
  - `precision.py`: `to_decimal()` (rejects `bool`, binary `float`, `NaN`, `Infinity`), `quantize_currency()`, `quantize_kwh()`, `format_currency_inr()`.
  - `periods.py`: `BillingPeriod`, `parse_iso_date()`, `days_in_month()` (handles 28-day vs leap 29-day February), `get_settlement_year()` (Apr–Mar `"YYYY-(YYYY+1)"`), `compute_due_date()` (`+15` days), `days_elapsed()`, `expected_settlement_periods()`.
  - `settings.py` & `ps081_rules.json`: Typed frozen configs (`TariffConfig`, `MeterValidationConfig`, `NetMeteringConfig`, `SettlementConfig`, `SubsidyConfig`, `PaymentConfig`, `PrecisionConfig`, `EngineConfig`).
- **`shared/models/`:** Canonical enums (`enums.py`), deterministic ID builders (`READ:...`, `BILL:...`, `SET:...`, `SUB:...`, `identifiers.py`), input command DTOs (`inputs.py`), and frozen domain records (`records.py`).
- **`shared/validators/`:** Primitive validators (`primitives.py`) and cross-module invariant checks (`contract.py`: `validate_monthly_bill_record`, `validate_march_bill_for_settlement`, `validate_inspection_linkage`, `validate_payment_against_bill`).

### 4.2 Module 1 — Solar Metering & Billing Engine ([modules/module_1_metering_billing/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/README.md))
- **Owner:** Dinesh Babu R S (`2460360`) | **Imports:** Stdlib + `shared/` ONLY (zero Module 2 or `application` imports).
- **Subpackages:**
  1. `consumer/` (`manager.py`, `repository.py`): Registers & looks up consumers; blocks duplicate IDs and invalid categories/loads.
  2. `installation/` (`manager.py`, `repository.py`): Links `0` or `1` rooftop plant to an existing consumer (`commissioning_date >= connection_date`); cleanly supports non-solar accounts (`get_installation(...) -> None`).
  3. `meter_readings/` (`plausibility.py`, `estimator.py`, `manager.py`, `repository.py`): Enforces chronological continuity, blocks duplicate `(consumer_id, year, month)`, evaluates `BR-10` ceiling, logs `REJECTED_IMPLAUSIBLE`, estimates via last `3` strictly `ACCEPTED` months (`ESTIMATED`), detects missing months (`detect_missing_readings`), and guards early-month / missing-reading / non-solar-nonzero-export policy hooks.
  4. `net_metering/` (`capacity_cap.py`, `banking.py`, `manager.py`): Applies `BR-05` `100%` import cap when `solar_kwp > sanctioned_load_kw` (`FORFEITED`), executes April 1 bank opening reset (`opening_bank_kwh = 0`), computes `net = import - effective_export`, deposits negative surplus, and draws banked units **before** tariff slabs (`BR-03`).
  5. `billing/` (`fixed_charge.py`, `tariff_slabs.py`, `electricity_duty.py`, `calculator.py`, `repository.py`, `formatter.py`): Computes fixed charge on `max(load, solar)`, telescopic domestic slabs / `Rs 9.00` commercial flat rate on `net_billed_units_kwh`, `9%` / `6%` statutory duty (`EC-02` hook isolated in `electricity_duty.py`), preserves bill/reading history & audit events, and prevents duplicate billing.
  6. `engine.py` (`Module1MeteringBillingEngine`): Implements `MeteringBillingProtocol` and stages calculation before atomic commit so a failing mid-cycle validation never corrupts historical bank balances.

### 4.3 Module 2 — Annual Settlement, Subsidy & Payment Engine ([modules/module_2_settlement_subsidy/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/README.md))
- **Owner:** Edwin Sam Liju (`2460362`) | **Imports:** Stdlib + `shared/` ONLY (zero Module 1 or `application` imports).
- **Subpackages:**
  1. `boundary_validator.py`: Strictly validates every incoming Module 1 `ConsumerRecord`, `SolarInstallationRecord`, `MonthlyBillRecord`, `InspectionEventInput`, and `PaymentInput` (verifying `gross == fixed + energy + duty`, valid bank drawdown, date order, and ID alignment via `IntegrationContractError` / `ValidationError`, never recalculating tariffs or inventing missing fields).
  2. `annual_settlement/` (`calculator.py`, `manager.py`, `repository.py`): Processes March (`billing_month == 3`) `MonthlyBillRecord` closing bank at `Rs 3.00/kWh`, marks `credit_note_issued = False` when bank is `0` (`EC-07`), confirms `1 April` reset (`bank_reset_confirmed = True`), enforces `is_non_cash = True`, blocks duplicate settlement per `(consumer_id, settlement_year)`, and stores multi-year history.
  3. `credits/` (`manager.py`, `repository.py`): Deposits non-cash credit notes, applies credit offsets strictly to `gross_bill_rs` (never `late_interest_rs` per `EC-12`), carries remainder forward across months (`EC-08`), prevents duplicate offset per `bill_id`, and checks `multi_year_credit_rollover` policy at cycle boundaries.
  4. `subsidy/` (`eligibility.py`, `calculator.py`, `inspection.py`, `manager.py`, `repository.py`): Evaluates eligibility (excludes `commercial` & non-solar with `Rs 0`, isolates `31 March` prior-year `EC-05` hook and `subsidy_eligible` flag hook), computes tiered base subsidy (`<=2 kW @ 30k`, `2..3 @ 18k`, cap `78k`), tracks inspection windows (`<= 90` days `PASS` -> `100%`, Day `91+` -> `LAPSED`, re-filed `PASS` -> `10%` penalty reduction), schedules single tranche `+30` days after `PASS`, and preserves `inspection_history`.
  5. `payments/` (`interest.py`, `manager.py`, `repository.py`): Enforces unique `payment_id` and single full settlement per `bill_id`, checks 15-day grace period (`payment_date <= bill.due_date` -> `Rs 0` interest), computes `1.5%/mo` prorated simple interest exclusively on `(fixed_charge_rs + energy_charge_rs)` excluding duty & credit offsets, and uses atomic commit/rollback.
  6. `reports/` (`credit_note_report.py`, `subsidy_schedule_report.py`, `summary_report.py`): Calculation-free report printers (`format_credit_note_report` returns `None` when `EC-07` zero bank applies).
  7. `engine.py` (`Module2SettlementSubsidyEngine`): Implements `SettlementSubsidyProtocol`.

### 4.4 Application Layer (`application/`)
- **Owners:** Shared (`Dinesh` & `Edwin`) | **Imports:** `shared/` + engine classes (`Module1MeteringBillingEngine`, `Module2SettlementSubsidyEngine`).
- **`command_parser.py`:** Parses `.json` and pipe-delimited `.txt`/`.cmd` DISCOM files into `ParsedBatchInput`, collecting malformed rows into `BatchErrorRecord` instead of crashing silently.
- **`orchestrator.py`:** Runs consumers -> installations -> chronologically sorted periods (`M1` -> `M2` offset -> `M2` payment -> `M2` March settlement) -> subsidies -> missing-period detection -> read-only `MonthlyConsumerLedger` assembly.
- **`report_formatter.py` & `main.py`:** Prints console sections, writes 7 files into `data/output/`, deduplicates `--ledger CONSUMER:YYYY-MM` queries (`_dedupe_queries`), and returns POSIX exit codes (`0` success, `1` fatal/file error, `2` `--strict` batch errors).

---

## 5. End-to-End Data Flow & Intra-March Sequencing

A critical architectural invariant solved during integration review (`AR-04`) is **intra-March execution ordering**:

```text
Within each sorted (billing_year, billing_month) period:
  1. module1.process_monthly_reading(reading)
        -> emits (ValidatedReadingRecord, MonthlyBillRecord)
        -> if month == 4 after prior cycle: opening_bank_kwh reset to 0 (BR-06)
        -> if month == 3: closing_bank_kwh preserved pre-reset for settlement
  2. module2.apply_bill_credit_offset(bill)
        -> offsets bill.gross_bill_rs using ONLY previously settled opening credit
  3. module2.record_payment(bill, payment)   [if payment for bill_id exists]
        -> settles cash due + computes 1.5%/mo interest excl. duty & credits
  4. [ONLY IF bill.is_march_settlement_month]:
     module2.process_march_settlement(bill)
        -> converts march_bank_kwh * Rs 3.00 into new non-cash credit note
        -> available starting April (NEVER offsets March's own bill!)
```

Why this order matters: If Step 4 executed *before* Step 2 in March, March's newly minted credit note would illegally offset March's own bill instead of rolling forward to **future** bills (`BR-06`, `BR-12`). Splitting `SettlementSubsidyProtocol` into `apply_bill_credit_offset`, `record_payment`, and `process_march_settlement` eliminates both March self-offset and double-credit deductions on delayed cash payments.

---

## 6. Complete Business Rules & Edge Cases Quick Reference

### Core Business Rules (`BR-01` – `BR-12`)
| Rule | Exact Formula / Rule |
|---|---|
| **`BR-01`** | $\text{net} = \text{import} - \text{effective\_export}$; $\text{net} < 0 \implies \text{bank} += |\text{net}|$; carries monthly Apr–Mar. |
| **`BR-02`** | Applied strictly to $\text{net\_billed\_units}$: Domestic `0–100 @ Rs 4.00`, `101–200 @ Rs 5.50`, `201–300 @ Rs 7.00`, `>300 @ Rs 8.00`; Commercial flat `Rs 9.00/kWh`. |
| **`BR-03`** | In a positive-net month, draw $\min(\text{bank}, \text{net})$ **before** evaluating tariff slabs. |
| **`BR-04`** | $\text{Fixed} = \max(L, C) \times \text{rate}$ (`Rs 50/kW` domestic, `Rs 150/kW` commercial; $K = L$ if non-solar). |
| **`BR-05`** | If $C > L$ and $\text{export} > \text{import}$: $\text{effective\_export} = \text{import}$, $\text{forfeited} = \text{export} - \text{import}$ (`FORFEITED`). |
| **`BR-06`** | 31 March remaining bank converts @ `Rs 3.00/kWh` to non-cash Credit Note; bank resets to `0` on `1 April`. |
| **`BR-07`** | Electricity Duty: `9%` domestic, `6%` commercial on energy charge only (min bill = Fixed + Duty on 0 energy). |
| **`BR-08`** | Domestic (`>= 1 Apr`): first `2 kW @ Rs 30,000/kW` + `2..3 kW @ Rs 18,000/kW`, capped at `Rs 78,000`. Commercial = `Rs 0`. |
| **`BR-09`** | Single-tranche payout `+30` days after `PASS`; inspection must occur `<= 90` days after commissioning else `LAPSED`, re-file w/ `10%` reduction. |
| **`BR-10`** | Export $> \text{kWp} \times 24 \times \text{days} \times 0.25 \implies$ `REJECTED_IMPLAUSIBLE`, replaced by mean of last `3` `ACCEPTED` months. |
| **`BR-11`** | Unpaid `> 15` days after `bill_date` accrues `1.5%/mo` simple interest on `(fixed + energy)` excl. duty, prorated by days; credit cannot pay interest. |
| **`BR-12`** | Unused Credit Note reduces future bill principal (`gross_bill_rs`) down to `Rs 0.00` and carries forward remainder (`EC-08`). |

### Key Edge Cases Tested (`EC-01` – `EC-16`)
- **`EC-01` (Net = 0):** Bill equals fixed charge + `Rs 0.00` duty (`QA-01`: `Rs 150.00` for `3 kW` domestic).
- **`EC-02` (Bank == Positive Net):** Energy billed `= Rs 0.00`; duty base isolated via `ec02_zero_billed_duty_policy` (`"pre_drawdown_slab_charge"` -> `Rs 60.75` vs `"zero_duty"` -> `Rs 0.00` vs `None` -> `UnresolvedRuleError`).
- **`EC-03` (Fractional `2.5 kW`):** $2 \times 30{,}000 + 0.5 \times 18{,}000 = \text{Rs } 69{,}000.00$.
- **`EC-04` (Day 90 vs Day 91):** Day `90` -> `100%` (`APPROVED_SCHEDULED`); Day `91` -> `LAPSED` (`0` approved until `is_refiled=True` -> `10%` deduction -> `REFILED_WITH_PENALTY`).
- **`EC-05` (`31 March` Commissioning):** Prior-year schedule applies; raises `UnresolvedRuleError` (`PRIOR_YEAR_SUBSIDY_UNRESOLVED`) under default `ps081_rules.json` rather than inventing prior-year rates.
- **`EC-06` (28-Day vs 29-Day Feb):** Standard Feb (`2026-02`) threshold for `4 kWp`: $4 \times 24 \times 28 \times 0.25 = 672\text{ kWh}$ (`700` rejected); Leap Feb (`2024-02`): $4 \times 24 \times 29 \times 0.25 = 696\text{ kWh}$ (`690` accepted).
- **`EC-07` (Zero March Bank):** `credit_note_issued = False`, `format_credit_note_report(...) -> None` (not printed).
- **`EC-08` (Credit Rollover):** Credit larger than April bill settles April principal to `0.00` and carries remainder into May.
- **`EC-09`–`EC-16`:** `C > L` fixed override (`EC-09`), `C > L` `FORFEITED` logging (`EC-10`), Day `15` (`Rs 0`) vs Day `16+` interest (`EC-11`), credit ban on late interest (`EC-12`), invalid/negative inputs & duplicate consumers/readings/payments (`EC-13`, `EC-15`, `EC-16`).

---

## 7. Worked Numerical Calculations (Verified Against Engine Output)

### 7.1 Sample CLI Execution (`C301` in [data/input/sample_discom_commands.txt](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/input/sample_discom_commands.txt))
- **Master Data:** `C301 | Rohan Verma | domestic | 3.0 kW | 2024-06-01`, `SOL-301 | 3.0 kWp | 2025-04-01 | eligible=true`, `INSPECTION | 2025-06-01 | PASS | is_refiled=false`.
- **Subsidy (`BR-08`, `BR-09`):** Commissioned `2025-04-01` (`>= 1 Apr`); capacity `3.0 kWp` -> `2 * 30,000 + 1 * 18,000 = Rs 78,000.00`. Inspected `2025-06-01` -> `days_to_inspection = 61 <= 90` -> `APPROVED_SCHEDULED`, `Penalty = Rs 0.00`, `Scheduled Payout = 2025-06-01 + 30d = 2025-07-01`.
- **March `2026-03` (`100` Import, `300` Export):**
  - Plausibility (`31` days): $3.0 \times 24 \times 31 \times 0.25 = 558.00\text{ kWh}$. `300 <= 558` -> `ACCEPTED`.
  - Capacity cap: $3.0 \le 3.0 \implies \text{WITHIN\_CAP}$, `forfeited_kwh = 0`.
  - Net & Bank: `100 - 300 = -200` -> `added = 200`, `closing_bank_kwh = 200`, `net_billed = 0`.
  - Charges: `Fixed = 3.0 * 50 = Rs 150.00`, `Energy = Rs 0.00`, `Duty = Rs 0.00`, `Gross = Rs 150.00`.
  - March Settlement (executed *after* March offset): `Credit Offset Applied = Rs 0.00`; `SET:C301:2025-2026 = 200 kWh * Rs 3.00 = Rs 600.00` non-cash Credit Note.
- **April `2026-04` (`250` Import, `100` Export):**
  - April 1 Bank Reset: `opening_bank_kwh = 0 kWh`.
  - Net Billed: `250 - 100 = 150 kWh`.
  - Slabs (`BR-02`): `100 * 4.00 + 50 * 5.50 = 400.00 + 275.00 = Rs 675.00`.
  - Fixed & Duty: `Fixed = Rs 150.00`; `Duty = 9% * 675.00 = Rs 60.75`; `Gross Bill = 150 + 675 + 60.75 = Rs 885.75`.
  - Credit Note Offset (`BR-12`): `Applied = min(600.00, 885.75) = Rs 600.00`; `Credit Closing = Rs 0.00`; `Net Payable = Rs 285.75`.

### 7.2 Late Interest Excluding Duty + Credit Interest Ban (`BR-11`, `EC-12`)
Suppose `Gross = Rs 1,190.00` (`Fixed Rs 150.00 + Energy Rs 950.00 + Duty Rs 90.00`), available Credit Note `= Rs 1,254.00` (larger than bill + interest!), and payment arrives on **Day 25** (`10` days past `due_date`):
- `credit_offset_applied_rs = min(1254.00, 1190.00) = Rs 1,190.00` -> `bill_principal_after_credit_rs = Rs 0.00`, remaining credit `= Rs 64.00`.
- `late_interest_base_rs = Fixed + Energy = 150.00 + 950.00 = Rs 1,100.00` (excludes `Rs 90.00` duty!).
- With `proration_denominator_policy="30_days"` & `late_day_count_start_policy="from_due_date"`:
  $$\text{late\_interest\_rs} = 1100.00 \times \frac{0.015}{30} \times 10 = \text{Rs } 5.50$$
- Remaining `Rs 64.00` credit **cannot** offset `Rs 5.50`; consumer pays `Rs 5.50` in cash (`Credit Closing = Rs 64.00`, verified in `M2-11` & `INT-03`).

---

## 8. Error Handling & Resilience Architecture

1. **Typed Domain Exceptions ([shared/exceptions/errors.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/exceptions/errors.py)):**
   - `ValidationError` (negative units/loads/amounts, unknown categories, bad dates, unsupported policies `INVALID_POLICY`)
   - `DuplicateRecordError` (duplicate consumers, plants, reading/billing cycles, March settlement years, bill offsets, or payments)
   - `EntityNotFoundError` (unregistered consumer/plant/ledger lookups)
   - `ChronologyError` (out-of-order billing months or chronological timeline regressions)
   - `IntegrationContractError` (upstream DTO arithmetic violations e.g. `gross != fixed + energy + duty`)
   - `UnresolvedRuleError` (hitting unset `null` policy in `ps081_rules.json` instead of silent guessing)
   - `ConfigurationError` (missing/malformed rules JSON or invalid tariff slabs)
2. **Atomic Engine Mutation Guards:** Both Module 1 (`process_monthly_reading`) and Module 2 (`record_payment`, `apply_bill_credit_offset`, `evaluate_subsidy`) validate inputs and compute outcomes **before** mutating repository dictionaries. Any raised error leaves bank/credit/payment history uncorrupted (`M1-19`, `M2-19`).
3. **Graceful Batch Resilience vs `--strict`:** `SolarApplicationRunner.run_batch` isolates bad records into `BatchErrorRecord` entries + `audit_events` so one corrupt consumer row never crashes valid consumers (`INT-04`). Passing `--strict` exits with code `2` whenever `result.errors` is non-empty (`E2E-02`).

---

## 9. Testing Strategy & Verified QA Summary

- **Test Pyramid (`73` tests total across 5 scoped suites — all passing cleanly with `0` skipped and `0` relaxed assertions):**
  - `tests/shared/` (**17 tests**): Precision, `to_decimal`, period/leap Feb math, IDs, frozen DTOs, validators, config loading, unresolved rule errors.
  - `modules/module_1_metering_billing/tests/` (**21 tests**): Independent Module 1 tests using zero Module 2 runtime.
  - `modules/module_2_settlement_subsidy/tests/` (**24 tests**): Independent Module 2 tests using synthetic `shared` DTO fixtures + static AST checks confirming zero Module 1/application imports, zero floats, and zero math in `reports/`.
  - `tests/integration/` (**5 tests**): End-to-end M1 -> M2 DTO handoffs, March sequencing, error resilience, unresolved default guard.
  - `tests/end_to_end/` (**6 tests**): Dual CLI invocation, output file persistence, application isolation scan, `EC-01`/`02` & leap Feb checks, full 15-consumer / 10-solar / 180-reading / 6-implausible simulation (`QA-02`), and defect regression tests (`DEF-01`–`DEF-04`).
- **Four Real Defects Found & Fixed During M5 QA (`DEF-01`–`DEF-04`):** Non-array JSON crash (`_iter_section_rows`), padded `bill_id` lookup miss (`strip()`), duplicate `--ledger` printouts (`_dedupe_queries`) + `runpy` import warning in `application/__init__.py`, and unvalidated `missing_reading_policy` config strings (`INVALID_POLICY`).
- **Open External Benchmark (`B-02`):** Official 10 SECONDS 15-consumer input files & 10 expected reference outputs have not been received; `QA-02` validates an equivalent 15-consumer / 180-reading dataset pending official delivery.

---

## 10. Individual Team Contributions (Strict 2-Member Ownership)

### 10.1 Dinesh Babu R S (`2460360`) — Module 1 & Co-Shared Core
- **Owned Package:** [modules/module_1_metering_billing/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/README.md) (`consumer/`, `installation/`, `meter_readings/`, `net_metering/`, `billing/`, `engine.py`, `tests/` — 21 unit tests, `README.md`).
- **Domain Rules Defended in Viva:** Consumer & solar validation (incl. grid-only non-solar consumers), `BR-10` 0.25 PF & 3-month strictly `ACCEPTED` rolling estimation, 28 vs 29-day February ceilings (`EC-06`), `BR-05` `C > L` export forfeiture (`FORFEITED`), `BR-01`/`BR-03` netting & priority bank drawdown before slabs, `BR-04` $\max(L, C)$ fixed charges, `BR-02` progressive domestic slabs vs commercial flat tariff, `BR-07` electricity duty (`9%` / `6%`), `EC-01`/`EC-02` hooks, and atomic reading/bill history preservation.
- **Shared Contributions:** Co-designed `shared/` DAG, `MeteringBillingProtocol`, integration test suite, `QA` audit, and architecture docs.

### 10.2 Edwin Sam Liju (`2460362`) — Module 2 & Co-Shared Orchestration
- **Owned Package:** [modules/module_2_settlement_subsidy/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/README.md) (`annual_settlement/`, `credits/`, `subsidy/`, `payments/`, `reports/`, `boundary_validator.py`, `engine.py`, `tests/` — 24 unit tests, `README.md`).
- **Domain Rules Defended in Viva:** Strict boundary contract validation (`IntegrationContractError` without tariff recalculation), `BR-06` March annual settlement @ `Rs 3.00/kWh`, `EC-07` zero-bank note suppression, `BR-12`/`EC-08` multi-month credit rollover, intra-March non-self-offset split (`apply_bill_credit_offset` vs `process_march_settlement`), `BR-08`/`EC-03`/`EC-05` domestic subsidy tiers (`Rs 78,000` cap, `2.5 kW -> Rs 69,000`), `BR-09`/`EC-04` Day 90 vs Day 91 lapse & `10%` re-filing penalty + `30`-day single-tranche schedule, `BR-11`/`EC-11`/`EC-12` 15-day grace, `1.5%/mo` interest excluding duty & credit-note interest offset ban, and calculation-free financial reporting.
- **Shared Contributions:** Co-designed `SettlementSubsidyProtocol`, `application/orchestrator.py` & `report_formatter.py`, end-to-end integration tests, `docs/final-test-report.md`, and `docs/viva-preparation.md`.

*(Zero code, docs, or tests belong to removed member Evan Devanand P A – `2460365`.)*

---

## 11. Likely Technical Viva Questions & Answers

### A. Architecture, Shared Layer & Financial Safety
1. **Q: Why did you forbid Module 1 and Module 2 from importing each other?**  
   **A:** To eliminate circular dependencies, allow Dinesh and Edwin to develop and test their modules independently (verified via `21` Module 1 tests using no Module 2 code and `24` Module 2 tests using synthetic `shared` DTO fixtures), and prevent duplicated logic. Even at runtime, `test_module_2_has_zero_module_1_or_application_imports_and_zero_floats` inspects the AST of every `.py` file inside Module 2 to guarantee isolation.
2. **Q: Why use `decimal.Decimal` everywhere and reject Python `float` inside `to_decimal()`?**  
   **A:** IEEE-754 binary `float` cannot represent `0.1`, `5.50`, or `0.015` exactly (`0.1 + 0.2 != 0.3`), which causes paise-level drift on slab sums, electricity duty, and prorated simple interest. In `shared/config/precision.py`, `to_decimal()` raises `ValidationError` if given a `float` or `bool` and converts only exact `Decimal`, `int`, or numeric `str` inputs.
3. **Q: Why are there `null` fields in `shared/config/ps081_rules.json` that raise `UnresolvedRuleError`?**  
   **A:** Per the assignment's zero-invention rule, we never hardcode arbitrary defaults for rules left ambiguous in the PDF brief (e.g., `EC-02` duty base formula, `EC-05` `31 March` prior-year rate, `BR-11` `30`-day vs calendar-day denominator, or `bill_date` auto-derivation). Those choices live strictly in external JSON and fail loudly with `UnresolvedRuleError` unless explicitly supplied in a runtime config (or explicit `bill_date` input values).
4. **Q: Why is there no SQLite/Postgres database?**  
   **A:** PS-081 specifies a command-file driven back-end engine with no UI. Using encapsulated in-memory dictionary repositories (`repository.py`) keeps every state invariant explicit, ensures zero external DB dependency setup during evaluation, and enables millisecond deterministic `pytest` execution.

### B. Module 1 Deep-Dive Questions (Dinesh)
5. **Q: Walk through how `BR-03` (bank drawdown) interacts with `BR-02` (progressive slabs) — why does order matter?**  
   **A:** Suppose net positive units are `300 kWh` and opening bank is `150 kWh`. Under `BR-03`, `net_metering/banking.py` draws `150 kWh` first so `net_billed_units_kwh = 150 kWh`, which costs `100*4.00 + 50*5.50 = Rs 675.00` instead of billing `300 kWh` (`100*4 + 100*5.5 + 100*7 = Rs 1,650.00`) and crediting at an arbitrary unit rate (`M1-17`).
6. **Q: How does `BR-10` prevent poisoned estimation chains across consecutive bad months?**  
   **A:** `estimator.py` filters history strictly for `validation_status == ReadingValidationStatus.ACCEPTED`. Prior `ESTIMATED` months are excluded (`M1-07`) so an estimated spike does not skew future 3-month rolling averages.
7. **Q: What happens when a domestic prosumer has `sanctioned_load_kw = 2.0` and `capacity_kwp = 4.0` (`C > L`)?**  
   **A:** Both `BR-04` and `BR-05` trigger: (1) Fixed charge bills on `max(2.0, 4.0) = 4.0 kW` (`Rs 200.00` instead of `Rs 100.00`); (2) Any monthly export exceeding `100%` of that month's import cannot enter the energy bank and is logged as `FORFEITED` (`export_cap_status = ExportCapStatus.FORFEITED`).
8. **Q: How are April 1 bank resets preserved alongside March annual settlement?**  
   **A:** In March (`billing_month == 3`), Module 1 keeps the pre-reset `closing_bank_kwh` on `MonthlyBillRecord` so Module 2 can settle it @ `Rs 3.00/kWh`. On receiving the subsequent April (`billing_month == 4`) reading, `net_metering/manager.py` resets `opening_bank_kwh = Decimal("0")` and emits an `APRIL_BANK_RESET` audit event.

### C. Module 2 & Integration Deep-Dive Questions (Edwin)
9. **Q: How do you prevent March's newly created Credit Note from paying March's own electricity bill?**  
   **A:** In `application/orchestrator.py`, each period calls `module1.process_monthly_reading(reading)` -> `module2.apply_bill_credit_offset(bill)` -> `module2.record_payment(bill, payment)`, and **only after** those calls completes `module2.process_march_settlement(bill)` when `bill.is_march_settlement_month` is `True`. Thus March settlement deposits credits *after* March's bill offset runs, making them available starting April (`BR-06`, `M2-10`).
10. **Q: If a consumer's credit note (`Rs 64`) is still positive when paying 10 days late (`Rs 5.50` interest), does Module 2 auto-deduct interest from the credit balance?**  
    **A:** Strictly no (`BR-11`, `EC-12`). `credits/manager.py` allows offsets only against `MonthlyBillRecord.gross_bill_rs`. `payments/manager.py` computes `late_interest_base_rs = bill.fixed_charge_rs + bill.energy_charge_rs` (excluding `electricity_duty_rs`) and adds `late_interest_rs` solely to cash `total_payable_rs`, leaving the remaining credit balance untouched (`M2-11`).
11. **Q: What makes Module 2's Day 90 vs Day 91 subsidy logic accurate across re-filing?**  
    **A:** `subsidy/inspection.py` measures `(inspection_date - commissioning_date).days`. Day `<= 90` with `PASS` grants `100%` of `base_subsidy_rs` (`APPROVED_SCHEDULED`, tranche `+30` days). Day `> 90` marks `is_lapsed = True`: if `is_refiled=False`, status becomes `LAPSED` (`Rs 0`); only an explicit re-filing (`is_refiled=True` & `PASS`) applies the `10%` deduction (`REFILED_WITH_PENALTY`, `M2-15`), while keeping full `inspection_history`.
12. **Q: Live Viva Modification Example — *"Change commercial tariff from Rs 9.00 to Rs 9.50 or late interest from 1.5% to 2.0%, then verify tests."***  
    **A:** Because rules are externalized in [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json) rather than hardcoded across files, we edit a single JSON key (`tariff.commercial_flat_rate_rs` or `payment.monthly_interest_rate`, or supply `--config custom.json`) and re-run `.\.venv\Scripts\python.exe -m pytest -v` without altering billing or payment formulas!

---

## 12. Known Limitations & Scope Boundaries
1. **No Persistence Between Separate CLI Runs:** In-memory repositories reset per CLI process execution (batch command file provides all master/event history).
2. **Optional Stretch Goals Not Implemented:** Virtual net metering across 3 flats and Time-of-Day export rates were explicitly excluded from core scope (tracked as Future Enhancements in [README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/README.md)).
3. **External Benchmark Gate (`B-02`):** Official 10 SECONDS 15-consumer input files & 10 expected reference outputs have not been received yet; official reference-file diffing waits on delivery.

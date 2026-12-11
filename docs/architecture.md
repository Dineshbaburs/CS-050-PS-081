# Software Architecture Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Reconciled to Implemented System (`M1`–`M6`)  
**Language & Toolchain:** Python 3.11+ (Standard Library `decimal`, `dataclasses`, `datetime`, `calendar`, `json`, `argparse` + `pytest` for verification)  
**Architecture Pattern:** 4-Layer Modular Engine with Dependency Inversion & In-Memory Repositories  
**Authors & Owners:** **Dinesh Babu R S (`2460360`)** & **Edwin Sam Liju (`2460362`)**

---

## 1. Architecture Overview

The implemented system for **PS-081** separates domain responsibilities cleanly across **four acyclic layers**, avoiding web frameworks, ORMs, external databases, or hardcoded business assumptions:

1. **Foundation & Contract Layer (`shared/`):** Shared immutable DTOs (`ConsumerRecord`, `SolarInstallationRecord`, `ValidatedReadingRecord`, `MonthlyBillRecord`, `AnnualSettlementRecord`, `CreditLedgerState`, `SubsidyRecord`, `PaymentAdjustmentRecord`, `MonthlyConsumerLedger`), canonical Enums, ID formatters, `Decimal` precision helpers, calendar/period rules, common validators, structured exceptions (`SolarEngineError` hierarchy), `Protocol` contracts (`MeteringBillingProtocol`, `SettlementSubsidyProtocol`), and externalized JSON rule configuration ([ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json)). Contains **zero calculation workflows**.
2. **Module 1 — Solar Metering & Billing Engine ([modules/module_1_metering_billing/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/README.md), Owner: Dinesh Babu R S):** Independent engine owning consumer/solar registration, `BR-10` meter plausibility & 3-month accepted rolling estimation, `BR-05` capacity cap & forfeiture logging, `BR-01`/`BR-03` monthly energy banking + April reset, and `BR-02`/`BR-04`/`BR-07` fixed charges, slab tariffs, and statutory electricity duty.
3. **Module 2 — Annual Settlement, Subsidy & Payment Engine ([modules/module_2_settlement_subsidy/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/README.md), Owner: Edwin Sam Liju):** Independent engine consuming Module 1 boundary DTOs (`ConsumerRecord`, `SolarInstallationRecord`, `MonthlyBillRecord`) via `boundary_validator.py` without duplicating upstream billing logic. Owns `BR-06` March settlement & non-cash credit notes, `BR-12` credit balance rollover, `BR-08`/`BR-09` central capital subsidies & 90-day inspection timelines, `BR-11` payment tracking & 1.5%/mo simple late interest (excluding duty & credit offsets), and module settlement reports.
4. **Application & Orchestration Layer ([application/](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/main.py), Shared):** CLI entry point (`application/main.py`), dual-format batch parser (`command_parser.py` supporting JSON & pipe-delimited command files), chronological multi-consumer workflow runner (`orchestrator.py`), and calculation-free report formatter (`report_formatter.py`) writing console summaries and `data/output/` files.

```text
data/input/ & data/sample/  (Command files, JSON batches & runtime rule overrides)
              │
              ▼
application/  (main.py · command_parser.py · orchestrator.py · report_formatter.py)
   ├── Calls MeteringBillingProtocol ────► modules/module_1_metering_billing/ (Dinesh)
   │                                         ├── consumer/       (manager, repository)
   │                                         ├── installation/   (manager, repository)
   │                                         ├── meter_readings/ (plausibility, estimator, manager, repo)
   │                                         ├── net_metering/   (capacity_cap, banking, manager)
   │                                         ├── billing/        (fixed_charge, slabs, duty, calc, repo, formatter)
   │                                         └── engine.py       (Module1MeteringBillingEngine)
   │
   └── Passes Immutable Shared DTOs ─────► modules/module_2_settlement_subsidy/ (Edwin)
                                             ├── annual_settlement/ (calculator, manager, repository)
                                             ├── credits/           (manager, repository)
                                             ├── subsidy/           (eligibility, calc, inspection, manager, repo)
                                             ├── payments/          (interest, manager, repository)
                                             ├── reports/           (credit_note, subsidy_schedule, summary)
                                             ├── boundary_validator.py
                                             └── engine.py          (Module2SettlementSubsidyEngine)
              ▲                                      ▲
              └────────────── shared/ ───────────────┘
          (exceptions · config · models · validators · interfaces)
```

---

## 2. Strictly Enforced Architectural Guarantees

### 2.1 Acyclic Module Isolation
- `shared/` depends **only** on Python stdlib (`exceptions -> config -> models -> validators -> interfaces`).
- `modules/module_1_metering_billing/` imports **only** `shared/` and stdlib. Never imports `module_2_settlement_subsidy` or `application`.
- `modules/module_2_settlement_subsidy/` imports **only** `shared/` and stdlib. Never imports `module_1_metering_billing` or `application`.
- `application/` imports **only** `shared/` plus the two public engine classes (`Module1MeteringBillingEngine`, `Module2SettlementSubsidyEngine`), never reaching into internal repositories or calculators.
- Verified automatically by unit, integration, and end-to-end static AST import tests (`modules/module_2_settlement_subsidy/tests/test_contract_validation.py`, `tests/end_to_end/test_cli_and_workflow.py`).

### 2.2 Externalized Rules & Explicit Ambiguity Guards (`ps081_rules.json`)
- Confirmed statutory parameters from the PS-081 brief (`Rs 4.00/5.50/7.00/8.00`, `Rs 9.00`, `Rs 50/150`, `9%/6%`, `0.25`, `Rs 3.00`, `Rs 30k/18k/78k`, `90d`, `10%`, `30d`, `15d`, `1.5%`) live inside [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json) and load into frozen dataclasses via `load_engine_config()`.
- Unconfirmed policy choices in the brief (`bill_date_derivation_policy`, `ec02_zero_billed_duty_policy`, `estimation_target_fields`, `early_month_fallback_policy`, `missing_reading_policy`, `non_solar_nonzero_export_policy`, `apply_cap_to_estimated_readings`, `prior_year_subsidy_policy`, `require_eligible_flag`, `proration_denominator_policy`, `late_day_count_start_policy`, `multi_year_credit_rollover`) remain explicitly `null` in the default config and trigger `require_resolved_policy(...) -> UnresolvedRuleError` rather than silently guessing unverified behavior.
- Runtime overrides (such as [data/sample/sample_runtime_config.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/sample_runtime_config.json)) supply explicit selections without editing Python code.

### 2.3 Separation of Pure Domain Formulas From State & I/O
- Inside both modules, mathematical formulas live in pure stateless functions (`plausibility.py`, `estimator.py`, `capacity_cap.py`, `banking.py`, `fixed_charge.py`, `tariff_slabs.py`, `electricity_duty.py`, `calculator.py`, `eligibility.py`, `inspection.py`, `interest.py`).
- State management lives in encapsulated per-domain repositories (`repository.py`), coordinated by managers (`manager.py`) and exposed through engine facades (`engine.py`).
- Text/JSON formatting lives strictly in `application/report_formatter.py` and `modules/*/reports` / `formatter.py` with zero arithmetic recomputation.

### 2.4 Financial Precision & Persistence Choice
- **Monetary & Unit Precision:** `decimal.Decimal` constructed strictly from string/int literals or validated numeric inputs (zero binary `float` literals in `shared/`, `modules/`, `application/`, verified by static AST scan tests).
- **Storage Mechanism:** In-memory dictionary repositories inside each package rather than a relational database, matching PS-081's command-file batch architecture and keeping every unit test fast and mock-free.

---

## 3. End-to-End Pipeline Sequence (`application/orchestrator.py`)

```mermaid
classDiagram
    direction TB

    class SolarApplicationRunner {
        +module1: Module1MeteringBillingEngine
        +module2: Module2SettlementSubsidyEngine
        +run_batch(parsed: ParsedBatchInput) BatchExecutionResult
    }

    class MeteringBillingProtocol {
        <<Protocol>>
        +register_consumer()
        +register_solar_installation()
        +process_monthly_reading()
        +detect_missing_readings()
        +get_bill_history()
        +get_current_bank_balance()
        +get_audit_events()
    }

    class SettlementSubsidyProtocol {
        <<Protocol>>
        +evaluate_subsidy()
        +apply_bill_credit_offset()
        +record_payment()
        +process_march_settlement()
        +get_credit_balance()
        +format_credit_note_report()
        +format_subsidy_schedule_report()
        +format_settlement_summary_report()
    }

    SolarApplicationRunner --> MeteringBillingProtocol : orchestrates M1
    SolarApplicationRunner --> SettlementSubsidyProtocol : passes immutable DTOs to M2
    MeteringBillingProtocol ..> SettlementSubsidyProtocol : decoupled via shared DTOs
```

### Chronological Execution Order (Preventing Intra-March Credit Self-Offset)
1. Register all consumers & solar installations in Module 1 (`CONSUME` -> `SOLAR`), preserving per-record validation failures as `BatchErrorRecord` entries in resilient mode (or halting under `--strict`).
2. Group monthly periods chronologically (`(billing_year, billing_month)`). Within each period:
   - Execute `module1.process_monthly_reading(reading)` -> returns `(ValidatedReadingRecord, MonthlyBillRecord)`.
   - Execute `module2.apply_bill_credit_offset(bill)` -> applies **only pre-existing** credit balance (`BR-12`), preventing March's newly minted credit note from offsetting March's own bill.
   - Process any payments received during or linked to that cycle via `module2.record_payment(bill, payment)` (evaluating 15-day grace, `1.5%/mo` interest excluding duty & credit offsets).
   - If `bill.is_march_settlement_month` (`billing_month == 3`), execute `module2.process_march_settlement(bill)` **after** March billing & offset so the credit note starts accruing for April onward (`BR-06`).
3. Evaluate central subsidies across registered installations & chronological inspection events (`module2.evaluate_subsidy(...)`, supporting `None -> PENDING`, initial `PASS`/`FAIL`, and `is_refiled=True` after Day 90 lapse).
4. Detect missing monthly periods (`module1.detect_missing_readings(...)`), assemble consolidated read-only `MonthlyConsumerLedger` objects, and render all outputs via `application/report_formatter.py`.

---

## 4. Test Pyramid (`122` Automated Tests Total)

- `tests/shared/` — **`17` tests**: `Decimal` bounds, period math, ID normalization, frozen DTO immutability, validator contracts, JSON config loading & `UnresolvedRuleError` guards.
- `modules/module_1_metering_billing/tests/` — **`21` tests**: Consumers, installations (solar & non-solar), reading validation, Feb 28 PF (`0.25`), 3-month accepted rolling estimation, `C > L` capacity cap (`FORFEITED`), April bank reset, `EC-01`/`EC-02`/`EC-06`/`EC-09`/`EC-10`, duplicate/missing guards.
- `modules/module_2_settlement_subsidy/tests/` — **`24` tests**: March settlement, zero-bank suppression (`EC-07`), multi-month credit rollover (`EC-08`), commercial/non-solar/`31 March` subsidy rules (`EC-03`/`04`/`05`/`14`), Day 90 vs 91 lapse + 10% penalty, `+30d` tranche, Day 15 vs 16 interest (`EC-11`/`12`), boundary contract validation & zero Module 1/float scan.
- `tests/unit/` — **`17` tests**: Extended shared, Module 1, Module 2 & application parser regression tests (`DEF-05`–`DEF-09`).
- `tests/validation/` — **`32` tests**: Complete `BR-01`–`BR-12` validation (`12`), all `8` mandatory edge cases (`8`), `15`-consumer / `180`-reading batch (`2`), and deep audit regressions (`10`).
- `tests/integration/` — **`5` tests**: Cross-module M1 -> M2 DTO handoffs, March sequencing, error resilience, missing field rejection.
- `tests/end_to_end/` — **`6` tests**: CLI execution (`-m application.main` & `application/main.py`), output file generation, package isolation + zero-float AST audit, realistic 15-consumer / 10-solar / 180-reading / 6-implausible simulation, invalid/duplicate batch handling, strict mode fail-fast.

# Comprehensive Project Test Plan — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Active Team Members:** Dinesh Babu R S (`2460360`) & Edwin Sam Liju (`2460362`) *(Evan Devanand P A removed)*  
**Prepared By:** Senior QA / Verification Pass (Phases 1–12 Comprehensive Testing)  
**Sources of Truth:** Official PS-081 PDF Assignment Brief, [docs/integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md), [docs/acceptance-criteria.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/acceptance-criteria.md), [docs/business-rules.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/business-rules.md), and [docs/architecture.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture.md).

---

## 1. Project Architecture Overview

The **CS-050 · PS-081** engine is a command-file driven pure Python back-end system organized in four strictly acyclic layers with encapsulated in-memory dictionary repositories and `decimal.Decimal` arithmetic:

1. **Shared Foundation (`shared/`):**
   - `shared/exceptions/errors.py`: `SolarEngineError` and 7 typed subclasses (`ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError`, `ConfigurationError`).
   - `shared/config/`: `precision.py` (strict `Decimal` parsing/quantization, INR formatting), `periods.py` (`BillingPeriod`, 28/29-day calendar math, April–March cycle labels, +15-day due dates), `settings.py` + `ps081_rules.json` (externalized brief rules + explicit `null` guards).
   - `shared/models/`: Canonical enums (`ConsumerCategory`, `ReadingValidationStatus`, `ExportCapStatus`, `InspectionResult`, `SubsidyStatus`, `PaymentStatus`), canonical ID builders (`make_reading_id`, `make_bill_id`, `make_settlement_id`, `make_subsidy_id`, `make_payment_id`), frozen input DTOs, and frozen boundary record DTOs.
   - `shared/validators/`: Primitive validators (`primitives.py`) and cross-module boundary invariants (`contract.py`).
   - `shared/interfaces/`: Runtime-checkable Protocols (`MeteringBillingProtocol`, `SettlementSubsidyProtocol`).
2. **Module 1 — Solar Metering and Billing Engine (`modules/module_1_metering_billing/`, Owner: Dinesh Babu R S):**
   - `consumer/`, `installation/`, `meter_readings/`, `net_metering/`, `billing/`, and `engine.py` (`Module1MeteringBillingEngine`).
   - Owns consumer registration, 1:0..1 solar plant registration (including non-solar accounts), reading plausibility (`BR-10` 0.25 PF) & 3-month strictly `ACCEPTED` rolling estimation, capacity cap (`BR-05` `FORFEITED`), energy banking + April 1 bank reset (`BR-01`, `BR-03`, `BR-06` boundary), fixed charges (`BR-04`), progressive domestic / flat commercial energy tariffs (`BR-02`), and electricity duty (`BR-07`, `EC-02`).
3. **Module 2 — Annual Settlement, Subsidy and Payment Engine (`modules/module_2_settlement_subsidy/`, Owner: Edwin Sam Liju):**
   - `boundary_validator.py`, `annual_settlement/`, `credits/`, `subsidy/`, `payments/`, `reports/`, and `engine.py` (`Module2SettlementSubsidyEngine`).
   - Owns strict upstream DTO validation, March annual banked-unit settlement (`BR-06` @ `Rs 3.00/kWh`, `EC-07` zero-bank omission), non-cash credit ledger & multi-month rollover (`BR-12`, `EC-08`, `EC-12` interest offset ban), domestic tiered central subsidies (`BR-08`, `EC-03`, `EC-05`, `EC-14`) & 90-day inspection / 10% penalty / 30-day payout scheduling (`BR-09`, `EC-04`), payment receipts & 1.5%/mo simple late interest excluding duty (`BR-11`, `EC-11`), and calculation-free financial formatting (`reports/`).
4. **Application Orchestrator (`application/`):**
   - `command_parser.py` (JSON & pipe-delimited command parser), `orchestrator.py` (`SolarApplicationRunner`), `report_formatter.py`, and `main.py` CLI (`execute_pipeline`, `main`).

---

## 2. Components Requiring Testing

| Layer / Scope | Target Files & Packages | Verification Focus |
|---|---|---|
| **Environment & Config** | `requirements.txt`, `pyproject.toml`, `shared/config/*`, `application/main.py` | Python 3.11 compatibility, package imports, `ps081_rules.json` schema/range validation, CLI startup, exit codes (`0`/`1`/`2`). |
| **Shared Foundation** | `shared/{exceptions,config,models,validators,interfaces}/` | Strict `Decimal` bounds & overflow safety, period/leap-Feb math, ID normalization, frozen DTO invariants, boundary validators, Protocols. |
| **Module 1** | `modules/module_1_metering_billing/{consumer,installation,meter_readings,net_metering,billing,engine}.py` | Consumer/installation validation, duplicate/missing/pre-connection/implausible reading handling, 3-mo estimation window, `C > L` capacity forfeiture, bank drawdown before slabs, slab boundaries, fixed overrides, duty (`EC-01`/`EC-02`), atomicity. |
| **Module 2** | `modules/module_2_settlement_subsidy/{boundary_validator,annual_settlement,credits,subsidy,payments,reports,engine}.py` | Boundary DTO integrity, March Rs 3.00/kWh credit notes & zero-bank omission, multi-year credit rollover & expiration, subsidy tiers/caps/90d lapse/10% penalty/+30d schedule, Day 15 grace & 1.5%/mo interest excl. duty, zero/negative/partial/over-payments, report totals & empty sets. |
| **Integration & E2E** | `application/{command_parser,orchestrator,report_formatter,main}.py`, `data/` | Cross-module `M1 -> shared -> M2` data consistency, intra-March sequencing, non-duplication, resilient error capture, dual input formats (JSON & pipe commands), ledger queries for any consumer/month, file export integrity. |
| **Security, Edge & Performance** | Full codebase AST, parser, precision helpers, 15+ to 500+ consumer scale batches | Untrusted JSON types, corrupted/binary/directory input files, config tampering, extreme `Decimal` exponents, secret scan, batch latency & peak memory telemetry. |

---

## 3. Testing Strategy

1. **Preserve Existing Baseline Suites & Augment Without Removal:** Keep all existing tests (`tests/shared/`, `modules/module_1_metering_billing/tests/`, `modules/module_2_settlement_subsidy/tests/`, `tests/integration/`, `tests/end_to_end/`) intact while expanding coverage across:
   - `tests/unit/` — Exhaustive function-level unit tests across `shared/`, Module 1, Module 2, and `application/`.
   - `tests/integration/` — Enhanced `M1 -> shared -> M2` handoff, chronology, and boundary verification.
   - `tests/end_to_end/` — Realistic multi-year CLI execution, mixed residential/commercial/non-solar cohorts, empty datasets, and report totals verification.
   - `tests/validation/` — Negative inputs, invalid CSV/JSON/corrupt binary files, type coercion resistance, security scans, extreme `Decimal` handling, and performance/memory benchmarks.
2. **Independent Expected-Value Oracle Rule:** Every financial and unit expectation in tests is calculated independently from PS-081 statutory formulas (`Decimal`), never copied from application output.
3. **Defect-First Debugging Discipline:** When tests expose genuine bugs (crashes, unhandled exceptions, silent bad-type coercion, missing pre-connection validation, zero-payment bill locking, or unchecked negative configs), classify them honestly (`Critical` / `High` / `Medium` / `Low`), fix root causes minimally without altering approved business rules, add dedicated regression tests, and re-run the entire suite.

---

## 4. Test Environment

- **Operating System:** Windows (`win32`), workspace `CS-050-PS-081`
- **Python Runtime:** Python `3.11.9` inside `.venv` (`.\.venv\Scripts\python.exe`)
- **Test Runner:** `pytest 9.2.0` (`pyproject.toml` configures `pythonpath = ["."]`, `testpaths = ["tests", "modules/module_1_metering_billing/tests", "modules/module_2_settlement_subsidy/tests"]`)
- **Coverage Tooling Status:** `pytest-cov` / `coverage` is not installed in `.venv` (`pytest --cov=...` returns exit `4`). Python standard library `trace` will be used for honest statement-coverage measurement if needed, explicitly noting `pytest-cov` absence.
- **Runtime Dependencies:** Python Standard Library only (`decimal`, `dataclasses`, `datetime`, `calendar`, `json`, `argparse`, `pathlib`, `typing`).

---

## 5. Critical Business Workflows

1. **Master Registration & Linkage:** Consumer registration (`domestic`/`commercial`, sanctioned load `> 0`, connection date) -> optional rooftop solar linking (`capacity > 0`, commissioning date `>=` connection date, 1 plant max per consumer) -> non-solar support (`has_solar = False`).
2. **Monthly Metering -> Net-Metering -> Billing (`Module 1`):** Bidirectional reading ingestion -> chronology & duplicate validation -> `BR-10` 0.25 PF check (28/29-day Feb aware) & last 3 `ACCEPTED` rolling average -> `BR-05` capacity cap (`FORFEITED` when `C > L` and `export > import`) -> April 1 bank opening reset -> `BR-01`/`BR-03` priority bank drawdown before slabs -> `BR-04` `max(load, solar)` fixed charge -> `BR-02` tariff slabs / commercial flat rate -> `BR-07` electricity duty (`9%` / `6%`).
3. **Intra-March Coordinated Settlement Cycle (`Application -> Module 2`):** Module 1 emits March `MonthlyBillRecord` with pre-reset `closing_bank_kwh` -> Module 2 runs `apply_bill_credit_offset(march_bill)` (using only prior credits) -> `record_payment(march_bill, ...)` -> `process_march_settlement(march_bill)` (`Rs 3.00/kWh` non-cash credit note for April onward, omitted if zero per `EC-07`).
4. **Subsidy Lifecycle (`Module 2`):** Commercial & non-solar excluded (`Rs 0.00`); domestic commissioned `>= 1 April` uses `30k/18k/78k` cap (`2.5 kW -> 69k`); inspection within `90` days -> `100%` payout scheduled `+30` days post-`PASS`; Day `91+` -> `LAPSED` until explicit re-filing (`10%` deduction); `FAIL -> REJECTED`.
5. **Payment & Late Interest (`Module 2`):** `payment_date <= due_date` (`+15` days) -> Rs `0` interest; late payment accrues `1.5%/mo` prorated simple interest on `(fixed + energy)` excluding duty; credit offsets apply to bill principal only (`EC-12`), never to late interest.

---

## 6. Dependencies Between Modules

- `shared/` depends only on Python standard library.
- `modules/module_1_metering_billing/` depends strictly on `shared/` and stdlib (**zero** Module 2 or `application` imports).
- `modules/module_2_settlement_subsidy/` depends strictly on `shared/` and stdlib (**zero** Module 1 or `application` imports).
- `application/` depends on `shared/` and the public `Module1MeteringBillingEngine` / `Module2SettlementSubsidyEngine` interfaces only.

---

## 7. Testing Risks & Assumptions

1. **Unresolved Brief Edge Policies (`B-03` / `UQ-01`–`UQ-15`):** Default [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json) intentionally leaves unconfirmed brief edge policies (`ec02_zero_billed_duty_policy`, `early_month_fallback_policy`, `missing_reading_policy`, `prior_year_subsidy_policy`, `proration_denominator_policy`, `late_day_count_start_policy`, `bill_date_derivation_policy`) as `null` so `UnresolvedRuleError` raises instead of guessing. Tests exercising those paths will test **both** default strict rejection (`UnresolvedRuleError`) **and** explicit resolved behaviors via test configs (such as [data/sample/sample_runtime_config.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/sample_runtime_config.json)).
2. **External Benchmark Gap (`B-02`):** The official **10 SECONDS** 15-consumer dataset and 10 expected reference outputs remain external blockers and cannot be byte-matched until supplied.
3. **In-Memory Scope Boundaries:** Consumer profile update (`update_consumer`), cross-run database persistence, CSV batch ingestion, and stretch goals (virtual net metering, ToD export tariffs) are outside the implemented PS-081 engine contract; tests verify implemented behavior faithfully without inventing unsupported features.

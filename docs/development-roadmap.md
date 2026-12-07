# Development Roadmap — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Team Members:**
1. **Dinesh Babu R S** (`2460360`) — Owner: **Module 1 (Solar Metering and Billing Engine)**
2. **Edwin Sam Liju** (`2460362`) — Owner: **Module 2 (Annual Settlement, Subsidy and Payment Engine)**
- *(Evan Devanand P A – `2460365` is officially removed; zero work assigned.)*

**Current Checkpoint:** **Historical Week 1 Roadmap (Superseded by [docs/complete-development-plan.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/complete-development-plan.md) and [docs/task-tracking.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/task-tracking.md); Milestones `M1`–`M5` Completed & Verified)**

---

## 1. Development Sequencing Rules

1. **Sequential Gate Discipline:** Week 1 design and integration planning are complete. **No code implementation begins until explicitly authorized.**
2. **Contract-First, Module-by-Module Delivery:** Do **not** build Module 1 and Module 2 simultaneously without first locking `shared/` and verifying Module 1's emitted outputs at the integration boundary.
3. **Zero Invention Guarantee:** Ambiguous rules (`UQ-01` to `UQ-16` in `docs/integration-contract.md`) are never guessed; unresolved edge hooks stay explicit until Week 2 sample datasets / evaluator email clarifications resolve them.
4. **Individual Accountability:** Every module has separate folders, separate unit tests, separate module `README.md`, and clean Git commit attribution for individual viva defense.

---

## 2. Roadmap Overview

```
[Phase 0: Week 1 Design & Integration Plan]   <-- COMPLETED (Current Stop Point)
                    │
        (User Authorization Gate)
                    ▼
[Phase 1: Shared Foundation & Scaffolding]     <-- shared/, folders, Decimal DTOs & Protocols
                    │
                    ▼
[Phase 2: Week 2 Sample Ingestion & Rules Lock]<-- Resolve UQ-01..UQ-16 from sample files/email
                    │
                    ▼
[Phase 3: Module 1 — Metering & Billing]       <-- Dinesh: BR-01..05, BR-07, BR-10 + Unit Tests
                    │
        (Interface Verification Gate)
                    ▼
[Phase 4: Module 2 — Settlement & Subsidy]     <-- Edwin: BR-06, BR-08, BR-09, BR-11, BR-12 + Unit Tests
                    │
                    ▼
[Phase 5: Main Application & Integration Tests]<-- application/ + End-to-End 15-Consumer Verification
                    │
                    ▼
[Phase 6: Final QA, Repo Submission & Viva]    <-- PDF Doc, Decision Log, 5-Min Video, Viva Prep
```

---

## 3. Detailed Phase-by-Phase Execution Plan

### Phase 0: Week 1 Finalization & Integration Architecture *(STATUS: COMPLETED — CURRENT GATE)*
- **Completed Deliverables:**
  - All 11 Week 1 foundation docs (`assignment-understanding.md`, `business-rules.md`, `system-workflow.md`, `architecture.md`, `data-dictionary.md`, `module-ownership.md`, `diagrams.md`, `edge-cases.md`, `test-matrix.md`, `decision-log.md`, `week1-review.md`).
  - Visual diagram suite (`01_er_diagram`, updated `02_system_architecture`, `03_system_workflow`, `04a_state_banking`, `04b_state_subsidy`, `05_module_ownership`, `06a_dfd_level0`, `06b_dfd_level1`).
  - Two-module architecture & detailed module design docs (`docs/module-division.md`, `docs/module-1-design.md`, `docs/module-2-design.md`, `docs/integration-contract.md`, `docs/development-roadmap.md`).
- **Exit Gate Condition:** User reviews & approves module division, unclear requirement resolutions (`M1-UQ-01`..`M1-UQ-08`, `M2-UQ-01`..`M2-UQ-09`, `UQ-01`..`UQ-16`), `Decimal` integration contract, and updated architecture diagram, and explicitly authorizes Phase 1.

---

### Phase 1: Project Scaffolding & `shared/` Contract Implementation *(Pending Authorization)*
- **Owner:** Shared (Lead: Dinesh Babu R S, Co-Reviewer: Edwin Sam Liju)
- **Scope & Tasks:**
  1. Create repository directories:
     - `shared/`
     - `modules/module_1_metering_billing/{consumer,installation,meter_readings,net_metering,billing,services,tests}/`
     - `modules/module_2_settlement_subsidy/{annual_settlement,subsidy,payments,credits,reports,services,tests}/`
     - `application/`, `data/{input,output}/`, `tests/unit/{shared,application}/`, `tests/integration/`.
  2. Create module documentation templates:
     - `shared/README.md`
     - `modules/module_1_metering_billing/README.md`
     - `modules/module_2_settlement_subsidy/README.md`
     - `application/README.md`
  3. Implement `shared/` modules strictly following `docs/integration-contract.md`:
     - `shared/precision.py` — `Decimal` constructors, safe zero/comparison helpers, configurable rounding placeholder (`UQ-13`).
     - `shared/config.py` & `shared/rates.py` — Injectable rule configuration dataclasses pre-loaded strictly with official PS-081 constants (no hardcoded magic numbers inside modules).
     - `shared/validators.py` — Canonical ID, date, period, and `Decimal` bounds validators shared across both modules.
     - `shared/enums.py` — Canonical Enums (`ConsumerCategory`, `ReadingValidationStatus`, `ExportCapStatus`, `InspectionResult`, `SubsidyStatus`, `PaymentStatus`).
     - `shared/models.py` — All immutable frozen DTOs (`ConsumerRegistrationInput`, `SolarInstallationInput`, `MonthlyReadingInput`, `InspectionEventInput`, `PaymentInput`, `ConsumerRecord`, `SolarInstallationRecord`, `ValidatedReadingRecord`, `MonthlyBillRecord`, `AnnualSettlementRecord`, `CreditLedgerState`, `SubsidyRecord`, `PaymentAdjustmentRecord`).
     - `shared/exceptions.py` — Custom exception hierarchy (`SolarEngineError`, `ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError`).
     - `shared/interfaces.py` — `MeteringBillingProtocol` and `SettlementSubsidyProtocol`.
  4. Write unit tests in `tests/unit/shared/` validating immutability, shared validators, ID formatting, `Decimal` safety, and config constraints.
- **Exit Gate 1:** `pytest tests/unit/shared/` passes 100%; zero business calculation logic present in `shared/`.

---

### Phase 2: Week 2 Sample Dataset Analysis & Ambiguity Closure *(Upon Receipt from 10 SECONDS)*
- **Owner:** Shared (`Dinesh` & `Edwin`)
- **Scope & Tasks:**
  1. Store official Week 2 sample files (`15` consumers, `10` solar installations, `180` monthly readings) and `10` visible expected ledgers inside `data/input/` and `data/expected/`.
  2. Inspect exact command syntax, dates, rounding, and edge behaviors (`EC-01`..`EC-08`) against supplied expected outputs.
  3. Reply on the single **10 SECONDS** email thread for any question not self-evident from sample files (specifically `UQ-04`, `UQ-07`, `UQ-08`, `UQ-09`, `UQ-11`, `UQ-13`).
  4. Update `docs/decision-log.md` and configure confirmed policy parameters in `shared/` (with zero guessing).
- **Exit Gate 2:** All `UQ-01`..`UQ-15` items affecting Module 1 & Module 2 math are verified against DISCOM sample rules/outputs.

---

### Phase 3: Module 1 Development — Solar Metering & Billing Engine *(Owner: Dinesh Babu R S)*
- **Target Folder:** `modules/module_1_metering_billing/` *(Full spec in `docs/module-1-design.md`)*
- **Dependency Restriction:** Imports **only** `shared/`. Uses `shared/` models, validators, config, precision, exceptions, and protocols without duplicating any shared types.
- **Build Sequence (Component by Component):**
  1. `consumer/`: Consumer repository & validation (`category`, `sanctioned_load_kw > 0`, `connection_date`, duplicate guard).
  2. `installation/`: Solar installation repository & validation (1:0..1 consumer link, `capacity_kwp > 0`, `commissioning_date >= connection_date`, non-solar consumer support).
  3. `meter_readings/`: Monthly bidirectional reading ingestion, missing/duplicate/invalid detection, `BR-10` 0.25 PF plausibility check (exact calendar days including 28-day Feb `EC-06`), `REJECTED_IMPLAUSIBLE` audit logging, and 3-month accepted rolling estimation (`ESTIMATED`).
  4. `net_metering/`: `BR-05` capacity cap (`C > L` & `Export > Import` -> `FORFEITED`), `BR-01` monthly net (`import - effective_export`), surplus bank deposit, April 1 zero-bank reset boundary, and `BR-03` priority bank drawdown **prior to slabs**.
  5. `billing/`: `BR-04` fixed charge (`max(load, solar) * 50 / 150`), `BR-02` domestic progressive slabs & commercial flat `Rs 9.00/kWh`, `BR-07` electricity duty (`9%` / `6%` on energy charge only) + `EC-02` hook, `gross_bill_rs` in `Decimal`.
  6. `services/`: Historical reading/bill repository (preventing duplicate billing) + `MeteringBillingProtocol` facade (`engine.py`).
  7. Update `modules/module_1_metering_billing/README.md` with standalone usage instructions and sample input notes.
- **Independent Unit Tests (`modules/module_1_metering_billing/tests/`):**
  - Test all 12 required areas from `docs/module-1-design.md` & `docs/test-matrix.md` (valid/invalid consumers, installation validation, valid/missing/duplicate/invalid readings, net-metering, monthly billing, boundary conditions, historical record handling, and output contract) plus non-solar consumers — zero dependency on Module 2.
- **Exit Gate 3:** `pytest modules/module_1_metering_billing/tests/` passes 100% independently; Dinesh commits Module 1 cleanly to Git.

---

### Phase 4: Inter-Module Interface Verification Checkpoint *(Shared Gate Before Module 2)*
- **Participants:** Dinesh Babu R S & Edwin Sam Liju
- **Verification Checklist:**
  - Verify `MonthlyBillRecord`, `ValidatedReadingRecord`, `ConsumerRecord`, and `SolarInstallationRecord` emitted by Module 1 expose exact `Decimal` fields required by Module 2 (`energy_charge_rs`, `fixed_charge_rs`, `electricity_duty_rs`, `closing_bank_kwh`, `bill_date`, `due_date`, `is_march_settlement_month`).
  - Confirm `EC-02`, `EC-06`, `EC-10`, and March boundary outputs match `docs/integration-contract.md`.
  - Freeze contract fixtures inside `tests/unit/module_2/` so Module 2 tests use authentic Module 1 DTO shapes without importing Module 1 implementation code.
- **Exit Gate 4:** Both developers sign off on shared DTO interface before Module 2 coding begins.

---

### Phase 5: Module 2 Development — Annual Settlement, Subsidy & Payment Engine *(Owner: Edwin Sam Liju)*
- **Target Folder:** `modules/module_2_settlement_subsidy/` *(Full spec in `docs/module-2-design.md`)*
- **Dependency Restriction:** Imports **only** `shared/` (strictly zero imports from `modules/module_1_metering_billing/` and zero billing/slab/banking recalculation). Raises validation errors on missing Module 1 inputs instead of inventing values.
- **Build Sequence (Component by Component):**
  1. `annual_settlement/`: March bank settlement at `Rs 3.00/kWh` feed-in rate (`BR-06`), credit note suppression when March bank = `0` (`EC-07`), April 1 reset confirmation, duplicate settlement prevention, and settlement history store.
  2. `subsidy/`: Commercial & non-solar exclusion (`EC-14`), pre-1-April check (`EC-05` / `M2-UQ-01`), domestic tiered subsidy calculation (`2 kW @ 30k + 1 kW @ 18k`, cap `78k`, `2.5 kW -> 69k` `EC-03`), `90`-day inspection check (`Day 90 ALLOWED` vs `Day 91 LAPSED`, `EC-04`), `10%` re-filing penalty (`BR-09`), and single-tranche disbursement date (`inspection_date + 30 days`).
  3. `credits/`: Consumer non-cash credit balance ledger (`BR-06`, `BR-12`), rollover across future bills (`EC-08`), and strict prohibition of offsetting `late_interest_rs` (`EC-12`).
  4. `payments/`: Payment validation linking to `consumer_id`, `bill_id`, and `settlement_year`, duplicate payment prevention, `15`-day grace period (`EC-11`), and `1.5%`/month simple late interest on `(energy_charge_rs + fixed_charge_rs)` excluding duty (`BR-11`).
  5. `reports/`: Pure calculation-free formatting for Annual Settlement Credit Notes, Subsidy Disbursement Schedules, and accurate `Decimal` summaries.
  6. `services/`: Contract boundary validator (`contract_validator.py`) + `SettlementSubsidyProtocol` facade (`engine.py`).
  7. Update `modules/module_2_settlement_subsidy/README.md` with standalone usage instructions and contract fixture samples.
- **Independent Unit Tests (`modules/module_2_settlement_subsidy/tests/`):**
  - Cover all 11 required Module 2 test categories from `docs/module-2-design.md` & `docs/test-matrix.md` using standalone `shared/` fixture objects.
- **Exit Gate 5:** `pytest modules/module_2_settlement_subsidy/tests/` passes 100% independently; audit confirms zero Module 1 logic duplication; Edwin commits Module 2 cleanly to Git.

---

### Phase 6: Main Application Orchestration & End-to-End Integration *(Shared)*
- **Target Folders:** `application/`, `data/`, `tests/integration/`
- **Scope & Tasks:**
  1. Implement `application/command_parser.py` for DISCOM command files (`data/input/`).
  2. Implement `application/orchestrator.py` connecting `Module 1 -> shared DTOs -> Module 2` chronologically (April through March).
  3. Implement `application/report_formatter.py` and `application/cli.py` to print & export:
     - Monthly Consumer Billing Ledgers (for any requested month/consumer)
     - Annual Settlement Credit Notes (in March where bank `> 0`)
     - Subsidy Disbursement Schedules
     - Plausibility Rejection (`REJECTED_IMPLAUSIBLE` / `ESTIMATED`) & Forfeiture (`FORFEITED`) Audit Logs
  4. Implement `tests/integration/` (`IT-01`..`IT-08` from `docs/integration-contract.md`).
  5. Validate complete batch run on the `15` consumers / `180` readings / `6` implausible readings dataset and verify 100% exact match against all `10` supplied expected ledgers.
  6. Reply on **10 SECONDS** email thread with GitHub repository link (`CS-050-PS-081`) by Week 2 checkpoint.
- **Exit Gate 6:** Full `pytest` suite (`unit` + `integration`) green; expected DISCOM outputs match 100%.

---

### Phase 7: Quality Audit, Final Deliverables & Viva Defense *(Week 4 Submission)*
- **Scope & Tasks:**
  1. Code review & refactoring check: clean docstrings, zero code duplication, strict `Decimal` currency handling, clean exception handling.
  2. Export updated Design Document to PDF (`README.md`, `decision-log.md`, module docs updated to reflect final implemented state).
  3. Record 5-minute demonstration video and add link per brief instructions.
  4. Viva preparation & live-modification drills covering:
     - Why bank drawdown precedes progressive tariff slab calculation (`BR-03`).
     - How capacity cap limits surplus export banking (`BR-05`).
     - Individual live walkthrough & modification of Module 1 (Dinesh) and Module 2 (Edwin).
  5. Reply on official email thread with subject **`CS-050 – Final Submission`**.
- *(Optional Post-Core Stretch Goals — Extra Credit Only):* Only if 100% of Phase 7 is verified complete and explicitly approved: virtual net metering across 3 flats with percentage allocation, and time-of-day export rates.

---

## 4. Checkpoint & Commit Attribution Plan

| Milestone | Responsible Contributor(s) | Primary Git Branch / Directories Touched |
|---|---|---|
| **Week 1 Baseline & Integration Architecture** | Dinesh & Edwin (Co-authored) | `docs/`, `scripts/` |
| **Phase 1 `shared/` Contract & Scaffold** | Dinesh (Lead) + Edwin (Review) | `shared/`, `tests/unit/shared/` |
| **Phase 3 Module 1 Implementation & Tests** | **Dinesh Babu R S** (`2460360`) | `modules/module_1_metering_billing/`, `tests/unit/module_1/` |
| **Phase 5 Module 2 Implementation & Tests** | **Edwin Sam Liju** (`2460362`) | `modules/module_2_settlement_subsidy/`, `tests/unit/module_2/` |
| **Phase 6 Orchestrator & Integration Suite** | Dinesh & Edwin (Paired) | `application/`, `data/`, `tests/integration/` |

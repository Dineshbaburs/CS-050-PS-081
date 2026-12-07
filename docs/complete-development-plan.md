# Complete Development Execution Plan — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Programming Language:** Python 3.11+ (`decimal.Decimal`, `pytest 9.2.0`)  
**Team Size:** 2 Active Members
1. **Dinesh Babu R S – `2460360`** (`dinesh.babu@btech.christuniversity.in`) — **Owner: Module 1 (Solar Metering and Billing Engine)**
2. **Edwin Sam Liju – `2460362`** (`edwin.sam@btech.christuniversity.in`) — **Owner: Module 2 (Annual Settlement, Subsidy and Payment Engine)**

> [!IMPORTANT]
> **Official Team Notice:** Evan Devanand P A (`2460365`) has been officially removed from Team CS-050. Zero modules, tasks, git commits, or viva responsibilities are assigned to him.

**Schedule Approach:** Milestone-based (`M0`–`M6`). *Because the exact number of weeks and calendar dates have not yet been confirmed by 10 SECONDS ("Release date, weekly checkpoint dates, final submission deadline and viva schedule will be shared in the next email shortly"), no arbitrary deadlines are invented.*  
**Current Gate:** **`M0` — Requirements & Architecture Approval (`AWAITING_APPROVAL`)** — *No application source files created yet.*

---

## 1. Authoritative Project Folder Structure

All implementation milestones align to this single repository structure (eliminating older `src/`, `cli.py`, `services/`, and duplicate `tests/unit/module_*/` variations):

```text
CS-050-PS-081/
│
├── README.md
├── requirements.txt                        # [PLANNED M1] pytest dependency pin
├── pyproject.toml                          # [PLANNED M1] Package & pytest testpaths config
│
├── shared/                                 # [PLANNED M1] Common foundation (no domain business logic)
│   ├── __init__.py
│   ├── models/                             # Frozen DTOs & canonical status enums
│   ├── interfaces/                         # Abstract Protocols (MeteringBillingProtocol, SettlementSubsidyProtocol)
│   ├── validators/                         # Reusable ID, Decimal, period & upstream DTO validators
│   ├── exceptions/                         # Structured SolarEngineError hierarchy & UnresolvedRuleError
│   └── config/                             # Externalized brief configuration loader, Decimal precision & calendar utils
│
├── modules/
│   ├── module_1_metering_billing/          # [PLANNED M2] Owner: Dinesh Babu R S (2460360)
│   │   ├── __init__.py                     # Public Module 1 service facade export
│   │   ├── consumer/                       # Consumer profiles, registration & lookup (incl. non-solar support)
│   │   ├── installation/                   # Solar plant registration & 1:0..1 consumer links
│   │   ├── meter_readings/                 # Import/export ingestion, duplicates/missing, BR-10 (0.25 PF & 3-mo avg)
│   │   ├── net_metering/                   # BR-01 netting, BR-03 bank drawdown before slabs, BR-05 cap (FORFEITED), Apr 1 reset
│   │   ├── billing/                        # BR-02 slabs/flat, BR-04 max(load, solar) fixed, BR-07 duty, Decimal bills
│   │   ├── tests/                          # Standalone Module 1 pytest suite (0 dependencies on Module 2)
│   │   └── README.md                       # Module 1 standalone docs & run instructions
│   │
│   └── module_2_settlement_subsidy/        # [PLANNED M3] Owner: Edwin Sam Liju (2460362)
│       ├── __init__.py                     # Public Module 2 service facade & boundary input validator export
│       ├── annual_settlement/              # BR-06 March settlement @ Rs 3.00/kWh, EC-07 zero-bank omit, history
│       ├── subsidy/                        # BR-08 tiers (30k/18k/78k cap), BR-09 90d window / 10% lapse / 30d tranche
│       ├── payments/                       # BR-11 payment validation, duplicate guard, 15d grace, 1.5%/mo simple interest
│       ├── credits/                        # BR-06/BR-12 non-cash credit ledger, rollover, strict ban on interest offset
│       ├── reports/                        # Calculation-free Credit Note, Subsidy Schedule & Decimal summary formatters
│       ├── tests/                          # Standalone Module 2 pytest suite (synthetic contract fixtures, 0 Module 1 imports)
│       └── README.md                       # Module 2 standalone docs & run instructions
│
├── application/                            # [PLANNED M4] Unified command-file application (Zero UI)
│   ├── __init__.py
│   └── main.py                             # Command parsing, chronological M1->M2 orchestration & unified output printing
│
├── data/                                   # [PLANNED M4 / Sample Ready]
│   ├── input/                              # Official DISCOM command files
│   ├── sample/                             # Standalone module test inputs & 10 DISCOM expected reference outputs
│   └── output/                             # Generated ledgers, credit notes, subsidy schedules & audit logs
│
├── tests/                                  # [PLANNED M1 / M4 / M5] Cross-cutting & system test suites
│   ├── integration/                        # Shared contract tests & Module 1 <-> Module 2 integration (IT-01..IT-08)
│   └── end_to_end/                         # Full application/main.py runs & 15-consumer/180-reading benchmark match
│
└── docs/                                   # [CURRENT] Design, contracts, tracking, acceptance criteria & risk docs
```

---

## 2. Official Brief vs. Existing Documents Inspection Findings

Every existing Week 1 document and diagram was verified directly against the official **PS-081 PDF brief** (`Capstone Project Assignment – Team CS-050 – PS-081_ Rooftop Solar Net-Metering and Subsidy Settlement Engine.pdf`). Key verification findings preventing faulty code assumptions:

| Inspected Artifact | Verified Finding / Discrepancy Against Official Brief | Resolution in Complete Plan |
|---|---|---|
| **Folder & Packaging (`module-division.md`, `architecture.md`, `README.md`)** | Older docs used `src/`, then intermediate drafts used flat `shared/*.py` + `services/` + `data/expected/`. | Standardized exclusively to the authoritative tree in Section 1 (`pyproject.toml`, `requirements.txt`, `shared/{models,interfaces,validators,exceptions,config}/`, module packages without extra `services/`, `data/sample/`, `tests/{integration,end_to_end}/`). |
| **Schedule & Deadlines (`development-roadmap.md`, `README.md`)** | Older drafts referred to "Week 2/3/4" deadlines; brief explicitly states release, checkpoint, submission, and viva dates *"will be shared in the next email shortly"*. | Converted plan strictly to milestone ordering **`M0`–`M6`** without invented dates. Repo sharing in Week 2 checkpoint aligns to `10 SECONDS` email announcement (`M4-INT-01` / earlier if repo requested at kickoff). |
| **Financial Numeric Types (`data-dictionary.md`, `01_er_diagram`)** | Legacy `data-dictionary.md` specifies `Float` for Rupee and unit fields. | Replaced strictly with `decimal.Decimal` (`shared/config/` precision rules & `shared/models/` DTOs). *(Legacy doc reconciliation scheduled cleanly in `M6` before PDF Design Doc export.)* |
| **Assumed Formulas in Legacy Docs (`assignment-understanding.md`, `business-rules.md`, `edge-cases.md`)** | Earlier docs silently wrote `1.5% / 30 * N` (`BR-11`), replaced *both* import & export (`BR-10`), assumed Day 16 = `1` day, assumed `EC-02` duty base formula, and invented enum status labels (`APPROVED`, `DISBURSED`, etc.). Official PDF only explicitly confirms `PASS`, `FORFEITED`, `REJECTED`. | **Never invent:** every unconfirmed detail (`UQ-01`–`UQ-16`, listed in Section 5) is isolated in injectable `shared/config/` policies raising `UnresolvedRuleError` until 10 SECONDS sample data / replies confirm the exact rule. |
| **Non-Solar Sample Accounts (5 of 15 Consumers)** | Brief specifies `15 consumers with 10 solar installations, 180 monthly readings including 6 implausible readings; expected ledgers for 10 consumers supplied`. Thus `5` consumers have no rooftop solar installation. | Explicitly routed in Module 1 (`net_metering` bypasses banking/cap) and Module 2 (`subsidy` skips with Rs `0`, `payments` still handles grid bill grace period & late interest per `BR-11`). |
| **March Settlement Order & Credit Idempotency** | `integration-contract.md` combined bill offset & payment in one call without stating intra-March ordering (`March grid bill` must finish before `March settlement credit` is created for April+). | `M1-SH-04` / `M3-E3` separates idempotent `apply_bill_credit_offset(bill)` from `record_payment(bill, payment)` and locks March execution order in `application/main.py`. |
| **Optional Stretch Goals** | Brief lists *virtual net metering across 3 flats* and *time-of-day export rates* as optional viva extra credit. | Excluded from `M1`–`M5` core delivery; only considered after `M5` passes 100% and explicit approval is given. |

---

## 3. Milestone Execution Roadmap (`M0` – `M6`)

```text
M0: Requirements & Architecture Approval          [CURRENT GATE — Awaiting Sign-Off]
 │
 ▼
M1: Shared Foundation & Interface Implementation  [shared/ + pyproject.toml + requirements.txt]
 │
 ▼
M2: Module 1 Implementation (Dinesh Babu R S)     [modules/module_1_metering_billing/ + tests/]
 │   └── (Interface DTO Output Check Before Locking M3 Fixtures)
 ▼
M3: Module 2 Implementation (Edwin Sam Liju)      [modules/module_2_settlement_subsidy/ + tests/]
 │
 ▼
M4: Integration (application/main.py)             [Connect M1 + M2 via shared + tests/integration/]
 │
 ▼
M5: Complete System Testing & Corrections         [tests/end_to_end/ + 15-consumer DISCOM verification + fixes]
 │
 ▼
M6: Documentation, Demonstration & Viva Prep      [Reconciled Design PDF + README + 5-min Video + Final Email + Viva]
```

**Mandatory Incremental Control Rule:** After every milestone task, inspect code (`Decimal`, zero hardcoding, zero cross-module imports), run relevant `pytest` suites, fix failures, update module `README.md` & `docs/task-tracking.md`, and report completed vs. pending items before continuing.

---

## 4. Proposed Task Allocation, Dependencies, Deliverables & Completion Criteria

### Milestone `M0` — Requirements & Architecture Approval *(Shared)*

| Task ID | Responsible | Dependencies | Deliverable(s) | Completion Criteria | Status |
|---|---|---|---|---|---|
| **`PLAN-00`** | Shared (Dinesh & Edwin) | Official PS-081 Brief | `docs/complete-development-plan.md`, `docs/task-tracking.md`, `docs/acceptance-criteria.md`, `docs/development-risks.md` | All planning docs verified against PS-081 brief; zero invented rules; explicit sign-off gate presented before `M1`. | `COMPLETED` *(Awaiting Sign-Off)* |

---

### Milestone `M1` — Shared Foundation & Interface Implementation *(Shared)*

| Task ID | Module / Folder | Responsible | Dependencies | Expected Functionality & Files | Test Cases | Completion Criteria |
|---|---|---|---|---|---|---|
| **`SH-01`** | Root & Package Tree | Shared (Lead: Dinesh) | `PLAN-00` Approval | Create `pyproject.toml` (configuring `pytest` discovery across `module_1/tests`, `module_2/tests`, `tests/`), `requirements.txt`, and exact folder skeletons under `shared/`, `modules/`, `application/`, `data/{input,sample,output}/`, `tests/{integration,end_to_end}/`. Reconcile earlier `docs/module-division.md`, `docs/integration-contract.md`, `02_system_architecture` diagram to match `M0`–`M6` & `shared/*/` tree. | `pytest --collect-only` runs cleanly | Exact repository tree exists; zero premature business logic. |
| **`SH-02`** | `shared/config/` & `shared/exceptions/` | Shared (Lead: Dinesh) | `SH-01` | Implement externalized rule config loader & typed frozen config dataclasses (`shared/config/` — default official PS-081 values loaded via config file/provider, zero hardcoded numbers inside math functions), `Decimal` precision helpers, calendar utilities (`get_settlement_year`, `days_in_month`), and `SolarEngineError` hierarchy (`ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError`). | Unit checks for `Decimal` conversion, leap/non-leap Feb days, Apr–Mar settlement year tags, `UnresolvedRuleError` on missing ambiguous policy | All `shared/config` & exception assertions pass in `tests/integration/test_shared_foundation.py`. |
| **`SH-03`** | `shared/models/` & `shared/validators/` | Shared (Lead: Edwin) | `SH-02` | Implement canonical Enums (`ConsumerCategory`, `ReadingValidationStatus`, `ExportCapStatus`, `InspectionResult`, `SubsidyStatus`, `PaymentStatus`), frozen `Decimal` input/output DTOs (`ConsumerRegistrationInput`, `SolarInstallationInput`, `MonthlyReadingInput`, `InspectionEventInput`, `PaymentInput`, `ConsumerRecord`, `SolarInstallationRecord`, `ValidatedReadingRecord`, `MonthlyBillRecord`, `AnnualSettlementRecord`, `CreditLedgerState`, `SubsidyRecord`, `PaymentAdjustmentRecord`, `MonthlyConsumerLedger`), and shared primitive + upstream bill integrity validators (`shared/validators/`). | DTO immutability (`FrozenInstanceError`), `Decimal` field validation, invalid ID/month/date/load boundary checks | All DTO & validator tests pass 100%. |
| **`SH-04`** | `shared/interfaces/` | Shared (Dinesh & Edwin) | `SH-03` | Implement `MeteringBillingProtocol` and `SettlementSubsidyProtocol` (with idempotent split `apply_bill_credit_offset` / `record_payment` + report methods & history queries) and package docstrings. | Structural `Protocol` checks in `test_shared_foundation.py` | Full `tests/integration/test_shared_foundation.py` passes; zero domain formulas inside `shared/`. |

---

### Milestone `M2` — Module 1 Implementation (`modules/module_1_metering_billing/`) — Owner: **Dinesh Babu R S (`2460360`)**

*Constraint: Imports ONLY `shared/` & Python stdlib. Independent unit tests live in `modules/module_1_metering_billing/tests/`.*

| Task ID | Component | Responsible | Files Involved | Dependencies | Expected Functionality | Test Cases | Completion Criteria |
|---|---|---|---|---|---|---|---|
| **`M1-01`** | `consumer/` | Dinesh | `consumer/{__init__.py,repository.py,manager.py}`, `tests/test_consumer.py` | `SH-04` | Register/store/query consumers (`consumer_id`, name, category `domestic`/`commercial`, sanctioned load `>0` in `Decimal`, `connection_date`, `has_solar` flag); block duplicate IDs & malformed inputs. | Valid domestic/commercial (`TC-VAL-01..02`), negative/zero load (`TC-INV-01`), bad category (`TC-INV-02`), duplicate ID, unknown consumer lookup | `test_consumer.py` passes 100%; zero invalid consumers ignored. |
| **`M1-02`** | `installation/` | Dinesh | `installation/{__init__.py,repository.py,manager.py}`, `tests/test_installation.py` | `M1-01` | Register rooftop solar installations (`installation_id`, linked `consumer_id`, `capacity_kwp > 0`, `commissioning_date >= connection_date`, `subsidy_eligible`); enforce 1:0..1 mapping & non-solar consumer support. | Valid solar link (`TC-VAL-03`), unknown consumer (`EntityNotFoundError`), duplicate plant per consumer, bad capacity/dates, non-solar `None` check | `test_installation.py` passes 100%. |
| **`M1-03`** | `meter_readings/` | Dinesh | `meter_readings/{__init__.py,repository.py,plausibility.py,estimator.py,manager.py}`, `tests/test_meter_readings.py` | `M1-02` | Monthly import/export ingestion; detect duplicate `(consumer_id, year, month)`, missing periods, negative/non-numeric readings, chronological violations; run `BR-10` `kWp * 24 * days * 0.25` check (28/29/30/31 days); mark breaches `REJECTED_IMPLAUSIBLE`; substitute 3-month `ACCEPTED` average via configured policy hook (`M1-UQ-02`). | Valid readings (`TC-R10-01`), Feb 28 boundary (`EC-06`/`TC-R10-03`), negative (`TC-INV-03`), unknown (`TC-MIS-01`), duplicate (`TC-DUP-01`), missing reading detection, 3-mo estimation (`TC-R10-02`), exclusion of prior `ESTIMATED` months, early-month unconfigured `UnresolvedRuleError` | `test_meter_readings.py` passes 100%. |
| **`M1-04`** | `net_metering/` | Dinesh | `net_metering/{__init__.py,capacity_cap.py,banking.py,ledger.py}`, `tests/test_net_metering.py` | `M1-03` | Enforce `BR-05` (`C > L` & `E > I` -> cap export at import, log `FORFEITED`); compute `net = import - effective_export` (`BR-01`); deposit surplus; draw bank **strictly before** slabs (`BR-03`); handle April 1 opening bank `= 0` while preserving March pre-reset closing balance (`BR-06`); handle non-solar grid-only consumers cleanly. | Surplus bank (`TC-R01-01`), partial/full draw (`TC-R03-01..02`, `TC-BND-02`), `C > L` cap (`TC-R05-01..03`), Net `= 0` (`TC-BND-01`), March->April bank reset | `test_net_metering.py` passes 100%. |
| **`M1-05`** | `billing/` | Dinesh | `billing/{__init__.py,fixed_charge.py,tariff_slabs.py,electricity_duty.py,calculator.py}`, `tests/test_billing.py` | `M1-04` | `BR-04` fixed charges on `max(load, solar)` (`50` dom / `150` comm from config); `BR-02` domestic progressive slabs (`4/5.5/7/8`) & commercial `9.00` on net billed units; `BR-07` `9%`/`6%` duty on energy charge only (`EC-02` hook isolated); `Decimal` `MonthlyBillRecord` with `bill_date` & `due_date`. | Slabs 1–4 + boundaries (`TC-R02-01..05`), fixed load vs capacity override (`TC-R04-01..02`), duty (`TC-R07-01..02`), zero-energy minimum bill (`TC-BND-01`), `EC-02` hook (`TC-BND-02`) | `test_billing.py` passes 100%; exact `Decimal` math. |
| **`M1-06`** | Module 1 Facade & History + E2E Suite | Dinesh | `module_1_metering_billing/{__init__.py,engine.py}`, `tests/{conftest.py,test_contract_and_history.py,test_module_1_standalone.py}`, `module_1_metering_billing/README.md` | `M1-01`–`M1-05` | Implement `MeteringBillingProtocol`, preserve billing/reading/bank history chronologically, prevent duplicate billing, run standalone 12-month domestic/commercial/capped/non-solar scenarios, verify DTO contract & publish Module 1 `README.md` + standalone fixture data. | Duplicate-billing rejection, historical query checks, 12-month standalone suite, DTO schema & `Decimal` assertions | Full `pytest modules/module_1_metering_billing/tests/` 100% passing; zero Module 2 imports. |

---

### Milestone `M3` — Module 2 Implementation (`modules/module_2_settlement_subsidy/`) — Owner: **Edwin Sam Liju (`2460362`)**

*Constraint: Imports ONLY `shared/` & Python stdlib (zero Module 1 code imports or billing recalculation). Independent unit tests in `modules/module_2_settlement_subsidy/tests/`.*

| Task ID | Component | Responsible | Files Involved | Dependencies | Expected Functionality | Test Cases | Completion Criteria |
|---|---|---|---|---|---|---|---|
| **`M2-01`** | Module 2 Boundary Validator & Contract Setup | Edwin | `module_2_settlement_subsidy/boundary_validator.py`, `tests/{conftest.py,test_contract_validation.py}` | `SH-04`, `M1-06` output snapshot | Verify incoming Module 1 `ConsumerRecord`, `SolarInstallationRecord`, `MonthlyBillRecord` using `shared.validators`; raise explicit `ValidationError` / `IntegrationContractError` on missing required fields, sum mismatches (`gross != fixed+energy+duty`), or ID mismatches — never invent defaults. Lock realistic contract fixtures from Module 1 output snapshot. | Missing field checks, invalid financial sum rejections, consumer ID mismatch, valid synthetic contract load | `test_contract_validation.py` passes 100%. |
| **`M2-02`** | `annual_settlement/` | Edwin | `annual_settlement/{__init__.py,calculator.py,repository.py,manager.py}`, `tests/test_annual_settlement.py` | `M2-01` | Validate March period (`billing_month == 3`) & `settlement_date`; settle `closing_bank_kwh * feed_in_rate` (`Rs 3.00/kWh` from config, `BR-06`) as strictly non-cash; set `credit_note_issued = False` when bank `= 0` (`EC-07`); confirm `1 April` reset; block duplicate settlement per `(consumer_id, settlement_year)`; preserve history. | Positive March (`TC-R06-01`), zero bank (`TC-R06-02`), non-March error, missing March error, duplicate year error | `test_annual_settlement.py` passes 100%. |
| **`M2-03`** | `credits/` | Edwin | `credits/{__init__.py,repository.py,manager.py}`, `tests/test_credits.py` | `M2-02` | Maintain non-cash credit balance history (`CreditLedgerState`) linked to settlement; idempotent `apply_bill_credit_offset(bill)` (once per `bill_id`, preventing double offset); carry remainder across months (`BR-12`, `EC-08`); enforce ban on cash payouts and late-interest offsets (`EC-12`). | Credit > April bill rollover (`EC-08`, `TC-R12-01`), partial offset (`TC-R12-02`), duplicate offset guard per `bill_id`, interest-offset ban (`TC-R11-03`) | `test_credits.py` passes 100%. |
| **`M2-04`** | `subsidy/` | Edwin | `subsidy/{__init__.py,eligibility.py,calculator.py,inspection.py,repository.py,manager.py}`, `tests/test_subsidy.py` | `M2-01` | Exclude commercial (`EC-14`), non-solar (`INELIGIBLE_NO_SOLAR`), & `subsidy_eligible=False`; isolate `< 1 April` (`EC-05`) via `UnresolvedRuleError` / config; compute domestic tiers (`<=2 kW @ 30k`, `2..3 @ 18k`, cap `78k`, `2.5 kW -> 69k` `EC-03`); enforce `90`-day inspection (`Day 90` allowed vs `Day 91 LAPSED` with `10%` penalty); schedule `1` tranche `30d` post-`PASS` (`REJECTED` on `FAIL`); preserve multi-event history. | Tier calc (`TC-R08-01..04`), `2.5 kW` (`EC-03`), Day `90` vs `91` (`TC-R09-01..02`), `FAIL` (`TC-R09-03`), `31 March` hook (`EC-05`), invalid date order | `test_subsidy.py` passes 100%. |
| **`M2-05`** | `payments/` | Edwin | `payments/{__init__.py,interest.py,repository.py,manager.py}`, `tests/test_payments.py` | `M2-03` | Validate payment DTOs (`>= 0`, `payment_date >= bill_date`, matching consumer & bill ID), link to consumer & settlement year/ID, prevent duplicate `payment_id` & duplicate settled bills; enforce `15`-day grace (`EC-11`); calculate `1.5%/mo` simple interest prorated by days on `(energy_charge_rs + fixed_charge_rs)` only (excl. duty, via configured proration hook); handle non-solar bills. | Grace boundary Day 15 vs 16 (`TC-R11-01..02`), duty exclusion verified, credit offset interest ban (`TC-R11-03`), duplicate payment rejection, negative/mismatched rejection | `test_payments.py` passes 100%. |
| **`M2-06`** | `reports/` + Facade & Standalone Docs | Edwin | `reports/{__init__.py,credit_note_report.py,subsidy_schedule_report.py,summary_report.py}`, `module_2_settlement_subsidy/{__init__.py,engine.py,README.md}`, `tests/{test_reports.py,test_module_2_standalone.py}` | `M2-01`–`M2-05` | Build calculation-free report formatters (Credit Notes omitting zero-bank `EC-07`, Subsidy Disbursement Schedules, exact `Decimal` summary totals); implement `SettlementSubsidyProtocol`; verify full 12-month standalone Module 2 execution & publish Module 2 `README.md`. | Report accuracy (`EC-07` omit, `Decimal` totals), 12-month standalone fixture flow, zero Module 1 imports audit | Full `pytest modules/module_2_settlement_subsidy/tests/` 100% passing. |

---

### Milestone `M4` — Integration (`application/main.py` & `tests/integration/`) — *Shared Ownership*

| Task ID | Component | Responsible | Files Involved | Dependencies | Expected Functionality | Test Cases | Completion Criteria |
|---|---|---|---|---|---|---|---|
| **`INT-01`** | DISCOM Sample Ingestion & Open Rule Closure | Shared (Dinesh & Edwin) | `data/input/*`, `data/sample/*`, `shared/config/`, `docs/decision-log.md` | Official 10 SECONDS sample files / email replies (`M1-01`+) | Place 15-consumer / 10-solar / 180-reading command inputs & 10 expected outputs in `data/input/` and `data/sample/`. Inspect & resolve `UQ-01`–`UQ-15` in `decision-log.md` and `shared/config/` (no guessing). Share `CS-050-PS-081` GitHub link when checkpoint requested. | Re-run shared/module suites under locked DISCOM config | All format, rounding & rule ambiguities resolved or explicitly confirmed. |
| **`INT-02`** | Unified Orchestrator & Entry Point (`application/main.py`) | Shared (Parser/M1 flow: Dinesh; Reports/M2 flow: Edwin) | `application/{__init__.py,main.py,command_parser.py,orchestrator.py,report_formatter.py}` | `M1-06`, `M2-06`, `INT-01` | Parse command files from `data/input/`, execute `Module 1 -> shared DTOs -> Module 2` chronologically (`March Bill -> March Bill Credit/Pay -> March Annual Settlement -> April 1 Bank Reset`), enforce atomic error handling preserving valid consumer state, delegate Credit Notes & Subsidy Schedules to `module_2/reports/`, build `MonthlyConsumerLedger` (supporting printing ledger *"for any month"* `Brief Req 6`) & audit logs to `data/output/`. Zero duplicated business logic. | Parser checks, intra-March sequence test, ledger query for any consumer/month, atomic bad-record recovery test | `application/main.py` executes cleanly end-to-end via CLI. |
| **`INT-03`** | Integration Test Suite (`tests/integration/`) | Shared (Dinesh & Edwin) | `tests/integration/{test_module_handoffs.py,test_error_resilience.py}` | `INT-02` | Execute `IT-01`–`IT-07` verifying live handoff between Module 1 & Module 2: subsidy linkage, non-solar grid+payment continuity, 12-month banking->settlement->reset->credit rollover, March zero-bank omission, late interest excluding duty & credit ban, `BR-05` forfeiture before March settlement, `BR-10` estimation handoff, duplicate/corrupt input resilience. | Automated assertions across `IT-01`–`IT-07` | 100% pass across all integration tests. |

---

### Milestone `M5` — Complete System Testing & Corrections (`tests/end_to_end/`) — *Shared Ownership*

| Task ID | Component | Responsible | Files Involved | Dependencies | Expected Functionality | Test Cases | Completion Criteria |
|---|---|---|---|---|---|---|---|
| **`QA-01`** | Official 15-Consumer / 180-Reading E2E Verification | Shared | `tests/end_to_end/test_discom_benchmark.py`, `data/output/` | `INT-01`, `INT-03` | Run complete `application/main.py` pipeline on official sample dataset (`15` consumers, `10` solar, `180` readings incl. `6` implausible) and compare generated ledgers, Credit Notes, Subsidy Schedules, `FORFEITED` flags, and audit logs directly against all `10` expected outputs in `data/sample/`. | Automated byte/Decimal assertion suite (`IT-08`) | Exact 100% match on all supplied expected DISCOM ledgers & schedules. |
| **`QA-02`** | Defect Fixing, Code Audit & Final Test Sign-Off | Dinesh & Edwin | Any fixed files + `docs/integration-test-report.md` | `QA-01` | Fix any mismatches/defects cleanly, add regression tests, verify `0` cross-module imports, `0` hardcoded tariff/subsidy numbers, `0` `float` math in finance, run full `pytest -v` across all suites (`module_1/tests`, `module_2/tests`, `tests/integration/`, `tests/end_to_end/`), and record full test results in `docs/integration-test-report.md`. | Full `pytest -v` green run post-final-edit | 100% tests passing with 0 skipped/relaxed assertions. |

---

### Milestone `M6` — Documentation, Demonstration & Viva Preparation *(Shared)*

| Task ID | Component | Responsible | Files Involved | Dependencies | Expected Functionality | Completion Criteria |
|---|---|---|---|---|---|---|
| **`DOC-01`** | Docs Reconciliation & PDF Design Document | Shared | `README.md`, `docs/{architecture,data-dictionary,module-division,integration-contract,decision-log}.md`, Design PDF export | `QA-02` | Update root `README.md` with verified CLI run instructions (Module 1, Module 2, `application/main.py`, `pytest`, sample I/O), reconcile legacy `Float`/`src/` docs to match final architecture, update `02_system_architecture` diagram if needed, and export Design Document PDF. | Every documented command verified live; PDF Design Doc complete. |
| **`DOC-02`** | 5-Min Demo Video, Git Audit & Viva Readiness | Dinesh & Edwin | GitHub `CS-050-PS-081`, Demo Video link | `DOC-01` | Record 5-minute demonstration video, verify `git log` reflects clear commits from Dinesh (Module 1 + shared) and Edwin (Module 2 + shared) with zero Evan attribution, rehearse individual viva questions (*why bank drawdown precedes slabs*, *how capacity cap limits banking*, live code modification drills), and reply with subject **`"CS-050 – Final Submission"`**. | Submission complete & team viva-ready. |

---

## 5. Open / Unresolved Questions Consolidated (Zero Invention Maintained)

All items absent from the PS-081 PDF brief remain tracked cleanly here and in `shared/config/` until `INT-01` (DISCOM sample files & 10 SECONDS clarifications):

1. **Formats & Commands (`UQ-01`, `UQ-15`):** Exact command-file syntax (`CSV`/`JSON`/line commands), report output format, and *"print consumer ledger for any month"* CLI flags (`M1`/`M4`).
2. **Calendar Year & `bill_date` (`UQ-02`, `UQ-03`):** Dataset calendar year(s) (Feb 28 vs 29 check) and how `bill_date` is provided or derived for `due_date = bill_date + 15 days`.
3. **Decimal Rounding (`UQ-13`):** Rounding scale (`0.01` vs whole Rupees) and mode (`ROUND_HALF_UP` vs `ROUND_HALF_EVEN`) for currency charges, duty, settlement credits, subsidies, interest, and 3-month kWh averages (`M1-SH-02`).
4. **Module 1 Ambiguities (`UQ-04`–`UQ-07`, `UQ-14`):**
   - `EC-02`: Exact algebraic formula for *"slab base nonzero for duty"* when bank drawdown wipes out positive net units (`BR-03` + `BR-07`).
   - `BR-10`: Whether *"the month is estimated"* replaces both import & export or export only; early-month fallback (`< 3` accepted prior months); handling of missing monthly readings; exclusion of `ESTIMATED` months from subsequent 3-mo windows; `BR-05` interaction on `ESTIMATED` export.
   - Non-solar consumers (`5` of `15`): behavior if non-zero export appears; duplicate/corrupt batch halt vs quarantine (`M4-INT-02`); April 1 auto-reset vs explicit reset call (`BR-06`).
5. **Module 2 Ambiguities (`UQ-08`–`UQ-12`):**
   - `EC-05`: Exact prior-year subsidy rate/tiers/cap for `31 March` commissioning.
   - `BR-09` & `BR-08`: Max re-filing deadline post-Day 90; `FAIL` re-inspection handling; precedence of `subsidy_eligible` flag vs statutory checks.
   - `BR-11`: Daily proration denominator (`30` vs calendar days in month vs `365/12`), Day 16 accrued days (`1` day overdue vs `16` days from bill date), cutoff date for unpaid bills, partial payment vs duplicate payment handling & cash priority.
   - `BR-06` / `BR-12`: Multi-year credit note rollover horizon and missing March record handling.
6. **Optional Stretch Goals Scope (`UQ-16`):** Virtual net metering (3 flats) & time-of-day export rates excluded unless approved after `M5`.

---

**STOP POINT (`M0`):** Development plan ready across `M0`–`M6`. **Zero application source code generated.** Awaiting your review and approval before beginning `M1` (`shared/` & project folder scaffolding).

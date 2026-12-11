# Module Division and Architecture Plan — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Team Composition (Strictly 2 Contributors):**
1. **Dinesh Babu R S** – `2460360` (`dinesh.babu@btech.christuniversity.in`, SSH alias `github-dinesh`, workspace `CS050-Dinesh`) — `shared/`, `modules/module_1_metering_billing/`, `application/`, Design Document, End-to-End Integration
2. **Edwin Sam Liju** – `2460362` (`edwin.sam@btech.christuniversity.in`, SSH alias `github-edwin`, workspace `CS050-Edwin`) — `modules/module_2_settlement_subsidy/`, `tests/validation/`, Business-Rule & Edge-Case Validation, Report Verification

**Phase Status:** Reconciled to Completed Two-Module Architecture (Weeks 1–4: Nov 13 – Dec 10, 2026; `122/122` Tests Passing)  
**Primary Source of Truth:** Official PS-081 Assignment Brief (`Capstone Project Assignment – Team CS-050 – PS-081_ Rooftop Solar Net-Metering and Subsidy Settlement Engine.pdf`)

---

## 1. Inspection Findings & Gap Reconciliation Against Existing Week 1 Docs

A full audit was conducted comparing the official PS-081 PDF brief, the existing Week 1 design documents in `docs/`, and the two-module engineering requirements.

### Verified Core Constraints from Official PS-081 Brief
- **Execution Mode:** Command-file driven Python 3.10+ (project uses Python 3.11+) back-end engine; strictly no User Interface.
- **Core Rule Set:** Business rules `BR-01` through `BR-11` plus 8 explicit edge cases (`EC-01` through `EC-08` in [edge-cases.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/edge-cases.md)).
- **Sample Dataset Scope:** `15` consumers with `10` solar installations (meaning `5` grid-only consumers without solar plants), `180` monthly readings (`15 × 12`) including `6` implausible readings; expected ledgers for `10` consumers provided in Week 2 (`5` hidden for evaluation).
- **Zero-Invention Mandate:** No tariff rates, subsidy values, billing formulas, settlement rules, eligibility conditions, interest rates, dates/deadlines, or unrequired features may be invented. Unspecified items are recorded as unresolved questions.

### Identified Documentation & Structural Gaps

| # | Area Inspected | Existing Week 1 State | Gap / Discrepancy Identified | How Resolved in Updated Architecture |
|---|---|---|---|---|
| **G-01** | **Physical Project Folder Structure** | `architecture.md`, `module-ownership.md`, and `README.md` planned a flat `src/` layout (`src/models/`, `src/services/`, `src/validators/`, `src/reports/`). | Did not enforce isolated top-level folders for two independently developed and independently tested engines plus shared contract and main application orchestrator. | Standardized target repository layout to `shared/`, `modules/module_1_metering_billing/`, `modules/module_2_settlement_subsidy/`, `application/`, `data/`, `tests/`, and `docs/`. |
| **G-02** | **Numeric & Financial Data Type** | `data-dictionary.md` and `01_er_diagram` specified `Float` for all Rupee (`_rs`) and unit (`_kwh`) attributes. | Binary IEEE-754 `float` risks rounding drift in financial calculations and slab boundaries when matching exact expected DISCOM outputs. | Mandate `decimal.Decimal` for all monetary amounts, tariff rates, interest, subsidies, and exact unit arithmetic in `shared/`. *(Quantization mode flagged as unresolved `UQ-13` until Week 2 samples arrive.)* |
| **G-03** | **Inter-Module Coupling (`MonthlyBillLedger`)** | `data-dictionary.md` combined Module 1 billing charges (`fixed_charge_rs`, `energy_charge_rs`, `duty_rs`, `total_bill_rs`) and Module 2 payment adjustments (`credit_offset_rs`, `net_payable_rs`) inside one mutable entity. | Lacked an explicit immutable boundary separating Module 1's output from Module 2's adjustments, risking duplicated tariff/duty logic or tight module coupling. | Split contract into immutable `MonthlyBillRecord` (produced by Module 1) and `PaymentAdjustmentRecord` / `CreditLedgerState` (produced by Module 2), joined only at presentation time in `application/`. |
| **G-04** | **Integration Contract & Protocol Interfaces** | `architecture.md` listed general DTO usage but had no formal contract spec, error hierarchy, status enums, or handoff invariants. | Developers could not implement Module 1 and Module 2 independently without risking mismatched IDs, dates, rounding, or duplicated logic. | Added formal contract specification in `docs/integration-contract.md` with dependency inversion through `shared/`. |
| **G-05** | **Non-Solar Consumers (`5` of `15` Sample Consumers)** | Brief states *"15 consumers with 10 solar installations"*. Existing rules docs focused almost exclusively on solar prosumers. | Needed explicit routing for consumers with zero solar installations (`has_solar = False`): fixed charge on sanctioned load, slab/flat billing with no banking, and subsidy skip (`INELIGIBLE_NO_SOLAR`). | Mapped non-solar handling cleanly in Module 1 (`net_metering` bypass / `effective_export = 0`) and Module 2 (`subsidy_engine` skip); flagged non-zero export on non-solar meter as `UQ-14`. |
| **G-06** | **Early Assumption Leakage on Unspecified Details** | Existing docs tentatively chose `30` days for late-interest proration (`DL-12`), replaced *both* import & export on `BR-10` estimation, and proposed fallback averaging for `< 3` prior months (`DL-09`). | Brief does not explicitly confirm proration denominator (`30` vs calendar days), whether `BR-10` estimates only export or import+export, exact `bill_date` derivation, or `EC-02` nonzero duty base formula. | Preserved all existing docs without deletion; reclassified all unconfirmed mechanics strictly as Open Questions (`UQ-01` through `UQ-16`) so zero assumptions are silently baked into code. |
| **G-07** | **Architecture Diagram Alignment** | `docs/diagrams/02_system_architecture.png/.svg` showed 9 scattered boxes under `src/` with crossing arrows. | Did not show the clean `shared/` contract layer, `application/` orchestrator, `data/` separation, independent module folders, unit test suites, and formal integration channel. | Updated `scripts/gen_02_arch.py` and regenerated `02_system_architecture.png/.svg` to reflect the clean two-module architecture. |
| **G-08** | **Module-by-Module Implementation Plan** | `week1-review.md` assumed monolithic Week 2/3 coding without an explicit interface-verification gate between Module 1 and Module 2. | Simultaneous uncoordinated development of Module 1 and Module 2 risks contract drift. | Created phased plan in `docs/development-roadmap.md`: `shared/` → `Module 1` → `Interface Gate` → `Module 2` → `Application & Integration Tests`. |

---

## 2. Implemented Project Directory Structure

The implemented repository separates concerns into seven clean top-level directories:

```text
CS-050-PS-081/
├── docs/                                   # Architecture, contracts, QA report & viva prep
│   ├── assignment-understanding.md
│   ├── business-rules.md
│   ├── system-workflow.md
│   ├── architecture.md
│   ├── data-dictionary.md
│   ├── module-ownership.md
│   ├── module-division.md                  # Authoritative two-module structure
│   ├── module-1-design.md                  # Module 1 design & test specification
│   ├── module-2-design.md                  # Module 2 design & test specification
│   ├── integration-contract.md             # Shared types, DTOs, protocols & handoffs
│   ├── development-roadmap.md              # Phase-gated execution roadmap
│   ├── final-test-report.md                # Full 10-area QA verification report (73 tests)
│   ├── viva-preparation.md                 # Complete evaluation & viva preparation guide
│   ├── diagrams.md
│   ├── edge-cases.md
│   ├── test-matrix.md
│   ├── decision-log.md
│   ├── week1-review.md
│   └── diagrams/                           # Week 1 rendered PNG/SVG visual diagrams + README.md
│
├── shared/                                 # Shared foundation (models, validators, config, interfaces, exceptions)
│   ├── __init__.py
│   ├── config/                             # Decimal precision, period helpers, settings & ps081_rules.json
│   ├── models/                             # Canonical Enums, ID formatters & frozen input/output DTOs
│   ├── validators/                         # Primitive & cross-module contract validators
│   ├── exceptions/                         # Structured domain & contract exception hierarchy (SolarEngineError)
│   ├── interfaces/                         # Runtime-checkable Protocols (MeteringBilling & SettlementSubsidy)
│   └── README.md                           # Shared contract usage guide
│
├── modules/                                # Independent domain engines
│   ├── __init__.py
│   ├── module_1_metering_billing/          # OWNER: Dinesh Babu R S (2460360)
│   │   ├── __init__.py
│   │   ├── consumer/                       # Consumer repository, registration & validation
│   │   ├── installation/                   # Solar installation repository, consumer linking & validation
│   │   ├── meter_readings/                 # Import/export readings, duplicate/missing guards, BR-10 PF & 3-mo avg
│   │   ├── net_metering/                   # BR-01, BR-03, BR-05 capacity cap, netting, banking & April reset
│   │   ├── billing/                        # BR-02, BR-04, BR-07 fixed, slabs, duty, Decimal bill assembly & repo
│   │   ├── engine.py                       # Module1MeteringBillingEngine (implements MeteringBillingProtocol)
│   │   ├── tests/                          # Independent Module 1 pytest suite (21 tests; zero Module 2 dependency)
│   │   └── README.md                       # Module 1 standalone documentation & usage instructions
│   │
│   └── module_2_settlement_subsidy/        # OWNER: Edwin Sam Liju (2460362)
│       ├── __init__.py
│       ├── annual_settlement/              # BR-06, EC-07 March settlement, bank reset confirm & settlement history
│       ├── subsidy/                        # BR-08, BR-09 subsidy eligibility, tiered calc, 90d lapse, 30d schedule
│       ├── payments/                       # BR-11 payment validation, duplicate guard, 15d grace & 1.5%/mo interest
│       ├── credits/                        # BR-06, BR-12 non-cash credit ledger, rollover & interest offset ban
│       ├── reports/                        # Module 2 Credit Note, Subsidy Schedule & Settlement Summary formatters
│       ├── boundary_validator.py           # Strict Module 1 DTO boundary validation (never invents missing values)
│       ├── engine.py                       # Module2SettlementSubsidyEngine (implements SettlementSubsidyProtocol)
│       ├── tests/                          # Independent Module 2 pytest suite (24 tests; zero Module 1 dependency)
│       └── README.md                       # Module 2 standalone documentation & usage instructions
│
├── application/                            # Unified CLI app & workflow orchestrator (Shared)
│   ├── __init__.py
│   ├── command_parser.py                   # Parses JSON & pipe-delimited DISCOM command files (zero UI)
│   ├── orchestrator.py                     # Executes chronological Module 1 -> Module 2 pipeline
│   ├── report_formatter.py                 # Renders monthly ledgers, credit notes, subsidy & audit logs
│   └── main.py                             # Single command-line entry point
│
├── data/                                   # Input command files, sample datasets & generated outputs
│   ├── input/                              # Sample pipe-delimited command files (official batch pending)
│   ├── sample/                             # Standalone 4-consumer JSON batch & runtime demo configuration
│   └── output/                             # Generated ledgers, credit notes, schedules, summaries & audit logs
│
├── tests/                                  # Cross-cutting & end-to-end pytest suites
│   ├── shared/                             # 17 unit tests for Decimal precision, validation, DTOs & config
│   ├── integration/                        # 5 cross-module M1 -> M2 handoff & error resilience tests
│   └── end_to_end/                         # 6 full CLI & realistic 15-consumer/180-reading QA tests
│
└── scripts/                                # Week 1 diagram generation scripts
```

---

## 3. High-Level Division Summary & Ownership Mapping

To guarantee strict accountability for the **10 SECONDS** individual viva and clear repository commit boundaries, the earlier 9 logical components are consolidated cleanly into two independent modules plus shared infrastructure and orchestrator:

| Package | Owner | Consolidated Logical Scopes (from earlier docs) | Official Business Rules Owned | Depends On |
|---|---|---|---|---|
| **`shared/`** | **Dinesh Babu R S (2460360)** | `models` (plus shared enums, `Decimal` precision, interfaces, exceptions, official constants) | Reference definitions & contracts (`BR-01`..`BR-12`) | Python Stdlib (`decimal`, `dataclasses`, `datetime`, `enum`, `typing`, `calendar`) |
| **`modules/module_1_metering_billing/`** | **Dinesh Babu R S (2460360)** | `consumer_installation`, `meter_reading`, `net_metering`, `billing` | `BR-01`, `BR-02`, `BR-03`, `BR-04`, `BR-05`, `BR-07`, `BR-10` | `shared/` ONLY |
| **`modules/module_2_settlement_subsidy/`** | **Edwin Sam Liju (2460362)** | `annual_settlement`, `subsidy`, `payment`, module-level settlement/subsidy records & reports | `BR-06`, `BR-08`, `BR-09`, `BR-11`, `BR-12` (credit carry-forward) | `shared/` ONLY |
| **`application/`** | **Dinesh Babu R S (2460360)** (Verified by Edwin) | Command parser, workflow orchestrator, `ledger_reporting` unified assembly & CLI entry point | Orchestrates workflow & exports reports (zero domain math) | `shared/`, `module_1_metering_billing`, `module_2_settlement_subsidy` |
| **`tests/validation/`** | **Edwin Sam Liju (2460362)** | Business-rule (`BR-01`–`BR-11`), 8 mandatory edge cases & 15-consumer/180-reading batch validation | Independent `Decimal` & report verification | `pytest`, all engine layers |

---

## 4. Detailed Module Specifications

### 4.1 Shared Layer (`shared/`)
- **Purpose:** Act as the single immutable boundary contract between Module 1, Module 2, and `application/`.
- **Strict Boundary Rule:** `shared/` contains data structures, status enums, numeric `Decimal` precision utilities, validation exceptions, interface `Protocol` definitions, and externalized brief rules JSON (`shared/config/ps081_rules.json` + `settings.py`). It contains **zero business workflow logic** (no tariff slab loops, no bank drawdowns, no subsidy date math, no interest loops).
- **Mandatory Technical Standards:**
  - Every currency value uses `decimal.Decimal`.
  - Dates use `datetime.date`.
  - All records crossing module boundaries are immutable (`@dataclass(frozen=True)`), preventing accidental side effects between Module 1 and Module 2.

---

### 4.2 Module 1 — Solar Metering and Billing Engine (`modules/module_1_metering_billing/`)
- **Owner:** **Dinesh Babu R S (`2460360`)**
- **Primary Responsibility:** Manage consumer and solar plant registrations, ingest and plausibility-validate bidirectional meter readings, compute capacity caps and monthly energy banking, and calculate itemized gross monthly electricity bills.

#### Internal Subpackages & Responsibilities *(Full design in [module-1-design.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-1-design.md))*
1. **`consumer/` — Consumer Management**
   - Registers consumers (`consumer_id`, `consumer_name`, `category` in `{domestic, commercial}`, `sanctioned_load_kw > 0`, `connection_date`) using `shared.validators`.
   - Rejects duplicate consumer IDs, negative loads, or invalid categories (`DuplicateRecordError`, `ValidationError`).
2. **`installation/` — Solar Installation Management**
   - Registers rooftop solar installations (`installation_id`, linked `consumer_id`, `capacity_kwp > 0`, `commissioning_date >= connection_date`, `subsidy_eligible`).
   - Validates consumer-to-installation relationship (`0` or `1` solar plant per consumer) and explicitly supports **non-solar consumers** (5 of 15 consumers in sample dataset).
3. **`meter_readings/` — Meter Reading Management, Plausibility & Estimation (`BR-10`, `EC-06`, `EC-15`, `EC-16`)**
   - Ingests monthly `(consumer_id, billing_year, billing_month, import_kwh, export_kwh, reading_date)` records; detects missing, duplicate, and invalid/negative readings.
   - Determines exact days in the billing month (`calendar.monthrange(year, month)[1]`, handling 28-day Feb vs leap 29-day Feb per `EC-06`).
   - Evaluates generation threshold for solar prosumers:
     $$\text{Max Plausible Export} = \text{Capacity (kWp)} \times 24 \times \text{Days in Month} \times 0.25$$
   - Flags implausible exports (`REJECTED_IMPLAUSIBLE`), logs audit event, computes **last 3 accepted (`ACCEPTED`) months** average (`ESTIMATED`), and outputs `ValidatedReadingRecord` (`M1-UQ-02` handles `< 3` prior months & missing readings).
4. **`net_metering/` — Capacity Cap, Netting & Banking (`BR-01`, `BR-03`, `BR-05`, `EC-01`, `EC-10`)**
   - For consumers without solar: sets `effective_export_kwh = Decimal("0")`, `forfeited_kwh = Decimal("0")`, `net_units = import_kwh`.
   - For solar prosumers, enforces Capacity Cap (`BR-05`): if `capacity_kwp > sanctioned_load_kw` and `export > import`, sets `effective_export_kwh = import_kwh`, `forfeited_kwh = export - import_kwh`, logs/flags `FORFEITED`.
   - Computes `net_units = import_kwh - effective_export_kwh` and manages April–March Energy Bank balances (resetting opening bank to `Decimal("0")` on 1 April after preserving March's closing balance; surplus deposit; priority drawdown before slabs per `BR-03`).
5. **`billing/` — Fixed Charges, Tariffs & Electricity Duty (`BR-02`, `BR-04`, `BR-07`, `EC-01`, `EC-02`, `EC-09`)**
   - Billing capacity base (`BR-04`): `max(sanctioned_load_kw, solar_capacity_kwp)` if solar installed, else `sanctioned_load_kw` (`Rs 50/kW` domestic, `Rs 150/kW` commercial).
   - Energy charge (`BR-02`) on `net_billed_units` (`0–100 @ 4.00`, `101–200 @ 5.50`, `201–300 @ 7.00`, `>300 @ 8.00` domestic; `9.00` commercial).
   - Statutory Electricity Duty (`BR-07`): `9%` domestic, `6%` commercial on energy charges only; isolates `EC-02` duty base hook (`UQ-07`).
   - Computes `gross_bill_rs` strictly in `Decimal` using configuration loaded via `shared.config.settings`.
6. **`engine.py` & `billing/repository.py` — Module 1 Public Facade & Historical Record Store**
   - `Module1MeteringBillingEngine` implements `MeteringBillingProtocol`, preserves historical validated readings & monthly bills (`meter_readings/repository.py` & `billing/repository.py`), prevents duplicate billing, and serves validated records to Module 2 & `application/`.
- **Module 1 Standalone Artifacts:**
  - Documentation: `modules/module_1_metering_billing/README.md` (plus design spec `docs/module-1-design.md`)
  - Unit Tests: `modules/module_1_metering_billing/tests/` (`21` tests; plus shared suite in `tests/shared/`; zero Module 2 imports)

---

### 4.3 Module 2 — Annual Settlement, Subsidy and Payment Engine (`modules/module_2_settlement_subsidy/`)
- **Owner:** **Edwin Sam Liju (`2460362`)**
- **Primary Responsibility:** Execute March annual banked energy settlements and non-cash credit note offsets, evaluate central capital subsidies and 90-day inspection timelines/disbursement schedules, and compute payment receipts with prorated late-payment interest.

#### Internal Subpackages & Responsibilities *(Full design in [module-2-design.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-2-design.md))*
1. **`annual_settlement/` — March Settlement & History (`BR-06`, `EC-07`)**
   - Consumes March `MonthlyBillRecord` from Module 1 (`billing_month == 3`), validates completeness without recalculating banking, settles `closing_bank_kwh * Rs 3.00/kWh`, suppresses Credit Note printing when balance is `0` (`EC-07`), confirms `1 April` reset, and prevents duplicate annual settlement per `(consumer_id, settlement_year)`.
2. **`subsidy/` — Central Subsidy & Inspection Schedule (`BR-08`, `BR-09`, `EC-03`, `EC-04`, `EC-05`, `EC-14`)**
   - Consumes `ConsumerRecord`, `SolarInstallationRecord`, and `InspectionEventInput`.
   - Commercial (`EC-14`) or non-solar consumers receive `Rs 0`; pre-1-April commissioning delegates to unresolved prior-year hook (`EC-05`).
   - Domestic `>= 1 April`: `2 kW @ 30k`, `3rd kW @ 18k`, `78k` cap (`EC-03` fractional `2.5 kW -> 69k`).
   - Inspection timeline: `<= 90` days & `PASS` → `100%` (`APPROVED_SCHEDULED`); `> 90` days → `LAPSED` (`10%` re-file penalty); disbursement date `= inspection_date + 30 days`.
3. **`payments/` — Payment Validation & Late Interest (`BR-11`, `EC-11`)**
   - Validates payments, links to `consumer_id`, `bill_id`, and `settlement_year`, prevents duplicate payment records (`DuplicateRecordError`), checks `15`-day grace period from `bill_date`, and computes `1.5%`/month simple interest prorated by days strictly on Module 1's `(energy_charge_rs + fixed_charge_rs)` (excluding duty).
4. **`credits/` — Non-Cash Credit Note Ledger (`BR-06`, `BR-12`, `EC-08`, `EC-12`)**
   - Maintains chronological `CreditLedgerState` balances, applies offsets only against bill principal (`gross_bill_rs`), carries remainder forward across months (`EC-08`), enforces non-cash rules, and prohibits credit notes from offsetting `late_interest_rs` (`EC-12`).
5. **`reports/` — Module 2 Settlement & Subsidy Reports**
   - Strictly separated from calculation logic: formats Annual Settlement Credit Notes, Subsidy Disbursement Schedules, and verified `Decimal` financial summaries without building a competing CLI application.
6. **`boundary_validator.py` & `engine.py` — Contract Boundary Validator & Public Facade**
   - Validates incoming Module 1 records (explicitly raising errors when required upstream fields are missing rather than inventing values) and exposes `Module2SettlementSubsidyEngine` implementing `SettlementSubsidyProtocol`.
- **Module 2 Standalone Artifacts:**
  - Documentation: `modules/module_2_settlement_subsidy/README.md` (plus design spec `docs/module-2-design.md`)
  - Unit Tests: `modules/module_2_settlement_subsidy/tests/` (tested independently using synthetic `shared/` `ConsumerRecord`, `SolarInstallationRecord`, and `MonthlyBillRecord` contract fixtures — zero dependency on Module 1 runtime)

---

### 4.4 Application Layer (`application/`)
- **Ownership:** Shared (`Dinesh Babu R S` & `Edwin Sam Liju`)
- **Responsibilities:**
  1. `command_parser.py`: Reads batch command files from `data/input/` and translates them into `shared/` input DTOs (`UQ-01` schema pending Week 2 sample files).
  2. `orchestrator.py`: Instantiates Module 1 engine and Module 2 engine; registers consumers & installations in Module 1, feeds readings chronologically (April -> March) through Module 1, passes Module 1's output DTOs to Module 2 for credit offsets, March settlement, subsidy tracking, and payments.
  3. `report_formatter.py`: Assembles the consolidated views (`MonthlyConsumerLedger`, Annual Settlement Credit Notes, Subsidy Disbursement Schedules, Validation/Forfeiture Audit Logs) for CLI console output and `data/output/` files — strictly **without performing any calculation**.
  4. `main.py`: Single CLI entry point executing the full workflow end-to-end (`python -m application.main ...` or `python application/main.py ...`).

---

## 5. Strict Non-Duplication & Isolation Rules

| Calculation / Business Responsibility | Single Owner Module | Explicitly Prohibited Elsewhere |
|---|---|---|
| Consumer/Solar validation & lookup | `module_1_metering_billing` | Module 2 / Application |
| `0.25` plant factor check & 3-month rolling estimation | `module_1_metering_billing` | Module 2 / Application |
| Capacity cap & `FORFEITED` calculation (`C > L`) | `module_1_metering_billing` | Module 2 / Application |
| Net units (`Import - Effective Export`) & Bank draw/deposit | `module_1_metering_billing` | Module 2 / Application |
| Fixed charge (`max(Load, Solar)`), slabs & electricity duty | `module_1_metering_billing` | Module 2 / Application |
| March banked units -> Credit Note (`Rs 3.00/kWh`) & rollover | `module_2_settlement_subsidy` | Module 1 / Application |
| Subsidy tier computation, 90d lapse penalty & 30d schedule | `module_2_settlement_subsidy` | Module 1 / Application |
| Credit offset application & 1.5%/mo simple late interest | `module_2_settlement_subsidy` | Module 1 / Application |
| File parsing, cross-module execution loop & printing | `application` | Domain calculations inside modules |

---

## 6. Unresolved Questions Impacting Module Division

See the full register in [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L276) (`UQ-01` to `UQ-16`). Specifically affecting module boundaries:
- **Exact Ledger Columns & Command Format (`UQ-01`, `UQ-15`):** Waiting on Week 2 sample dataset to finalize exact CLI/command grammar and output formatting in `application/`.
- **Non-Solar Consumer Export Handling (`UQ-14`):** If a non-solar consumer accidentally has `export_kwh > 0` in input readings, should `module_1` reject the reading or zero it out?
- **April 1 Bank Reset Mechanics (`BR-06`):** Module 1 enforces `opening_bank_kwh = 0` when crossing from March (`month == 3`) to April (`month == 4`), while Module 2 emits `bank_reset_confirmed = True` on settling March's closing balance; both modules must agree on financial-year tag consistency when inputs span partial years.

---

## 7. Final Documentation & 5-Minute Demo Video

- **Consolidated Design Document:** [docs/design-document.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/design-document.md) & `docs/design-document.pdf`
- **Weekly Progress Logs (Nov 13 – Dec 10, 2026):** `docs/weekly-logs/week-1-log.md` .. `week-4-log.md`
- **5-Minute Demo Video Link:** *[5-Minute Demo Video Link Placeholder — Update Upon Video Upload]* (Script: [docs/demo-video-script.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/demo-video-script.md))

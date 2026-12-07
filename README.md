# CS-050 · PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine

**Department of Computer Science and Engineering — B.Tech Capstone Project (`6BTCS C`)**  
**Organization / Evaluation Partner:** 10 SECONDS – Placement Training Team  
**Language:** Python `3.11+` (`decimal.Decimal`, `pytest 9.2.0`)  
**GitHub Repository:** [CS-050-PS-081](https://github.com/Dineshbaburs/CS-050-PS-081)

---

## Current Project Status

> [!IMPORTANT]
> **CURRENT MILESTONE: `M6` FINAL EVALUATION & VIVA DOCUMENTATION RECONCILED (`73/73` TESTS PASSING) — OFFICIAL 10 SECONDS SAMPLES (`B-02` / `B-03`), PDF EXPORT & DEMO VIDEO PENDING**  
> - `M0` (Design, Contracts, Complete Execution Plan & Risk Register): **Completed**  
> - `M1` (`shared/` package, `pyproject.toml`, `requirements.txt`, and `tests/shared/`): **Completed & Verified (`17/17` tests passing)**  
> - `M2` (`modules/module_1_metering_billing/` — Dinesh Babu R S): **Completed & Verified (`21/21` Module 1 tests passing)**  
> - `M3` (`modules/module_2_settlement_subsidy/` — Edwin Sam Liju): **Completed & Verified (`24/24` Module 2 tests passing)**  
> - `M4` (`application/`, `tests/integration/`): **Completed & Verified (`5/5` integration tests passing)**  
> - `M5` (`tests/end_to_end/`, [docs/final-test-report.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md)): **QA Suite Passed (`6/6` E2E/QA tests; `73/73` total; `DEF-01`–`DEF-04` resolved) — official `15`-consumer reference matching pending `10 SECONDS` dataset.**  
> - `M6` (Reconciled Docs, [docs/viva-preparation.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/viva-preparation.md), Final `README.md`): **Markdown Docs & Viva Guide Complete · Design PDF Export, 5-Min Demo Video & Final Submission Pending.**

---

## Project Overview

- **Project ID:** `CS-050`
- **Problem Statement:** `PS-081` — Rooftop Solar Net-Metering and Subsidy Settlement Engine
- **Domain:** Energy – Rooftop Solar (`Medium-High`)
- **Execution Mode:** Command-file driven Python engine (`application/main.py`); strictly **no UI**.
- **Schedule Strategy:** Milestone-based (`M0`–`M6`) — exact calendar deadlines await confirmation from 10 SECONDS.

---

## Official Team Roster (2 Members)

| Member Name | Register No. | Email Address | Assigned Ownership |
|---|---|---|---|
| **Dinesh Babu R S** | **`2460360`** | `dinesh.babu@btech.christuniversity.in` | **Module 1 (`modules/module_1_metering_billing/`)** — Solar Metering & Billing Engine (`BR-01..05, BR-07, BR-10`) + Co-owner `shared/`, `application/`, `tests/` |
| **Edwin Sam Liju** | **`2460362`** | `edwin.sam@btech.christuniversity.in` | **Module 2 (`modules/module_2_settlement_subsidy/`)** — Annual Settlement, Subsidy & Payment Engine (`BR-06, BR-08, BR-09, BR-11, BR-12`) + Co-owner `shared/`, `application/`, `tests/` |

> [!NOTE]
> **Official Team Notice:** Evan Devanand P A (`2460365`) has been officially removed from Team CS-050. Zero modules, tasks, git commits, or viva responsibilities are assigned to him.

---

## Authoritative Project Structure

```text
CS-050-PS-081/
│
├── README.md
├── requirements.txt                        # [CREATED M1] pytest dependency pin
├── pyproject.toml                          # [CREATED M1] Package & pytest testpaths config
│
├── shared/                                 # [CREATED M1] Common foundation (zero domain calculations)
│   ├── README.md                           # Usage guide & example code
│   ├── models/                             # Frozen Decimal DTOs, canonical IDs & Enums
│   ├── interfaces/                         # Abstract Protocols for Module 1 & Module 2
│   ├── validators/                         # Reusable ID, Decimal, period & boundary validators
│   ├── exceptions/                         # Structured SolarEngineError hierarchy & UnresolvedRuleError
│   └── config/                             # Externalized PS-081 rules JSON loader, precision & calendar helpers
│
├── modules/
│   ├── module_1_metering_billing/          # [CREATED M2] Owner: Dinesh Babu R S (2460360)
│   │   ├── __init__.py                     # Exports Module1MeteringBillingEngine
│   │   ├── engine.py                       # MeteringBillingProtocol facade + atomic commit
│   │   ├── consumer/
│   │   ├── installation/
│   │   ├── meter_readings/
│   │   ├── net_metering/
│   │   ├── billing/
│   │   ├── tests/                          # Standalone Module 1 pytest suite (21 tests, 0 M2 deps)
│   │   └── README.md
│   │
│   └── module_2_settlement_subsidy/        # [CREATED M3] Owner: Edwin Sam Liju (2460362)
│       ├── __init__.py                     # Exports Module2SettlementSubsidyEngine & boundary checks
│       ├── boundary_validator.py           # Strict Module 1 DTO contract validation
│       ├── engine.py                       # SettlementSubsidyProtocol facade + atomic commit
│       ├── annual_settlement/
│       ├── subsidy/
│       ├── payments/
│       ├── credits/
│       ├── reports/
│       ├── tests/                          # Standalone Module 2 pytest suite (24 tests, 0 M1 deps)
│       └── README.md
│
├── application/                            # [CREATED M4] Single unified command-file orchestrator (Zero UI)
│   ├── __init__.py                         # Public orchestrator, parser & formatter exports
│   ├── command_parser.py                   # JSON & pipe-delimited command parser (Decimal-exact)
│   ├── orchestrator.py                     # Module 1 -> shared -> Module 2 workflow coordinator
│   ├── report_formatter.py                 # MonthlyConsumerLedger & Module 2 report delegation
│   └── main.py                             # Single CLI entry point (`application/main.py`)
│
├── data/                                   # [CREATED M4] Demo inputs, configs & generated runtime outputs
│   ├── input/                              # Command-line sample inputs (`sample_discom_commands.txt`)
│   ├── sample/                             # Standalone batch & demo config (`sample_discom_batch.json`)
│   └── output/                             # Generated ledgers, credit notes, schedules & audit logs
│
├── tests/                                  # [CREATED M1, M4, M5] Complete pytest suites
│   ├── shared/                             # Shared foundation unit & contract tests (17 tests)
│   ├── integration/                        # Cross-module integration & error resilience tests (5 tests)
│   └── end_to_end/                         # CLI workflow, 10-area QA & 15-consumer simulation (6 tests)
│
├── docs/                                   # [CREATED] Plans, contracts, specs, audit & diagrams
└── scripts/                                # [CREATED] Diagram generator scripts
```

---

## Milestone Roadmap (`M0` – `M6`)

| Milestone | Scope | Owner | Status |
|---|---|---|---|
| **`M0`** | Requirements, Brief Verification, Architecture & Complete Execution Plan Approval | Shared | **Completed** |
| **`M1`** | Shared Foundation (`shared/`, `pyproject.toml`, `requirements.txt`, Protocols & DTOs) | Shared | **Completed (`17/17` Tests Passing)** |
| **`M2`** | Module 1 Implementation & Independent Unit Tests (`module_1_metering_billing/`) | **Dinesh Babu R S** | **Completed (`21/21` Tests Passing)** |
| **`M3`** | Module 2 Implementation & Independent Unit Tests (`module_2_settlement_subsidy/`) | **Edwin Sam Liju** | **Completed (`24/24` Tests Passing)** |
| **`M4`** | Integration (`application/main.py`, `data/sample/`, `tests/integration/`, CLI E2E) | Shared | **Completed (`8/8` Integration + E2E Tests Passing; Official Samples `M4-INT-01` Pending)** |
| **`M5`** | Quality Assurance Audit, 15-Consumer QA Suite & Defect Fixes (`docs/final-test-report.md`) | Shared | **Code QA Passed (`73/73` Tests) · Official 10 SECONDS Benchmark Pending `M4-INT-01`** |
| **`M6`** | Documentation Reconciliation, `docs/viva-preparation.md`, PDF Design Doc, 5-Min Demo Video & Submission | Shared | **Markdown Docs & Viva Guide Complete · PDF Export, Video & Official Benchmark Pending** |

---

## Installation & Environment Setup

Requires **Python 3.10+** (verified on **Python 3.11.9**, Windows PowerShell):

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install test dependencies (runtime engine uses Python stdlib only)
pip install -r requirements.txt

# 3. Verify package imports cleanly
.\.venv\Scripts\python.exe -c "import shared, modules.module_1_metering_billing, modules.module_2_settlement_subsidy, application; print('ALL_IMPORTS_OK')"
```

---

## Configuration

All regulatory rates, slabs, subsidy tiers, grace periods, and precision settings live strictly outside business formulas in [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json):

- **Default strict rules (`--config` omitted):** Loads [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json). Unconfirmed PS-081 ambiguities (`UQ-01`–`UQ-15`) remain `null` and trigger `UnresolvedRuleError` rather than inventing assumptions unless explicit fields (such as `bill_date`) are supplied in input rows.
- **Demo/Sample override config (`--config`):** Pass [data/sample/sample_runtime_config.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/sample_runtime_config.json) when running multi-month demos that exercise `EC-02`, early-month `BR-10` fallback, `BR-05` cap on estimated readings, or `BR-11` late-payment proration pending official 10 SECONDS rule clarifications.

---

## User Execution Guide (`application/main.py`)

Run from the repository root via either module mode or direct script execution:

```powershell
# Run JSON sample batch with demo policy config and print specific consumer/month ledgers
.\.venv\Scripts\python.exe -m application.main --input data/sample/sample_discom_batch.json --config data/sample/sample_runtime_config.json --output-dir data/output --ledger C101:2026-04 --strict

# Run pipe-delimited command file directly against default ps081_rules.json (explicit bill_dates included)
.\.venv\Scripts\python.exe application/main.py --input data/input/sample_discom_commands.txt --output-dir data/output --ledger C301:2026-04 --strict
```

### Supported CLI Arguments & Exit Codes
- `--input PATH` *(required)*: Path to batch command file (`.json` batch object or pipe-delimited `.txt`/`.cmd`).
- `--config PATH` *(optional)*: External rules JSON override (defaults to `shared/config/ps081_rules.json`).
- `--output-dir DIR` *(default: `data/output`)*: Destination for generated text/JSON reports.
- `--scheme-year YYYY` *(optional)*: Optional scheme financial start year (`>= YYYY-04-01` for `BR-08`).
- `--ledger CONSUMER:YYYY-MM` *(repeatable)*: Prints specific consumer/month ledger(s) (automatically deduplicated).
- `--strict`: Exits with POSIX status `2` if any record-level batch error occurred (exit `0` on clean completion; exit `1` on fatal/CLI argument errors).

Generated outputs written to `--output-dir`: `monthly_ledgers.txt`, `credit_notes.txt`, `subsidy_schedule.txt`, `settlement_summaries.txt`, `audit_and_errors.txt`, `requested_ledgers.txt`, and `batch_summary.json`.

---

## Sample Input & Verified CLI Output

Sample pipe-delimited input ([data/input/sample_discom_commands.txt](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/input/sample_discom_commands.txt)):

```text
REGISTER_CONSUMER|C301|Rohan Verma|domestic|3.0|2024-06-01
REGISTER_SOLAR|SOL-301|C301|3.0|2025-04-01|true
INSPECTION|C301|SOL-301|2025-06-01|PASS|false
READING|C301|2026|3|100|300||2026-03-31
READING|C301|2026|4|250|100||2026-04-30
PRINT_LEDGER|C301|2026|3
PRINT_LEDGER|C301|2026|4
```

Observed CLI output excerpt (`C301` March settlement -> April bank reset & credit offset):

```text
ANNUAL SETTLEMENT CREDIT NOTE — SET:C301:2025-2026
March Bank Balance : 200 kWh | Feed-in Tariff : Rs 3.00/kWh | Credit Note Amount : Rs 600.00
Settlement Mode    : NON-CASH CREDIT NOTE (Future Bill Offset Only) | April 1 Bank Reset : YES

SUBSIDY DISBURSEMENT SCHEDULE (CS-050 · PS-081)
SUB:C301:SOL-301 | 3.0 kWp | Insp: 2025-06-01 (PASS, d=61) | Status: APPROVED_SCHEDULED | Final: Rs 78,000.00 | Payout: 2025-07-01

MONTHLY CONSUMER LEDGER — C301 | Rohan Verma | 2026-04
Net Units: 150 kWh | Bank Open=0 | Fixed = Rs 150.00 | Energy = Rs 675.00 | Duty = Rs 60.75 | Gross = Rs 885.75
Credit Offset: Applied=Rs 600.00 | Credit Ledger (Open/Close)=Rs 600.00/Rs 0.00 | Payable=Rs 285.75
```

---

## Running Tests (`Shared` + `Module 1` + `Module 2` + `Integration` + `End-to-End`)

```powershell
# Run Shared component tests (17 tests)
.\.venv\Scripts\python.exe -m pytest tests/shared -v

# Run Module 1 unit tests (21 tests)
.\.venv\Scripts\python.exe -m pytest modules/module_1_metering_billing/tests -v

# Run Module 2 unit tests (24 tests)
.\.venv\Scripts\python.exe -m pytest modules/module_2_settlement_subsidy/tests -v

# Run Integration tests (5 tests)
.\.venv\Scripts\python.exe -m pytest tests/integration -v

# Run End-to-End & 10-Area QA tests (6 tests)
.\.venv\Scripts\python.exe -m pytest tests/end_to_end -v

# Run full repository test suite (73 tests)
.\.venv\Scripts\python.exe -m pytest -v
```

See [Final QA Test Report](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md), [shared/README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/README.md), [modules/module_1_metering_billing/README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/README.md), [modules/module_2_settlement_subsidy/README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/README.md), and [data/sample/README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/README.md) for test matrices, module guides, and sample data notes.

---

## Key Documentation Index (14 Evaluation & Viva Areas)

- **Viva Preparation & Final QA Verification:**
  - [Viva Preparation Guide (Complete Architecture, Formulas, Q&A & Contributions)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/viva-preparation.md)
  - [Final QA Test Report (`73/73` Passing + `DEF-01`–`DEF-04` Resolution Log)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md)
  - [Sample Datasets & Demo Configuration Guide](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/README.md)
- **System Architecture, Contract & Module Specs:**
  - [Software Architecture Specification](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture.md) · [Module Division](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md) · [Integration Contract](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md) · [System Workflow](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/system-workflow.md)
  - [Data Dictionary & In-Memory Storage Model](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/data-dictionary.md) · [Shared Foundation Guide](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/README.md)
  - [Module 1 Documentation (Dinesh)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/README.md) · [Module 1 Design](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-1-design.md)
  - [Module 2 Documentation (Edwin)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/README.md) · [Module 2 Design](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-2-design.md)
- **Business Rules, Edge Cases, Planning & Diagrams:**
  - [Business Rules & Formulas](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/business-rules.md) · [Edge Cases](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/edge-cases.md) · [Test Matrix](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/test-matrix.md) · [Decision Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/decision-log.md)
  - [Complete Development Plan](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/complete-development-plan.md) · [Task Tracking Register](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/task-tracking.md) · [Acceptance Criteria](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/acceptance-criteria.md) · [Development Risks](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-risks.md)
  - [Architecture Review](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture-review.md) · [Week 1 Review](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/week1-review.md) · [Module Ownership](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-ownership.md)
  - [Mermaid Diagrams](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/diagrams.md) · [Visual Diagrams Index (Week 1 PNG/SVG)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/diagrams/README.md)

---

## Known Limitations

1. **In-Memory Runtime State Only:** Per PS-081's command-file batch engine design, all consumer, reading, bill, settlement, credit, subsidy, and payment repositories reside in memory for a single CLI batch run and reset when the process exits (no relational database or ORM persistence across independent runs).
2. **Default Unconfirmed Policy Hooks Remain Strict (`null`):** Ambiguous rules left open by the official PDF brief (such as `EC-02` zero-billed duty base, `EC-05` prior-year `31 March` subsidy rate, `BR-10` early-month/missing fallback, `BR-11` interest denominator/Day 16 count, and automatic `bill_date` derivation) intentionally raise `UnresolvedRuleError` under the default `ps081_rules.json` unless explicitly configured via `--config` or input `bill_date` values (`B-03`).
3. **Official 10 SECONDS Sample Files Not Yet Delivered (`B-02`):** Reference comparison has been verified on realistic `4`-consumer (`E2E-01`) and `15`-consumer / `180`-reading (`QA-02`) synthetic batches, but exact byte-for-byte comparison against **10 SECONDS**'s official 10 expected ledger files awaits delivery.
4. **No UI & Single-Installation-Per-Consumer:** Command-file CLI only (no GUI/web frontend by specification), and each consumer maps `1:0..1` to a single solar installation.

---

## Future Enhancements *(Not Currently Implemented)*

1. **Optional Stretch Goals (Excluded From Core Scope):**
   - Virtual net metering across multi-flat residential premises (e.g., 3-flat sharing).
   - Time-of-Day (ToD) peak vs. off-peak export tariff settlement rates.
2. **Optional Persistent Storage Adapter:** Adding a SQLite/PostgreSQL repository backend behind Module 1 and Module 2 repository boundaries for multi-batch continuity.
3. **External Regulatory Synchronization:** Updating default `null` keys in `shared/config/ps081_rules.json` cleanly once `UQ-01`–`UQ-15` official confirmations are published by **10 SECONDS**.

---

## Final Delivery Checklist & Open External Items

- [x] Authoritative 4-layer acyclic architecture (`shared/`, Module 1, Module 2, `application/main.py`) with zero cross-module imports and zero binary `float` financial math.
- [x] Full `BR-01`–`BR-12` and `EC-01`–`EC-16` coverage verified cleanly across `73/73` passing `pytest` cases (`0` failures, `0` skipped) and documented in [docs/final-test-report.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md).
- [x] Legacy architecture, data-dictionary, ownership, module design, integration contract, and diagram markdown docs reconciled cleanly to implemented code.
- [x] Comprehensive [docs/viva-preparation.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/viva-preparation.md) and finalized `README.md` verified against live CLI runs.
- [ ] **External Benchmark (`B-02` / `M5-QA-01`):** Run `application/main.py` on official **10 SECONDS** 15-consumer / 180-reading files and confirm exact match against all 10 expected reference outputs upon receipt.
- [ ] **Manual Team Deliverables (`M6-DOC-01` / `M6-DOC-02`):** Export Design Document PDF (`AC-QA-03`), record 5-minute demonstration video, verify clean GitHub commits attributable solely to Dinesh & Edwin, and reply `"CS-050 – Final Submission"` on the 10 SECONDS email thread.

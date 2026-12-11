# CS-050 · PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine

**Department of Computer Science and Engineering — B.Tech Capstone Project (`6BTCS C`)**  
**Organization / Evaluation Partner:** 10 SECONDS – Placement Training Team  
**Language:** Python `3.10+` (verified on Python `3.11.9`, `decimal.Decimal`, `pytest 9.2.0`)  
**GitHub Repository:** [CS-050-PS-081](https://github.com/Dineshbaburs/CS-050-PS-081)

---

## Current Project Status (`118/118` Tests Passing)

> [!IMPORTANT]
> **WEEK 4 COMPLETE (`Nov 13 – Dec 10, 2026`): FULL APPLICATION, `118/118` AUTOMATED TESTS, DESIGN DOCUMENT + PDF EXPORT & WEEKLY LOGS COMPLETE**
> - **Week 1 (`Nov 13 – Nov 19, 2026`):** Architecture, `shared/` domain models, `BR-01`–`BR-11` registration, 2-member ownership split, decision log — [Week 1 Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-1-log.md)
> - **Week 2 (`Nov 20 – Nov 26, 2026`):** Command/batch ingestion, Module 1 consumer/installation/readings, `BR-10` plant-factor plausibility + 3-month estimation, `BR-05` capacity cap forfeiture, Module 1 unit tests — [Week 2 Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-2-log.md)
> - **Week 3 (`Nov 27 – Dec 3, 2026`):** Module 1 monthly billing + Module 2 annual settlement (`Rs 3.00/kWh`, April 1 reset), central subsidy (`30k/30k/18k`, cap `78k`, 90d/30d/-10% penalty), `1.5%/mo` late interest & all 8 edge cases — [Week 3 Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-3-log.md)
> - **Week 4 (`Dec 4 – Dec 10, 2026`):** Complete `tests/validation/` suite (`28` tests), full `118/118` `pytest` pass, Design Document ([docs/design-document.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/design-document.md) & PDF), 5-min demo script & Week 4 verification — [Week 4 Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-4-log.md)

---

## Project Overview

- **Project ID:** `CS-050`
- **Problem Statement:** `PS-081` — Rooftop Solar Net-Metering and Subsidy Settlement Engine
- **Domain:** Energy – Rooftop Solar (`Medium-High`)
- **Execution Mode:** Command-file driven Python engine ([application/main.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/main.py)); strictly **no UI**.

---

## Official Two-Member Team Roster & Ownership

| Member Name | Register No. | Verified Email | SSH Host Alias | Workspace | Assigned Ownership |
|---|---|---|---|---|---|
| **Dinesh Babu R S** | **`2460360`** | `dinesh.babu@btech.christuniversity.in` | `github-dinesh` | `CS050-Dinesh` | `shared/`, [module_1_metering_billing](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/README.md), `application/`, system architecture, Design Document (`docs/design-document.md`/`.pdf`), and end-to-end integration |
| **Edwin Sam Liju** | **`2460362`** | `edwin.sam@btech.christuniversity.in` | `github-edwin` | `CS050-Edwin` | [module_2_settlement_subsidy](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/README.md), `tests/validation/`, edge-case (`EC-01`–`EC-08`) & business-rule (`BR-01`–`BR-11`) validation suite, and report verification |

---

## 5-Minute Demonstration Video

- **Demo Video Link:** *[5-Minute Project Walkthrough Video — Placeholder for Uploaded Video URL]*
- **Terminal & Code Walkthrough Script:** [docs/demo-video-script.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/demo-video-script.md)

---

## Authoritative Project Structure

```text
CS-050-PS-081/
│
├── README.md
├── requirements.txt                        # pytest dev dependency pin
├── pyproject.toml                          # Package & pytest testpaths config
│
├── shared/                                 # Common foundation (Dinesh Babu R S)
│   ├── README.md
│   ├── models/                             # Frozen Decimal DTOs, canonical IDs & Enums
│   ├── interfaces/                         # Abstract Protocols for Module 1 & Module 2
│   ├── validators/                         # Reusable ID, Decimal, period & boundary validators
│   ├── exceptions/                         # Structured SolarEngineError hierarchy & UnresolvedRuleError
│   └── config/                             # Externalized PS-081 rules JSON loader, precision & calendar helpers
│
├── modules/
│   ├── module_1_metering_billing/          # Owner: Dinesh Babu R S (2460360)
│   │   ├── __init__.py                     # Exports Module1MeteringBillingEngine
│   │   ├── engine.py                       # MeteringBillingProtocol facade + atomic commit
│   │   ├── consumer/
│   │   ├── installation/
│   │   ├── meter_readings/
│   │   ├── net_metering/
│   │   ├── billing/
│   │   ├── tests/                          # Standalone Module 1 pytest suite (21 tests)
│   │   └── README.md
│   │
│   └── module_2_settlement_subsidy/        # Owner: Edwin Sam Liju (2460362)
│       ├── __init__.py                     # Exports Module2SettlementSubsidyEngine & boundary checks
│       ├── boundary_validator.py           # Strict Module 1 DTO contract validation
│       ├── engine.py                       # SettlementSubsidyProtocol facade + atomic commit
│       ├── annual_settlement/
│       ├── subsidy/
│       ├── payments/
│       ├── credits/
│       ├── reports/
│       ├── tests/                          # Standalone Module 2 pytest suite (24 tests)
│       └── README.md
│
├── application/                            # Unified CLI orchestrator (Dinesh Babu R S)
│   ├── __init__.py
│   ├── command_parser.py                   # JSON & pipe-delimited command parser (Decimal-exact)
│   ├── orchestrator.py                     # Module 1 -> shared -> Module 2 workflow coordinator
│   ├── report_formatter.py                 # Consolidated ledger & Module 2 report delegation
│   └── main.py                             # Single CLI entry point
│
├── data/
│   ├── input/                              # Command-line sample inputs (`sample_discom_commands.txt`)
│   ├── sample/                             # Standalone JSON batch & runtime config
│   └── output/                             # Generated ledgers, credit notes, schedules & audit logs
│
├── tests/                                  # Complete automated verification suites
│   ├── shared/                             # Shared foundation tests (17 tests)
│   ├── unit/                               # Extended component unit tests (17 tests)
│   ├── validation/                         # Owner: Edwin Sam Liju — BR-01..12, 8 edge cases, batch & regressions (28 tests)
│   ├── integration/                        # Cross-module M1 -> M2 handoff & error resilience (5 tests)
│   └── end_to_end/                         # CLI workflow, QA & 15-consumer simulation (6 tests)
│
├── docs/                                   # Design Document + PDF, specs, weekly logs, video script & diagrams
│   ├── design-document.md
│   ├── design-document.pdf
│   ├── demo-video-script.md
│   ├── weekly-logs/
│   └── diagrams/
└── scripts/                                # Visual diagram & Design PDF generator scripts
```

---

## Installation & Environment Setup

Requires **Python 3.10+** (verified on **Python 3.11.9**, Windows PowerShell):

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install pytest (runtime engine uses Python stdlib only)
pip install -r requirements.txt

# 3. Verify package imports cleanly
.\.venv\Scripts\python.exe -c "import shared, modules.module_1_metering_billing, modules.module_2_settlement_subsidy, application; print('ALL_IMPORTS_OK')"
```

---

## Configuration

All regulatory rates, slabs, subsidy tiers, grace periods, and precision settings live strictly outside business formulas in [ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json):

- **Default strict rules (`--config` omitted):** Loads [ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json). Unconfirmed PS-081 policy ambiguities remain `null` and trigger `UnresolvedRuleError` rather than inventing assumptions unless explicit fields (such as `bill_date`) are supplied in input rows.
- **Demo/Sample override config (`--config`):** Pass [sample_runtime_config.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/sample_runtime_config.json) when running multi-month demos that exercise `EC-02`, early-month `BR-10` fallback, `BR-05` cap on estimated readings, or `BR-11` late-payment proration.

---

## User Execution Guide (`application/main.py`)

```powershell
# Run JSON sample batch with runtime policy config and print C101 April ledger
.\.venv\Scripts\python.exe -m application.main --input data/sample/sample_discom_batch.json --config data/sample/sample_runtime_config.json --output-dir data/output --ledger C101:2026-04 --strict

# Run pipe-delimited command file directly against default ps081_rules.json
.\.venv\Scripts\python.exe application/main.py --input data/input/sample_discom_commands.txt --output-dir data/output --ledger C301:2026-04 --strict
```

Generated reports in `data/output/`: `monthly_ledgers.txt`, `credit_notes.txt`, `subsidy_schedule.txt`, `settlement_summaries.txt`, `audit_and_errors.txt`, `requested_ledgers.txt`, and `batch_summary.json`.

---

## Running Tests (`118/118` Passing)

```powershell
# Run Shared foundation unit tests (17 tests)
.\.venv\Scripts\python.exe -m pytest tests/shared -v

# Run Module 1 unit tests (21 tests)
.\.venv\Scripts\python.exe -m pytest modules/module_1_metering_billing/tests -v

# Run Module 2 unit tests (24 tests)
.\.venv\Scripts\python.exe -m pytest modules/module_2_settlement_subsidy/tests -v

# Run Extended Unit tests (17 tests)
.\.venv\Scripts\python.exe -m pytest tests/unit -v

# Run Edwin's Business-Rule, Edge-Case, Batch & Regression Validation Suite (28 tests)
.\.venv\Scripts\python.exe -m pytest tests/validation -v

# Run Integration (5 tests) and End-to-End (6 tests) suites
.\.venv\Scripts\python.exe -m pytest tests/integration tests/end_to_end -v

# Run complete repository suite (118 tests)
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Submission Deliverables & Documentation Index dinesh

- **Consolidated Design Document & PDF:** [design-document.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/design-document.md) · `docs/design-document.pdf` ([build_design_pdf.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/scripts/build_design_pdf.py))
- **Weekly Progress Logs (Nov 13 – Dec 10, 2026):** [week-1-log.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-1-log.md) · [week-2-log.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-2-log.md) · [week-3-log.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-3-log.md) · [week-4-log.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/weekly-logs/week-4-log.md)
- **5-Minute Demo Walkthrough Script:** [demo-video-script.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/demo-video-script.md)
- **Architecture, Modules, Contracts & Decisions:** [architecture.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture.md) · [module-ownership.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-ownership.md) · [module-division.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md) · [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md) · [business-rules.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/business-rules.md) · [edge-cases.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/edge-cases.md) · [decision-log.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/decision-log.md) · [data-dictionary.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/data-dictionary.md)



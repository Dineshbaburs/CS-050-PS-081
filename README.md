# CS-050 · PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine

**Department of Computer Science and Engineering — B.Tech Capstone Project (`6BTCS C`)**  
**Organization / Evaluation Partner:** 10 SECONDS – Placement Training Team  
**Language:** Python `3.10+` (verified on Python `3.11.9`, `decimal.Decimal`, `pytest 9.2.0`)  
**GitHub Repository:** [Dineshbaburs/CS-050-PS-081](https://github.com/Dineshbaburs/CS-050-PS-081)

---

## Final Submission Checklist (Week 4)

| Required Deliverable | Repository Location | Status |
| :--- | :--- | :--- |
| **Project Overview & Execution Guide** | [README.md](README.md) | Complete |
| **Consolidated Design Document (PDF & Markdown)** | [docs/design-document.pdf](docs/design-document.pdf) · [docs/design-document.md](docs/design-document.md) | Complete |
| **Automated Test Suite (`128/128` Passing)** | [tests/](tests/) · [modules/module_1_metering_billing/tests/](modules/module_1_metering_billing/tests/) · [modules/module_2_settlement_subsidy/tests/](modules/module_2_settlement_subsidy/tests/) | Complete (`128 passed`) |
| **Architecture & Policy Decision Log** | [docs/decision-log.md](docs/decision-log.md) | Complete |
| **5-Minute Demo Video & Script** | **[5-Minute Project Walkthrough Video — Paste Uploaded URL Here]** · [docs/demo-video-script.md](docs/demo-video-script.md) | Script ready; add video URL |
| **Weekly Progress Logs (`Nov 13 – Dec 10, 2026`)** | [Week 1](docs/weekly-logs/week-1-log.md) · [Week 2](docs/weekly-logs/week-2-log.md) · [Week 3](docs/weekly-logs/week-3-log.md) · [Week 4](docs/weekly-logs/week-4-log.md) | Complete |

---

## Problem Statement & Scope (`PS-081`)

- **Team ID:** `CS-050` (`6BTCS C`)
- **Problem Statement:** `PS-081` — Rooftop Solar Net-Metering and Subsidy Settlement Engine
- **Domain & Difficulty:** Energy – Rooftop Solar (`Medium-High`)
- **Execution Mode:** Command-file driven Python back-end engine ([application/main.py](application/main.py)); strictly **no UI**.

### Core Functional Requirements
1. **Consumer & Installation Registration:** Register domestic and commercial consumers (sanctioned load in kW, connection date) and rooftop solar installations (capacity in kWp, commissioning date, subsidy eligibility).
2. **Bidirectional Meter Ingestion:** Ingest monthly import and export kWh readings with plant-factor plausibility checks and 3-month historical rolling estimation for rejected/missing readings.
3. **Monthly Net Billing & Banking:** Compute monthly net units (`import - export`), apply banked unit drawdown before tariff slabs, calculate tiered domestic or flat commercial energy charges, fixed charges, and electricity duty, and carry surplus units forward across the April–March settlement year.
4. **Annual March Settlement & Credit Notes:** Settle remaining banked units at the end of March at `Rs 3.00/kWh` into non-cash credit notes adjustable against future bills, and reset the unit bank to `0` on April 1.
5. **Central Subsidy & Disbursement Schedule:** Calculate PM Surya Ghar tiered domestic subsidy (`Rs 30,000/kW` up to `2 kW`, `Rs 18,000/kW` for `2–3 kW`, capped at `Rs 78,000`), enforce the 90-day inspection deadline (`-10%` lapse refiling penalty), and schedule single-tranche disbursement 30 days after inspection `PASS`.
6. **Consumer Ledger & Audit Reporting:** Generate monthly consumer ledgers, annual settlement summaries, credit-note registers, subsidy schedules, and structured validation/error logs.

---

## Team Roster & Module Ownership

| Member Name | Register No. | Email | Assigned Module & Responsibilities |
| :--- | :--- | :--- | :--- |
| **Dinesh Babu R S** | `2460360` | `dinesh.babu@btech.christuniversity.in` | [shared/](shared/) foundation, [module_1_metering_billing](modules/module_1_metering_billing/README.md) (consumer, installation, meter plausibility/estimation, net-metering banking, monthly slab/duty billing), [application/](application/) CLI orchestrator, system architecture, and Design Document ([docs/design-document.pdf](docs/design-document.pdf)) |
| **Edwin Sam Liju** | `2460362` | `edwin.sam@btech.christuniversity.in` | [module_2_settlement_subsidy](modules/module_2_settlement_subsidy/README.md) (boundary contract validator, annual March settlement, non-cash credit notes, central subsidy & inspection schedule, payment allocation & late interest, report generators) and [tests/validation/](tests/validation/) (`BR-01`–`BR-12`, `EC-01`–`EC-08`, batch & regression suites) |

---

## Business Rules (`BR-01`–`BR-11`) & Edge Cases (`EC-01`–`EC-08`)

All regulatory parameters are externalized in [shared/config/ps081_rules.json](shared/config/ps081_rules.json) and computed using exact `decimal.Decimal` arithmetic.

| Rule / Case | Summary of Enforced Logic |
| :--- | :--- |
| **BR-01 · Net Units & Banking** | `net = import - export`; positive net is billed after bank drawdown; negative net adds surplus units to the bank within the April–March settlement year. |
| **BR-02 · Tariff Slabs** | Domestic net billed units: `0–100 kWh @ Rs 4.00`, `101–200 @ Rs 5.50`, `201–300 @ Rs 7.00`, `>300 @ Rs 8.00`. Commercial: flat `Rs 9.00/kWh`. |
| **BR-03 · Bank Drawdown Order** | Banked units are drawn **before** slab computation (capped at positive net units) so bank credits offset the highest marginal tariff slabs first. |
| **BR-04 · Fixed Charges** | `Rs 50/kW` domestic and `Rs 150/kW` commercial per month regardless of net units; billed on solar capacity (`kWp`) instead when `capacity_kwp > sanctioned_load_kw`. |
| **BR-05 · 100% Capacity Cap** | When `capacity_kwp > 100%` of sanctioned load, monthly export above `100%` of import is marked `FORFEITED` and excluded from banking. |
| **BR-06 · March Settlement** | Remaining March banked units settle at `Rs 3.00/kWh` as a non-cash credit note for future bills; unit bank resets to `0` on `1 April`. |
| **BR-07 · Electricity Duty** | `9%` domestic and `6%` commercial on energy charge only (excluding fixed charge); minimum bill equals fixed charge plus duty on zero energy. |
| **BR-08 · Central Subsidy** | Domestic installations commissioned on/after `1 April`: `Rs 30,000/kW` (first `2 kW`) + `Rs 18,000/kW` (third `kW`), capped at `Rs 78,000`; commercial gets `Rs 0`. |
| **BR-09 · Inspection & Tranche** | Single tranche released `30` days after inspection `PASS`; inspection after `90` days lapses the application and reduces subsidy by `10%` on refiling. |
| **BR-10 · Plausibility & Estimation** | Readings where `export > capacity_kwp × 24 × days_in_month × 0.25` are `REJECTED` and estimated from the average of the last `3` accepted months. |
| **BR-11 · Late-Payment Interest** | Bills unpaid after `15` days accrue `1.5%/month` simple interest on energy + fixed charges (prorated by days); credit notes cannot offset interest. |
| **EC-01 – EC-08 · Edge Cases** | Explicitly verified in [test_edge_cases_validation.py](tests/validation/test_edge_cases_validation.py): zero net month (`EC-01`), bank equals positive net (`EC-02`), `2.5 kW` fractional subsidy `Rs 69,000` (`EC-03`), day `90` vs day `91` inspection (`EC-04`), `31 March` prior-year cutoff (`EC-05`), 28-day February plausibility (`EC-06`), zero-bank March settlement suppressing credit note (`EC-07`), and credit-note carry-forward across bills (`EC-08`). |

---

## Project Architecture & Directory Layout

```text
CS-050-PS-081/
├── README.md
├── pyproject.toml                          # Package & pytest configuration
├── requirements.txt                        # Dev test dependency (pytest)
│
├── shared/                                 # Common foundation (Dinesh Babu R S)
│   ├── models/                             # Frozen Decimal DTOs, canonical IDs & Enums
│   ├── interfaces/                         # Abstract Protocols for Module 1 & Module 2
│   ├── validators/                         # Reusable ID, Decimal, period & boundary validators
│   ├── exceptions/                         # Structured SolarEngineError & UnresolvedRuleError hierarchy
│   └── config/                             # Externalized PS-081 rules JSON loader, precision & calendar helpers
│
├── modules/
│   ├── module_1_metering_billing/          # Owner: Dinesh Babu R S (2460360)
│   │   ├── consumer/                       # Consumer registration & validation
│   │   ├── installation/                   # Solar installation registration & eligibility metadata
│   │   ├── meter_readings/                 # BR-10 plausibility check & 3-month rolling estimation
│   │   ├── net_metering/                   # BR-05 capacity cap forfeiture & monthly banking ledger
│   │   ├── billing/                        # BR-02 slabs, BR-04 fixed charges, BR-07 electricity duty
│   │   ├── engine.py                       # MeteringBillingProtocol facade
│   │   └── tests/                          # Module 1 unit tests (21 tests)
│   │
│   └── module_2_settlement_subsidy/        # Owner: Edwin Sam Liju (2460362)
│       ├── boundary_validator.py           # Strict Module 1 -> Module 2 DTO contract checks
│       ├── annual_settlement/              # BR-06 March settlement & April 1 bank reset
│       ├── subsidy/                        # BR-08 & BR-09 subsidy calculation & inspection schedule
│       ├── payments/                       # BR-11 payment allocation, grace period & late interest
│       ├── credits/                        # Non-cash credit note issuance & multi-bill carry-forward
│       ├── reports/                        # Credit note, subsidy schedule & settlement formatters
│       ├── engine.py                       # SettlementSubsidyProtocol facade
│       └── tests/                          # Module 2 unit tests (24 tests)
│
├── application/                            # Unified CLI orchestrator (Dinesh Babu R S)
│   ├── command_parser.py                   # JSON & pipe-delimited command parser (Decimal-exact)
│   ├── orchestrator.py                     # End-to-end Module 1 -> shared -> Module 2 workflow
│   ├── report_formatter.py                 # Consolidated ledger & report output writer
│   └── main.py                             # Single CLI entry point
│
├── data/
│   ├── input/                              # Pipe-delimited sample commands (`sample_discom_commands.txt`)
│   ├── sample/                             # Standalone 15-consumer JSON batch & runtime policy config
│   └── output/                             # Generated ledgers, credit notes, schedules & audit logs
│
├── tests/                                  # Complete automated verification suites (128 tests total)
│   ├── shared/                             # Shared foundation tests (17 tests)
│   ├── unit/                               # Component unit tests (17 tests)
│   ├── validation/                         # Business rules, edge cases, batch & audit regressions (38 tests)
│   ├── integration/                        # Cross-module handoff & error resilience tests (5 tests)
│   └── end_to_end/                         # CLI workflow & full QA simulation tests (6 tests)
│
├── docs/                                   # Design Document + PDF, specs, weekly logs, video script & diagrams
└── scripts/                                # Diagram & Design Document PDF generator scripts
```

---

## Setup & Execution (`application/main.py`)

### 1. Environment Setup (Python 3.10+)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run the Settlement Engine

- **Default strict rules (`--config` omitted):** Loads [shared/config/ps081_rules.json](shared/config/ps081_rules.json), raising `UnresolvedRuleError` on unspecified policy ambiguities unless explicit input fields are provided.
- **Sample/Demo override config (`--config`):** Loads [data/sample/sample_runtime_config.json](data/sample/sample_runtime_config.json) for multi-month batch runs covering all edge cases.

```powershell
# Run JSON batch simulation and print consumer C101 April 2026 ledger
.\.venv\Scripts\python.exe -m application.main --input data/sample/sample_discom_batch.json --config data/sample/sample_runtime_config.json --output-dir data/output --ledger C101:2026-04 --strict

# Run pipe-delimited command file against default ps081_rules.json
.\.venv\Scripts\python.exe application/main.py --input data/input/sample_discom_commands.txt --output-dir data/output --ledger C301:2026-04 --strict
```

Generated output files in `data/output/`:
- [monthly_ledgers.txt](data/output/monthly_ledgers.txt) · [settlement_summaries.txt](data/output/settlement_summaries.txt) · [credit_notes.txt](data/output/credit_notes.txt) · [subsidy_schedule.txt](data/output/subsidy_schedule.txt) · [requested_ledgers.txt](data/output/requested_ledgers.txt) · [audit_and_errors.txt](data/output/audit_and_errors.txt) · [batch_summary.json](data/output/batch_summary.json)

---

## Running Automated Tests (`128/128` Passing)

```powershell
# Run the complete repository test suite (128 tests)
.\.venv\Scripts\python.exe -m pytest -v

# Run targeted suites by module or layer
.\.venv\Scripts\python.exe -m pytest tests/shared -v                             # 17 tests
.\.venv\Scripts\python.exe -m pytest modules/module_1_metering_billing/tests -v  # 21 tests
.\.venv\Scripts\python.exe -m pytest modules/module_2_settlement_subsidy/tests -v # 24 tests
.\.venv\Scripts\python.exe -m pytest tests/unit -v                               # 17 tests
.\.venv\Scripts\python.exe -m pytest tests/validation -v                         # 38 tests
.\.venv\Scripts\python.exe -m pytest tests/integration tests/end_to_end -v       # 11 tests
```

---

## Documentation & Evaluation Index

- **Design Document & PDF:** [docs/design-document.md](docs/design-document.md) · [docs/design-document.pdf](docs/design-document.pdf) (built via [scripts/build_design_pdf.py](scripts/build_design_pdf.py))
- **Architecture & Contracts:** [docs/architecture.md](docs/architecture.md) · [docs/integration-contract.md](docs/integration-contract.md) · [docs/data-dictionary.md](docs/data-dictionary.md) · [docs/system-workflow.md](docs/system-workflow.md) · [docs/diagrams/README.md](docs/diagrams/README.md)
- **Specifications & Decisions:** [docs/business-rules.md](docs/business-rules.md) · [docs/edge-cases.md](docs/edge-cases.md) · [docs/decision-log.md](docs/decision-log.md) · [docs/acceptance-criteria.md](docs/acceptance-criteria.md)
- **QA & Viva Readiness:** [docs/final-test-report.md](docs/final-test-report.md) · [docs/test-matrix.md](docs/test-matrix.md) · [docs/viva-preparation.md](docs/viva-preparation.md)
- **Evaluation Alignment (`100` Marks):** Business-Rule Correctness (`40`) · Domain Design (`20`) · Validation (`15`) · Tests (`10`) · Code Quality (`5`) · Viva (`10`)
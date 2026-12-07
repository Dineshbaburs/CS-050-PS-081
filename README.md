# CS-050 · PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine

**Department of Computer Science and Engineering — B.Tech Capstone Project (`6BTCS C`)**  
**Organization / Evaluation Partner:** 10 SECONDS – Placement Training Team  
**Language:** Python `3.11+` (`decimal.Decimal`, `pytest 9.2.0`)  
**GitHub Repository:** [CS-050-PS-081](https://github.com/Dineshbaburs/CS-050-PS-081)

---

## Current Project Status

> [!IMPORTANT]
> **CURRENT MILESTONE: `M1` (SHARED FOUNDATION) IMPLEMENTED & TESTED — AWAITING INTERFACE APPROVAL BEFORE `M2` (MODULE 1)**  
> - `M0` (Design, Contracts, Complete Execution Plan & Risk Register): **Completed**  
> - `M1` (`shared/` package, `pyproject.toml`, `requirements.txt`, and `tests/shared/`): **Implemented & Verified (`pytest tests/shared`)**  
> - `M2` (Module 1 — Dinesh Babu R S) and `M3` (Module 2 — Edwin Sam Liju): **Awaiting mutual sign-off on shared interfaces before implementation begins.**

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
│   ├── module_1_metering_billing/          # [PLANNED M2] Owner: Dinesh Babu R S (2460360)
│   │   ├── consumer/
│   │   ├── installation/
│   │   ├── meter_readings/
│   │   ├── net_metering/
│   │   ├── billing/
│   │   ├── tests/                          # Standalone Module 1 pytest suite (0 Module 2 deps)
│   │   └── README.md
│   │
│   └── module_2_settlement_subsidy/        # [PLANNED M3] Owner: Edwin Sam Liju (2460362)
│       ├── annual_settlement/
│       ├── subsidy/
│       ├── payments/
│       ├── credits/
│       ├── reports/
│       ├── tests/                          # Standalone Module 2 pytest suite (0 Module 1 imports)
│       └── README.md
│
├── application/                            # [PLANNED M4] Unified command-file orchestrator
│   └── main.py
│
├── data/                                   # [PLANNED] Inputs, DISCOM samples/expected outputs & generated files
│   ├── input/
│   ├── sample/
│   └── output/
│
├── tests/                                  # [CREATED M1 / EXPANDING IN M4–M5]
│   ├── shared/                             # Shared foundation unit & contract tests (pytest)
│   ├── integration/                        # [PLANNED M4] Cross-module integration tests
│   └── end_to_end/                         # [PLANNED M5] Complete application/main.py & 15-consumer verification
│
├── docs/                                   # [CREATED] Plans, contracts, specs, audit & diagrams
└── scripts/                                # [CREATED] Diagram generator scripts
```

---

## Milestone Roadmap (`M0` – `M6`)

| Milestone | Scope | Owner | Status |
|---|---|---|---|
| **`M0`** | Requirements, Brief Verification, Architecture & Complete Execution Plan Approval | Shared | **Completed** |
| **`M1`** | Shared Foundation (`shared/`, `pyproject.toml`, `requirements.txt`, Protocols & DTOs) | Shared | **Completed (Tests Passing · Interface Sign-Off Pending)** |
| **`M2`** | Module 1 Implementation & Independent Unit Tests (`module_1_metering_billing/`) | **Dinesh Babu R S** | Awaiting `M1` Interface Sign-Off |
| **`M3`** | Module 2 Implementation & Independent Unit Tests (`module_2_settlement_subsidy/`) | **Edwin Sam Liju** | Pending `M1` + `M2` DTO Snapshot |
| **`M4`** | Integration (`application/main.py`, `data/sample/`, `tests/integration/`) | Shared | Pending `M2`, `M3` |
| **`M5`** | Complete System Testing (`tests/end_to_end/`, 15-consumer benchmark) & Fixes | Shared | Pending `M4` |
| **`M6`** | Documentation Reconciliation, PDF Design Doc, 5-Min Demo Video, Submission & Viva Prep | Shared | Pending `M5` |

---

## Running Tests (Current `M1` Shared Foundation)

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Run all shared foundation tests
python -m pytest tests/shared -v
```

See [shared/README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/README.md) for package structure and example usage.

---

## Key Documentation Index

- **Master Planning, Tracking & Risk Management (`M0`):**
  - [Complete Development Plan](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/complete-development-plan.md)
  - [Task Tracking Register](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/task-tracking.md)
  - [Project Acceptance Criteria](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/acceptance-criteria.md)
  - [Development Risk Register & Mitigation Plan](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-risks.md)
  - [Architecture & Consistency Review](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture-review.md)
- **Architecture, Contract & Module Specs:**
  - [Module Division](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md) · [Integration Contract](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md) · [Development Roadmap](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md)
  - [Module 1 Design (Dinesh)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-1-design.md) · [Module 2 Design (Edwin)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-2-design.md)
- **Official PS-081 Analysis & Diagrams:**
  - [Assignment Understanding](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/assignment-understanding.md) · [Business Rules](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/business-rules.md) · [Edge Cases](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/edge-cases.md) · [Test Matrix](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/test-matrix.md) · [Decision Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/decision-log.md)
  - [System Workflow](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/system-workflow.md) · [Architecture](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture.md) · [Data Dictionary](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/data-dictionary.md) · [Module Ownership](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-ownership.md) · [Week 1 Review](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/week1-review.md)
  - [Mermaid Diagrams](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/diagrams.md) · [Visual Diagrams Index (PNG/SVG)](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/diagrams/README.md)

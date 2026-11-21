# CS-050 · PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine

**Department of Computer Science and Engineering — B.Tech Capstone Project**  
**Academic Year:** 2026–2027  
**Evaluation Partner:** 10 SECONDS  

---

## Current Project Status

> [!IMPORTANT]
> **CURRENT STATUS: WEEK 1 – DESIGN AND PLANNING**  
> **No application implementation has started.**  
> Week 1 is strictly dedicated to requirements understanding, business rules identification, workflow design, architecture definition, data modeling, module ownership planning, edge case mapping, and test matrix formulation.

---

## Project Overview

- **Project ID:** CS-050
- **Problem Statement:** PS-081
- **Domain:** Energy – Rooftop Solar Net-Metering
- **Target User:** Electricity Distribution Companies (DISCOMs) billing prosumers with bidirectional rooftop solar connections.
- **Interface Style:** Command-file driven; strictly no User Interface (UI).

### Problem Statement
Electricity Distribution Companies (DISCOMs) increasingly interface with "prosumers"—consumers who both draw energy from the grid and inject locally generated rooftop solar electricity back into the grid. Managing prosumer accounts requires:
- Ingesting bidirectional meter readings (import and export) and screening for physical plausibility.
- Calculating monthly net energy under progressive domestic slab tariffs or flat commercial tariffs.
- Maintaining an energy bank for surplus export credits carried forward across the April–March settlement year.
- Executing annual settlements in March at a designated feed-in tariff (Rs 3.00/kWh) via non-cash credit notes.
- Computing central government capital subsidies with strict commissioning dates and 90-day technical inspection timelines.
- Generating auditable monthly consumer ledgers and credit note records.

### Project Objectives
1. Provide a reliable, deterministic back-end calculation engine for rooftop solar net-metering.
2. Accurately enforce progressive slab tariffs, solar capacity caps, priority bank drawdowns, and statutory electricity duties.
3. Automate annual energy banking settlements and non-cash credit note adjustments.
4. Manage solar capital subsidy calculations, 90-day inspection windows, and 30-day disbursement scheduling.
5. Guarantee 100% compliance with DISCOM business rules and sample dataset expectations.

---

## Official Team Roster

**Team ID:** CS-050  
**Section:** 6BTCS C  
**Team Size:** 2 Members  

| Member Name | Student ID (Register No.) | Email Address | Assigned Role |
|---|---|---|---|
| **Dinesh Babu R S** | **2460360** | `dinesh.babu@btech.christuniversity.in` | Lead Architect & Core Metering/Billing Engineer |
| **Edwin Sam Liju** | **2460362** | `edwin.sam@btech.christuniversity.in` | Co-Architect & Settlement/Subsidy/Reporting Engineer |

> [!NOTE]
> **Official Team Update:** Evan Devanand P A (2460365) has been officially removed from Team CS-050. No tasks, responsibilities, or git commits are allocated to him. Team CS-050 consists exclusively of Dinesh Babu R S and Edwin Sam Liju.

---

## Proposed Technology Stack

- **Programming Language:** Python 3.11+ (Standard Library used for all domain logic)
- **Testing Framework:** `pytest` (Unit, boundary, and end-to-end integration testing)
- **Version Control:** Git & GitHub (`CS-050-PS-081`)
- **Documentation:** Markdown, Mermaid.js diagrams, PDF export
- **Operating Environment:** Windows PowerShell / Cross-platform CLI

---

## Planned Architecture

The application is architected as a **Layered Modular Pipeline** without heavy external frameworks or database engines:
1. **Master Management & Ingestion Layer:** Ingests consumer and installation records.
2. **Validation & Estimation Layer:** Enforces the 0.25 plant capacity factor check and 3-month rolling averages (`BR-10`).
3. **Net-Metering & Capacity Capping Layer:** Enforces sanctioned load capacity caps (`BR-05`), calculates net energy (`BR-01`), and executes priority bank drawdowns before slab computation (`BR-03`).
4. **Billing Engine Layer:** Calculates sanctioned load fixed charges (`BR-04`), progressive domestic slabs / commercial flat tariffs (`BR-02`), and statutory electricity duty (`BR-07`).
5. **Settlement & Subsidy Layer:** Executes March annual settlement at Rs 3.00/kWh (`BR-06`), credit note rollover (`BR-12`), capital subsidy tiers (`BR-08`), and 90-day inspection tracking (`BR-09`).
6. **Payment & Output Layer:** Calculates late interest (`BR-11`) and formats monthly ledgers and audit reports.

---

## Planned Module Ownership

| Module Name | Primary Owner | Responsibilities |
|---|---|---|
| `models` | Dinesh Babu R S | Core data transfer objects, entity definitions, and enums |
| `consumer_installation` | Dinesh Babu R S | Consumer & solar installation master registration and queries |
| `meter_reading` | Dinesh Babu R S | Bidirectional reading ingestion, 0.25 plant factor validation, and 3-month historical estimation |
| `net_metering` | Dinesh Babu R S | Capacity cap forfeiture, net energy calculation, surplus banking, and priority bank drawdowns |
| `billing` | Dinesh Babu R S | Fixed charges, progressive domestic slabs, commercial flat rate, and electricity duty |
| `annual_settlement` | Edwin Sam Liju | March settlement @ Rs 3.00/kWh, credit note generation, 1 April bank reset, credit rollover |
| `subsidy` | Edwin Sam Liju | Central domestic subsidy computation, 90-day inspection tracking, 10% lapse penalties, disbursement scheduling |
| `payment` | Edwin Sam Liju | Grace period evaluation, prorated 1.5% late interest, credit note offset restrictions |
| `ledger_reporting` | Edwin Sam Liju | Monthly consumer billing ledgers, credit note printing, subsidy schedules, and exception logs |
| `tests/` | Shared | Comprehensive unit, boundary, and end-to-end test suite |

---

## Planned Project Folder Structure

```
CS-050-PS-081/
├── .venv/                      # Python virtual environment
├── docs/                       # Week 1 Design & Planning Documentation
│   ├── assignment-understanding.md  # Detailed requirements analysis
│   ├── business-rules.md            # Formally registered rules (BR-01 to BR-12)
│   ├── system-workflow.md           # End-to-end processing pipeline
│   ├── architecture.md              # Modular software design specification
│   ├── data-dictionary.md           # Entity definitions and attributes
│   ├── module-ownership.md          # Team responsibility breakdown
│   ├── diagrams.md                  # Complete Mermaid design diagrams
│   ├── edge-cases.md                # Boundary conditions and failure modes
│   ├── test-matrix.md               # Test scenarios and priority matrix
│   ├── decision-log.md              # Architectural and design decision records
│   └── week1-review.md              # Week 1 audit and compliance review
├── src/                        # Application source code (Planned for Week 2+)
│   ├── models/                 # Data transfer objects and entity classes
│   ├── services/               # Core domain calculation services
│   ├── validators/             # Plausibility and format validation engines
│   └── reports/                # Ledger and report formatters
├── tests/                      # Automated test suite (Planned for Week 2+)
├── Capstone Project Assignment...pdf # Official assignment brief
├── README.md                   # Main project documentation
└── requirements.txt            # Python dependencies (pytest)
```

---

## Development Phases & Milestones

- **Week 1 (Current):** Understanding, requirements analysis, system architecture, data modeling, module ownership, edge cases, and test matrix formulation. *(No code implementation)*.
- **Week 2:** Ingest sample data (15 consumers, 10 solar plants, 180 readings); implement core models, meter reading validation, and netting/billing modules. Share repository link with evaluators.
- **Week 3:** Implement annual settlement, subsidy engine, payment tracking, and ledger generators; execute automated test suite.
- **Week 4:** Final end-to-end integration testing, sample data verification, PDF documentation generation, 5-minute demonstration video, and final submission.

---

## Design Documentation Index

For in-depth technical specifications, consult the documents in the `docs/` folder:
- [Assignment Understanding](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/assignment-understanding.md)
- [Business Rules Specification](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/business-rules.md)
- [System Workflow Specification](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/system-workflow.md)
- [Software Architecture Specification](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture.md)
- [Data Dictionary](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/data-dictionary.md)
- [Module Ownership Plan](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-ownership.md)
- [Design Diagrams](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/diagrams.md)
- [Edge Cases & Failure Conditions](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/edge-cases.md)
- [Test Matrix](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/test-matrix.md)
- [Decision Log](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/decision-log.md)
- [Week 1 Review & Audit](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/week1-review.md)

# Architectural and Design Decision Log — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Design & Implementation Decision Log *(Historical `DL-01`–`DL-15`; open policy ambiguities `UQ-01`–`UQ-15` isolated cleanly via `null` hooks in [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json))*  
**Guidelines:** Every critical technical and business interpretation decision is recorded here. Decisions are marked as `Approved by Team`, `Proposed (Pending Team Review)`, or `Awaiting Clarification from Evaluators`.  

---

## Decision Records

### [DL-01] Primary Implementation Language
- **Decision:** Select Python 3.11+ as the sole programming language for the project.
- **Reason:** The assignment permits Java 17+ or Python 3.10+ (fixed in Week 1). Python provides clean, readable syntax, strong standard library numeric handling, easy testability with `pytest`, and suitability for a two-student team to write, inspect, and defend during viva.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team** (Dinesh Babu R S & Edwin Sam Liju)

---

### [DL-02] Application Architecture and Interface Model
- **Decision:** Implement a **Layered Modular Pipeline** driven strictly by command files, with no UI or web framework.
- **Reason:** The assignment explicitly specifies *"Command-file driven; no UI"*. A layered modular design separates concerns across ingestion, validation, net-metering, billing, settlement, subsidy, and reporting without framework bloat.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-03] Team Roster and Removal of Evan Devanand P A
- **Decision:** Formalize Team CS-050 as an exclusively two-member team consisting of Dinesh Babu R S (2460360) and Edwin Sam Liju (2460362). Remove Evan Devanand P A (2460365) from all project plans, module assignments, git responsibilities, and documentation.
- **Reason:** User instruction and official team restructuring.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-04] Functional Module Ownership Division
- **Decision:** Partition module ownership equally:
  - **Dinesh Babu R S:** `models`, `consumer_installation`, `meter_reading` (plausibility & estimation), `net_metering` (capacity cap & banking), and `billing` (slabs, fixed charges, duty).
  - **Edwin Sam Liju:** `annual_settlement` (March feed-in settlement & credit notes), `subsidy` (tiered rates, 90-day lapse & 30-day tranches), `payment` (1.5% late interest & credit restriction), and `ledger_reporting` (monthly ledgers & schedules).
  - **Shared:** Architecture, integration contracts, test matrix, and viva preparation.
- **Reason:** Ensures balanced individual ownership for viva defense while maintaining clear, testable module boundaries.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-05] In-Memory Data Models vs. Database Engines
- **Decision:** Use pure Python in-memory data classes (`@dataclass` / typed dictionaries) and structured file parsers instead of an external database engine (SQLite, PostgreSQL).
- **Reason:** The dataset consists of 15 consumers and 180 monthly readings. An external database engine adds unnecessary setup dependencies and configuration overhead without providing value for a deterministic command-file batch engine.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-06] Testing Strategy and Test Framework
- **Decision:** Adopt `pytest` as the official test runner and assertion framework for all unit, edge case, and integration test suites.
- **Reason:** `pytest` offers lightweight, expressive assertions and parameterization, making it easy to test every business rule (BR-01 to BR-11) independently.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-07] Banking Priority Drawdown Execution Order
- **Decision:** Banked units are drawn strictly *before* calculating slab tariffs on net positive units, and drawdown is capped at that month's net positive units.
- **Reason:** Explicitly mandated by BR-03 and the assignment expectation: *"Student must explain why bank drawdown precedes slab computation"*.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-08] Fixed Charge Base Evaluation
- **Decision:** Assess fixed charges on $\max(\text{Sanctioned Load}, \text{Solar Capacity})$.
- **Reason:** Explicitly mandated by BR-04: prosumers whose solar capacity exceeds sanctioned load are billed on solar capacity instead of sanctioned load.
- **Date:** 2026-11-21
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team**

---

### [DL-09] Historical Estimation Fallback for Early Months (< 3 Historical Accepted Months)
- **Decision:** Record as an open clarification request. In the interim, if an implausible reading occurs when fewer than 3 accepted months exist, the system will average whatever accepted months are currently available; if zero exist, it will flag an unrecoverable validation error.
- **Reason:** BR-10 requires the average of the last 3 accepted months, but the brief does not define the behavior for Months 1, 2, or 3.
- **Date:** 2026-11-21
- **Status:** Proposed (Pending Evaluator Clarification)
- **Team Approval Status:** **Pending Team & Evaluator Confirmation**

---

### [DL-10] Prior Year Subsidy Formula for 31 March Commissioning
- **Decision:** Record as an open clarification request. Acknowledge that the current subsidy scheme applies on/after 1 April.
- **Reason:** Edge case in assignment brief notes: *"Commissioning date 31 March - subsidy rate of the prior year applies"*, but the numerical formula for the prior year was not provided in the brief.
- **Date:** 2026-11-21
- **Status:** Proposed (Pending Evaluator Clarification)
- **Team Approval Status:** **Pending Team & Evaluator Confirmation**

---

### [DL-11] Electricity Duty Base when Bank Exactly Equals Positive Net Units
- **Decision:** Record as an open clarification request. For design purposes, calculate duty on the slab energy charge that would have been payable prior to bank deduction, keeping the billed energy charge at Rs 0.00.
- **Reason:** Edge case states: *"Banked units exactly equal to net positive units - billed units zero but slab base nonzero for duty"*.
- **Date:** 2026-11-21
- **Status:** Proposed (Pending Evaluator Clarification)
- **Team Approval Status:** **Pending Team & Evaluator Confirmation**

---

### [DL-12] Late Payment Daily Proration Basis
- **Decision:** Propose calculating daily proration on a standard 30-day commercial month basis ($\frac{1.5\%}{30} \times \text{days}$).
- **Reason:** Standard practice in Indian DISCOM billing systems, but will be validated against Week 2 expected output samples.
- **Date:** 2026-11-21
- **Status:** Proposed (Pending Week 2 Sample Verification)
- **Team Approval Status:** **Pending Team & Evaluator Confirmation**

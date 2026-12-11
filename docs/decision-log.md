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

### [DL-03] Two-Member Team Composition and Ownership Split
- **Decision:** Formalize Team CS-050 strictly as a two-member engineering team consisting solely of **Dinesh Babu R S (2460360)** (`github-dinesh`, `CS050-Dinesh`) and **Edwin Sam Liju (2460362)** (`github-edwin`, `CS050-Edwin`). All design, implementation, testing, documentation, Git branches, and viva deliverables are divided cleanly between these two contributors.
- **Reason:** Clear two-member capstone accountability aligned with the PS-081 submission guidelines.
- **Date:** 2026-11-16
- **Status:** Finalized
- **Team Approval Status:** **Approved by Team** (Dinesh Babu R S & Edwin Sam Liju)

---

### [DL-04] Functional Module & Repository Ownership Division
- **Decision:** Partition codebase and verification deliverables across the two contributors:
  - **Dinesh Babu R S (`2460360`):** `shared/`, `modules/module_1_metering_billing/` (`consumer`, `installation`, `meter_readings`, `net_metering`, `billing`), `application/` CLI orchestrator, system architecture, consolidated Design Document (`docs/design-document.md` / `.pdf`), and end-to-end integration.
  - **Edwin Sam Liju (`2460362`):** `modules/module_2_settlement_subsidy/` (`annual_settlement`, `subsidy`, `payments`, `credits`, `reports`), `tests/validation/` (`BR-01`–`BR-11`, 8 mandatory edge cases, and 15-consumer/180-reading batch validation), and report verification.
- **Reason:** Ensures balanced individual ownership for GitHub commit attribution and viva defense while maintaining strict zero-cross-import module boundaries.
- **Date:** 2026-11-16 (Reconciled 2026-12-10)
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

---

### [DL-13] Strict `decimal.Decimal` Precision & Guarded Overflow Handling
- **Decision:** Prohibit binary `float` literals/inputs in financial and unit math (`to_decimal`, static AST checks), quantize currency to `0.01` INR (`ROUND_HALF_UP`) and energy/capacity to configured decimals via `shared/config/precision.py`, and convert `decimal.InvalidOperation` overflows into structured `ValidationError(code="DECIMAL_PRECISION_OVERFLOW")`.
- **Date:** 2026-12-08
- **Status:** Finalized & Implemented
- **Team Approval Status:** **Approved by Team**

---

### [DL-14] Unresolved Brief Policy Isolation (`ps081_rules.json` Null Hooks)
- **Decision:** Keep unconfirmed PS-081 policy choices (`ec02_zero_billed_duty_policy`, `early_month_fallback_policy`, `missing_reading_policy`, `prior_year_subsidy_policy`, `proration_denominator_policy`, `late_day_count_start_policy`, `bill_date_derivation_policy`) as `null` in `shared/config/ps081_rules.json` triggering `UnresolvedRuleError` rather than silent assumptions, while supporting explicit configuration overrides in `data/sample/sample_runtime_config.json`.
- **Date:** 2026-12-07
- **Status:** Finalized & Implemented
- **Team Approval Status:** **Approved by Team**

---

### [DL-15] Validation Suite, Pre-Connection & Non-Positive Payment Hardening
- **Decision:** Enforce pre-connection billing period/date guards (`ChronologyError` in Module 1), reject non-positive (`<= 0`) payment amounts (`NON_POSITIVE_PAYMENT` in Module 2), guard invalid parser string/int/BOM/file inputs, and maintain comprehensive validation coverage across all `BR-01`–`BR-12` rules, 8 edge cases, and 15-consumer/180-reading batches inside `tests/validation/`.
- **Date:** 2026-12-10
- **Status:** Finalized & Verified (`122/122` Pytest Passing)
- **Team Approval Status:** **Approved by Team**

---

## 5-Minute Demonstration Video & Submission Artifacts

- **5-Minute Demo Video Link:** *[Insert Recorded Walkthrough URL Here Upon Upload]*
- **Video Narration & Terminal Walkthrough Script:** [docs/demo-video-script.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/demo-video-script.md)
- **Consolidated Design Document:** [docs/design-document.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/design-document.md) & `docs/design-document.pdf`

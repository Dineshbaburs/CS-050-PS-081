# Week 1 Design and Planning Review — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Review Date:** 2026-11-21  
**Phase Under Review:** Week 1 – Design and Planning *(Historical Snapshot; `M1`–`M5` Implementation & QA Subsequently Completed — see [docs/final-test-report.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md))*  
**Auditors:** Dinesh Babu R S (2460360) & Edwin Sam Liju (2460362)  
**Evaluation Standard:** 10 SECONDS PS-081 Assignment Brief & Antigravity Planning Framework  

---

## 1. Compliance Audit Checklist

| Item # | Audit Verification Checkpoint | Finding / Evidence | Audit Classification |
|---|---|---|---|
| **1** | Has every functional requirement from the brief been identified? | Identified prosumer registration, bidirectional metering, monthly net billing, progressive slabs, annual March settlement @ Rs 3.00, central subsidy calculation, 90-day inspection tracking, and consumer ledgers. Documented in `docs/assignment-understanding.md`. | **PASS** |
| **2** | Has every business rule been formally documented? | All 11 assignment rules (BR-01 through BR-11) plus derived edge case rules (BR-12 Credit Note Rollover) have been formally registered with input, output, formula, and module references in `docs/business-rules.md`. | **PASS** |
| **3** | Does the software architecture match the assignment constraints? | Layered Modular Pipeline designed strictly for a command-file driven engine with no UI; mapped into clean Python modules with pure functions in `docs/architecture.md`. | **PASS** |
| **4** | Does the data model support all required features and edge cases? | Seven domain entities defined with complete field names, types, primary/foreign keys, and constraints in `docs/data-dictionary.md`. Supports forfeited units, bank tracking, credit balances, and inspection dates. | **PASS** |
| **5** | Is module ownership clear, fair, and balanced for individual viva? | Evenly split across functional boundaries: Dinesh owns metering, plausibility validation, netting, and slab billing; Edwin owns annual settlement, subsidy engine, payment tracking, and ledger generation. Documented in `docs/module-ownership.md`. | **PASS** |
| **6** | Is the official team roster correct? | Confirmed: Dinesh Babu R S (2460360) and Edwin Sam Liju (2460362). Recorded in `README.md` and `docs/module-ownership.md`. | **PASS** |
| **7** | Has Evan Devanand P A been removed from all assignments? | Verified: Evan Devanand P A (2460365) has zero assigned modules, tasks, or viva roles, and is officially marked as removed across all project documents. | **PASS** |
| **8** | Are all Mermaid design diagrams consistent with documentation? | Workflow, Architecture, ER, and State Diagrams in `docs/diagrams.md` match entity names, formulas, and rule IDs in `business-rules.md`, `architecture.md`, and `data-dictionary.md`. | **PASS** |
| **9** | Have edge cases and boundary conditions been documented? | 16 edge cases (including all 8 explicit brief cases plus data integrity scenarios) documented in `docs/edge-cases.md` with explicit behavior or clarification status. | **PASS** |
| **10** | Does the test matrix cover all identified rules and edge cases? | Test matrix contains 43 test scenarios (`TC-VAL-01` to `TC-INT-02`) mapped to rules, priorities, input conditions, and owners in `docs/test-matrix.md`. | **PASS** |
| **11** | Are unresolved questions and ambiguities recorded without guessing? | Four key open items recorded under Open Questions in `docs/assignment-understanding.md`, `docs/business-rules.md`, and `docs/decision-log.md`. | **PASS** |
| **12** | Does the README reflect the exact current project status? | `README.md` explicitly states: **WEEK 1 – DESIGN AND PLANNING. No application implementation has started.** | **PASS** |

---

## 2. Classification Summary

- **Total Checkpoints Evaluated:** 12
- **PASS:** 12 / 12
- **NEEDS REVIEW:** 0
- **NEEDS CLARIFICATION (Items Flagged to Evaluators):** 4 items recorded in Open Questions log
- **MISSING:** 0

---

## 3. Items Flagged as NEEDS CLARIFICATION

1. **Fallback for Implausible Readings in Early Months (BR-10):**
   - *Status:* **NEEDS CLARIFICATION**
   - *Detail:* If an implausible reading occurs in Month 1, Month 2, or Month 3, 3 accepted prior historical months do not exist. Interim design uses available accepted months or flags an unrecoverable validation error.
2. **Prior Year Subsidy Rate for Commissioning on 31 March (BR-08 / EC-05):**
   - *Status:* **NEEDS CLARIFICATION**
   - *Detail:* The brief notes that commissioning on 31 March applies the subsidy rate of the prior year, but does not specify the formula for that prior year.
3. **Duty Base when Banked Units Exactly Equal Net Positive Units (BR-07 / EC-02):**
   - *Status:* **NEEDS CLARIFICATION**
   - *Detail:* The brief states billed units are zero but slab base is non-zero for duty. Design assumes duty applies to the theoretical slab energy charge before bank drawdown.
4. **Daily Proration Denominator for Late Payment Simple Interest (BR-11):**
   - *Status:* **NEEDS CLARIFICATION**
   - *Detail:* Awaiting confirmation on whether 30 days flat or exact days in billing month is the divisor for $(1.5\% / \text{days})$.

---

## 4. Verification of Implementation Boundary

- **Application Code Check:** Verified that no Python files exist in `src/` or root (only `.venv` virtual environment created in project setup).
- **Test Code Check:** Verified that no automated test scripts exist in `tests/`.
- **Database Code Check:** Verified that no database schemas, migrations, or SQLite files exist.
- **Phase Gate Status:** **WEEK 1 COMPLETE. Ready to transition to Week 2 upon team and evaluator approval.**

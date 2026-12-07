# Master Task Tracking Register — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Team Composition (Strictly 2 Active Members):**
- **Dinesh Babu R S (`2460360`)** — Module 1 Owner (`modules/module_1_metering_billing/`)
- **Edwin Sam Liju (`2460362`)** — Module 2 Owner (`modules/module_2_settlement_subsidy/`)
- *(Evan Devanand P A – `2460365` officially removed; zero assigned tasks.)*

**Schedule Format:** Milestone-based (`M0`–`M6`, no invented deadlines pending 10 SECONDS schedule email)  
**Current Milestone Gate:** **`M1` Implemented & Verified — Awaiting Both Members' Interface Approval Before `M2`**

---

## 1. Milestone Progress Summary

| Milestone | Scope | Owner | Total Tasks | Completed | Awaiting Approval / Blocked | Not Started |
|---|---|---|---|---|---|---|
| **`M0`** | Requirements, Audit, Specs & Architecture Approval | Shared | 3 | **3** | 0 | 0 |
| **`M1`** | Shared Foundation (`shared/`, `pyproject.toml`, `requirements.txt`) | Shared | 4 | **4** | 0 | 0 |
| **`M2`** | Module 1 Implementation (`module_1_metering_billing/`) | **Dinesh** | 6 | 0 | **6** *(Interface sign-off pending)* | 0 |
| **`M3`** | Module 2 Implementation (`module_2_settlement_subsidy/`) | **Edwin** | 6 | 0 | 6 | 0 |
| **`M4`** | Integration (`application/main.py` & `tests/integration/`) | Shared | 3 | 0 | 3 | 0 |
| **`M5`** | Complete System Testing & Fixes (`tests/end_to_end/`) | Shared | 2 | 0 | 2 | 0 |
| **`M6`** | Documentation, Video Demonstration & Viva Prep | Shared | 2 | 0 | 2 | 0 |
| **Total** | — | — | **26** | **7** | **19** | **0** |

---

## 2. Detailed Task Register (`M0` – `M6`)

| Task ID | Milestone | Owner | Priority | Status | Dependencies | Acceptance Criteria Summary |
|---|---|---|---|---|---|---|
| **`M0-01`** | `M0` | Shared | `P0` | `COMPLETED` | Official PS-081 PDF Brief | Brief analyzed (`BR-01`–`BR-11`, 8 edge cases); diagrams, module designs, integration contract & architecture audit created (`docs/architecture-review.md`). |
| **`M0-02`** | `M0` | Shared | `P0` | `COMPLETED` | `M0-01` | Milestone execution plan (`M0`–`M6`), authoritative tree, task tracker, acceptance criteria & risk register finalized with zero invented rules or deadlines. |
| **`M0-03`** | `M0` | **User + Both** | `P0` | `COMPLETED` | `M0-02` | Architecture approved; `M1` authorized. |
| **`M1-SH-01`** | `M1` | Shared (Lead: Dinesh) | `P0` | `COMPLETED` | `M0-03` | Created `pyproject.toml`, `requirements.txt`, `shared/{exceptions,config,models,validators,interfaces}/`, and `tests/shared/`. |
| **`M1-SH-02`** | `M1` | Shared (Lead: Dinesh) | `P0` | `COMPLETED` | `M1-SH-01` | Implemented `shared/config/{precision.py,periods.py,settings.py,ps081_rules.json}` + `shared/exceptions/errors.py`. |
| **`M1-SH-03`** | `M1` | Shared (Lead: Edwin) | `P0` | `COMPLETED` | `M1-SH-02` | Implemented `shared/models/{enums.py,identifiers.py,inputs.py,records.py}` + `shared/validators/{primitives.py,contract.py}`. |
| **`M1-SH-04`** | `M1` | Shared (Dinesh & Edwin) | `P0` | `COMPLETED` | `M1-SH-03` | Implemented `shared/interfaces/{metering_billing.py,settlement_subsidy.py}` + `shared/README.md`; all `tests/shared` passing (`AC-SH-01`–`05`); awaiting mutual sign-off before `M2`. |
| **`M2-D1`** | `M2` | **Dinesh Babu R S** | `P0` | `BLOCKED_ON_M1` | `M1-SH-04` | Implement `consumer/` (`repository.py`, `manager.py`); validate category, `>0` load, connection date, non-solar flag; block duplicates (`TC-VAL-01..02`, `TC-INV-01..02`). `test_consumer.py` 100% pass. |
| **`M2-D2`** | `M2` | **Dinesh Babu R S** | `P0` | `BLOCKED_ON_M1` | `M2-D1` | Implement `installation/` (`repository.py`, `manager.py`); validate 1:0..1 consumer link, `capacity_kwp > 0`, `commissioning >= connection`; support 5 non-solar sample accounts (`TC-VAL-03`). `test_installation.py` 100% pass. |
| **`M2-D3`** | `M2` | **Dinesh Babu R S** | `P0` | `BLOCKED_ON_M1` | `M2-D2` | Implement `meter_readings/` (`plausibility.py`, `estimator.py`, `repository.py`, `manager.py`); enforce negative/duplicate/missing/chronology checks + `BR-10` (`0.25` PF incl. 28d/29d Feb) + 3-mo `ACCEPTED` average with `< 3` hook (`TC-R10-01..03`, `TC-INV-03`, `TC-DUP-01`, `TC-MIS-01`). |
| **`M2-D4`** | `M2` | **Dinesh Babu R S** | `P0` | `BLOCKED_ON_M1` | `M2-D3` | Implement `net_metering/` (`capacity_cap.py`, `banking.py`, `ledger.py`); enforce `BR-05` `FORFEITED` cap, `BR-01` netting, `BR-03` drawdown **before slabs**, `1 April` bank reset keeping March closing balance, non-solar bypass (`TC-R01`, `TC-R03`, `TC-R05`, `TC-BND-01..02`). |
| **`M2-D5`** | `M2` | **Dinesh Babu R S** | `P0` | `BLOCKED_ON_M1` | `M2-D4` | Implement `billing/` (`fixed_charge.py`, `tariff_slabs.py`, `electricity_duty.py`, `calculator.py`); apply external config rules for `BR-04`, `BR-02`, `BR-07`, `EC-02` hook using `Decimal` only (`TC-R02`, `TC-R04`, `TC-R07`, slab boundaries). |
| **`M2-D6`** | `M2` | **Dinesh Babu R S** | `P0` | `BLOCKED_ON_M1` | `M2-D5` | Expose `MeteringBillingProtocol` facade + history store (blocking duplicate billing), complete 12-month standalone suite in `modules/module_1_metering_billing/tests/` (`0` Module 2 imports, `AC-M1-01`–`08`), write Module 1 `README.md` & sample inputs. |
| **`M3-E1`** | `M3` | **Edwin Sam Liju** | `P0` | `BLOCKED_ON_M2` | `M1-SH-04`, `M2-D6` (Contract snapshot) | Implement Module 2 boundary validator rejecting missing/corrupted/mismatched `MonthlyBillRecord`, `ConsumerRecord`, `SolarInstallationRecord` inputs without inventing values (`AC-M2-02`) + lock Module 1 output snapshots in `modules/module_2_settlement_subsidy/tests/conftest.py`. |
| **`M3-E2`** | `M3` | **Edwin Sam Liju** | `P0` | `BLOCKED_ON_M2` | `M3-E1` | Implement `annual_settlement/` (`BR-06` March settlement @ `Rs 3.00/kWh`, `EC-07` zero-bank suppression, `1 April` reset confirmation, non-cash guard, settlement history & duplicate year prevention — `TC-R06-01..02`). |
| **`M3-E3`** | `M3` | **Edwin Sam Liju** | `P0` | `BLOCKED_ON_M2` | `M3-E2` | Implement `credits/` (`BR-06`, `BR-12` non-cash ledger, idempotent single offset per `bill_id`, remainder carry-forward `EC-08`, ban on late-interest offset `EC-12` — `TC-R12-01..02`, `TC-R11-03`). |
| **`M3-E4`** | `M3` | **Edwin Sam Liju** | `P0` | `BLOCKED_ON_M2` | `M3-E1` | Implement `subsidy/` (`BR-08`, `BR-09` exclusions for commercial/non-solar/flag, `EC-05` `31 Mar` hook, tiers `30k/18k/78k` & `2.5 kW -> 69k`, Day `90` vs `91` `10%` lapse penalty, `+30d` tranche, multi-event history — `TC-R08`, `TC-R09`). |
| **`M3-E5`** | `M3` | **Edwin Sam Liju** | `P0` | `BLOCKED_ON_M2` | `M3-E3` | Implement `payments/` (`BR-11` validation, linking consumer/bill/settlement, duplicate `payment_id` & duplicate settlement prevention, `15`-day grace `EC-11`, `1.5%/mo` simple interest on `energy + fixed` excl. duty, configurable denominator hook — `TC-R11-01..03`). |
| **`M3-E6`** | `M3` | **Edwin Sam Liju** | `P0` | `BLOCKED_ON_M2` | `M3-E2`–`M3-E5` | Implement calculation-free `reports/` (Credit Notes, Subsidy Schedules, exact `Decimal` totals) + `SettlementSubsidyProtocol` facade, pass full `modules/module_2_settlement_subsidy/tests/` (`0` Module 1 imports, `AC-M2-01`–`07`), write Module 2 `README.md` & sample fixture data. |
| **`M4-INT-01`** | `M4` | Shared | `P0` | `BLOCKED_ON_SAMPLES` | 10 SECONDS Sample Email | Ingest official 15-consumer / 10-solar / 180-reading command files & 10 expected outputs into `data/input/` and `data/sample/`; close `UQ-01`–`UQ-15` in `docs/decision-log.md` & `shared/config/`; reply with `CS-050-PS-081` repo link at checkpoint. |
| **`M4-INT-02`** | `M4` | **Dinesh + Edwin** | `P0` | `BLOCKED_ON_M3` | `M2-D6`, `M3-E6`, `M4-INT-01` | Implement `application/main.py` (command parser, chronological M1->M2 orchestrator enforcing March sequence & atomic error handling, ledger assembly + delegation to `module_2/reports/`, *"print consumer ledger for any month"*, `data/output/` export, zero duplicated math). |
| **`M4-INT-03`** | `M4` | Shared | `P0` | `BLOCKED_ON_M3` | `M4-INT-02` | Implement & pass `tests/integration/` (`IT-01`–`IT-07` cross-module handoff, bank-to-settlement-to-reset cycle, non-solar continuity, error safety — `AC-INT-01`–`04`). |
| **`M5-QA-01`** | `M5` | Shared | `P0` | `BLOCKED_ON_M4` | `M4-INT-01`, `M4-INT-03` | Implement `tests/end_to_end/`; execute `application/main.py` on official `15`-consumer / `180`-reading dataset (`6` implausible) and confirm exact `Decimal` equality against all `10` supplied outputs (`AC-INT-05`). |
| **`M5-QA-02`** | `M5` | **Dinesh + Edwin** | `P0` | `BLOCKED_ON_M4` | `M5-QA-01` | Resolve all E2E discrepancies/bugs cleanly, add regression tests, verify AST/import purity (`0` cross-imports, `0` hardcoded rules, `0` finance `float`s), run complete `pytest -v` (`AC-QA-01`–`02`), publish `docs/integration-test-report.md`. |
| **`M6-DOC-01`** | `M6` | Shared | `P1` | `BLOCKED_ON_M5` | `M5-QA-02` | Update `README.md` with working setup, run, and test instructions; reconcile legacy docs (`architecture.md`, `data-dictionary.md`, etc.) to implemented design; export Design Document PDF (`AC-QA-03`). |
| **`M6-DOC-02`** | `M6` | **Dinesh & Edwin** | `P1` | `BLOCKED_ON_M5` | `M6-DOC-01` | Record 5-minute demonstration video & link in repo; verify commit attribution (`Dinesh` & `Edwin` only); complete individual viva rehearsal drills; reply `"CS-050 – Final Submission"` on 10 SECONDS email thread (`AC-QA-04`–`05`). |

---

## 3. Open Blockers Impacting Schedule

| Blocker ID | Blocker | Impacted Tasks | Action to Unblock | Status |
|---|---|---|---|---|
| **`B-01`** | Team & user approval required on `M0` plan, `shared/*/` interface layout, `application/main.py`, and unresolved-rule hook design before starting `M1`. | `M1-SH-01`–`M6-DOC-02` | Explicit confirmation to begin `M1` | `ACTIVE` |
| **`B-02`** | Official sample command files (`15` consumers, `180` readings, `10` expected outputs) & milestone calendar dates not yet received from **10 SECONDS**. | `M4-INT-01`, `M5-QA-01`, exact CLI parser/rounding lock | Receipt of 10 SECONDS Week 2 / schedule email | `ACTIVE` |
| **`B-03`** | Clarifications needed on `EC-02` duty base, `EC-05` prior-year subsidy rate, `BR-10` early-month/missing fallback, `BR-11` proration denominator & Day 16 count, `Decimal` rounding (`UQ-01`–`UQ-15`). | Exact config defaults in `M1-SH-02` & edge branches in `M2`/`M3` | Expected output inspection or reply on 10 SECONDS thread | `ACTIVE` |

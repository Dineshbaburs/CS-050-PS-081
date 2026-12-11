# Consolidated Capstone Design Document — CS-050 · PS-081

**Project Title:** Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Project ID / Problem Statement:** CS-050 / PS-081 (Domain: Energy – Rooftop Solar)  
**Evaluation Partner:** 10 SECONDS – Placement Training Team  
**Submission Date:** December 10, 2026 (4-Week Delivery Cycle: Nov 13 – Dec 10, 2026)  
**Technology Stack:** Python `3.11+` (Standard Library `decimal.Decimal`, `dataclasses`, `datetime`, `calendar`, `json`, `argparse` + `pytest 9.2.0`)  

---

## 1. Team Composition & Authorship Matrix

Team **CS-050** comprises strictly two active contributors with clear module, documentation, and verification ownership:

| Contributor | Register No. | Verified Email | SSH Host Alias | Workspace | Owned Scope |
|---|---|---|---|---|---|
| **Dinesh Babu R S** | `2460360` | `dinesh.babu@btech.christuniversity.in` | `github-dinesh` | `CS050-Dinesh` | `shared/`, `modules/module_1_metering_billing/`, `application/`, System Architecture, Consolidated Design Document, End-to-End Integration |
| **Edwin Sam Liju** | `2460362` | `edwin.sam@btech.christuniversity.in` | `github-edwin` | `CS050-Edwin` | `modules/module_2_settlement_subsidy/`, `tests/validation/`, Business-Rule (`BR-01`–`BR-11`) & Edge-Case (`EC-01`–`EC-08`) Validation Suite, Report Verification |

---

## 2. Executive Summary & Engineering Objectives

Indian state DISCOMs managing grid-tied rooftop solar installations must enforce strict bidirectional net-metering limits, physical plausibility checks, multi-tier progressive tariffs, annual feed-in tariff settlements, statutory electricity duty exemptions, and national capital subsidy timelines in a reproducible audit trail.

This project implements an authoritative, zero-UI, command-file driven backend engine fulfilling every core requirement of **PS-081**:
- **Zero-Float Financial Arithmetic:** 100% of Rupee (`*_rs`), tariff, interest, subsidy, and unit (`*_kwh`) values use exact `decimal.Decimal` quantized cleanly (`0.01` INR `ROUND_HALF_UP`). Binary IEEE-754 `float` literals are prohibited and verified automatically by AST scans.
- **Externalized Regulatory Rules (`shared/config/ps081_rules.json`):** No hardcoded magic business constants inside domain logic. Ambiguous edge mechanics (`EC-02` duty base, `31 March` prior-year rate, `<3` month fallback, interest proration denominator) stay strictly `null` by default raising `UnresolvedRuleError` unless explicitly overridden via `--config`.
- **Decoupled Independent Modules:** Module 1 and Module 2 import **only** `shared/` and Python stdlib—never each other—ensuring independent development, testing, and viva ownership.

---

## 3. System Architecture & Module Separation

![System Architecture Diagram](diagrams/02_system_architecture.png)

### 3.1 Four Acyclic Layers
1. **`shared/` (`Dinesh Babu R S`):** Defines `SolarEngineError` exceptions, externalized JSON `EngineConfig` loader, `Decimal` precision helpers, April–March calendar rules, frozen input/output DTOs, primitive/boundary validators, and `@runtime_checkable` Protocols (`MeteringBillingProtocol`, `SettlementSubsidyProtocol`). Contains **zero domain formulas**.
2. **`modules/module_1_metering_billing/` (`Dinesh Babu R S`):** Owns consumer profiles, `0..1` rooftop solar plant registration, `BR-10` bidirectional reading plausibility & `3`-month `ACCEPTED` rolling average estimation, `BR-05` capacity cap forfeiture (`C > L`), `BR-01`/`BR-03` energy banking & April `1` reset, and `BR-02`/`BR-04`/`BR-07` fixed charges, progressive tariffs, and electricity duty.
3. **`modules/module_2_settlement_subsidy/` (`Edwin Sam Liju`):** Consumes immutable `MonthlyBillRecord`, `ConsumerRecord`, and `SolarInstallationRecord` DTOs via `boundary_validator.py` without recalculating upstream tariffs. Owns `BR-06` March `Rs 3.00/kWh` settlement, `BR-12` non-cash credit ledger rollover, `BR-08`/`BR-09` domestic tiered subsidies (`Rs 30k/30k/18k`, cap `Rs 78k`, `90`-day inspection, `10%` re-file penalty, `+30`-day payout), `BR-11` payments & `1.5%/mo` simple interest, and formatted reports.
4. **`application/` (`Dinesh Babu R S`, verified by `Edwin Sam Liju`):** Command parser (`JSON` and pipe-delimited `.txt`), chronological batch orchestrator (`run_batch`), calculation-free formatter, and single CLI entry point (`application/main.py`).

### 3.2 End-to-End Execution Pipeline

![System Workflow Flowchart](diagrams/03_system_workflow.png)

Inside `application/orchestrator.py`, events execute strictly chronologically by `(billing_year, billing_month)` to guarantee `BR-06` & `BR-12` accounting accuracy:
1. Register consumers & solar installations in Module 1.
2. Within each chronological billing period:
   - Process monthly meter reading & generate `MonthlyBillRecord` in Module 1.
   - Apply **pre-existing** credit balance via `module2.apply_bill_credit_offset(bill)` (preventing March's own end-of-year credit note from offsetting March's bill).
   - Process linked cash payments via `module2.record_payment(bill, payment)`.
   - If `bill.is_march_settlement_month` (`month == 3`), run `module2.process_march_settlement(bill)` to compute credit notes effective April onward and confirm April 1 bank reset.
3. Evaluate central subsidy timelines across chronological inspection events (`PENDING` / `PASS` / `FAIL` / `is_refiled`).
4. Detect missing monthly cycles and export all `7` structured reports to `data/output/`.

---

## 4. Data Dictionary & State Lifecycles

![Entity Relationship Diagram](diagrams/01_er_diagram.png)

### 4.1 Immutable Cross-Module DTOs (`shared/models/records.py`)
- **`ConsumerRecord`:** `consumer_id`, `consumer_name`, `category` (`domestic` | `commercial`), `sanctioned_load_kw`, `connection_date`, `has_solar`.
- **`SolarInstallationRecord`:** `installation_id`, `consumer_id`, `capacity_kwp`, `commissioning_date`, `subsidy_eligible`.
- **`ValidatedReadingRecord`:** Stores `raw_*` vs `validated_*`, `max_plausible_export_kwh`, `validation_status` (`ACCEPTED` | `ESTIMATED`), `effective_export_kwh`, `forfeited_kwh`, `export_cap_status` (`WITHIN_CAP` | `FORFEITED`).
- **`MonthlyBillRecord`:** Immutable handoff DTO containing energy bank state (`opening`, `drawn`, `surplus_banked`, `closing`), `billing_capacity_kw`, itemized `fixed_charge_rs`, `energy_charge_rs`, `duty_base_rs`, `electricity_duty_rs`, `gross_bill_rs`, `bill_date`, `due_date`, `is_march_settlement_month`.
- **`AnnualSettlementRecord`, `CreditLedgerState`, `SubsidyRecord`, `PaymentAdjustmentRecord`:** Immutable Module 2 settlement, rollover, subsidy tranche, and payment records assembled into read-only `MonthlyConsumerLedger` views by `application/`.

### 4.2 Domain State Lifecycles

![Energy Banking Lifecycle](diagrams/04a_state_banking.png)

![Subsidy Processing Lifecycle](diagrams/04b_state_subsidy.png)

---

## 5. Business Rules (`BR-01` – `BR-12`) & Formulas

| Rule ID | Summary & Formula | Module | Owner |
|---|---|---|---|
| **`BR-01`** | Net energy $= I - E_{\text{effective}}$; negative surplus deposits into April–March bank | `net_metering/banking.py` | Dinesh Babu R S |
| **`BR-02`** | Domestic progressive slabs on `net_billed_units` (`0–100 @ 4.00`, `101–200 @ 5.50`, `201–300 @ 7.00`, `>300 @ 8.00`); Commercial flat `Rs 9.00/kWh` | `billing/tariff_slabs.py` | Dinesh Babu R S |
| **`BR-03`** | Priority bank drawdown `min(opening_bank, net)` runs strictly **before** slab evaluation | `net_metering/banking.py` | Dinesh Babu R S |
| **`BR-04`** | Fixed charge on $\max(\text{Sanctioned Load}, \text{Solar Capacity})$: `Rs 50/kW` dom, `Rs 150/kW` comm | `billing/fixed_charge.py` | Dinesh Babu R S |
| **`BR-05`** | If $C > L$, export $> 100$% of import is flagged `FORFEITED`; `effective_export = min(E, I)` | `net_metering/capacity_cap.py` | Dinesh Babu R S |
| **`BR-06`** | March closing bank $\times \text{Rs } 3.00/\text{kWh}$ -> non-cash Credit Note; omitted if `0`; April 1 bank reset to `0` | `annual_settlement/` | Edwin Sam Liju |
| **`BR-07`** | Statutory electricity duty: `9%` domestic / `6%` commercial on energy charge only | `billing/electricity_duty.py` | Dinesh Babu R S |
| **`BR-08`** | Domestic central subsidy (`>= 1 Apr`): `2 kW @ 30,000`, next `1 kW @ 18,000`, capped at `Rs 78,000` (`2.5 kW -> 69,000`); commercial excluded | `subsidy/calculator.py` | Edwin Sam Liju |
| **`BR-09`** | Inspection $\le 90$ days & `PASS` -> `100%` (`+30d` tranche); $> 90$ days -> `LAPSED` (`10%` penalty on re-filing) | `subsidy/inspection.py` | Edwin Sam Liju |
| **`BR-10`** | Max export $\le C \times 24 \times D \times 0.25$ ($D \in \{28,29,30,31\}$); exceeded -> `REJECTED_IMPLAUSIBLE`, estimated as mean of last `3` `ACCEPTED` months | `meter_readings/` | Dinesh Babu R S |
| **`BR-11`** | Due `bill_date + 15d`; late payments accrue `1.5%/mo` prorated simple interest on `(fixed + energy)` excluding duty | `payments/interest.py` | Edwin Sam Liju |
| **`BR-12`** | Excess non-cash credit balance rolls forward across April -> future months (`EC-08`); prohibited from offsetting late interest (`EC-12`) | `credits/manager.py` | Edwin Sam Liju |

---

## 6. Verification Strategy, Edge Cases & Test Summary

All `128/128` automated `pytest` tests pass cleanly (`0` failures, `0` skipped), including Edwin's complete validation suite in `tests/validation/`:

| Suite Directory | Owner | Tests | Scope Covered |
|---|---|---|---|
| `tests/shared/` | Dinesh | `17` | `Decimal` precision, ID/period bounds, frozen DTOs, strict config checks |
| `modules/module_1_metering_billing/tests/` | Dinesh | `21` | Consumers, installations, `BR-10` Feb 28/29 PF, `BR-05` cap, slabs & rollback |
| `modules/module_2_settlement_subsidy/tests/` | Edwin | `24` | Contract checks, March settlement, subsidy tiers/90d lapse, Day 15/16 interest, credits, reports |
| `tests/unit/` | Shared | `17` | Regression hardening (`DEF-05`–`DEF-09`), parser types/BOM/dirs, config validation |
| `tests/validation/` | Edwin | `38` | `BR-01`–`BR-12` (`12`), all `8` mandatory edge cases (`8`), `15`-consumer / `180`-reading batch (`2`), audit regressions (`16`) |
| `tests/integration/` & `tests/end_to_end/` | Dinesh | `11` | Cross-module handoffs, March sequencing, error resilience, CLI entry points & determinism |
| **Total Repository Suite** | **Both** | **`128`** | **`128/128` PASS (`0` Failed, `0` Skipped)** |

### Verification of All 8 Mandatory Edge Cases (`tests/validation/test_edge_cases_validation.py`)
1. **`EC-01` (`Net == 0`):** Fixed charge only + `Rs 0.00` energy charge + `Rs 0.00` duty.
2. **`EC-02` (`Banked == Net`):** `0` billed units (`Rs 0.00` energy) while retaining non-zero pre-drawdown slab base for `9%` duty (when configured).
3. **`EC-03` (`2.5 kW` Subsidy Split):** `(2.0 * 30,000) + (0.5 * 18,000) = Rs 69,000.00`.
4. **`EC-04` (`Day 90 vs Day 91`):** Day `90` approves `Rs 78,000.00` (`+30d` tranche); Day `91` transitions to `LAPSED` and re-filing applies `10%` deduction (`Rs 70,200.00`).
5. **`EC-05` (`31 March` Commissioning):** Default configuration raises `UnresolvedRuleError` cleanly; explicit policy marks `PRIOR_YEAR_PENDING_RATE` without guessing rates.
6. **`EC-06` (`28-Day Feb` Plant Factor):** Enforces exact `kWp * 24 * 28 * 0.25` threshold (`504.00 kWh` for `3 kWp`), estimating `504.01 kWh` from last `3` `ACCEPTED` months.
7. **`EC-07` (`Zero-Bank March`):** `closing_bank = 0` emits `credit_note_amount_rs = 0.00`, `credit_note_issued = False`, confirms April 1 reset, and suppresses credit-note printout.
8. **`EC-08` & `EC-12` (`Credit > April Bill`):** Excess credit pays April bill to `Rs 0.00`, rolls remainder into May, and leaves `BR-11` late interest cash-payable (`CR` offset blocked).

---

## 7. Timeline Summary (`Nov 13 – Dec 10, 2026`), Limitations & Demo

- **4-Week Progress Logs:** Recorded file-by-file authorship across `docs/weekly-logs/week-1-log.md` through `week-4-log.md`.
- **5-Minute Walkthrough Video Link:** *[Insert Final Uploaded Demo Video URL Here]* (Script: `docs/demo-video-script.md`).
- **Scope Boundaries:** In-memory batch repositories (zero external DB runtime dependency), strict `null` policy toggles pending official **10 SECONDS** evaluator clarifications (`B-03`), and official 15-consumer expected ledger CSV/JSON comparison pending evaluator reference drop (`B-02`).

# Project Acceptance Criteria — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Team Members:** Dinesh Babu R S (`2460360`) & Edwin Sam Liju (`2460362`) *(Evan Devanand P A – `2460365` officially removed)*  
**Evaluation Benchmark (10 SECONDS 100-Mark Rubric):** Business-rule correctness (`40`), Domain design (`20`), Validation (`15`), Tests (`10`), Code quality (`5`), Viva (`10`). Minimum passing score: `50/100`. Code similarity `> 40%` or inability to modify code live in viva = failure.

No milestone is complete merely because code runs without crashing. Every requirement below must pass objective inspection and automated `pytest` assertions.

---

## 1. Functional Requirements Verification

| Criterion ID | Functional Requirement (PS-081 Brief) | Verification Check |
|---|---|---|
| **`AC-FN-01`** | **Consumer & Installation Management (`consumer/`, `installation/`):** Register `domestic` & `commercial` consumers (`sanctioned_load_kw > 0`, `connection_date`) and rooftop solar plants (`capacity_kwp > 0`, `commissioning_date`, `subsidy_eligible`), supporting `0` or `1` solar plant per consumer (`15` consumers, `10` solar plants). | Both solar prosumers and the `5` grid-only non-solar consumers register, validate, and query cleanly. |
| **`AC-FN-02`** | **Monthly Bidirectional Metering (`meter_readings/`):** Ingest monthly `import_kwh` and `export_kwh` records across April–March, tracking period keys, reading dates, and plausibility/estimation statuses. | All `180` monthly readings (`15 × 12`) ingest chronologically with preserved history. |
| **`AC-FN-03`** | **Net-Metering & Monthly Billing (`net_metering/`, `billing/`):** Compute monthly net energy, carry forward banked surplus, draw banked energy first before slabs, apply fixed charges, progressive domestic / flat commercial tariffs, capacity cap forfeiture (`FORFEITED`), and statutory electricity duty. | Monthly `MonthlyBillRecord` contains complete `Decimal` energy, fixed, duty, and bank figures. |
| **`AC-FN-04`** | **Annual Settlement & Credit Notes (`annual_settlement/`, `credits/`, `reports/`):** Settle March remaining banked energy at `Rs 3.00/kWh`, emit non-cash Credit Notes (suppressed if zero bank), reset bank to `0` on `1 April`, carry remaining credit forward across future bills. | March credit notes issue, print only when `> 0`, carry forward properly, and never disburse cash. |
| **`AC-FN-05`** | **Central Subsidy & Disbursement Schedule (`subsidy/`, `reports/`):** Compute domestic tiered subsidy up to `Rs 78,000` cap, check `90`-day inspection timeliness, apply `10%` lapse penalty upon re-filing at Day `91+`, and schedule `1`-tranche payout `30` days post-`PASS`. | Printed Subsidy Disbursement Schedule shows exact amounts, penalties, statuses, and payout dates. |
| **`AC-FN-06`** | **Payment & Ledger Reporting (`payments/`, `application/main.py`):** Track payments with `15`-day grace & `1.5%/mo` prorated late interest on energy + fixed charges (never offset by credits), and print verified consumer ledgers **for any requested month** showing imported, exported, banked, billed, charges, and payable amounts. | Monthly Consumer Ledgers, Credit Notes, Subsidy Schedules, and Audit Logs generate cleanly for any consumer/month query and full batch. |

---

## 2. Non-Functional Requirements Verification

| Criterion ID | Non-Functional Requirement | Objective Check |
|---|---|---|
| **`AC-NF-01`** | **Command-File Driven Only (Zero UI):** Entire engine runs via Python CLI (`application/main.py`) consuming batch files in `data/input/` and emitting console/file reports to `data/output/`; zero GUI, web server, or browser dependencies. | Dependency audit confirms `stdlib` + `pytest` only for runtime execution (`requirements.txt`). |
| **`AC-NF-02`** | **`Decimal` Financial Precision & No Hardcoded Rates:** Zero `float` usage in financial math, rates, taxes, interest, subsidies, or unit billing thresholds; all brief tariffs, subsidy tiers, duties, and deadlines load from externalized `shared/config/` objects. | Static grep + unit assertions verify all money fields are `decimal.Decimal` and rate tables live solely in `shared/config/`. |
| **`AC-NF-03`** | **Clear Error Handling & Duplicate Prevention:** Invalid values (negative kWh/load, bad category, mismatched IDs, missing required fields) raise explicit `SolarEngineError` subclasses without silent skipping; duplicate consumers, installations, readings, bills, settlements, bill credit offsets, and payment IDs raise `DuplicateRecordError`. | Negative & idempotency tests prove invalid batches never corrupt valid consumer ledgers or double-bill. |
| **`AC-NF-04`** | **Determinism & Modular Maintainability:** Repeatable runs on identical inputs yield byte-identical `Decimal` outputs; clean single-purpose functions with concise docstrings suitable for viva walkthrough and live code modification. | Two sequential batch runs match identically; functions follow clean module boundaries. |

---

## 3. Official Business Rule Verification (`BR-01` – `BR-11` & Edge Cases)

Every official PS-081 business rule and edge case must pass dedicated unit AND integration assertions:

| Rule / Edge | Mandatory Condition Verified |
|---|---|
| **`BR-01`** | `net = import - effective_export`; positive net billed on slabs (post-bank); negative net adds surplus to energy bank; bank carries forward monthly strictly within April–March. |
| **`BR-02`** | Domestic slabs (`0–100 @ Rs 4.00`, `101–200 @ Rs 5.50`, `201–300 @ Rs 7.00`, `>300 @ Rs 8.00`) and commercial flat (`Rs 9.00/kWh`) apply strictly to net billed units, never gross import. |
| **`BR-03`** | Positive-net month draws available banked energy first (capped at net positive units) **prior to** slab evaluation. |
| **`BR-04` / `EC-09`** | Fixed charge = `Rs 50/kW` (domestic) or `Rs 150/kW` (commercial) on sanctioned load; overrides to **solar capacity kWp** whenever `solar_capacity_kwp > sanctioned_load_kw`; levied regardless of net consumption. |
| **`BR-05` / `EC-10`** | If `solar_capacity_kwp > sanctioned_load_kw` (`> 100%`), export exceeding `100%` of monthly import is not banked, flagged & printed explicitly as `FORFEITED`; exports up to `100%` of import net/bank normally. |
| **`BR-06` / `EC-07` / `EC-08`** | March remaining banked units settle @ `Rs 3.00/kWh` into a non-cash Credit Note (no credit note printed if bank `= 0`); bank strictly resets to `0` on `1 April`; excess credit note larger than April bill carries remainder forward to subsequent bills. |
| **`BR-07` / `EC-01` / `EC-02`** | Duty = `9%` domestic / `6%` commercial on energy charge only (never fixed charge); net `0` month = fixed charge + zero duty; when banked units equal positive net (`billed = 0`), duty obeys the verified `EC-02` nonzero slab base rule confirmed in `M4-INT-01`. |
| **`BR-08` / `EC-03` / `EC-05` / `EC-14`** | Domestic installations commissioned `>= 1 April`: `Rs 30,000/kW` (first `2 kW`) + `Rs 18,000/kW` (`3rd kW`), capped at `Rs 78,000` (`>= 3 kW`), proportional fractions (`2.5 kW -> Rs 69,000`); commercial & non-solar receive Rs `0`; `31 March` commissioning applies confirmed prior-year rule (`UnresolvedRuleError` until locked). |
| **`BR-09` / `EC-04`** | Inspection `<= 90` days post-commissioning (`Day 90` allowed) -> `100%` approved; inspection `>= 91` days (`Day 91`) -> `LAPSED`, re-filing reduces subsidy by `10%`; single tranche disbursed `30` days after `PASS` (`FAIL` yields rejection/withholding). |
| **`BR-10` / `EC-06`** | Reading with `export > kWp * 24 * days_in_month * 0.25` (exact `28` days in non-leap Feb) is `REJECTED` as implausible and estimated from the last `3` accepted months using the sample-verified estimation mechanics. |
| **`BR-11` / `EC-11` / `EC-12`** | Bills unpaid after `15` days (`Day 16+` vs `Day 15` allowed) accrue `1.5%`/month simple interest prorated by days exclusively on `(energy_charge + fixed_charge)` (duty excluded); Credit Notes **never** offset late-payment interest. |

---

## 4. Independent Module Testing Requirements

### Module 1 (`modules/module_1_metering_billing/tests/`) — *Owner: Dinesh Babu R S*
- **Zero dependency on Module 2** (must pass even if `modules/module_2_settlement_subsidy/` is absent).
- Must contain passing automated tests for all 12 categories:
  1. Valid consumer records (`domestic`, `commercial`, solar & non-solar)
  2. Invalid consumer records (bad category, `<= 0` load, duplicate/empty ID)
  3. Installation validation (consumer link, capacity, date order, duplicate plant, `None` solar lookup)
  4. Valid meter readings (28/29/30/31-day thresholds)
  5. Missing meter readings detection (`detect_missing_readings`)
  6. Duplicate reading rejection (`(consumer_id, year, month)`)
  7. Invalid & implausible readings (`< 0`, unknown consumer, `0.25` PF breach + 3-mo `ACCEPTED` rolling average)
  8. Net-metering cases (`BR-01`, `BR-03`, `BR-05` forfeiture, March->April reset)
  9. Monthly billing cases (`BR-02` slabs/flat, `BR-04` override, `BR-07` duty)
  10. Boundary conditions (`100`/`200`/`300` slab edges, Net `= 0`, Bank `==` Net, Feb 28)
  11. Historical record preservation & anti-duplicate billing guard
  12. Output DTO contract validation (exact `Decimal` fields, immutability matching `integration-contract.md`)

### Module 2 (`modules/module_2_settlement_subsidy/tests/`) — *Owner: Edwin Sam Liju*
- **Zero dependency on Module 1 runtime** (uses contract-compliant frozen `shared/` DTO fixtures matching `MonthlyBillRecord`, `ConsumerRecord`, `SolarInstallationRecord`).
- Must contain passing automated tests for all 11 categories:
  1. Valid annual settlement records (`Rs 3.00/kWh`, `1 April` reset confirmation)
  2. Missing settlement data rejections (missing March record/fields, non-March bill, missing IDs -> raises error, zero guessing)
  3. Settlement boundaries (March bank `= 0` `EC-07`, multi-year reset, duplicate settlement guard)
  4. Subsidy eligibility (commercial/non-solar exclusion, flag check, `31 March` hook, `PASS`/`FAIL`/`PENDING`)
  5. Subsidy calculation (`1.5`, `2.0`, `2.5`, `3.0+` kW cap, Day `90` vs `91` `10%` penalty, `+30d` tranche)
  6. Payment validation (`consumer_id`/`bill_id`/`settlement` linkage, Day 15 vs 16 grace, `1.5%` interest excl. duty)
  7. Duplicate payment prevention (`DuplicateRecordError`)
  8. Credit processing (April > May rollover `EC-08`, non-cash, ban on late-interest offset `EC-12`)
  9. Invalid financial records (`gross != fixed + energy + duty`, negative sums, mismatch rejection)
  10. Settlement report accuracy (Credit Note omission on zero, Subsidy Schedule formatting, `Decimal` totals separated from calculation logic)
  11. Integration readiness using live-shaped Module 1 contract fixture streams

---

## 5. System Integration Requirements (`application/main.py` & `tests/`)

1. **Single Application Entry (`application/main.py`):** Coordinates `data/input/` parsing -> `Module 1` -> `shared/` immutable DTOs -> `Module 2` -> `data/output/` & CLI printing cleanly without competing applications.
2. **Acyclic Import & Zero Duplication Audit:** AST/module scan proves `Module 1` and `Module 2` never import each other; `Module 2` never recomputes tariffs, slabs, net units, or duty; `application/` contains zero billing or settlement formulas.
3. **Intra-March Sequence & Atomic Error Safety:** March monthly bill & offsets process **before** March annual settlement generates next year's credit note; invalid records surface cleanly without mutating valid consumer state.
4. **Full Suite Coverage (`tests/integration/` & `tests/end_to_end/`):** Passes `IT-01`–`IT-08` including exact `Decimal` match on all `10` visible expected ledgers from the `15`-consumer / `180`-reading (`6` implausible) DISCOM dataset, and demonstrates *"print consumer ledger for any month"*.

---

## 6. Final Project Completion & Submission Requirements (`M6`)

Before final submission to **10 SECONDS**:
1. Complete full `pytest -v` test suite runs with **100% pass** across `module_1/tests/`, `module_2/tests/`, `tests/integration/`, and `tests/end_to_end/`, documented in `docs/integration-test-report.md`.
2. Root [README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/README.md) and both module `README.md` files include verified setup, standalone module run, integrated `application/main.py`, and test execution commands + sample I/O examples.
3. Reconciled **Design Document exported to PDF** matching final code and `docs/decision-log.md`.
4. **5-minute demonstration video** recorded and linked in `CS-050-PS-081` repo.
5. **Repository Git hygiene verified:** Clean commit history proving independent contributions from **Dinesh Babu R S (`2460360`)** and **Edwin Sam Liju (`2460362`)** with **zero Evan Devanand P A (`2460365`) references**.
6. **Viva Readiness Rehearsal Passed:** Both students explain why bank drawdown precedes slabs, why capacity cap forfeits excess export, and execute a live modification to their own module under 10 minutes.
7. Reply submitted on official email thread with subject **`CS-050 – Final Submission`**.

# Module Ownership Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Team Composition:** Exactly 2 Members  
**Document Status:** Reconciled to Implemented Two-Module Architecture (`M1`–`M6`)  
**Implementation Phase:** Complete & Verified (`shared/`, `modules/module_1_metering_billing/`, `modules/module_2_settlement_subsidy/`, `application/`, `73/73` pytest passing)  

---

## 1. Official Team Roster

| Member Name | Student ID (Register No.) | Email Address | Assigned Role |
|---|---|---|---|
| **Dinesh Babu R S** | **2460360** | `dinesh.babu@btech.christuniversity.in` | Lead Architect & Core Metering/Billing Engineer |
| **Edwin Sam Liju** | **2460362** | `edwin.sam@btech.christuniversity.in` | Co-Architect & Settlement/Subsidy/Reporting Engineer |

> [!IMPORTANT]
> **Roster Notice:** Evan Devanand P A (2460365) has been officially removed from Team CS-050. No project tasks, code modules, git commits, documentation deliverables, or viva responsibilities are assigned to him. Team CS-050 is strictly a two-member team.

---

## 2. Work Division Strategy & Viva Alignment

In accordance with the 10 SECONDS assignment brief:
> *"Split the work into named modules and record in your Week 1 design document which member owns which module. Every member is expected to commit to the repository and will be asked about their own modules in the individual viva."*

The workload is split evenly across functional boundaries to ensure that both members have substantial, distinct domain components to develop, test, and defend during viva examinations:
- **Dinesh Babu R S** owns the front half of the pipeline: foundational data structures, consumer/solar registration, meter reading ingestion, 0.25 plant factor plausibility validation, historical 3-month rolling average estimation, solar capacity capping & export forfeiture, net energy banking, and domestic/commercial monthly slab billing.
- **Edwin Sam Liju** owns the second half of the pipeline: March annual settlement at the Rs 3.00/kWh feed-in tariff, credit note generation and carry-forward, central capital subsidy computation, 90-day inspection tracking with 10% lapse penalties, 30-day disbursement scheduling, payment recording with prorated late interest, and final output ledger generation.
- **Shared Ownership:** Architecture, integration contracts, test matrix design, system integration testing, and final viva preparation.

---

## 3. Detailed Module Specifications

### Module 1: `models` (Core Data Models & Types)
- **Primary Owner:** Dinesh Babu R S
- **Integration Partner:** Edwin Sam Liju
- **Responsibilities:** Define immutable Python data transfer objects (`dataclass` / typed dictionaries) representing Consumers, Solar Installations, Meter Readings, Ledgers, Settlement Records, and Subsidy Records.
- **Inputs:** Raw input dictionaries / parameters.
- **Outputs:** Structured, validated data objects.
- **Dependencies:** Standard library (`dataclasses`, `datetime`, `typing`, `enum`).
- **Implemented Files:** `shared/models/{enums,identifiers,inputs,records}.py`, `shared/config/`, `shared/validators/`, `shared/exceptions/`, `shared/interfaces/`.

---

### Module 2: `consumer_installation` (Consumer & Solar Registration)
- **Primary Owner:** Dinesh Babu R S
- **Integration Partner:** Edwin Sam Liju
- **Responsibilities:**
  - Ingests and registers consumers with category (`domestic`/`commercial`), sanctioned load kW, and connection date.
  - Ingests and registers linked solar rooftop systems with capacity kWp, commissioning date, and subsidy eligibility.
  - Provides lookup methods by `consumer_id`.
- **Inputs:** Consumer and installation command/input files.
- **Outputs:** In-memory registry of consumer and installation objects.
- **Dependencies:** `models`.
- **Implemented Files:** `modules/module_1_metering_billing/consumer/{manager,repository}.py`, `modules/module_1_metering_billing/installation/{manager,repository}.py`.

---

### Module 3: `meter_reading` (Meter Ingestion, Plausibility & Estimation)
- **Primary Owner:** Dinesh Babu R S
- **Integration Partner:** Edwin Sam Liju
- **Responsibilities:**
  - Ingests monthly bidirectional meter reading records (import kWh, export kWh).
  - Enforces `BR-10` plausibility check: $\text{Export} \le \text{kWp} \times 24 \times \text{Days} \times 0.25$.
  - Flags implausible readings as `REJECTED_IMPLAUSIBLE`.
  - Estimates rejected readings using the 3-month rolling average of prior accepted readings.
- **Inputs:** Raw monthly meter reading records, solar capacity from `consumer_installation`.
- **Outputs:** Validated and estimated monthly meter reading stream tagged with audit flags.
- **Dependencies:** `models`, `consumer_installation`.
- **Implemented Files:** `modules/module_1_metering_billing/meter_readings/{plausibility,estimator,manager,repository}.py`.

---

### Module 4: `net_metering` (Capacity Cap, Net Energy & Banking Engine)
- **Primary Owner:** Dinesh Babu R S
- **Integration Partner:** Edwin Sam Liju
- **Responsibilities:**
  - Enforces `BR-05`: Checks if solar capacity exceeds sanctioned load; caps export at 100% of import and logs excess as `FORFEITED`.
  - Computes monthly net energy (`BR-01`): $\text{Net} = \text{Import} - \text{Effective Export}$.
  - Manages surplus banking: deposits negative net surplus into the bank balance.
  - Enforces priority bank drawdown (`BR-03`): draws banked units first before slab computation in positive-net months.
- **Inputs:** Validated meter readings from `meter_reading`, sanctioned load and solar capacity from `consumer_installation`, opening bank balance.
- **Outputs:** Net billed units, units drawn, surplus banked, closing bank balance, forfeited units.
- **Dependencies:** `models`, `consumer_installation`, `meter_reading`.
- **Implemented Files:** `modules/module_1_metering_billing/net_metering/{capacity_cap,banking,manager}.py`.

---

### Module 5: `billing` (Slab Tariffs, Fixed Charges & Electricity Duty)
- **Primary Owner:** Dinesh Babu R S
- **Integration Partner:** Edwin Sam Liju
- **Responsibilities:**
  - Evaluates fixed charges (`BR-04`): based on $\max(\text{Sanctioned Load}, \text{Solar Capacity})$.
  - Evaluates energy charges (`BR-02`): domestic progressive slabs (0-100, 101-200, 201-300, >300) and commercial flat Rs 9.00/kWh applied to net billed units.
  - Evaluates statutory electricity duty (`BR-07`): 9% domestic, 6% commercial on energy charges only.
  - Computes gross monthly bill amount.
- **Inputs:** Net billed units from `net_metering`, consumer profile from `consumer_installation`.
- **Outputs:** Breakdown of fixed charge, energy charge, electricity duty, and gross bill amount.
- **Dependencies:** `models`, `consumer_installation`, `net_metering`.
- **Implemented Files:** `modules/module_1_metering_billing/billing/{fixed_charge,tariff_slabs,electricity_duty,calculator,repository,formatter}.py`, `modules/module_1_metering_billing/engine.py`.

---

### Module 6: `annual_settlement` (March Settlement & Credit Note Management)
- **Primary Owner:** Edwin Sam Liju
- **Integration Partner:** Dinesh Babu R S
- **Responsibilities:**
  - Detects March annual billing cycle (`BR-06`).
  - Settles remaining banked energy at feed-in tariff of Rs 3.00/kWh into a non-cash Credit Note.
  - Suppresses credit note generation if March bank balance is 0.
  - Strictly resets prosumer banked balance to zero on 1 April.
  - Implements credit note carry-forward against future bills (`BR-12`).
- **Inputs:** March closing bank balance from `net_metering`, billing month.
- **Outputs:** Annual Settlement Credit Note record, updated credit balance, 1 April bank reset.
- **Dependencies:** `models`, `net_metering`.
- **Implemented Files:** `modules/module_2_settlement_subsidy/annual_settlement/{calculator,manager,repository}.py`, `modules/module_2_settlement_subsidy/credits/{manager,repository}.py`.

---

### Module 7: `subsidy` (Subsidy Calculation, Inspection & Disbursement)
- **Primary Owner:** Edwin Sam Liju
- **Integration Partner:** Dinesh Babu R S
- **Responsibilities:**
  - Evaluates central subsidy eligibility for domestic prosumers (`BR-08`).
  - Computes tiered base subsidy: first 2 kW @ Rs 30,000/kW; 3rd kW @ Rs 18,000; capped at Rs 78,000.
  - Evaluates technical inspection timeline (`BR-09`): validates $\le 90$ day window.
  - Flags applications $> 90$ days as `LAPSED`; calculates 10% penalty upon re-filing.
  - Schedules single tranche disbursement date exactly 30 days after inspection `PASS`.
- **Inputs:** Installation specifications from `consumer_installation`, technical inspection records.
- **Outputs:** Approved subsidy amount, penalty deduction, scheduled disbursement date, status.
- **Dependencies:** `models`, `consumer_installation`.
- **Implemented Files:** `modules/module_2_settlement_subsidy/subsidy/{eligibility,calculator,inspection,manager,repository}.py`.

---

### Module 8: `payment` (Late Payment Tracking & Interest Engine)
- **Primary Owner:** Edwin Sam Liju
- **Integration Partner:** Dinesh Babu R S
- **Responsibilities:**
  - Records payments against issued bills.
  - Evaluates 15-day grace period from bill date (`BR-11`).
  - Computes prorated simple interest at 1.5% per month on unpaid energy and fixed charges.
  - Strictly enforces that credit notes cannot offset late-payment interest.
- **Inputs:** Bill generation date, payment date, billed energy and fixed charges, credit note balance.
- **Outputs:** Days late, late interest accrued, net payable, credit offset applied.
- **Dependencies:** `models`, `billing`, `annual_settlement`.
- **Implemented Files:** `modules/module_2_settlement_subsidy/payments/{interest,manager,repository}.py`, `modules/module_2_settlement_subsidy/engine.py`.

---

### Module 9: `ledger_reporting` (Reports, Ledgers & Console Output)
- **Primary Owner:** Edwin Sam Liju
- **Integration Partner:** Dinesh Babu R S
- **Responsibilities:**
  - Generates the monthly consumer billing ledger showing import, export, banked units, billed units, charges, duty, and total payable.
  - Generates annual settlement credit note statements.
  - Generates subsidy disbursement schedules.
  - Formats audit logs for rejected readings, 3-month estimations, and forfeited units.
- **Inputs:** Consolidated results from all billing, settlement, and subsidy modules.
- **Outputs:** Formatted report files and command-line standard outputs.
- **Dependencies:** `models`, `billing`, `annual_settlement`, `subsidy`, `payment`.
- **Implemented Files:** `modules/module_2_settlement_subsidy/reports/{credit_note_report,subsidy_schedule_report,summary_report}.py`, `application/report_formatter.py`, `application/main.py`.

---

## 4. Shared Responsibilities

Both team members share equal responsibility for cross-cutting tasks:
1. **Architecture & Design Review:** Authoring and validating design specifications in Week 1.
2. **Integration Contract Planning:** Defining interfaces between Dinesh's metering/billing modules and Edwin's settlement/subsidy/payment modules.
3. **Test Suite Planning:** Designing the comprehensive test matrix (`docs/test-matrix.md`) with 100% rule coverage.
4. **Continuous Integration & Git Hygiene:** Maintaining atomic commits, descriptive pull request reviews, and zero code overlap.
5. **Final Viva Preparation:** Cross-rehearsing all 11 business rules, formula derivations, and live code modification scenarios.

---

## 5. Summary Ownership Matrix

| Area | Module Name | Primary Owner | Integration Partner |
|---|---|---|---|
| Foundation | `models` | Dinesh Babu R S | Edwin Sam Liju |
| Ingestion & Master | `consumer_installation` | Dinesh Babu R S | Edwin Sam Liju |
| Validation & Estimation | `meter_reading` | Dinesh Babu R S | Edwin Sam Liju |
| Net-Metering & Banking | `net_metering` | Dinesh Babu R S | Edwin Sam Liju |
| Tariff & Billing | `billing` | Dinesh Babu R S | Edwin Sam Liju |
| Annual Settlement | `annual_settlement` | Edwin Sam Liju | Dinesh Babu R S |
| Subsidy Engine | `subsidy` | Edwin Sam Liju | Dinesh Babu R S |
| Payment & Late Interest | `payment` | Edwin Sam Liju | Dinesh Babu R S |
| Reporting & Ledgers | `ledger_reporting` | Edwin Sam Liju | Dinesh Babu R S |
| Testing & QA | Test Suite (`tests/`) | Shared (Dinesh & Edwin) | Both |

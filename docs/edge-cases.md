# Edge Cases and Failure Conditions Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Reconciled Edge Case Specification (`EC-01`–`EC-16` Tested & Verified in `M1`–`M5`)  
**Scope:** Specification of edge cases, boundary conditions, and exception scenarios grounded in the official brief, implemented across `shared/`, Module 1, and Module 2 (unconfirmed policy mechanics isolated via `ps081_rules.json` / `UnresolvedRuleError`).  
**Primary Reference:** Official PS-081 Assignment Brief and `docs/business-rules.md`  

---

## 1. Edge Case Register

The following register details all edge cases explicitly stated in the PS-081 assignment brief, along with domain boundary scenarios derived directly from the system rules.

| Edge Case ID | Category | Description | Related Business Rule | Specification Status |
|---|---|---|---|---|
| **EC-01** | Billing Boundary | Net energy is exactly zero in a month | BR-01, BR-04, BR-07 | Explicitly Defined |
| **EC-02** | Billing Boundary | Banked units exactly equal net positive units | BR-03, BR-07 | Explicitly Defined / Needs Clarification |
| **EC-03** | Subsidy Boundary | Fractional capacity calculation (e.g., 2.5 kW) | BR-08 | Explicitly Defined |
| **EC-04** | Subsidy Timeline | Inspection on Day 90 vs Day 91 | BR-09 | Explicitly Defined |
| **EC-05** | Subsidy Timeline | Commissioning date on 31 March | BR-08 | Needs Clarification |
| **EC-06** | Validation Plausibility | Export exceeding 0.25 plant factor in 28-day February | BR-10 | Explicitly Defined |
| **EC-07** | Annual Settlement | March settlement when banked units are zero | BR-06 | Explicitly Defined |
| **EC-08** | Payment / Offset | Credit note larger than April bill | BR-06, BR-12 | Explicitly Defined |
| **EC-09** | Fixed Charge Override | Solar capacity exceeds sanctioned load | BR-04 | Explicitly Defined |
| **EC-10** | Capacity Capping | Solar capacity $>$ load and Export $>$ Import | BR-05 | Explicitly Defined |
| **EC-11** | Payment Grace Period | Payment received exactly on Day 15 vs Day 16 | BR-11 | Explicitly Defined |
| **EC-12** | Payment Offset | Attempting to use credit note to offset late interest | BR-11 | Explicitly Defined |
| **EC-13** | Validation Fallback | Implausible reading with fewer than 3 historical months | BR-10 | Needs Clarification |
| **EC-14** | Subsidy Eligibility | Commercial consumer applying for solar subsidy | BR-08 | Explicitly Defined |
| **EC-15** | Data Integrity | Negative meter reading or non-numeric consumption | BR-10 | Explicitly Defined |
| **EC-16** | Data Integrity | Duplicate meter reading for same consumer & month | BR-10 | Needs Clarification |

---

## 2. Detailed Edge Case Analysis

### [EC-01] Net Exactly Zero in a Month
- **Description:** A consumer's monthly import exactly equals effective solar export ($\text{Import} = \text{Export}$, hence $\text{Net} = 0$).
- **Related Business Rule:** BR-01, BR-04, BR-07
- **Expected System Behavior:**
  - Net units $= 0.0$.
  - Bank balance is untouched (no units added, no units drawn).
  - Net billed units $= 0.0$.
  - Energy charge $= \text{Rs } 0.00$.
  - Electricity duty on zero energy $= \text{Rs } 0.00$.
  - Total monthly bill equals the fixed charge plus zero duty ($\text{Bill} = \text{Fixed Charge}$).
- **Specification Status:** **Explicitly Defined** in the assignment brief: *"Net exactly zero in a month - bill equals fixed charge plus zero duty."*

---

### [EC-02] Banked Units Exactly Equal to Net Positive Units
- **Description:** In a positive-net month, the consumer's available banked energy balance is identical to the net positive consumption ($\text{Bank Balance} = \text{Net}$).
- **Related Business Rule:** BR-03, BR-07
- **Expected System Behavior:**
  - Units drawn from bank $= \text{Net}$.
  - Closing bank balance becomes $0.0$.
  - Net billed units for energy charges $= 0.0$.
  - Energy charge billed to consumer $= \text{Rs } 0.00$.
  - Duty base handling: As stated in the brief, the slab base is non-zero for duty. Therefore, the statutory duty (9% domestic) is assessed on the base energy charge that would have been payable prior to bank drawdown, even though billed energy charge is zero.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"Banked units exactly equal to net positive units - billed units zero but slab base nonzero for duty."* (Calculation mechanics marked for team alignment).

---

### [EC-03] Fractional Solar Capacity Subsidy (e.g., 2.5 kW Installation)
- **Description:** A domestic installation with non-integer capacity falling into the intermediate tier between 2 kW and 3 kW.
- **Related Business Rule:** BR-08
- **Expected System Behavior:**
  - First 2.0 kW is subsidized at Rs 30,000 per kW: $2.0 \times 30,000 = \text{Rs } 60,000$.
  - Remaining 0.5 kW is subsidized at Rs 18,000 per kW: $0.5 \times 18,000 = \text{Rs } 9,000$.
  - Total base subsidy: $60,000 + 9,000 = \text{Rs } 69,000$.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"Installation of 2.5 kW - subsidy for 2 kW at Rs 30,000 plus 0.5 kW at Rs 18,000 per kW."*

---

### [EC-04] Subsidy Inspection Window: Day 90 vs Day 91
- **Description:** Technical inspection occurs at the extreme boundary of the 90-day post-commissioning deadline ($\Delta D = T_{\text{insp}} - T_{\text{comm}}$).
- **Related Business Rule:** BR-09
- **Expected System Behavior:**
  - If $\Delta D = 90$ days: Inspection is considered timely (`ALLOWED`). Full subsidy approved; disbursement scheduled for Day $90 + 30 = \text{Day } 120$.
  - If $\Delta D = 91$ days: Application is flagged as `LAPSED`. Upon re-filing and `PASS`, a 10% penalty reduction is enforced ($\text{Final Subsidy} = 0.90 \times \text{Base Subsidy}$).
- **Specification Status:** **Explicitly Defined** in assignment brief: *"Inspection on day 90 after commissioning (allowed) vs day 91 (lapsed)."*

---

### [EC-05] Commissioning Date on 31 March
- **Description:** Solar installation commissioned on 31 March, the final day of the prior financial year, whereas the current subsidy scheme applies to systems commissioned "on or after 1 April."
- **Related Business Rule:** BR-08
- **Expected System Behavior:**
  - The current central subsidy formula ($30\text{k}/18\text{k}/\text{cap } 78\text{k}$) does not apply.
  - The system must apply the subsidy rate of the prior year.
- **Specification Status:** **Needs Clarification**. The brief notes: *"Commissioning date 31 March - subsidy rate of the prior year applies"*, but does not state what the prior year rate or formula was. This is recorded in the open questions log.

---

### [EC-06] Solar Export Plausibility Check in a 28-day February
- **Description:** Enforcing the 0.25 plant capacity factor check during February, which contains only 28 calendar days (non-leap year).
- **Related Business Rule:** BR-10
- **Expected System Behavior:**
  - The plausibility threshold must evaluate using exactly 28 days ($D = 28$):
    $$\text{Max Plausible Export} = \text{Capacity (kWp)} \times 24 \times 28 \times 0.25 = \text{kWp} \times 168$$
  - In a 31-day month, the threshold is $\text{kWp} \times 186$.
  - If reported export $> \text{kWp} \times 168$ in February, the reading must be rejected as `REJECTED_IMPLAUSIBLE` and replaced with the 3-month rolling average.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"Export exceeding plant-factor plausibility check in a 28-day February."*

---

### [EC-07] March Annual Settlement When Banked Units Are Zero
- **Description:** In the annual settlement month (March), a prosumer has exhausted all banked units during winter months, leaving a bank balance of 0 kWh.
- **Related Business Rule:** BR-06
- **Expected System Behavior:**
  - The system calculates settlement value: $0 \times \text{Rs } 3.00 = \text{Rs } 0.00$.
  - No credit note is generated or printed.
  - Bank balance resets to 0 on 1 April as normal.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"March settlement when banked units are zero - no credit note printed."*

---

### [EC-08] Settlement Credit Note Exceeds Subsequent April Bill
- **Description:** A prosumer generates a large March credit note (e.g. Rs 4,500), but their April electricity bill is lower (e.g. Rs 1,200).
- **Related Business Rule:** BR-06, BR-12
- **Expected System Behavior:**
  - April bill is fully offset: net payable becomes Rs 0.00.
  - The unutilized remainder ($4,500 - 1,200 = \text{Rs } 3,300$) is carried forward to offset the May bill (and subsequent months until exhausted).
  - Under no circumstances is the surplus refunded as cash.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"Credit note larger than the April bill - carry forward the remainder."*

---

### [EC-09] Solar Capacity Exceeds Sanctioned Load (Fixed Charge Override)
- **Description:** A prosumer installs a 5 kWp solar array on a connection with only a 3 kW sanctioned load ($C = 5 > L = 3$).
- **Related Business Rule:** BR-04
- **Expected System Behavior:**
  - The billing engine overrides the sanctioned load base.
  - Fixed charge is assessed on the 5 kWp solar capacity instead of 3 kW.
  - Domestic: $5 \times \text{Rs } 50 = \text{Rs } 250$ (instead of $3 \times 50 = 150$).
  - Commercial: $5 \times \text{Rs } 150 = \text{Rs } 750$ (instead of $3 \times 150 = 450$).
- **Specification Status:** **Explicitly Defined** in assignment brief: *"a prosumer whose solar capacity exceeds sanctioned load is billed fixed charge on solar capacity instead."*

---

### [EC-10] Solar Capacity Exceeds Sanctioned Load and Monthly Export Exceeds Import
- **Description:** A prosumer with $C > L$ exports 400 kWh to the grid in a month where they imported only 250 kWh.
- **Related Business Rule:** BR-05
- **Expected System Behavior:**
  - Capacity cap is triggered: export is capped at 100% of import ($250\text{ kWh}$).
  - Excess export ($400 - 250 = 150\text{ kWh}$) is forfeited and printed as `FORFEITED`.
  - Effective export $= 250\text{ kWh}$.
  - Net units $= 250 - 250 = 0\text{ kWh}$.
  - Bank balance receives 0 units.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"solar capacity above 100 percent of sanctioned load means export above 100 percent of import in any month is not banked (forfeited and printed as FORFEITED)."*

---

### [EC-11] Payment Grace Period: Day 15 vs Day 16
- **Description:** Bill is issued on 1st of the month (due date 16th, which is Day 15 after bill date).
- **Related Business Rule:** BR-11
- **Expected System Behavior:**
  - Payment on or before Day 15: On-time; late days $= 0$; late interest $= \text{Rs } 0.00$.
  - Payment on Day 16 (1 day late): Accrues simple interest on $(\text{Energy Charge} + \text{Fixed Charge})$ for 1 day at 1.5%/month prorated by days.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"bills unpaid 15 days after the bill date accrue 1.5 percent per month simple interest on the energy and fixed charges, prorated by days."*

---

### [EC-12] Attempting to Offset Late Payment Interest with Credit Notes
- **Description:** A consumer has an active credit note balance of Rs 1,000, and incurs a bill with Rs 500 regular charges and Rs 50 late payment interest.
- **Related Business Rule:** BR-11
- **Expected System Behavior:**
  - Credit note offsets the Rs 500 regular charges.
  - Credit note is **prohibited** from offsetting the Rs 50 late interest.
  - Consumer must make a direct payment of Rs 50.
  - Credit note balance becomes Rs 500.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"credit notes cannot be used to offset late-payment interest."*

---

### [EC-13] Implausible Reading When Fewer Than 3 Accepted Historical Months Exist
- **Description:** A new connection has an implausible meter reading in Month 1, Month 2, or Month 3, meaning 3 prior accepted months are not available.
- **Related Business Rule:** BR-10
- **Expected System Behavior:**
  - The assignment states estimation is the average of the last 3 accepted months, but does not define behavior for early connections.
- **Specification Status:** **Needs Clarification**. Fallback proposal: If 1 or 2 accepted months exist, average available months; if 0 exist, use sanctioned load base or reject with error flag.

---

### [EC-14] Commercial Consumer Applying for Solar Subsidy
- **Description:** A commercial consumer installs rooftop solar and submits an inspection report seeking subsidy disbursement.
- **Related Business Rule:** BR-08
- **Expected System Behavior:**
  - The engine evaluates category = `commercial`.
  - Base subsidy is set to Rs 0.00.
  - Subsidy status is marked as `INELIGIBLE_COMMERCIAL`.
  - No disbursement is scheduled.
- **Specification Status:** **Explicitly Defined** in assignment brief: *"commercial gets no subsidy."*

---

### [EC-15] Data Sanity: Negative Meter Readings or Non-Numeric Inputs
- **Description:** An input meter reading file contains negative numbers (e.g. import = -50 kWh) or non-numeric corrupted text.
- **Related Business Rule:** BR-10
- **Expected System Behavior:**
  - The ingestion validator flags the record as invalid during initial parse.
  - The corrupted record is rejected and logged in the error audit log without crashing the batch run.
- **Specification Status:** **Explicitly Defined** under input validation requirements.

---

### [EC-16] Duplicate Meter Reading for Same Consumer and Month
- **Description:** Input command files supply two different meter readings for the same consumer in the same billing cycle (e.g. two entries for Consumer C101 in 2026-06).
- **Related Business Rule:** BR-10
- **Expected System Behavior:**
  - Ingestion validator detects key collision (`consumer_id` + `billing_month`).
  - System flags record as duplicate error and logs the collision.
- **Specification Status:** **Needs Clarification** (whether the system should reject both, take the latest, or raise a fatal batch exception).

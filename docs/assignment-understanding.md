# Assignment Understanding — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081  
**Project Name:** Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Domain:** Energy – Rooftop Solar  
**Difficulty:** Medium-High  
**Phase:** Requirements Analysis Baseline *(Reconciled Across `M1`–`M6` Implementation & Verification)*  
**Target Organization / System:** Back-end engine for an Electricity Distribution Company (DISCOM)  
**Interface Type:** Command-file driven; strictly no User Interface (UI)  
**Primary Source of Truth:** Official PS-081 Assignment Brief (`Capstone Project Assignment – Team CS-050 – PS-081_ Rooftop Solar Net-Metering and Subsidy Settlement Engine.pdf`)

---

## 1. Problem Statement

Electricity Distribution Companies (DISCOMs) increasingly interface with "prosumers" (consumers who both consume grid electricity and produce electricity via rooftop solar photovoltaic installations). Managing billing for prosumers requires handling bidirectional energy flows (import from the grid and export to the grid), calculating net energy usage under progressive domestic slab tariffs or flat commercial tariffs, maintaining an energy bank for surplus exported units across billing cycles, executing annual settlements at a designated feed-in rate, calculating central government capital subsidies with strict commissioning and inspection criteria, and recording consumer ledgers and payment histories.

The purpose of **PS-081** is to design and develop a robust, deterministic, command-file driven back-end engine that automates these operations according to regulatory billing rules without a graphical user interface.

---

## 2. Project Objectives

1. **Automate Prosumer Registration:** Register consumers (domestic and commercial) with sanctioned load details and solar installations with peak capacity (kWp) and commissioning records.
2. **Bidirectional Meter Reading Ingestion:** Ingest monthly bidirectional meter readings (import kWh and export kWh) and perform physical plausibility validation against plant capacity factors.
3. **Net-Metering & Slab Tariff Billing:** Accurately compute monthly net billing by applying banked unit drawdowns before progressive slab tariffs (for domestic) or flat rates (for commercial), calculating sanctioned load / capacity-based fixed charges, applying statutory electricity duty, and enforcing solar capacity caps.
4. **Energy Banking and Annual Settlement:** Maintain month-to-month banked unit carry-forward within each financial settlement year (April to March), execute March annual settlements at the official feed-in rate of Rs 3.00/kWh, issue non-cash credit notes, and reset banking balances to zero on 1 April.
5. **Subsidy Calculation and Disbursement Tracking:** Determine central subsidy amounts based on tiered kWp thresholds, validate inspection timeliness within 90 days, apply lapse penalties upon re-filing, and generate 30-day post-inspection disbursement schedules.
6. **Consumer Ledger & Audit Reporting:** Generate complete, verifiable monthly consumer ledgers showing gross import, export, banked units, billed units, charges, duty, and net payable amounts.

---

## 3. Required Features

As specified in the official PS-081 assignment brief:

1. **Consumer & Solar Installation Registration:**
   - Register consumers with consumer category (`domestic` or `commercial`), sanctioned load in kW, and connection date.
   - Register solar rooftop installations linked to consumers, recording solar capacity in kWp, commissioning date, and subsidy eligibility.

2. **Bidirectional Meter Reading Ingestion & Validation:**
   - Ingest monthly meter readings containing import kWh and export kWh.
   - Enforce meter reading plausibility check based on solar capacity, calendar days in the month, and a 0.25 plant capacity factor.
   - Estimate consumption/export for rejected implausible readings based on the average of the last 3 accepted months.

3. **Monthly Net Billing Engine:**
   - Compute net units: $\text{net} = \text{import} - \text{export}$.
   - Manage surplus energy banking and carry-forward within the settlement year (April to March).
   - Draw from banked units in positive-net months prior to calculating slab tariffs.
   - Calculate domestic energy charges across four progressive slabs (0–100, 101–200, 201–300, >300 kWh).
   - Calculate commercial energy charges at a flat rate of Rs 9.00/kWh.
   - Calculate monthly fixed charges based on sanctioned load kW (Rs 50/kW for domestic, Rs 150/kW for commercial), or on solar capacity kWp if solar capacity exceeds sanctioned load.
   - Enforce capacity cap: If solar capacity exceeds 100% of sanctioned load, monthly export exceeding 100% of monthly import is forfeited and logged as `FORFEITED`.
   - Calculate statutory electricity duty (9% for domestic, 6% for commercial on energy charges only).

4. **Annual Banked Energy Settlement:**
   - In the billing month of March, calculate settlement for all remaining banked units at the feed-in tariff of Rs 3.00/kWh.
   - Issue an annual settlement credit note adjustable exclusively against future electricity bills (strictly non-cash).
   - Reset the banked units balance to 0 on 1 April.
   - Carry forward unexhausted credit note balances if the credit note exceeds subsequent bill amounts.

5. **Subsidy Computation and Disbursement Engine:**
   - Compute central subsidy for eligible domestic installations commissioned on or after 1 April:
     - First 2 kW: Rs 30,000 per kW.
     - Third kW (2 to 3 kW): Rs 18,000 per kW.
     - Maximum cap: Rs 78,000 for 3 kW and above.
   - Commercial installations receive Rs 0 subsidy.
   - Enforce inspection timeline: Technical inspection must occur within 90 days of commissioning.
   - If inspection occurs on day 91 or later, the application lapses; when re-filed, subsidy is penalized by 10%.
   - Schedule disbursement in a single tranche exactly 30 days after inspection `PASS`.

6. **Consumer Ledger & Credit Note Reporting:**
   - Output detailed monthly consumer ledger showing imported units, exported units, banked units (drawn/added/balance), billed units, energy charges, fixed charges, electricity duty, total bill amount, and payment status.
   - Output annual settlement credit note and subsidy disbursement schedules.

---

## 4. Input Data

The system is command-file driven. The input data comprises:

1. **Consumer Registration Records:**
   - Consumer Identifier (unique)
   - Consumer Name
   - Category (`domestic` | `commercial`)
   - Sanctioned Load (in kW)
   - Connection Date (YYYY-MM-DD)

2. **Solar Installation Records:**
   - Installation Identifier (unique)
   - Consumer Identifier (foreign key)
   - Solar Plant Capacity (in kWp)
   - Commissioning Date (YYYY-MM-DD)
   - Subsidy Eligibility Flag (Boolean / Status)

3. **Monthly Bidirectional Meter Reading Records:**
   - Consumer Identifier
   - Billing Month and Year (e.g., `YYYY-MM`)
   - Total Grid Import (in kWh)
   - Total Solar Export (in kWh)
   - Reading Date / Timestamp

4. **Technical Inspection Records (for Subsidy):**
   - Installation Identifier / Consumer Identifier
   - Inspection Date (YYYY-MM-DD)
   - Inspection Outcome (`PASS` | `FAIL`)
   - Re-filing Flag / Status (if lapsed after 90 days)

5. **Payment Records (for Late Interest & Credit Adjustment):**
   - Consumer Identifier
   - Bill Identifier / Billing Month
   - Payment Date (YYYY-MM-DD)
   - Amount Paid
   - Due Date (derived as Bill Date + 15 days)

---

## 5. Expected Output

1. **Monthly Consumer Ledger:**
   - Detailed per-consumer line items for each month:
     - Month & Year
     - Gross Import kWh, Gross Export kWh
     - Forfeited Units kWh (if capacity cap breached)
     - Net Units kWh
     - Banked Units Drawn kWh, Banked Units Added kWh, Closing Bank Balance kWh
     - Net Billed Units kWh
     - Energy Charge (Rs), Fixed Charge (Rs), Electricity Duty (Rs)
     - Total Monthly Bill Amount (Rs)
     - Credit Note Offset Applied (Rs)
     - Net Payable (Rs)

2. **Annual Settlement Credit Note (Issued in March):**
   - Consumer Identifier
   - Settlement Period (April – March)
   - Total Accumulated Banked Units Settled (kWh)
   - Applicable Feed-in Tariff Rate (Rs 3.00/kWh)
   - Total Credit Note Amount Generated (Rs)
   - Reset Confirmation (Bank balance reset to 0 effective 1 April)
   - Non-cash advisory notice

3. **Subsidy Disbursement Schedule:**
   - Consumer Identifier & Installation Identifier
   - System Capacity (kWp)
   - Base Subsidy Computed (Rs)
   - Commissioning Date, Inspection Date, Days Elapsed
   - Status (`APPROVED`, `LAPSED`, `RE-FILED WITH PENALTY`, `REJECTED`)
   - Penalty Deducted (Rs) (if re-filed after lapse)
   - Final Subsidy Payable (Rs)
   - Scheduled Disbursement Date (Inspection Date + 30 days)

4. **Plausibility & Error Logs:**
   - Log of rejected implausible meter readings (failing the 0.25 capacity factor check).
   - Log of estimation events showing the 3-month historical average applied.
   - Log of forfeited energy units when solar capacity exceeds sanctioned load.

---

## 6. Business Rules Summary

The official assignment specifies 11 numbered core business rules (registered as BR-01 through BR-11):

- **BR-01 (Net Units & Carry-Forward):** $\text{net} = \text{import} - \text{export}$. Positive net is billed; negative net (surplus) is added to bank. Bank carries forward month-to-month within April–March.
- **BR-02 (Tariff Slabs):** Domestic net billed units: 0–100 kWh @ Rs 4.00; 101–200 @ Rs 5.50; 201–300 @ Rs 7.00; >300 @ Rs 8.00. Commercial: flat Rs 9.00/kWh. Slabs apply to net units, not gross import.
- **BR-03 (Banked Unit Drawdown):** In positive-net months, banked units are drawn first to reduce billed units before slabs are computed. Capped at month's net positive units.
- **BR-04 (Fixed Charges):** Rs 50/kW/month (domestic), Rs 150/kW/month (commercial). If solar capacity (kWp) > sanctioned load (kW), fixed charge is billed on solar capacity instead.
- **BR-05 (Capacity Cap & Forfeiture):** If solar capacity > 100% of sanctioned load, monthly export exceeding 100% of import is forfeited and logged as `FORFEITED`. Exports up to 100% of import bank normally.
- **BR-06 (Annual Settlement):** In March, remaining banked units are settled at Rs 3.00/kWh feed-in tariff as a non-cash credit note. Bank balance resets to zero on 1 April.
- **BR-07 (Electricity Duty):** 9% of energy charges for domestic, 6% for commercial. Charged on energy charge only (not on fixed charge). Minimum bill = fixed charge + duty on zero energy.
- **BR-08 (Subsidy Rates):** Domestic installations on/after 1 April: Rs 30,000/kW for first 2 kW; Rs 18,000 for 3rd kW; Rs 78,000 cap for $\ge 3\text{ kW}$. Commercial gets no subsidy.
- **BR-09 (Subsidy Inspection & Lapse):** Released in one tranche 30 days post-inspection PASS. Inspection must occur $\le 90$ days of commissioning; otherwise application lapses and re-filing penalizes subsidy by 10%.
- **BR-10 (Meter Reading Validation):** If export exceeds $\text{kWp} \times 24 \times \text{days} \times 0.25$, reading is REJECTED as implausible. Month is estimated as the average of the last 3 accepted months.
- **BR-11 (Late Payment Interest):** Bills unpaid 15 days after bill date accrue 1.5% per month simple interest on energy + fixed charges, prorated by days. Credit notes cannot offset late-payment interest.

*(Full specifications for BR-01 to BR-11 are documented in `docs/business-rules.md`)*.

---

## 7. Calculation Rules and Formulas

### A. Net Energy Calculation
$$\text{Gross Net} = \text{Import} - \text{Export}$$

If $\text{Solar Capacity} > \text{Sanctioned Load}$:
$$\text{Max Allowed Export} = \text{Import}$$
$$\text{Forfeited Units} = \max(0, \text{Export} - \text{Import})$$
$$\text{Effective Export} = \min(\text{Export}, \text{Import})$$
$$\text{Net} = \text{Import} - \text{Effective Export}$$

### B. Energy Banking Drawdown & Addition
- **If $\text{Net} > 0$ (Positive-Net Month):**
  $$\text{Units Drawn} = \min(\text{Bank Balance}_{\text{prev}}, \text{Net})$$
  $$\text{Bank Balance}_{\text{curr}} = \text{Bank Balance}_{\text{prev}} - \text{Units Drawn}$$
  $$\text{Net Billed Units} = \text{Net} - \text{Units Drawn}$$
- **If $\text{Net} \le 0$ (Surplus Month):**
  $$\text{Units Drawn} = 0$$
  $$\text{Surplus Added} = |\text{Net}|$$
  $$\text{Bank Balance}_{\text{curr}} = \text{Bank Balance}_{\text{prev}} + \text{Surplus Added}$$
  $$\text{Net Billed Units} = 0$$

### C. Domestic Energy Charges (Progressive Slabs on Net Billed Units)
For Net Billed Units $U$:
- Slab 1 ($0 \le U \le 100$): $U_1 \times \text{Rs } 4.00$
- Slab 2 ($101 \le U \le 200$): $U_2 \times \text{Rs } 5.50$
- Slab 3 ($201 \le U \le 300$): $U_3 \times \text{Rs } 7.00$
- Slab 4 ($U > 300$): $U_4 \times \text{Rs } 8.00$
$$\text{Total Domestic Energy Charge} = \sum (\text{Slab Units} \times \text{Slab Rate})$$

For Commercial:
$$\text{Total Commercial Energy Charge} = U \times \text{Rs } 9.00$$

### D. Fixed Charges
$$\text{Billing Base (kW)} = \max(\text{Sanctioned Load}, \text{Solar Capacity})$$
- Domestic: $\text{Billing Base} \times \text{Rs } 50.00$
- Commercial: $\text{Billing Base} \times \text{Rs } 150.00$

### E. Electricity Duty
- Domestic: $9\% \times \text{Energy Charge}$
- Commercial: $6\% \times \text{Energy Charge}$

### F. Annual Settlement (March)
$$\text{Credit Note Amount} = \text{Bank Balance}_{\text{March}} \times \text{Rs } 3.00$$
$$\text{Bank Balance}_{\text{April 1}} = 0$$

### G. Subsidy Calculation (Domestic on/after 1 April)
For capacity $C$ (in kWp):
- If $C \le 2.0$: $\text{Subsidy} = C \times 30,000$
- If $2.0 < C < 3.0$: $\text{Subsidy} = (2.0 \times 30,000) + ((C - 2.0) \times 18,000)$
- If $C \ge 3.0$: $\text{Subsidy} = \text{Rs } 78,000$ (Cap)
- If re-filed after lapse (inspection $> 90$ days):
  $$\text{Final Subsidy} = \text{Subsidy} \times (1 - 0.10) = 0.90 \times \text{Subsidy}$$

### H. Meter Plausibility Check (Validation)
$$\text{Max Plausible Export} = \text{Capacity (kWp)} \times 24 \times \text{Days in Month} \times 0.25$$
If $\text{Export} > \text{Max Plausible Export}$, the reading is rejected and replaced by the average of the last 3 accepted months.

### I. Late Payment Interest
$$\text{Late Interest} = (\text{Energy Charge} + \text{Fixed Charge}) \times \left(\frac{1.5\%}{30}\right) \times \text{Late Days}$$
*(Subject to confirmation on whether a standard 30-day month or exact days in month is used for daily proration).*

---

## 8. Validation Requirements

1. **Category Validation:** Must be either `domestic` or `commercial`.
2. **Numeric Sanity:** Sanctioned load $> 0$, Solar capacity $> 0$, Import $\ge 0$, Export $\ge 0$.
3. **Plausibility Validation:** Monthly export must not exceed theoretical solar generation envelope ($\text{kWp} \times 24 \times \text{days} \times 0.25$).
4. **Chronology Validation:** Readings must follow month-by-month chronological sequence within the April–March settlement year.
5. **Timeline Validation:** Inspection date must be $\ge$ commissioning date. Lapse occurs if inspection date $-$ commissioning date $> 90$ days.
6. **Settlement Reset Validation:** Bank balance must strictly reset to 0 on 1 April.

---

## 9. Error-Handling Requirements

1. **Implausible Meter Readings:** Must not crash the billing run; rejected explicitly, marked as `REJECTED`, and substituted using a 3-month rolling average.
2. **Missing Historical Readings for Estimation:** If fewer than 3 historical accepted months exist when estimation is needed, record as a fallback situation (NEEDS CLARIFICATION).
3. **Lapsed Inspection Applications:** Flag application as `LAPSED`; require re-filing with an automatic 10% penalty reduction.
4. **Late Payment Interest Isolation:** Ensure system prevents application of credit notes to offset late interest.

---

## 10. Constraints and Limitations

1. **No User Interface:** Must be completely command-line / file-driven.
2. **Deterministic Outputs:** Output files must exactly match expected DISCOM outputs for sample data.
3. **Settlement Boundary:** Settlement year runs strictly from April to March.
4. **Credit Note Utilization:** Credit notes are non-refundable and non-cash; they offset future energy bills only.
5. **Team Size:** Strictly 2 members (Dinesh Babu R S and Edwin Sam Liju).

---

## 11. Required Reports or Records

1. **Monthly Consumer Billing Ledger (12 months per consumer)**
2. **Annual Settlement Credit Note (Issued in March for non-zero banked units)**
3. **Subsidy Disbursement Schedule (Tranche release dates and net amounts)**
4. **Audit and Validation Exception Log (Plausibility rejections, estimations, capacity cap forfeitures)**

---

## 12. Evaluation Requirements (From Brief)

- **Total Score:** 100 marks
  - Business-rule correctness: 40 marks
  - Domain design: 20 marks
  - Validation: 15 marks
  - Tests: 10 marks
  - Code quality: 5 marks
  - Viva: 10 marks
- **Passing Mark:** Minimum 50 marks.
- **Integrity Rule:** Code similarity $> 40\%$ with another team or inability to modify code live during viva results in immediate failure.
- **Viva Focus Areas:** Why bank drawdown precedes slab computation, how capacity cap limits banking, and individual module ownership mastery.

---

## Summary Overview

### Simple Explanation of What the Project Does
The **Rooftop Solar Net-Metering and Subsidy Settlement Engine** is a back-end software program designed for electricity distribution companies. When homeowners and commercial establishments install rooftop solar panels, electricity flows both ways: they consume power from the grid (import) and push excess solar power back into the grid (export). 

Our software reads these monthly numbers, checks whether the solar generation reported is scientifically plausible, figures out whether the consumer owes money or generated a surplus, stores surplus power in an "energy bank," applies government tariffs, issues annual credit notes for unused banked energy at the end of the financial year (March), and calculates government subsidies for new solar installations based on strict inspection timelines.

### What the System Must Do
- Register domestic and commercial consumers and solar installations.
- Validate monthly bidirectional meter readings using a 25% plant capacity factor check.
- Replace implausible readings with a 3-month rolling historical average.
- Forfeit export units that exceed import when solar capacity is greater than sanctioned load.
- Deduct banked units from positive net energy *before* applying tariff slabs.
- Compute domestic bills across 4 progressive tariff slabs and commercial bills at a flat rate.
- Bill fixed charges on sanctioned load (or on solar capacity if capacity exceeds load).
- Charge electricity duty solely on energy charges.
- Settle banked units in March at Rs 3.00/kWh as a non-cash credit note and reset banking to zero on 1 April.
- Carry forward remaining credit note amounts if larger than April bills.
- Calculate domestic solar subsidies up to 3 kW with a Rs 78,000 maximum cap.
- Penalize subsidy by 10% if inspection occurs after 90 days.
- Schedule subsidy payment exactly 30 days after inspection approval.
- Compute late payment interest at 1.5% per month prorated by days, and prohibit credit notes from offsetting interest.
- Produce clean monthly ledgers, annual credit notes, and subsidy disbursement schedules.

### What the System Must Not Do
- Must **not** provide a GUI, web frontend, or mobile application (command-file driven only).
- Must **not** apply domestic progressive slabs to gross import; slabs apply strictly to net billed units.
- Must **not** apply fixed charges to net energy; fixed charges are independent of consumption.
- Must **not** pay out March annual settlement credits in cash or direct bank transfer (credit notes only).
- Must **not** allow credit notes to offset late-payment interest.
- Must **not** grant any subsidy to commercial installations.
- Must **not** allow banking of exports above 100% of imports when solar capacity exceeds sanctioned load.
- Must **not** carry banked energy forward past 31 March into the new financial year.

### Unanswered Questions & Open Items (NEEDS CLARIFICATION)
1. **Historical Average Fallback for First 3 Months:** If an implausible reading occurs in Month 1, Month 2, or Month 3, there are not yet 3 accepted historical months. How should the DISCOM estimate these early months?
2. **Subsidy Rate Prior to 1 April:** The assignment states: *"Commissioning date 31 March - subsidy rate of the prior year applies."* What was the exact prior year subsidy formula/rate, or does prior year commissioning yield zero under the current scheme?
3. **Duty Base on Complete Bank Offset:** Edge case states: *"Banked units exactly equal to net positive units - billed units zero but slab base nonzero for duty."* Does duty apply to the energy charge that would have been payable before the bank deduction, while the consumer pays Rs 0 energy charge?
4. **Daily Proration of Late Interest:** Is the 1.5% monthly late interest prorated using exact calendar days in the billing month (e.g., 28, 30, 31) or a standard 30-day commercial month basis ($\frac{1.5\%}{30} \times \text{days}$)?
5. **Exact Input/Output File Formats:** While command-file driven, are the input files CSV, JSON, or plain text tables? (To be confirmed when Week 2 sample data is received).

# Business Rules Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Reconciled to Implemented Engines (`M1`–`M6`; unconfirmed rule hooks parameterized in `shared/config/ps081_rules.json`)  
**Source of Truth:** Official PS-081 Assignment Brief  

---

## 1. Overview of Business Rules

This document specifies all business rules governing the Rooftop Solar Net-Metering and Subsidy Settlement Engine. In accordance with the assignment brief, each rule is formally registered with a unique Rule ID (`BR-01` through `BR-11`, plus supporting rules `BR-12` and `BR-13` derived directly from official edge cases).

---

## 2. Rule Registry

### Category A: Consumer and Installation Rules

#### [BR-04] Fixed Charge and Capacity Billing Rule
- **Rule ID:** BR-04
- **Rule Name:** Fixed Charge Determination and Solar Capacity Override
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 4
- **Category:** Consumer and Installation / Monthly Billing
- **Related Module:** `consumer_installation` & `billing`
- **Description:** A monthly fixed charge is levied on all consumers regardless of their energy consumption or net balance. The base for calculation is normally the sanctioned load in kW. However, if a prosumer installs solar capacity exceeding their sanctioned load, the fixed charge is calculated on the solar capacity instead.
- **Required Input:**
  - Consumer Category (`domestic` | `commercial`)
  - Sanctioned Load ($L$, in kW)
  - Solar Installation Capacity ($C$, in kWp)
- **Expected Behavior:**
  1. Determine effective billing capacity: $K = \max(L, C)$.
  2. If Category is `domestic`: $\text{Fixed Charge} = K \times \text{Rs } 50.00$.
  3. If Category is `commercial`: $\text{Fixed Charge} = K \times \text{Rs } 150.00$.
- **Expected Output:** Monthly fixed charge amount in Rupees (Rs).
- **Validation / Exception Conditions:**
  - $L$ must be $> 0$.
  - If $C$ is absent or not installed, $K = L$.

---

### Category B: Meter Reading & Validation Rules

#### [BR-10] Meter Reading Plausibility Validation and Historical Estimation Rule
- **Rule ID:** BR-10
- **Rule Name:** Solar Generation Plausibility Check and 3-Month Average Estimation
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 10 & Edge Cases
- **Category:** Meter Reading & Data Validation
- **Related Module:** `meter_reading`
- **Description:** A physical plausibility check is enforced on all submitted solar export readings. If reported export exceeds the theoretical generation envelope calculated using a 0.25 (25%) plant capacity factor, the reading is rejected as implausible, and the month's figures are estimated using the average of the last 3 accepted months.
- **Required Input:**
  - Solar Plant Capacity ($C$, in kWp)
  - Calendar Days in Billing Month ($D$, e.g., 28 in February non-leap, 30, or 31)
  - Reported Monthly Export ($E_{\text{reported}}$, in kWh)
  - Historical Accepted Monthly Readings for the consumer
- **Expected Behavior:**
  1. Calculate generation threshold:
     $$\text{Max Allowed Export} = C \times 24 \times D \times 0.25$$
  2. If $E_{\text{reported}} \le \text{Max Allowed Export}$:
     - Mark reading status as `ACCEPTED`.
     - Use reported import and export values.
  3. If $E_{\text{reported}} > \text{Max Allowed Export}$:
     - Mark reading status as `REJECTED_IMPLAUSIBLE`.
     - Retrieve the last 3 consecutive accepted monthly readings.
     - Estimate current month's import = average of last 3 accepted months' imports.
     - Estimate current month's export = average of last 3 accepted months' exports.
     - Flag record as `ESTIMATED`.
- **Expected Output:** Validated or estimated monthly import and export readings with diagnostic flags.
- **Validation / Exception Conditions:**
  - Leap year February has 29 days; standard February has 28 days.
  - *Exception / Open Question:* If fewer than 3 historical accepted months exist (e.g., month 1, 2, or 3 of a new connection), a documented fallback strategy is required.

---

### Category C: Net-Metering & Capacity Cap Rules

#### [BR-01] Net Units Calculation and Bank Carry-Forward Rule
- **Rule ID:** BR-01
- **Rule Name:** Monthly Netting, Surplus Banking, and Settlement Year Carry-Forward
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 1
- **Category:** Net-Metering
- **Related Module:** `net_metering`
- **Description:** Determines the net energy flow for the month. Positive net energy is passed to the billing engine. Negative net energy represents surplus export that is deposited into the consumer's energy bank and carried forward month-to-month across the settlement year (1 April to 31 March).
- **Required Input:**
  - Monthly Validated Import ($I$, in kWh)
  - Monthly Validated Export ($E$, in kWh, after capacity cap if applicable)
  - Opening Bank Balance from previous month ($B_{\text{prev}}$, in kWh)
- **Expected Behavior:**
  1. Calculate gross net: $\text{Net} = I - E$.
  2. If $\text{Net} > 0$: Net positive units to be billed after bank drawdown.
  3. If $\text{Net} < 0$: Surplus units $= |\text{Net}|$.
     - Add surplus to bank: $B_{\text{curr}} = B_{\text{prev}} + |\text{Net}|$.
     - Net billed units before bank drawdown $= 0$.
  4. If $\text{Net} == 0$: Neither surplus added nor bank drawn.
- **Expected Output:** Net units for billing consideration, surplus banked, closing bank balance.
- **Validation / Exception Conditions:**
  - Bank carry-forward is restricted strictly within the financial settlement year (April to March). Reset occurs on 1 April (see BR-06).

#### [BR-05] Solar Capacity Cap and Export Forfeiture Rule
- **Rule ID:** BR-05
- **Rule Name:** Sanctioned Load Capacity Cap and Excess Export Forfeiture
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 5
- **Category:** Net-Metering
- **Related Module:** `net_metering`
- **Description:** If a consumer's solar capacity exceeds 100% of their sanctioned load ($C > L$), they are not allowed to bank unlimited energy. Any export in a month exceeding 100% of that month's import is forfeited and cannot be banked.
- **Required Input:**
  - Solar Capacity ($C$, in kWp)
  - Sanctioned Load ($L$, in kW)
  - Monthly Validated Import ($I$, in kWh)
  - Monthly Validated Export ($E$, in kWh)
- **Expected Behavior:**
  1. Check condition: Is $C > L$?
  2. If $C \le L$:
     - No capacity cap restriction applies.
     - Entire export $E$ is eligible for netting and banking.
     - Forfeited units $= 0$.
  3. If $C > L$:
     - Capped export limit $= I$ (100% of import).
     - If $E > I$:
       $$\text{Forfeited Units} = E - I$$
       $$\text{Effective Export} = I$$
       - Log and print forfeited units explicitly as `FORFEITED`.
       - Because $\text{Effective Export} = I$, $\text{Net} = I - I = 0$.
       - No excess units are added to the bank.
     - If $E \le I$:
       $$\text{Effective Export} = E$$
       $$\text{Forfeited Units} = 0$$
- **Expected Output:** Effective Export for netting, Forfeited Units logged.
- **Validation / Exception Conditions:**
  - Forfeited units must never be added to bank balance or paid in cash.

#### [BR-03] Banked Unit Consumption Order Rule
- **Rule ID:** BR-03
- **Rule Name:** Priority Bank Drawdown Prior to Tariff Slab Calculation
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 3 & Final Expectation
- **Category:** Net-Metering / Billing
- **Related Module:** `net_metering` & `billing`
- **Description:** In any month where net energy is positive ($\text{Net} > 0$), banked units from previous months must be drawn first to offset the positive net units *before* progressive tariff slabs are evaluated. Drawdown is capped at the month's net positive units.
- **Required Input:**
  - Net Positive Units ($\text{Net}$, in kWh)
  - Available Opening Bank Balance ($B_{\text{prev}}$, in kWh)
- **Expected Behavior:**
  1. Calculate units drawn from bank:
     $$\text{Units Drawn} = \min(B_{\text{prev}}, \text{Net})$$
  2. Calculate remaining net billed units for tariff application:
     $$\text{Net Billed Units} = \text{Net} - \text{Units Drawn}$$
  3. Update closing bank balance:
     $$B_{\text{curr}} = B_{\text{prev}} - \text{Units Drawn}$$
- **Expected Output:** Net Billed Units (passed to slab engine), Units Drawn, Remaining Bank Balance.
- **Validation / Exception Conditions:**
  - Bank balance cannot become negative ($B_{\text{curr}} \ge 0$).
  - Drawdown cannot exceed the month's net positive units.

---

### Category D: Monthly Billing Rules

#### [BR-02] Energy Tariff Slabs Rule
- **Rule ID:** BR-02
- **Rule Name:** Progressive Domestic Slabs and Flat Commercial Energy Charges
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 2
- **Category:** Monthly Billing
- **Related Module:** `billing`
- **Description:** Computes the energy charge component of the monthly bill based on the net billed units (after bank drawdown). Progressive slabs apply to domestic consumers; a flat tariff applies to commercial consumers.
- **Required Input:**
  - Consumer Category (`domestic` | `commercial`)
  - Net Billed Units ($U$, in kWh)
- **Expected Behavior:**
  1. If Category is `commercial`:
     $$\text{Energy Charge} = U \times \text{Rs } 9.00$$
  2. If Category is `domestic`:
     Apply progressive telescopic slabs:
     - Slab 1 (0 to 100 kWh): Charged @ Rs 4.00/kWh
     - Slab 2 (101 to 200 kWh): Charged @ Rs 5.50/kWh
     - Slab 3 (201 to 300 kWh): Charged @ Rs 7.00/kWh
     - Slab 4 (Above 300 kWh): Charged @ Rs 8.00/kWh
- **Expected Output:** Total energy charge in Rupees (Rs).
- **Validation / Exception Conditions:**
  - Slabs are applied to net billed units, *never* to gross import.
  - If $U == 0$, energy charge $= \text{Rs } 0.00$.

#### [BR-07] Statutory Electricity Duty Rule
- **Rule ID:** BR-07
- **Rule Name:** Electricity Duty Calculation on Energy Charges
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 7 & Edge Cases
- **Category:** Monthly Billing
- **Related Module:** `billing`
- **Description:** A percentage-based statutory electricity duty is levied on energy charges only. Duty is not levied on fixed charges. A minimum bill comprises the fixed charge plus duty on zero energy.
- **Required Input:**
  - Consumer Category (`domestic` | `commercial`)
  - Energy Charge Amount ($\text{EC}$, in Rs)
  - Pre-drawdown Energy Base (for specific edge cases)
- **Expected Behavior:**
  - Standard calculation:
    - Domestic: $\text{Duty} = \text{EC} \times 0.09$ (9%)
    - Commercial: $\text{Duty} = \text{EC} \times 0.06$ (6%)
  - If energy charge is Rs 0.00 (e.g. net is exactly zero): Duty is Rs 0.00.
  - Total monthly bill before credit note adjustment:
    $$\text{Total Bill} = \text{Fixed Charge} + \text{EC} + \text{Duty}$$
- **Expected Output:** Electricity duty amount in Rupees (Rs), Total Bill Amount in Rupees (Rs).
- **Validation / Exception Conditions:**
  - Edge Case (EC-02): When banked units exactly equal net positive units, billed units become 0, but the slab base for duty is nonzero (refer to Section 4 Open Questions / Clarifications).

---

### Category E: Annual Settlement Rules

#### [BR-06] March Annual Settlement and Feed-in Tariff Credit Note Rule
- **Rule ID:** BR-06
- **Rule Name:** Annual Banked Energy Settlement and Financial Year Reset
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 6 & Edge Cases
- **Category:** Annual Settlement
- **Related Module:** `annual_settlement`
- **Description:** In the final month of the settlement year (March), any remaining banked units are settled at the official feed-in tariff rate of Rs 3.00/kWh. This produces a non-cash credit note that can only be adjusted against future electricity bills. On 1 April, the banked units balance is strictly reset to zero.
- **Required Input:**
  - Billing Month (`March` / Month 12 of settlement year)
  - Closing Bank Balance in March ($B_{\text{March}}$, in kWh)
- **Expected Behavior:**
  1. Check if $B_{\text{March}} > 0$:
     - Compute credit note value:
       $$\text{Credit Note Amount} = B_{\text{March}} \times \text{Rs } 3.00$$
     - Issue and print official Annual Settlement Credit Note.
  2. If $B_{\text{March}} == 0$:
     - No credit note is generated or printed (as specified in Edge Cases).
  3. Effective 1 April:
     $$\text{Bank Balance}_{\text{April 1}} = 0$$
- **Expected Output:** Settlement Credit Note, opening bank balance of 0 for next year.
- **Validation / Exception Conditions:**
  - Credit note can *never* be disbursed as cash or direct bank transfer.
  - Credit note is strictly applied to future bills.

#### [BR-12] Credit Note Carry-Forward Rule (Derived from Official Edge Case)
- **Rule ID:** BR-12
- **Rule Name:** Credit Note Adjustment and Remainder Carry-Forward
- **Source Reference:** PS-081 Brief, Edge Cases ("Credit note larger than the April bill - carry forward the remainder")
- **Category:** Annual Settlement / Payment
- **Related Module:** `annual_settlement` & `payment`
- **Description:** When a March annual settlement credit note is applied against the subsequent April bill, if the credit note amount exceeds the April total bill amount, the entire April bill is paid off, and the remaining credit note balance is carried forward to offset May (and future) bills.
- **Required Input:**
  - Unutilized Credit Note Balance ($\text{CN}_{\text{bal}}$, in Rs)
  - Current Monthly Bill Amount ($\text{Bill}$, in Rs)
- **Expected Behavior:**
  - If $\text{CN}_{\text{bal}} \ge \text{Bill}$:
    - Amount adjusted against bill $= \text{Bill}$
    - Consumer payable for current month $= \text{Rs } 0.00$
    - Remaining Credit Note carried forward $= \text{CN}_{\text{bal}} - \text{Bill}$
  - If $\text{CN}_{\text{bal}} < \text{Bill}$:
    - Amount adjusted against bill $= \text{CN}_{\text{bal}}$
    - Consumer payable for current month $= \text{Bill} - \text{CN}_{\text{bal}}$
    - Remaining Credit Note carried forward $= \text{Rs } 0.00$
- **Expected Output:** Adjusted payable bill, updated credit note balance.

---

### Category F: Subsidy Rules

#### [BR-08] Central Subsidy Tiered Rate and Eligibility Rule
- **Rule ID:** BR-08
- **Rule Name:** Domestic Tiered Subsidy Calculation and Capacity Cap
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 8 & Edge Cases
- **Category:** Subsidy Processing
- **Related Module:** `subsidy`
- **Description:** Calculates the central government capital subsidy for rooftop solar. Subsidy is exclusively available for domestic installations commissioned on or after 1 April. Commercial installations are not eligible.
- **Required Input:**
  - Consumer Category (`domestic` | `commercial`)
  - Commissioning Date ($T_{\text{comm}}$)
  - Solar Capacity ($C$, in kWp)
  - Subsidy Eligibility Flag (Boolean)
- **Expected Behavior:**
  1. If Category is `commercial` or eligibility is False:
     $$\text{Subsidy} = \text{Rs } 0.00$$
  2. If Category is `domestic` and $T_{\text{comm}} \ge \text{1 April}$:
     - For $C \le 2.0\text{ kWp}$:
       $$\text{Subsidy} = C \times \text{Rs } 30,000$$
     - For $2.0 < C < 3.0\text{ kWp}$ (e.g., 2.5 kWp):
       $$\text{Subsidy} = (2.0 \times 30,000) + ((C - 2.0) \times 18,000)$$
     - For $C \ge 3.0\text{ kWp}$:
       $$\text{Subsidy} = \text{Rs } 78,000\text{ (Absolute Cap)}$$
- **Expected Output:** Base subsidy entitlement amount in Rupees (Rs).
- **Validation / Exception Conditions:**
  - Proportional pro-rata calculation applies to fractional kW (e.g. 2.5 kW yields $60,000 + 9,000 = \text{Rs } 69,000$).
  - For installations commissioned prior to 1 April (e.g., 31 March), prior year rules apply (see Open Questions).

#### [BR-09] Subsidy Inspection, Lapse Penalty, and Disbursement Schedule Rule
- **Rule ID:** BR-09
- **Rule Name:** Technical Inspection 90-Day Window, Re-filing Penalty, and 30-Day Tranche Disbursement
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 9 & Edge Cases
- **Category:** Subsidy Processing
- **Related Module:** `subsidy`
- **Description:** To receive the approved subsidy, a physical technical inspection must be completed and marked `PASS` within 90 days of commissioning. If inspection occurs on day 91 or later, the original application lapses and must be re-filed, resulting in a mandatory 10% penalty reduction. Disbursement is released in a single tranche exactly 30 days after inspection `PASS`.
- **Required Input:**
  - Base Subsidy ($\text{Sub}_{\text{base}}$, in Rs)
  - Commissioning Date ($T_{\text{comm}}$)
  - Inspection Date ($T_{\text{insp}}$)
  - Inspection Result (`PASS` | `FAIL`)
- **Expected Behavior:**
  1. Calculate elapsed days: $\Delta D = T_{\text{insp}} - T_{\text{comm}}$ (in calendar days).
  2. If $\Delta D \le 90$ days (e.g., day 90):
     - Inspection is on-time (`ALLOWED`).
     - If Result == `PASS`:
       $$\text{Final Subsidy} = \text{Sub}_{\text{base}}$$
       $$\text{Disbursement Date} = T_{\text{insp}} + 30\text{ days}$$
       - Status: `SCHEDULED_FOR_DISBURSEMENT`
  3. If $\Delta D > 90$ days (e.g., day 91):
     - Application status: `LAPSED`.
     - Upon re-filing and `PASS`:
       $$\text{Penalty} = 0.10 \times \text{Sub}_{\text{base}}$$
       $$\text{Final Subsidy} = 0.90 \times \text{Sub}_{\text{base}}$$
       $$\text{Disbursement Date} = T_{\text{insp}} + 30\text{ days}$$
       - Status: `RE-FILED_WITH_PENALTY`
  4. If Result == `FAIL`:
     - Subsidy disbursement is rejected / withheld.
- **Expected Output:** Final Subsidy Amount, Scheduled Disbursement Date, Subsidy Status.
- **Validation / Exception Conditions:**
  - Day 90 is explicitly allowed without penalty; day 91 triggers lapse.

---

### Category G: Payment and Late Interest Rules

#### [BR-11] Late Payment Interest and Credit Note Restriction Rule
- **Rule ID:** BR-11
- **Rule Name:** Prorated Simple Late Interest and Credit Note Offset Prohibition
- **Source Reference:** PS-081 Brief, Core Business Rules, Item 11
- **Category:** Payment and Settlement
- **Related Module:** `payment`
- **Description:** Electricity bills are due 15 days after the bill generation date. Bills remaining unpaid past the 15-day grace period accrue simple interest at 1.5% per month on the unpaid energy and fixed charges, prorated by the number of days delayed. Crucially, credit notes cannot be used to offset late-payment interest.
- **Required Input:**
  - Bill Generation Date ($T_{\text{bill}}$)
  - Payment Date ($T_{\text{pay}}$)
  - Energy Charge ($\text{EC}$, in Rs)
  - Fixed Charge ($\text{FC}$, in Rs)
- **Expected Behavior:**
  1. Determine Due Date: $T_{\text{due}} = T_{\text{bill}} + 15\text{ days}$.
  2. If $T_{\text{pay}} \le T_{\text{due}}$:
     - Late days $= 0$.
     - $\text{Late Interest} = \text{Rs } 0.00$.
  3. If $T_{\text{pay}} > T_{\text{due}}$:
     - Late days $N = T_{\text{pay}} - T_{\text{due}}$.
     - Eligible principal base $= \text{EC} + \text{FC}$ (duty is excluded from interest base as per brief).
     - Calculate prorated simple interest:
       $$\text{Late Interest} = (\text{EC} + \text{FC}) \times \left(\frac{0.015}{30}\right) \times N$$
  4. Enforce offset restriction:
     - Available credit notes can only offset $(\text{EC} + \text{FC} + \text{Duty})$.
     - The consumer must pay $\text{Late Interest}$ directly; credit notes cannot absorb late interest.
- **Expected Output:** Late interest amount, Total payable with late fees.
- **Validation / Exception Conditions:**
  - Credit note offset must strictly exclude late interest balance.

---

## 3. Summary Mapping of Rules to Implemented Packages

| Rule ID | Rule Name | Category | Primary Owner | Implemented Package / Module | Config Key (`ps081_rules.json`) |
|---|---|---|---|---|---|
| **BR-01** | Net Units & Bank Carry-Forward | Net-Metering | Dinesh Babu R S | `module_1_metering_billing/net_metering/` | `net_metering.settlement_start_month` (`4`) |
| **BR-02** | Progressive Domestic Slabs & Commercial Tariff | Billing | Dinesh Babu R S | `module_1_metering_billing/billing/tariff_slabs.py` | `tariff.domestic_slabs`, `commercial_flat_rate_rs` |
| **BR-03** | Priority Bank Drawdown Before Slabs | Net-Metering / Billing | Dinesh Babu R S | `module_1_metering_billing/net_metering/banking.py` | Executed strictly prior to `tariff_slabs` |
| **BR-04** | Fixed Charge & Capacity Override | Consumer / Billing | Dinesh Babu R S | `module_1_metering_billing/billing/fixed_charge.py` | `tariff.domestic_fixed_rate_rs` / `commercial_fixed_rate_rs` |
| **BR-05** | Solar Capacity Cap & Export Forfeiture | Net-Metering | Dinesh Babu R S | `module_1_metering_billing/net_metering/capacity_cap.py` | `net_metering.capacity_cap_ratio` (`"1.00"`) |
| **BR-06** | March Settlement & Feed-in Tariff Credit Note | Annual Settlement | Edwin Sam Liju | `module_2_settlement_subsidy/annual_settlement/` | `settlement.feed_in_tariff_rs` (`"3.00"`), `settlement_month` (`3`) |
| **BR-07** | Electricity Duty on Energy Charges | Billing | Dinesh Babu R S | `module_1_metering_billing/billing/electricity_duty.py` | `tariff.domestic_duty_rate` (`"0.09"`), `commercial_duty_rate` (`"0.06"`) |
| **BR-08** | Domestic Tiered Subsidy Calculation | Subsidy | Edwin Sam Liju | `module_2_settlement_subsidy/subsidy/calculator.py` | `subsidy.tier1_*`, `tier2_*`, `max_subsidy_cap_rs` (`"78000"`) |
| **BR-09** | Subsidy Inspection, 90-Day Lapse & Tranche | Subsidy | Edwin Sam Liju | `module_2_settlement_subsidy/subsidy/inspection.py` | `inspection_window_days` (`90`), `lapse_refiling_penalty_rate` (`"0.10"`), `disbursement_delay_days` (`30`) |
| **BR-10** | 0.25 Plant Factor Validation & 3-Month Average | Meter Reading | Dinesh Babu R S | `module_1_metering_billing/meter_readings/{plausibility,estimator}.py` | `validation.plant_capacity_factor` (`"0.25"`), `estimation_window_months` (`3`) |
| **BR-11** | Late Payment Simple Interest & Offset Ban | Payment | Edwin Sam Liju | `module_2_settlement_subsidy/payments/interest.py` | `payment.grace_period_days` (`15`), `monthly_interest_rate` (`"0.015"`) |
| **BR-12** | Credit Note Rollover against Future Bills | Credit Ledger | Edwin Sam Liju | `module_2_settlement_subsidy/credits/manager.py` | `settlement.credit_note_non_cash` (`true`) |

> [!NOTE]
> **Unconfirmed Edge Policy Hooks:** In the default [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json), unconfirmed policy mechanics (`ec02_zero_billed_duty_policy`, `early_month_fallback_policy`, `missing_reading_policy`, `prior_year_subsidy_policy`, `proration_denominator_policy`, `late_day_count_start_policy`, etc.) remain `null` and explicitly raise `UnresolvedRuleError` unless resolved via an explicit runtime config (such as [data/sample/sample_runtime_config.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/data/sample/sample_runtime_config.json)).

---

## 4. Open Questions & Ambiguities Recorded

The following questions arise directly from the official text of the assignment brief and are flagged for clarification without inventing arbitrary answers:

1. **Duty Base when Bank Exactly Equals Positive Net Units (Edge Case 2):**
   - *Brief Statement:* *"Banked units exactly equal to net positive units - billed units zero but slab base nonzero for duty."*
   - *Question:* When banked units wipe out net positive units, the energy charge billed to the consumer is Rs 0.00. Does electricity duty get computed on the theoretical slab energy charge before the bank drawdown, or does duty have a special calculation in this scenario?
   - *Design Status:* Documented in edge cases; will isolate in the billing module behind a dedicated configuration function.

2. **Estimation Fallback When Fewer Than 3 Historical Accepted Months Exist:**
   - *Brief Statement:* *"Implausible reading is REJECTED and estimated as the average of the last 3 accepted months."*
   - *Question:* If an implausible reading occurs in Month 1, Month 2, or Month 3 of a prosumer's connection, 3 accepted prior months do not exist. What is the fallback rule (e.g., average of available accepted months, or sanctioned load baseline)?

3. **Prior Year Subsidy Scheme for Commissioning on 31 March (Edge Case 5):**
   - *Brief Statement:* *"Commissioning date 31 March - subsidy rate of the prior year applies."*
   - *Question:* Does the test dataset contain any installation commissioned on 31 March, and what exact prior year subsidy schedule should be applied?

4. **Late Payment Proration Denominator:**
   - *Brief Statement:* *"1.5 percent per month simple interest on the energy and fixed charges, prorated by days."*
   - *Question:* Is daily proration calculated using a flat 30-day denominator ($\frac{1.5\%}{30} \times \text{days}$) or the exact calendar days of that specific billing month?

# Test Matrix Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Complete Test Matrix Specification (`M1`–`M5` implemented & verified; see [docs/final-test-report.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/final-test-report.md))  
**Testing Framework:** `pytest 9.2.0` (`73` passing tests across `tests/shared/`, Module 1, Module 2, `tests/integration/`, `tests/end_to_end/`)  
**Current Execution Notice:** Core test matrix automated & passing (`0` failures, `0` skips); official 10 SECONDS dataset verification remains pending (`B-02`).  
**Primary Reference:** Official PS-081 Assignment Brief, `docs/business-rules.md`, and `docs/edge-cases.md`  

---

## 1. Testing Strategy Overview

The testing strategy is designed to ensure 100% compliance with the 10 SECONDS evaluation rubric (Business-rule correctness 40 marks, Domain design 20 marks, Validation 15 marks, Tests 10 marks).

The test suite will cover eight distinct test categories:
1. **Valid Standard Inputs:** Normal monthly cycles, typical prosumer generation, standard slab billing.
2. **Invalid & Corrupt Inputs:** Negative values, malformed dates, invalid categories.
3. **Business Rule Verification:** Explicit verification of rules BR-01 through BR-11.
4. **Calculation Boundary Conditions:** Telescopic slab thresholds (100, 200, 300), net zero, bank exact match, capacity cap equality.
5. **Missing & Incomplete Data:** Missing prior months, missing solar installation records.
6. **Duplicate Data Scenarios:** Duplicate readings for the same consumer/month.
7. **End-to-End Inter-Module Integration:** Ingestion to validation, netting to billing, settlement to payment, and ledger generation.
8. **Sample Data Verification:** Verifying the 15-consumer / 180-reading dataset with 6 implausible readings to match expected outputs.

---

## 2. Test Matrix Register

| Test ID | Rule ID | Category | Test Scenario Description | Input Condition | Expected Result | Priority | Responsible Owner |
|---|---|---|---|---|---|---|---|
| **TC-VAL-01** | BR-04 | Valid Inputs | Register valid domestic consumer | Load = 3 kW, Category = `domestic` | Registered successfully; fixed charge base = 3 kW | High | Dinesh Babu R S |
| **TC-VAL-02** | BR-04 | Valid Inputs | Register valid commercial consumer | Load = 10 kW, Category = `commercial` | Registered successfully; fixed charge base = 10 kW | High | Dinesh Babu R S |
| **TC-VAL-03** | BR-08 | Valid Inputs | Register solar installation within load | Capacity = 3 kWp, Load = 3 kW | Registered; no capacity cap triggered | High | Dinesh Babu R S |
| **TC-INV-01** | BR-04 | Invalid Inputs | Reject negative sanctioned load | Load = -2.5 kW | Validation Error; record rejected | High | Dinesh Babu R S |
| **TC-INV-02** | BR-02 | Invalid Inputs | Reject unknown consumer category | Category = `'industrial'` | Validation Error; record rejected | High | Dinesh Babu R S |
| **TC-INV-03** | BR-10 | Invalid Inputs | Reject negative meter import | Import = -100 kWh, Export = 50 kWh | Validation Error; reading rejected | High | Dinesh Babu R S |
| **TC-DUP-01** | - | Duplicate Data | Detect duplicate meter reading for same month | Consumer C101 has two readings for 2026-05 | Ingestion error flagged; collision detected | Medium | Dinesh Babu R S |
| **TC-MIS-01** | - | Missing Data | Meter reading for unregistered consumer | Reading with unknown Consumer ID `C999` | Orphan reading error; logged in audit log | Medium | Dinesh Babu R S |
| **TC-R10-01** | BR-10 | Plausibility | Reading within 0.25 plant factor (Plausible) | 3 kWp, 30 days, Export = 400 kWh (Max allowed = $3 \times 24 \times 30 \times 0.25 = 540$) | Reading marked `ACCEPTED` | Critical | Dinesh Babu R S |
| **TC-R10-02** | BR-10 | Plausibility | Reading exceeding 0.25 plant factor (Implausible) | 3 kWp, 30 days, Export = 600 kWh ($> 540$ kWh) | Reading marked `REJECTED_IMPLAUSIBLE`; 3-month average substituted; tagged `ESTIMATED` | Critical | Dinesh Babu R S |
| **TC-R10-03** | BR-10 | Plausibility / Boundary | February non-leap 28-day plausibility check | 4 kWp, Feb 28 days, Export = 700 kWh ($> 4 \times 24 \times 28 \times 0.25 = 672$) | Rejected as implausible due to 28-day threshold | Critical | Dinesh Babu R S |
| **TC-R05-01** | BR-05 | Capacity Cap | Solar capacity $>$ load; Export exceeds Import | Load = 3 kW, Solar = 5 kWp, Import = 200 kWh, Export = 350 kWh | Effective export capped at 200 kWh; 150 kWh marked `FORFEITED`; Net = 0; Bank added = 0 | Critical | Dinesh Babu R S |
| **TC-R05-02** | BR-05 | Capacity Cap | Solar capacity $>$ load; Export within Import | Load = 3 kW, Solar = 5 kWp, Import = 300 kWh, Export = 250 kWh | Effective export = 250 kWh; Forfeited = 0; Net = 50 kWh | High | Dinesh Babu R S |
| **TC-R05-03** | BR-05 | Capacity Cap | Solar capacity $\le$ load; Export exceeds Import | Load = 5 kW, Solar = 4 kWp, Import = 200 kWh, Export = 350 kWh | Normal banking; Effective export = 350; Net = -150; Bank added = 150 kWh | Critical | Dinesh Babu R S |
| **TC-R01-01** | BR-01 | Netting & Banking | Monthly surplus added to bank | Import = 150 kWh, Export = 250 kWh, Opening Bank = 50 kWh | Net = -100 kWh; Bank added = 100 kWh; Closing Bank = 150 kWh; Net Billed = 0 | Critical | Dinesh Babu R S |
| **TC-R03-01** | BR-03 | Bank Drawdown | Positive net drawing available banked units | Import = 300 kWh, Export = 100 kWh (Net = 200), Opening Bank = 80 kWh | Units drawn = 80 kWh; Closing Bank = 0; Net Billed Units = 120 kWh | Critical | Dinesh Babu R S |
| **TC-R03-02** | BR-03 | Bank Drawdown | Bank balance exceeds positive net | Import = 250 kWh, Export = 100 kWh (Net = 150), Opening Bank = 200 kWh | Units drawn = 150 kWh; Closing Bank = 50 kWh; Net Billed Units = 0 | Critical | Dinesh Babu R S |
| **TC-BND-01** | BR-01 | Boundary | Net exactly zero in a month | Import = 200 kWh, Export = 200 kWh, Load = 3 kW | Net = 0; Billed units = 0; Energy charge = Rs 0; Duty = Rs 0; Bill = Fixed Charge only (Rs 150) | High | Dinesh Babu R S |
| **TC-BND-02** | BR-03, BR-07 | Boundary | Banked units exactly equal net positive units | Net = 150 kWh, Opening Bank = 150 kWh, Domestic | Bank drawn = 150; Billed units = 0; Energy billed = Rs 0; Duty assessed on slab base | High | Dinesh Babu R S |
| **TC-R02-01** | BR-02 | Slab Billing | Domestic Slab 1 only ($\le 100$ kWh) | Net Billed Units = 80 kWh | Energy Charge = $80 \times 4.00 = \text{Rs } 320.00$ | High | Dinesh Babu R S |
| **TC-R02-02** | BR-02 | Slab Billing | Domestic across Slabs 1 and 2 (150 kWh) | Net Billed Units = 150 kWh | Energy Charge = $(100 \times 4) + (50 \times 5.50) = 400 + 275 = \text{Rs } 675.00$ | High | Dinesh Babu R S |
| **TC-R02-03** | BR-02 | Slab Billing | Domestic across Slabs 1, 2, and 3 (250 kWh) | Net Billed Units = 250 kWh | $(100 \times 4) + (100 \times 5.50) + (50 \times 7.00) = 400 + 550 + 350 = \text{Rs } 1300.00$ | High | Dinesh Babu R S |
| **TC-R02-04** | BR-02 | Slab Billing | Domestic into Slab 4 (350 kWh) | Net Billed Units = 350 kWh | $400 + 550 + 700 + (50 \times 8.00) = 1650 + 400 = \text{Rs } 2050.00$ | High | Dinesh Babu R S |
| **TC-R02-05** | BR-02 | Tariff Billing | Commercial flat tariff calculation | Commercial, Net Billed Units = 250 kWh | Energy Charge = $250 \times 9.00 = \text{Rs } 2250.00$ | High | Dinesh Babu R S |
| **TC-R04-01** | BR-04 | Fixed Charge | Fixed charge when Solar Capacity $\le$ Load | Load = 4 kW, Solar = 3 kWp, Domestic | Fixed Charge = $4 \times \text{Rs } 50 = \text{Rs } 200.00$ | High | Dinesh Babu R S |
| **TC-R04-02** | BR-04 | Fixed Charge | Fixed charge override when Solar Capacity $>$ Load | Load = 3 kW, Solar = 6 kWp, Domestic | Fixed Charge = $6 \times \text{Rs } 50 = \text{Rs } 300.00$ | High | Dinesh Babu R S |
| **TC-R07-01** | BR-07 | Duty Calculation | Electricity duty on domestic energy charge | Energy Charge = Rs 1000.00, Fixed Charge = Rs 200.00 | Duty = $1000 \times 0.09 = \text{Rs } 90.00$; Gross Bill = $200 + 1000 + 90 = \text{Rs } 1290.00$ | High | Dinesh Babu R S |
| **TC-R07-02** | BR-07 | Duty Calculation | Electricity duty on commercial energy charge | Energy Charge = Rs 2000.00, Fixed Charge = Rs 450.00 | Duty = $2000 \times 0.06 = \text{Rs } 120.00$; Gross Bill = $450 + 2000 + 120 = \text{Rs } 2570.00$ | High | Dinesh Babu R S |
| **TC-R06-01** | BR-06 | Annual Settlement | March settlement with positive banked energy | Month = March, Bank Balance = 500 kWh | Credit Note issued = $500 \times 3.00 = \text{Rs } 1500.00$; Bank reset to 0 on 1 April | Critical | Edwin Sam Liju |
| **TC-R06-02** | BR-06 | Annual Settlement | March settlement with zero banked energy | Month = March, Bank Balance = 0 kWh | No credit note printed; Bank remains 0 on 1 April | High | Edwin Sam Liju |
| **TC-R12-01** | BR-12 | Credit Offset | Credit note larger than April bill | Credit Note = Rs 2000, April Bill = Rs 800 | Net payable = Rs 0; Remaining Credit = Rs 1200 carried forward to May | High | Edwin Sam Liju |
| **TC-R12-02** | BR-12 | Credit Offset | Credit note smaller than April bill | Credit Note = Rs 500, April Bill = Rs 1200 | Net payable = Rs 700; Remaining Credit = Rs 0 | High | Edwin Sam Liju |
| **TC-R08-01** | BR-08 | Subsidy Calculation | Domestic installation $\le 2.0$ kW | Domestic, Capacity = 1.5 kWp, Commissioned 15 May | Base Subsidy = $1.5 \times 30,000 = \text{Rs } 45,000.00$ | High | Edwin Sam Liju |
| **TC-R08-02** | BR-08 | Subsidy Calculation | Domestic installation 2.5 kW (Fractional) | Domestic, Capacity = 2.5 kWp, Commissioned 10 June | $(2.0 \times 30,000) + (0.5 \times 18,000) = 60,000 + 9,000 = \text{Rs } 69,000.00$ | High | Edwin Sam Liju |
| **TC-R08-03** | BR-08 | Subsidy Calculation | Domestic installation $\ge 3.0$ kW (Capped) | Domestic, Capacity = 5.0 kWp, Commissioned 01 July | Base Subsidy = Rs 78,000.00 (Cap enforced) | High | Edwin Sam Liju |
| **TC-R08-04** | BR-08 | Subsidy Calculation | Commercial installation ineligible | Commercial, Capacity = 10 kWp, Commissioned 01 May | Base Subsidy = Rs 0.00 (Ineligible) | High | Edwin Sam Liju |
| **TC-R09-01** | BR-09 | Subsidy Inspection | Inspection on Day 90 (Allowed boundary) | Comm: 01 April, Insp: 30 June (Day 90), Result: PASS | Subsidy = Base Subsidy (100%); Disburse Date = 30 July (Insp + 30 days) | Critical | Edwin Sam Liju |
| **TC-R09-02** | BR-09 | Subsidy Inspection | Inspection on Day 91 (Lapsed boundary) | Comm: 01 April, Insp: 01 July (Day 91), Result: PASS | Status = `LAPSED`; Upon re-file, 10% penalty deducted ($0.90 \times \text{Base}$); Disburse = 31 July | Critical | Edwin Sam Liju |
| **TC-R09-03** | BR-09 | Subsidy Inspection | Inspection failed | Result: `FAIL` | Status = `REJECTED`; No disbursement scheduled | Medium | Edwin Sam Liju |
| **TC-R11-01** | BR-11 | Late Payment | Bill paid within 15-day grace period | Bill Date: 01 Oct, Pay Date: 16 Oct (Day 15) | Late days = 0; Late interest = Rs 0.00 | High | Edwin Sam Liju |
| **TC-R11-02** | BR-11 | Late Payment | Bill paid 10 days late (Day 25) | Bill Date: 01 Oct, Pay Date: 26 Oct, Charges = Rs 1000 | Interest = $1000 \times (0.015 / 30) \times 10 = \text{Rs } 5.00$ | High | Edwin Sam Liju |
| **TC-R11-03** | BR-11 | Late Payment | Prohibit credit note from offsetting late interest | Late Interest = Rs 50, Regular Charges = Rs 500, Credit Note = Rs 600 | Credit offsets Rs 500 charges only; Consumer pays Rs 50 interest in cash; Remaining credit = Rs 100 | Critical | Edwin Sam Liju |
| **TC-INT-01** | Pipeline | Integration | Full 12-month lifecycle for 1 prosumer | 12 monthly readings with April banking and March settlement | Bank tracks monthly, resets 1 April, credit note generated in March | Critical | Shared (Dinesh & Edwin) |
| **TC-INT-02** | Pipeline | Integration | Batch run with 15 consumers / 180 readings | Full sample dataset with 6 implausible readings | Outputs match expected DISCOM ledgers exactly | Critical | Shared (Dinesh & Edwin) |

---

## 3. Implementation Plan for Week 2

When implementation commences in Week 2, this test matrix will be translated into executable unit and integration test scripts using `pytest`:
- `tests/test_consumer_installation.py` (TC-VAL-01, 02, 03, TC-INV-01, 02)
- `tests/test_meter_reading.py` (TC-R10-01 to 03, TC-INV-03, TC-DUP-01)
- `tests/test_net_metering.py` (TC-R01-01, TC-R03-01 to 02, TC-R05-01 to 03, TC-BND-01)
- `tests/test_billing.py` (TC-R02-01 to 05, TC-R04-01 to 02, TC-R07-01 to 02, TC-BND-02)
- `tests/test_annual_settlement.py` (TC-R06-01 to 02, TC-R12-01 to 02)
- `tests/test_subsidy.py` (TC-R08-01 to 04, TC-R09-01 to 03)
- `tests/test_payment.py` (TC-R11-01 to 03)
- `tests/test_integration.py` (TC-INT-01, TC-INT-02)

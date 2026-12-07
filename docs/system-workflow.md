# System Workflow Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Reconciled Workflow Specification (`M1`–`M5` Orchestrated via [application/orchestrator.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/orchestrator.py))  
**Interface Type:** Command-file driven; strictly no UI  
**Primary Reference:** Official PS-081 Assignment Brief and `docs/business-rules.md`  

---

## 1. High-Level Workflow Overview

The **Rooftop Solar Net-Metering and Subsidy Settlement Engine** operates as an automated, batch-oriented back-end processing pipeline for an electricity distribution company (DISCOM). The engine ingests input command files containing consumer profiles, solar installation details, monthly bidirectional meter readings, inspection logs, and payment histories. It performs sequential validation, net-metering accounting, monthly billing with slab tariffs, annual banking settlement, subsidy disbursement scheduling, and ledger generation.

---

## 2. End-to-End System Processing Stages

The processing workflow is organized into six deterministic, sequential stages:

```
[Stage 1: Ingestion & Registration]
             │
             ▼
[Stage 2: Validation & Historical Estimation]
             │
             ▼
[Stage 3: Net-Metering & Capacity Capping]
             │
             ▼
[Stage 4: Monthly Billing & Tariff Computation]
             │
             ▼
[Stage 5: Annual Settlement & Subsidy Lifecycle]
             │
             ▼
[Stage 6: Ledger, Credit Note & Schedule Generation]
```

---

## 3. Detailed Stage-by-Stage Flow

### Stage 1: Ingestion & Master Registration
1. **Input Ingestion:** The engine reads master consumer records and solar installation records from input command files.
2. **Entity Initialization:**
   - Registers consumer category (`domestic` or `commercial`), sanctioned load in kW, and connection date.
   - Registers linked solar rooftop systems with capacity in kWp, commissioning date, and subsidy eligibility.
3. **Master Validation:**
   - Validates that consumer IDs are unique.
   - Validates that sanctioned load $L > 0$ and capacity $C > 0$.
   - Flags invalid master records before meter reading ingestion proceeds.

### Stage 2: Meter Reading Ingestion, Validation & Estimation
1. **Reading Ingestion:** Reads monthly bidirectional meter reading records containing gross grid import (kWh) and gross solar export (kWh).
2. **Physical Plausibility Check (BR-10):**
   - For each reading, calculates the physical generation envelope:
     $$\text{Max Plausible Export} = C \times 24 \times D \times 0.25$$
     *(where $C$ is solar capacity in kWp, $D$ is the exact days in that month, and $0.25$ is the plant capacity factor).*
3. **Branching Logic:**
   - **Case A (Plausible Reading):** If $\text{Export} \le \text{Max Plausible Export}$, the reading is marked `ACCEPTED`.
   - **Case B (Implausible Reading):** If $\text{Export} > \text{Max Plausible Export}$, the reading is flagged as `REJECTED_IMPLAUSIBLE`.
     - The engine logs an audit error specifying the breach.
     - The engine accesses the historical register of accepted readings for that consumer.
     - Current month's import is substituted with the arithmetic average of the last 3 accepted months' imports.
     - Current month's export is substituted with the arithmetic average of the last 3 accepted months' exports.
     - The reading is tagged as `ESTIMATED`.

### Stage 3: Net-Metering, Capacity Cap & Banking
1. **Solar Capacity Ratio Evaluation (BR-05):**
   - Compares solar capacity $C$ against sanctioned load $L$.
   - **If $C > L$ (Capacity Cap Breached):**
     - Maximum permitted export is capped at 100% of that month's import ($E_{\text{cap}} = I$).
     - Any export above import ($E - I$) is not banked; it is marked as `FORFEITED` and recorded in the audit log.
     - Effective export $= \min(E, I)$.
   - **If $C \le L$:**
     - Effective export $= E$. Forfeited units $= 0$.
2. **Monthly Net Calculation (BR-01):**
   - Net Energy: $\text{Net} = I - \text{Effective Export}$.
3. **Banking Operations:**
   - **If $\text{Net} < 0$ (Surplus Month):**
     - Monthly surplus $|\text{Net}|$ is deposited into the energy bank.
     - Closing Bank Balance: $B_{\text{curr}} = B_{\text{prev}} + |\text{Net}|$.
     - Net units to be billed $= 0$.
   - **If $\text{Net} > 0$ (Deficit / Positive-Net Month) (BR-03):**
     - Bank units are drawn first: $\text{Drawn} = \min(B_{\text{prev}}, \text{Net})$.
     - Closing Bank Balance: $B_{\text{curr}} = B_{\text{prev}} - \text{Drawn}$.
     - Net Billed Units: $U = \text{Net} - \text{Drawn}$.
   - **If $\text{Net} == 0$:**
     - Bank balance remains unchanged ($B_{\text{curr}} = B_{\text{prev}}$).
     - Net Billed Units: $U = 0$.

### Stage 4: Monthly Billing & Tariff Computation
1. **Fixed Charge Calculation (BR-04):**
   - Billing base capacity: $K = \max(L, C)$.
   - Domestic: $K \times \text{Rs } 50.00$.
   - Commercial: $K \times \text{Rs } 150.00$.
2. **Energy Charge Calculation (BR-02):**
   - Applied strictly to Net Billed Units ($U$), not gross import.
   - **Commercial:** $U \times \text{Rs } 9.00/\text{kWh}$.
   - **Domestic:** Telescopic slab calculation:
     - Tier 1 (0 to 100 kWh): @ Rs 4.00/kWh
     - Tier 2 (101 to 200 kWh): @ Rs 5.50/kWh
     - Tier 3 (201 to 300 kWh): @ Rs 7.00/kWh
     - Tier 4 (> 300 kWh): @ Rs 8.00/kWh
3. **Statutory Electricity Duty (BR-07):**
   - Domestic: 9% of Energy Charge.
   - Commercial: 6% of Energy Charge.
   - No duty is charged on the fixed charge.
   - Special handling for edge cases (e.g., duty base when bank equals net positive units).
4. **Gross Monthly Bill:**
   $$\text{Gross Bill} = \text{Fixed Charge} + \text{Energy Charge} + \text{Duty}$$
5. **Credit Note Offset Application (BR-12):**
   - If an unexhausted credit note balance exists from annual settlement, it offsets the current bill up to the bill amount.
   - Net payable is computed, and remaining credit balance is carried forward.

### Stage 5: Annual Settlement & Subsidy Lifecycle
1. **Annual Settlement (March Cycle) (BR-06):**
   - When processing March (end of financial year):
     - If closing bank balance $B_{\text{March}} > 0$:
       - Calculate Credit Note Amount $= B_{\text{March}} \times \text{Rs } 3.00$.
       - Generate non-cash Credit Note for future bill adjustment.
     - If $B_{\text{March}} == 0$:
       - No credit note is generated.
     - Effective 1 April: Bank balance strictly resets to 0.
2. **Subsidy Processing & Inspection Workflow (BR-08, BR-09):**
   - For registered domestic installations:
     - Base subsidy calculated: first 2 kW @ Rs 30,000/kW; 3rd kW @ Rs 18,000; capped at Rs 78,000.
     - Evaluates technical inspection record:
       - If $\text{Days} \le 90$ and `PASS`: Full subsidy approved.
       - If $\text{Days} > 90$: Marked `LAPSED`. Upon re-filing and `PASS`, 10% penalty applied ($0.90 \times \text{Base Subsidy}$).
       - Disbursement scheduled in 1 tranche exactly 30 days after inspection `PASS`.

### Stage 6: Output & Ledger Generation
1. **Monthly Consumer Ledger:** Formatted records showing monthly import, export, banked units (drawn/added/balance), billed units, charges, duty, and amounts.
2. **Annual Settlement Credit Notes:** Printed for consumers with non-zero banked energy in March.
3. **Subsidy Disbursement Schedule:** Formatted report showing approval status, penalty deductions, and release dates.
4. **Validation and Audit Log:** Detailed list of implausible readings, 3-month estimations, and forfeited units.

---

## 4. Overall System Workflow Flowchart (Mermaid)

```mermaid
flowchart TD
    Start(["Start Monthly Batch Run"]) --> IngestMaster["Ingest Consumer & Solar Installation Data"]
    IngestMaster --> IngestReadings["Ingest Monthly Bidirectional Readings (Import & Export kWh)"]
    
    subgraph Validation ["Data Validation & Plausibility Check (BR-10)"]
        IngestReadings --> CheckPlausibility{"Export <= kWp * 24 * Days * 0.25?"}
        CheckPlausibility -- Yes --> AcceptReading["Mark Reading ACCEPTED"]
        CheckPlausibility -- No --> RejectReading["Mark REJECTED_IMPLAUSIBLE<br/>Log Plausibility Error"]
        RejectReading --> EstimateReading["Estimate Import & Export from<br/>Average of Last 3 Accepted Months"]
        EstimateReading --> PassValidated["Set Validated Monthly Readings"]
        AcceptReading --> PassValidated
    end

    subgraph CapacityCap ["Capacity Capping (BR-05)"]
        PassValidated --> CheckCap{"Solar Capacity > Sanctioned Load?"}
        CheckCap -- Yes --> CheckExportRatio{"Export > Import?"}
        CheckExportRatio -- Yes --> ForfeitUnits["Cap Effective Export at Import<br/>Mark Excess as FORFEITED"]
        CheckExportRatio -- No --> NormalExport["Effective Export = Export"]
        CheckCap -- No --> NormalExport
    end

    subgraph NettingAndBanking ["Netting & Energy Banking (BR-01, BR-03)"]
        ForfeitUnits --> CalcNet["Net = Import - Effective Export"]
        NormalExport --> CalcNet
        CalcNet --> NetCheck{"Net Flow Direction"}
        
        NetCheck -- "Net < 0 (Surplus)" --> AddBank["Add Surplus |Net| to Bank Balance<br/>Net Billed Units = 0"]
        NetCheck -- "Net == 0" --> ZeroNet["No Bank Change<br/>Net Billed Units = 0"]
        NetCheck -- "Net > 0 (Deficit)" --> DrawBank["Draw Available Banked Units First<br/>Units Drawn = min(Bank, Net)<br/>Net Billed Units = Net - Units Drawn"]
    end

    subgraph BillingEngine ["Monthly Billing Engine (BR-02, BR-04, BR-07)"]
        AddBank --> CalcFixed["Compute Fixed Charge on max(Load, Solar kWp)"]
        ZeroNet --> CalcFixed
        DrawBank --> CalcFixed
        CalcFixed --> CalcEnergy["Compute Energy Charge on Net Billed Units<br/>(Domestic Progressive Slabs / Commercial Flat)"]
        CalcEnergy --> CalcDuty["Compute Electricity Duty<br/>(9% Domestic / 6% Commercial on Energy Charge)"]
        CalcDuty --> CalcTotal["Total Monthly Bill = Fixed Charge + Energy Charge + Duty"]
    end

    subgraph SettlementAndPayment ["Settlement, Subsidy & Output"]
        CalcTotal --> OffsetCredit{"Has Unused Settlement Credit Note?"}
        OffsetCredit -- Yes --> ApplyOffset["Offset Bill against Credit Note<br/>Carry Forward Remainder (BR-12)"]
        OffsetCredit -- No --> FinalizeBill["Finalize Net Payable Amount"]
        ApplyOffset --> FinalizeBill
        
        FinalizeBill --> CheckMarch{"Is Billing Month March?"}
        CheckMarch -- Yes --> SettleMarch["Annual Settlement (BR-06):<br/>If Bank > 0, Credit Note = Bank * Rs 3.00<br/>Reset Bank to 0 on 1 April"]
        CheckMarch -- No --> CarryBank["Carry Forward Bank to Next Month"]
        
        SettleMarch --> OutputGen["Generate Monthly Ledger & Credit Notes"]
        CarryBank --> OutputGen
        
        OutputGen --> SubsidyModule["Process Subsidy Applications & Schedules (BR-08, BR-09)"]
        SubsidyModule --> End(["Batch Execution Complete"])
    end
```

---

## 5. Handling of Invalid Data and Exceptions

| Input Condition | Detection Point | Handling / System Action | Output Impact |
|---|---|---|---|
| **Negative meter reading** (Import $< 0$ or Export $< 0$) | Stage 1 / Stage 2 | Record rejected with validation error; processing halted for that consumer record. | Logged in Error Audit Report; excluded from billing. |
| **Solar Export exceeds 0.25 plant factor** | Stage 2 (BR-10) | Marked `REJECTED_IMPLAUSIBLE`; replaced by arithmetic average of prior 3 accepted months. | Tagged as `ESTIMATED` in monthly ledger; logged in audit log. |
| **Solar Capacity $>$ Sanctioned Load with Export $>$ Import** | Stage 3 (BR-05) | Excess export beyond 100% of import is barred from banking. | Forfeited units logged and printed as `FORFEITED`; zero net units billed. |
| **Inspection occurs on Day 91 or later** | Stage 5 (BR-09) | Status marked `LAPSED`; upon re-filing and `PASS`, 10% penalty deducted from base subsidy. | Subsidy schedule reflects 10% penalty reduction and new status. |
| **Late payment ($> 15$ days after bill date)** | Stage 5 (BR-11) | Simple interest at 1.5%/month prorated by delay days is computed on energy + fixed charges. | Added to payment record; credit note prohibited from offsetting this interest. |
| **Non-existent consumer ID in meter readings** | Stage 1 | Integrity check failure; reading orphaned and flagged. | Logged in Error Audit Report. |

# System Design Diagrams — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Complete (Week 1 Design Phase)  
**Consistency Standard:** Fully aligned with `docs/assignment-understanding.md`, `docs/business-rules.md`, `docs/system-workflow.md`, `docs/architecture.md`, `docs/data-dictionary.md`, and `docs/module-ownership.md`.  

---

## 1. Overall System Workflow Flowchart

Illustrates the end-to-end command-file driven batch processing flow from raw ingestion to billing, annual settlement, and report printing.

```mermaid
flowchart TD
    Start(["Start DISCOM Batch Processing"]) --> ReadFiles["Read Input Command Files<br/>(Consumers, Installations, Meter Readings, Inspections, Payments)"]

    subgraph MasterReg ["1. Registration & Ingestion (consumer_installation)"]
        ReadFiles --> RegConsumers["Register Consumers (Category, Sanctioned Load kW, Date)"]
        RegConsumers --> RegSolar["Register Solar Plants (Capacity kWp, Commissioning Date, Subsidy Eligibility)"]
    end

    subgraph PlausibilityModule ["2. Validation & Plausibility (meter_reading - BR-10)"]
        RegSolar --> IngestReadings["Ingest Monthly Bidirectional Readings (Import, Export kWh)"]
        IngestReadings --> CheckFactor{"Export <= kWp * 24 * Days * 0.25?"}
        CheckFactor -- "Yes (Plausible)" --> MarkAccepted["Mark Reading as ACCEPTED"]
        CheckFactor -- "No (Implausible)" --> MarkRejected["Mark REJECTED_IMPLAUSIBLE<br/>Log Plausibility Error"]
        MarkRejected --> RollAverage["Estimate Import & Export from<br/>Average of Last 3 Accepted Months"]
        RollAverage --> OutputValidReading["Generate Final Validated Reading Stream"]
        MarkAccepted --> OutputValidReading
    end

    subgraph NettingModule ["3. Capacity Capping & Banking (net_metering - BR-01, BR-03, BR-05)"]
        OutputValidReading --> CheckCap{"Solar kWp > Sanctioned Load kW?"}
        CheckCap -- "Yes" --> CheckRatio{"Export > Import?"}
        CheckRatio -- "Yes" --> ForfeitExport["Cap Effective Export at Import (100%)<br/>Mark Excess as FORFEITED"]
        CheckRatio -- "No" --> PassExport["Effective Export = Export"]
        CheckCap -- "No" --> PassExport
        
        ForfeitExport --> CalcNet["Net = Import - Effective Export"]
        PassExport --> CalcNet
        
        CalcNet --> NetDirection{"Net Energy Direction"}
        NetDirection -- "Net < 0 (Surplus)" --> BankSurplus["Add |Net| to Bank Balance<br/>Net Billed Units = 0"]
        NetDirection -- "Net == 0" --> NetZero["Bank Unchanged<br/>Net Billed Units = 0"]
        NetDirection -- "Net > 0 (Deficit)" --> DrawBank["Draw Available Banked Units First<br/>Drawn = min(Bank, Net)<br/>Net Billed Units = Net - Drawn"]
    end

    subgraph BillingModule ["4. Tariff & Billing Engine (billing - BR-02, BR-04, BR-07)"]
        BankSurplus --> CalcFCCap["Fixed Charge = max(Load, Solar kWp) * Rate (BR-04)"]
        NetZero --> CalcFCCap
        DrawBank --> CalcFCCap
        CalcFCCap --> CalcTariff["Compute Energy Charge on Net Billed Units<br/>(Domestic Progressive Slabs / Commercial Flat Rs 9)"]
        CalcTariff --> CalcDuty["Electricity Duty on Energy Charge<br/>(9% Domestic / 6% Commercial)"]
        CalcDuty --> GrossBill["Gross Bill = Fixed Charge + Energy Charge + Duty"]
    end

    subgraph SettlementModule ["5. Annual Settlement & Payments (annual_settlement, payment)"]
        GrossBill --> CheckCreditNote{"Has Unused Settlement Credit Note?"}
        CheckCreditNote -- "Yes" --> ApplyCredit["Offset Bill against Credit Note<br/>Carry Forward Remainder (BR-12)"]
        CheckCreditNote -- "No" --> NetPayable["Compute Net Payable Amount"]
        ApplyCredit --> NetPayable
        
        NetPayable --> CheckMarch{"Is Billing Month March? (BR-06)"}
        CheckMarch -- "Yes" --> SettleMarch{"Bank Balance > 0?"}
        SettleMarch -- "Yes" --> GenerateCN["Issue Credit Note = Bank * Rs 3.00<br/>Reset Bank to 0 on 1 April"]
        SettleMarch -- "No" --> ResetBankOnly["No Credit Note Printed<br/>Reset Bank to 0 on 1 April"]
        CheckMarch -- "No" --> CarryForwardBank["Carry Forward Bank to Next Month"]
    end

    subgraph SubsidyModule ["6. Subsidy Processing (subsidy - BR-08, BR-09)"]
        RegSolar --> CheckDomestic{"Domestic & Commissioned >= 1 April?"}
        CheckDomestic -- "Yes" --> CalcBaseSubsidy["Base Subsidy: 1st 2 kW @ 30k, 3rd kW @ 18k<br/>Cap = Rs 78,000"]
        CheckDomestic -- "No" --> ZeroSubsidy["Subsidy = Rs 0 (Commercial / Ineligible)"]
        CalcBaseSubsidy --> CheckInspWindow{"Inspection within 90 Days?"}
        CheckInspWindow -- "Yes (<= 90 Days)" --> NormalSubsidy["Disbursement Scheduled: Insp Date + 30 Days<br/>Amount = Base Subsidy"]
        CheckInspWindow -- "No (> 90 Days)" --> LapsedSubsidy["Application Lapsed; Re-file<br/>Penalty = 10% Reduction<br/>Amount = 0.90 * Base Subsidy"]
    end

    subgraph ReportingModule ["7. Output & Report Printing (ledger_reporting)"]
        GenerateCN --> PrintReports["Print Monthly Consumer Ledgers<br/>Print Annual Credit Notes<br/>Print Subsidy Schedules<br/>Print Audit Logs"]
        ResetBankOnly --> PrintReports
        CarryForwardBank --> PrintReports
        NormalSubsidy --> PrintReports
        LapsedSubsidy --> PrintReports
        ZeroSubsidy --> PrintReports
    end

    PrintReports --> Finish(["End Batch Execution"])
```

---

## 2. Modular Architecture Diagram

Shows the two-module software architecture, team member ownership boundaries, `shared/` dependency inversion contract, and integration flow through `application/`.

```mermaid
graph TB
    INPUT["data/input/ — DISCOM Command Files (Zero UI)"]
    APP["application/ — cli.py, command_parser.py, orchestrator.py, report_formatter.py"]

    subgraph SHARED ["shared/ — Shared Contract & Types (Single Source of Truth)"]
        S_CORE["models.py (Frozen DTOs) · validators.py · config.py & rates.py<br/>precision.py (Decimal) · enums.py · interfaces.py (Protocols) · exceptions.py"]
    end

    subgraph M1 ["Module 1: modules/module_1_metering_billing/ — Dinesh Babu R S (2460360)"]
        M1_CONS["consumer/ & installation/<br/>(Registration, Links & Non-Solar)"]
        M1_VAL["meter_readings/<br/>(Valid/Dup/Missing/BR-10 PF & Avg)"]
        M1_NET["net_metering/<br/>(Cap FORFEITED, Net & Bank — BR-01, 03, 05)"]
        M1_BILL["billing/<br/>(Fixed, Slabs & Duty — BR-02, 04, 07)"]
        M1_SVC["services/ (Facade + History Store) + tests/"]
        M1_CONS --> M1_VAL --> M1_NET --> M1_BILL --> M1_SVC
    end

    subgraph M2 ["Module 2: modules/module_2_settlement_subsidy/ — Edwin Sam Liju (2460362)"]
        M2_SET["annual_settlement/<br/>(March Settlement Rs 3/kWh, History & Reset — BR-06)"]
        M2_CRED["credits/<br/>(Non-Cash Balance, Rollover & Int. Ban — BR-12)"]
        M2_SUB["subsidy/<br/>(Tiers, 90d Window, 10% Lapse & 30d Tranche — BR-08, 09)"]
        M2_PAY["payments/<br/>(Validation, Dup Guard, 15d Grace, 1.5% Int. — BR-11)"]
        M2_REP["reports/ & services/<br/>(Credit Notes, Schedules, Validator & Facade) + tests/"]
        M2_SET --> M2_CRED --> M2_PAY --> M2_REP
        M2_SUB --> M2_REP
    end

    OUTPUT["data/output/ & CLI — Monthly Ledgers · Credit Notes · Subsidy Schedules · Audit Logs"]

    INPUT --> APP
    APP -->|Invokes| M1_SVC
    APP -->|Invokes| M2_REP
    M1_SVC -->|ConsumerRecord, SolarInstallationRecord, MonthlyBillRecord| APP
    APP -->|Shared Immutable DTOs via Integration Contract| M2_REP
    M1 -.->|imports only| SHARED
    M2 -.->|imports only| SHARED
    APP -->|Renders Consolidated Output| OUTPUT
```

---

## 3. Entity Relationship (ER) Diagram

Defines the relational data entities, primary/foreign keys, cardinality, and field attributes.

```mermaid
erDiagram
    CONSUMER ||--o| SOLAR_INSTALLATION : "installs"
    CONSUMER ||--o{ METER_READING : "records"
    CONSUMER ||--o{ MONTHLY_BILL_LEDGER : "billed_to"
    CONSUMER ||--o{ ANNUAL_SETTLEMENT : "receives"
    CONSUMER ||--o{ SUBSIDY_RECORD : "claims"
    CONSUMER ||--o{ PAYMENT_RECORD : "submits"

    SOLAR_INSTALLATION ||--o| SUBSIDY_RECORD : "qualifies"
    METER_READING ||--|| MONTHLY_BILL_LEDGER : "generates"
    MONTHLY_BILL_LEDGER ||--o{ PAYMENT_RECORD : "settles"
    ANNUAL_SETTLEMENT ||--o{ MONTHLY_BILL_LEDGER : "offsets"

    CONSUMER {
        string consumer_id PK
        string consumer_name
        string category "domestic | commercial"
        float sanctioned_load_kw
        date connection_date
    }

    SOLAR_INSTALLATION {
        string installation_id PK
        string consumer_id FK
        float capacity_kwp
        date commissioning_date
        boolean subsidy_eligible
    }

    METER_READING {
        string reading_id PK
        string consumer_id FK
        int billing_year
        int billing_month
        float import_kwh
        float export_kwh
        boolean is_valid
        boolean is_estimated
        float effective_export_kwh
        float forfeited_kwh
    }

    MONTHLY_BILL_LEDGER {
        string ledger_id PK
        string consumer_id FK
        string reading_id FK
        int billing_month
        int billing_year
        float opening_bank_kwh
        float net_units_kwh
        float bank_drawn_kwh
        float surplus_banked_kwh
        float closing_bank_kwh
        float net_billed_units
        float fixed_charge_rs
        float energy_charge_rs
        float duty_rs
        float total_bill_rs
        float credit_offset_rs
        float net_payable_rs
        date bill_date
        date due_date
    }

    ANNUAL_SETTLEMENT {
        string settlement_id PK
        string consumer_id FK
        string settlement_year
        float march_bank_kwh
        float feed_in_tariff_rate "Rs 3.00"
        float credit_note_amount
        float credit_balance_remaining
        date settlement_date
    }

    SUBSIDY_RECORD {
        string subsidy_id PK
        string installation_id FK
        string consumer_id FK
        float solar_capacity_kwp
        float base_subsidy_rs
        date commissioning_date
        date inspection_date
        string inspection_result "PASS | FAIL"
        int days_to_inspection
        boolean is_lapsed
        float penalty_deduction_rs
        float final_subsidy_rs
        date disbursement_date
        string disbursement_status
    }

    PAYMENT_RECORD {
        string payment_id PK
        string ledger_id FK
        string consumer_id FK
        date payment_date
        float amount_paid
        int days_late
        float late_interest_rs
        float credit_applied_rs
    }
```

---

## 4. State Diagram: Monthly Net-Metering and Banking Lifecycle

Depicts the state transitions of a prosumer's energy bank across billing cycles and annual settlement.

```mermaid
stateDiagram-v2
    [*] --> NewFinancialYear : 1 April (Bank = 0)
    
    state "Active Settlement Year (Apr - Feb)" as ActiveCycle {
        NewFinancialYear --> IngestReading : Month Start
        IngestReading --> EvaluateNet : Plausibility Verified
        
        state EvaluateNet <<choice>>
        EvaluateNet --> SurplusState : Net < 0 (Surplus)
        EvaluateNet --> ZeroNetState : Net == 0
        EvaluateNet --> DeficitState : Net > 0 (Deficit)
        
        SurplusState --> BankUpdated : Add |Net| to Bank Balance
        ZeroNetState --> BankUpdated : Bank Unchanged
        DeficitState --> BankDrawdown : Banked Units Drawn First
        BankDrawdown --> SlabBilling : Draw Capped at Net; Remainder Billed
        SlabBilling --> BankUpdated : Bank Balance Reduced
        
        BankUpdated --> NextMonth : Month End
        NextMonth --> IngestReading : Next Month (Apr to Feb)
    }

    ActiveCycle --> MarchCycle : Ingest March Reading
    
    state "March Annual Settlement (BR-06)" as MarchCycle {
        state SettleCheck <<choice>>
        SettleCheck --> GenerateCreditNote : March Bank > 0
        SettleCheck --> NoCreditNote : March Bank == 0
        
        GenerateCreditNote --> IssueCN : Credit Note = Bank * Rs 3.00
        NoCreditNote --> SuppressCN : No Credit Note Generated
        
        IssueCN --> FinalReset
        SuppressCN --> FinalReset
        FinalReset --> BankZero : Reset Bank to 0 on 1 April
    }

    BankZero --> NewFinancialYear : Begin Next Cycle
```

---

## 5. State Diagram: Subsidy Processing & Inspection Lifecycle

Depicts the lifecycle of a rooftop solar capital subsidy application from commissioning to disbursement.

```mermaid
stateDiagram-v2
    [*] --> Registered : Solar Installation Commissioned
    
    state Registered {
        [*] --> CheckEligibility : Category Check
        state CheckEligibility <<choice>>
        CheckEligibility --> CommercialIneligible : Commercial Category
        CheckEligibility --> DomesticEligible : Domestic Category
    }
    
    CommercialIneligible --> [*] : Subsidy = Rs 0
    
    DomesticEligible --> Commissioned : Commissioned >= 1 April
    
    state Commissioned {
        [*] --> AwaitingInspection : Base Subsidy Computed (Cap Rs 78k)
    }
    
    AwaitingInspection --> InspectedWithin90 : Inspection Held <= 90 Days
    AwaitingInspection --> LapsedOver90 : Days > 90 Days
    
    state LapsedOver90 {
        [*] --> RequireRefiling : Application Lapsed
        RequireRefiling --> Refiled : Re-file Application
        Refiled --> Penalized : 10% Penalty Reduction Applied
    }

    InspectedWithin90 --> InspectionOutcome : Inspect System
    Penalized --> InspectionOutcome : Inspect System
    
    state InspectionOutcome <<choice>>
    InspectionOutcome --> InspectionFailed : Result = FAIL
    InspectionOutcome --> InspectionPassed : Result = PASS
    
    InspectionFailed --> Withheld : Subsidy Withheld / Rejected
    Withheld --> [*]
    
    InspectionPassed --> Scheduled : Release in 1 Tranche (Insp Date + 30 Days)
    Scheduled --> Disbursed : 30 Days Elapsed
    Disbursed --> [*] : Complete
```

---

## 6. Process Flow: Capacity Capping & Banking Decision Logic

Visualizes the decision paths for enforcing the solar capacity cap (`BR-05`) and export forfeiture.

```mermaid
flowchart TD
    StartReading["Receive Monthly Meter Reading (Import I, Export E)"] --> CompareLoad{"Is Solar Capacity kWp > Sanctioned Load kW?"}
    
    CompareLoad -- "No (Capacity <= Load)" --> NormalNetting["Capacity Cap Inactive<br/>Effective Export = E<br/>Forfeited Units = 0"]
    
    CompareLoad -- "Yes (Capacity > Load)" --> CapActive["Capacity Cap Active (BR-05)"]
    CapActive --> CompareExport{"Is Export E > Import I?"}
    
    CompareExport -- "Yes" --> EnforceForfeiture["Effective Export = I (100% of Import)<br/>Forfeited Units = E - I<br/>Log and Print as 'FORFEITED'"]
    CompareExport -- "No" --> WithinCap["Effective Export = E<br/>Forfeited Units = 0"]
    
    NormalNetting --> ComputeNetFlow["Net Energy = I - Effective Export"]
    EnforceForfeiture --> ComputeNetFlow
    WithinCap --> ComputeNetFlow
    
    ComputeNetFlow --> CheckDirection{"Is Net Energy < 0?"}
    CheckDirection -- "Yes" --> DepositBank["Deposit |Net| into Energy Bank<br/>Bank Carries Forward to Next Month"]
    CheckDirection -- "No" --> CheckPositive{"Is Net Energy > 0?"}
    CheckPositive -- "Yes" --> PriorBankDraw["Draw Banked Units First (BR-03)<br/>Units Drawn = min(Bank, Net)<br/>Net Billed Units = Net - Drawn"]
    CheckPositive -- "No (Net == 0)" --> ZeroUnits["Net Billed Units = 0<br/>Bank Balance Unchanged"]
```

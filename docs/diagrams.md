# System Design Diagrams — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Reconciled to Implemented Two-Module System (`M1`–`M6`; Architecture & ER diagrams updated to `Decimal`, `application/main.py`, and separated `MonthlyBillRecord` / `PaymentAdjustmentRecord` / `CreditLedgerState` records)  
**Consistency Standard:** Aligned with [architecture.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/architecture.md), [data-dictionary.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/data-dictionary.md), [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md), and [module-ownership.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-ownership.md).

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
    APP["application/ — main.py, command_parser.py, orchestrator.py, report_formatter.py"]

    subgraph SHARED ["shared/ — Shared Contract & Types (Single Source of Truth)"]
        S_CORE["models/ (Frozen DTOs, Enums, IDs) · validators/ · config/ (ps081_rules.json, periods)<br/>config/precision.py (Decimal) · interfaces/ (Protocols) · exceptions/"]
    end

    subgraph M1 ["Module 1: modules/module_1_metering_billing/ — Dinesh Babu R S (2460360)"]
        M1_CONS["consumer/ & installation/<br/>(Registration, Links & Non-Solar)"]
        M1_VAL["meter_readings/<br/>(Valid/Dup/Missing/BR-10 PF & Avg)"]
        M1_NET["net_metering/<br/>(Cap FORFEITED, Net & Bank — BR-01, 03, 05)"]
        M1_BILL["billing/<br/>(Fixed, Slabs, Duty, Repo & Formatter — BR-02, 04, 07)"]
        M1_SVC["engine.py (MeteringBillingProtocol) + tests/ (21)"]
        M1_CONS --> M1_VAL --> M1_NET --> M1_BILL --> M1_SVC
    end

    subgraph M2 ["Module 2: modules/module_2_settlement_subsidy/ — Edwin Sam Liju (2460362)"]
        M2_SET["annual_settlement/<br/>(March Settlement Rs 3/kWh, History & Reset — BR-06)"]
        M2_CRED["credits/<br/>(Non-Cash Balance, Rollover & Int. Ban — BR-12)"]
        M2_SUB["subsidy/<br/>(Tiers, 90d Window, 10% Lapse & 30d Tranche — BR-08, 09)"]
        M2_PAY["payments/<br/>(Validation, Dup Guard, 15d Grace, 1.5% Int. — BR-11)"]
        M2_REP["reports/, boundary_validator.py & engine.py + tests/ (24)"]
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
    CONSUMER_RECORD ||--o| SOLAR_INSTALLATION_RECORD : "installs"
    CONSUMER_RECORD ||--o{ VALIDATED_READING_RECORD : "records"
    CONSUMER_RECORD ||--o{ MONTHLY_BILL_RECORD : "billed_to"
    CONSUMER_RECORD ||--o{ ANNUAL_SETTLEMENT_RECORD : "receives"
    CONSUMER_RECORD ||--o{ CREDIT_LEDGER_STATE : "tracks"
    CONSUMER_RECORD ||--o{ SUBSIDY_RECORD : "claims"
    CONSUMER_RECORD ||--o{ PAYMENT_ADJUSTMENT_RECORD : "submits"

    SOLAR_INSTALLATION_RECORD ||--o| SUBSIDY_RECORD : "qualifies"
    VALIDATED_READING_RECORD ||--|| MONTHLY_BILL_RECORD : "generates"
    MONTHLY_BILL_RECORD ||--|| PAYMENT_ADJUSTMENT_RECORD : "adjusted_by"
    ANNUAL_SETTLEMENT_RECORD ||--o{ CREDIT_LEDGER_STATE : "funds"

    CONSUMER_RECORD {
        string consumer_id PK
        string consumer_name
        string category "domestic | commercial"
        Decimal sanctioned_load_kw
        date connection_date
        boolean has_solar
    }

    SOLAR_INSTALLATION_RECORD {
        string installation_id PK
        string consumer_id FK
        Decimal capacity_kwp
        date commissioning_date
        boolean subsidy_eligible
    }

    VALIDATED_READING_RECORD {
        string reading_id PK
        string consumer_id FK
        int billing_year
        int billing_month
        Decimal raw_import_kwh
        Decimal raw_export_kwh
        Decimal validated_import_kwh
        Decimal validated_export_kwh
        string validation_status
        Decimal effective_export_kwh
        Decimal forfeited_kwh
        string export_cap_status
    }

    MONTHLY_BILL_RECORD {
        string bill_id PK
        string consumer_id FK
        string reading_id FK
        int billing_month
        int billing_year
        string settlement_year
        Decimal opening_bank_kwh
        Decimal net_units_kwh
        Decimal bank_drawn_kwh
        Decimal surplus_banked_kwh
        Decimal closing_bank_kwh
        Decimal net_billed_units_kwh
        Decimal billing_capacity_kw
        Decimal fixed_charge_rs
        Decimal energy_charge_rs
        Decimal duty_base_rs
        Decimal electricity_duty_rs
        Decimal gross_bill_rs
        date bill_date
        date due_date
    }

    ANNUAL_SETTLEMENT_RECORD {
        string settlement_id PK
        string consumer_id FK
        string settlement_year
        Decimal march_bank_kwh
        Decimal feed_in_tariff_rate_rs "Rs 3.00"
        Decimal credit_note_amount_rs
        boolean credit_note_issued
        boolean bank_reset_confirmed
        date settlement_date
    }

    CREDIT_LEDGER_STATE {
        string consumer_id FK
        int billing_year
        int billing_month
        Decimal opening_credit_rs
        Decimal credit_added_rs
        Decimal credit_applied_to_bill_rs
        Decimal closing_credit_rs
    }

    SUBSIDY_RECORD {
        string subsidy_id PK
        string installation_id FK
        string consumer_id FK
        Decimal capacity_kwp
        Decimal base_subsidy_rs
        date commissioning_date
        date inspection_date
        string inspection_result "PASS | FAIL | PENDING"
        int days_to_inspection
        boolean is_lapsed
        Decimal penalty_deduction_rs
        Decimal final_subsidy_rs
        date scheduled_disbursement_date
        string status
    }

    PAYMENT_ADJUSTMENT_RECORD {
        string payment_id PK
        string bill_id FK
        string consumer_id FK
        string settlement_year
        date payment_date
        Decimal credit_offset_applied_rs
        Decimal bill_principal_after_credit_rs
        int days_late
        Decimal late_interest_base_rs
        Decimal late_interest_rs
        Decimal total_payable_rs
        Decimal amount_paid_rs
        Decimal outstanding_balance_rs
        string payment_status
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

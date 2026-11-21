# Software Architecture Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Complete (Week 1 Design Phase)  
**Proposed Language:** Python 3.11+ (Standard Library + pytest for testing)  
**Architecture Pattern:** Layered Modular Pipeline (Command-File Driven)  
**Target Audience:** Two-member student team (Dinesh Babu R S & Edwin Sam Liju), faculty evaluators, and viva examiners  

---

## 1. Architecture Overview

The software architecture for **PS-081** is deliberately designed to be clean, modular, and beginner-friendly, strictly avoiding over-engineered frameworks, microservices, external databases, or web stacks. 

The application is structured as a **Layered Modular Pipeline** operating in three distinct tiers:
1. **Data Ingestion & Master Management Layer:** Reads and validates input files, registering consumer and solar installation records.
2. **Core Domain & Calculation Engine Layer:** Implements pure, deterministic domain logic (plausibility validation, capacity capping, energy banking, slab tariffs, electricity duty, annual settlement, and subsidy rules).
3. **Settlement, Payment & Output Layer:** Manages non-cash credit notes, payment records with late interest, and outputs formatted monthly ledgers, annual credit notes, and subsidy schedules.

```
┌─────────────────────────────────────────────────────────────┐
│                 Input Layer (Command Files)                 │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│           Core Modules (Pure Python Domain Logic)           │
│  ┌────────────────────────┐    ┌─────────────────────────┐  │
│  │ consumer_installation  │    │      meter_reading      │  │
│  └───────────┬────────────┘    └────────────┬────────────┘  │
│              │                              │               │
│              └──────────────┬───────────────┘               │
│                             │                               │
│              ┌──────────────▼───────────────┐               │
│              │         net_metering         │               │
│              └──────────────┬───────────────┘               │
│                             │                               │
│              ┌──────────────▼───────────────┐               │
│              │           billing            │               │
│              └──────────────┬───────────────┘               │
│                             │                               │
│              ┌──────────────┴───────────────┐               │
│              │                              │               │
│     ┌────────▼──────────┐         ┌─────────▼─────────┐     │
│     │ annual_settlement │         │      subsidy      │     │
│     └────────┬──────────┘         └─────────┬─────────┘     │
│              │                              │               │
│              └──────────────┬───────────────┘               │
│                             │                               │
│              ┌──────────────▼───────────────┐               │
│              │           payment            │               │
│              └──────────────┬───────────────┘               │
└─────────────────────────────┼───────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────┐
│              Output Layer (ledger_reporting)                │
│   • Monthly Ledgers  • Credit Notes  • Subsidy Schedules    │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Responsibilities of Each Module

The system is partitioned into eight focused modules, each mapping directly to assignments requirements:

### Module 1: `consumer_installation` (Consumer & Solar Installation Management)
- **Primary Owner:** Dinesh Babu R S
- **Responsibilities:**
  - Loads, stores, and validates consumer profile records (category `domestic` / `commercial`, sanctioned load in kW, connection date).
  - Loads, stores, and validates solar installation records (solar capacity in kWp, commissioning date, subsidy eligibility).
  - Provides query functions to retrieve prosumer specifications by `consumer_id`.

### Module 2: `meter_reading` (Meter Reading Ingestion & Validation)
- **Primary Owner:** Dinesh Babu R S
- **Responsibilities:**
  - Ingests monthly bidirectional meter reading records (import kWh, export kWh).
  - Executes the 0.25 plant capacity factor plausibility check (`BR-10`):
    $$\text{Max Plausible Export} = \text{Capacity (kWp)} \times 24 \times \text{Days} \times 0.25$$
  - Flags implausible readings as `REJECTED_IMPLAUSIBLE`.
  - Computes historical fallback estimations using the average of the last 3 accepted months.
  - Maintains the history of accepted versus estimated readings.

### Module 3: `net_metering` (Net Calculation, Capacity Cap & Banking)
- **Primary Owner:** Dinesh Babu R S
- **Responsibilities:**
  - Enforces solar capacity cap (`BR-05`): If solar capacity $>$ sanctioned load, caps export at 100% of import and marks excess as `FORFEITED`.
  - Calculates net units (`BR-01`): $\text{Net} = \text{Import} - \text{Effective Export}$.
  - Manages surplus energy banking: deposits negative net energy into the bank.
  - Manages banked unit drawdown (`BR-03`): draws banked units first before slab computation in positive-net months.
  - Maintains running month-to-month bank balances.

### Module 4: `billing` (Tariff Slabs, Fixed Charges & Electricity Duty)
- **Primary Owner:** Dinesh Babu R S
- **Responsibilities:**
  - Calculates monthly fixed charges (`BR-04`) based on $\max(\text{Sanctioned Load}, \text{Solar Capacity})$.
  - Evaluates energy charges (`BR-02`) on net billed units:
    - Domestic progressive slabs (0–100, 101–200, 201–300, >300 kWh).
    - Commercial flat rate of Rs 9.00/kWh.
  - Computes statutory electricity duty (`BR-07`): 9% domestic, 6% commercial on energy charge.
  - Calculates total monthly bill amount before credit adjustments.

### Module 5: `annual_settlement` (March Settlement & Credit Notes)
- **Primary Owner:** Edwin Sam Liju
- **Responsibilities:**
  - Detects the end of the settlement year (March billing cycle).
  - Settles remaining banked units at the feed-in tariff of Rs 3.00/kWh (`BR-06`).
  - Generates non-cash Credit Notes adjustable strictly against future electricity bills.
  - Suppresses credit note generation if March banked units are 0.
  - Resets the prosumer's banked energy balance to zero on 1 April.
  - Tracks unutilized credit note balances across subsequent billing cycles (`BR-12`).

### Module 6: `subsidy` (Subsidy Calculation, Inspection & Disbursement)
- **Primary Owner:** Edwin Sam Liju
- **Responsibilities:**
  - Validates subsidy eligibility (domestic installations commissioned on or after 1 April) (`BR-08`).
  - Computes tiered central subsidy: first 2 kW @ Rs 30,000/kW; 3rd kW @ Rs 18,000; capped at Rs 78,000.
  - Evaluates inspection timelines (`BR-09`):
    - Validates if inspection date $-$ commissioning date $\le 90$ days.
    - If $> 90$ days, flags application as `LAPSED`, requiring re-filing with a 10% penalty reduction ($0.90 \times \text{Base Subsidy}$).
  - Calculates disbursement date: exactly 30 days after inspection `PASS`.

### Module 7: `payment` (Payment Tracking & Late Payment Interest)
- **Primary Owner:** Edwin Sam Liju
- **Responsibilities:**
  - Records bill payment dates against generation dates.
  - Enforces the 15-day grace period (`BR-11`).
  - Computes prorated simple interest at 1.5% per month on unpaid energy and fixed charges when payment is delayed.
  - Ensures credit notes offset energy, fixed charge, and duty, but **strictly never offset late-payment interest**.

### Module 8: `ledger_reporting` (Output Formatting & Report Generation)
- **Primary Owner:** Edwin Sam Liju
- **Responsibilities:**
  - Generates formatted monthly consumer ledgers showing import, export, banked units, billed units, charges, duty, and amounts.
  - Formats and outputs annual settlement credit notes.
  - Formats and outputs subsidy disbursement schedules.
  - Formats audit exception reports for implausible readings, estimations, and forfeitures.

---

## 3. Inter-Module Communication

- **In-Memory Data Transfer Objects (DTOs):** Modules communicate using clean, typed Python data structures (`dataclass` or `NamedTuple`).
- **No Global Mutable State:** State is encapsulated within domain service classes or passed explicitly into calculation functions.
- **Pure Functions for Calculations:** All tariff, banking, interest, and subsidy formulas are implemented as pure, deterministic functions that take inputs and return calculation result objects. This guarantees 100% testability with `pytest`.

---

## 4. Data Flow Between Modules

```
[Master Input Data]
       │
       ▼
[consumer_installation] ──(Consumer & Solar Specs)──┐
                                                    │
[Meter Reading Inputs]                              │
       │                                            │
       ▼                                            │
[meter_reading] ────(Plausibility Validated Readings)─┤
                                                    │
                                                    ▼
                                            [net_metering]
                                                    │
                           (Net Billed Units, Bank State, Forfeited)
                                                    │
                                                    ▼
                                                [billing]
                                                    │
                                      (Fixed, Energy, Duty, Gross Bill)
                                                    │
                                                    ▼
                                            [annual_settlement]
                                                    │
                                        (Credit Notes, March Reset)
                                                    │
                                                    ▼
                                                [payment]
                                                    │
                                     (Late Interest, Bill Offsets)
                                                    │
                                                    ▼
                                            [ledger_reporting]
                                                    │
                                                    ▼
                                            [Output Ledgers]
```

---

## 5. Why This Architecture is Suitable for a College Capstone

1. **Clear Division of Labor:** Exactly partitions into Dinesh's ownership (metering, validation, netting, billing) and Edwin's ownership (settlement, subsidy, payments, reporting).
2. **Zero Framework Overhead:** Uses pure standard library Python 3.11 with no third-party web frameworks, ORMs, or database servers.
3. **High Testability:** Every calculation module can be unit-tested in isolation using `pytest` without mocking complex databases.
4. **Viva-Ready Clarity:** Evaluators can inspect any single module and immediately understand which business rule it executes. Live code modification during viva can be performed without breaking distant dependencies.

---

## 6. Module Dependencies

```
consumer_installation: None (Foundation)
meter_reading:         consumer_installation
net_metering:          consumer_installation, meter_reading
billing:               consumer_installation, net_metering
annual_settlement:     consumer_installation, net_metering
subsidy:               consumer_installation
payment:               billing, annual_settlement
ledger_reporting:      all modules (Consolidated output)
```

---

## 7. Modular Architecture Diagram (Mermaid)

```mermaid
classDiagram
    direction TB

    class ConsumerInstallation {
        +register_consumer()
        +register_solar_installation()
        +get_consumer()
        +get_installation()
    }

    class MeterReadingService {
        +validate_reading()
        +check_plausibility()
        +estimate_from_history()
    }

    class NetMeteringService {
        +apply_capacity_cap()
        +calculate_net()
        +draw_banked_units()
        +add_surplus_to_bank()
    }

    class BillingEngine {
        +calculate_fixed_charge()
        +calculate_slab_energy_charge()
        +calculate_commercial_charge()
        +calculate_electricity_duty()
    }

    class AnnualSettlementService {
        +process_march_settlement()
        +generate_credit_note()
        +reset_bank_april()
        +track_credit_balance()
    }

    class SubsidyService {
        +evaluate_eligibility()
        +compute_tiered_subsidy()
        +verify_inspection_timeline()
        +schedule_disbursement()
    }

    class PaymentService {
        +record_payment()
        +calculate_late_interest()
        +apply_credit_offset()
    }

    class LedgerReportingService {
        +generate_monthly_ledger()
        +generate_annual_credit_note()
        +generate_subsidy_schedule()
        +generate_audit_log()
    }

    MeterReadingService --> ConsumerInstallation : reads specs
    NetMeteringService --> ConsumerInstallation : reads load & capacity
    NetMeteringService --> MeterReadingService : gets validated readings
    BillingEngine --> ConsumerInstallation : reads category & load
    BillingEngine --> NetMeteringService : gets net billed units
    AnnualSettlementService --> NetMeteringService : gets March bank balance
    PaymentService --> BillingEngine : gets bill amounts
    PaymentService --> AnnualSettlementService : adjusts credit notes
    LedgerReportingService ..> BillingEngine : formats bills
    LedgerReportingService ..> AnnualSettlementService : formats credit notes
    LedgerReportingService ..> SubsidyService : formats subsidy
```

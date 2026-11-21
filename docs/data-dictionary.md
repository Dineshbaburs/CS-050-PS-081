# Data Dictionary Specification — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081: Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Document Status:** Complete (Week 1 Design Phase)  
**Scope:** Design-only conceptual data models and entity attributes; no physical database implementation code.  
**Primary Reference:** Official PS-081 Assignment Brief and `docs/business-rules.md`  

---

## 1. Simple Explanation of the Data Model

The data model for the Rooftop Solar Net-Metering Engine represents the business reality of an electricity distribution company (DISCOM) managing solar prosumers:
1. A **Consumer** is an electricity subscriber with a sanctioned grid capacity.
2. A **Solar Installation** represents the physical rooftop photovoltaic system installed on the consumer's premises.
3. Every month, a **Meter Reading** records how much electricity flowed in from the grid (import) and out to the grid (export), along with flags indicating whether the reading was physically plausible or estimated.
4. The **Monthly Bill Ledger** tracks the monthly accounting: net energy, energy drawn from or deposited into the energy bank, tariff charges, fixed charges, electricity duty, and total amount due.
5. In March, an **Annual Settlement Record** is created to settle remaining banked energy into a monetary credit note at the official feed-in tariff.
6. A **Subsidy Record** manages central capital subsidies, tracking installation commissioning, technical inspection dates, lapse penalties, and scheduled disbursement dates.
7. A **Payment Record** tracks payments, calculates late payment interest if paid after the 15-day grace period, and tracks credit note offsets.

---

## 2. Entity Definitions

### 1. `Consumer`
- **Purpose:** Stores core registration details of electricity consumers and prosumers.
- **Primary Key:** `consumer_id`
- **Foreign Keys:** None
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `consumer_id` | String | PK, Unique | Required | Non-empty alphanumeric string (e.g. `C101`) | Unique identifier for consumer |
  | `consumer_name` | String | - | Required | Non-empty string | Name of the consumer or business |
  | `category` | String (Enum) | - | Required | Must be either `'domestic'` or `'commercial'` | Tariff category determining slab structure and duty |
  | `sanctioned_load_kw` | Float | - | Required | Numeric $> 0.0$ | Approved grid connection load in kW |
  | `connection_date` | Date | - | Required | Valid ISO 8601 Date (`YYYY-MM-DD`) | Date of initial electricity connection |
- **Relationships:**
  - One-to-One (or One-to-Zero) with `SolarInstallation` (a consumer may have at most one solar plant).
  - One-to-Many with `MeterReading` (one reading per billing month).
  - One-to-Many with `MonthlyBillLedger`.
  - One-to-Many with `AnnualSettlementRecord`.

---

### 2. `SolarInstallation`
- **Purpose:** Stores technical and regulatory specifications of the rooftop solar photovoltaic system.
- **Primary Key:** `installation_id`
- **Foreign Keys:** `consumer_id` (references `Consumer.consumer_id`)
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `installation_id` | String | PK, Unique | Required | Non-empty alphanumeric string (e.g. `SOL-101`) | Unique installation identifier |
  | `consumer_id` | String | FK | Required | Must match valid `Consumer.consumer_id` | Linked consumer identifier |
  | `capacity_kwp` | Float | - | Required | Numeric $> 0.0$ | Peak DC capacity in kWp |
  | `commissioning_date` | Date | - | Required | Valid ISO 8601 Date (`YYYY-MM-DD`) | Date system was commissioned |
  | `subsidy_eligible` | Boolean | - | Required | True/False | Whether installation qualifies for central subsidy |
- **Relationships:**
  - Belongs to `Consumer`.
  - One-to-One with `SubsidyRecord` (if domestic and eligible).

---

### 3. `MeterReading`
- **Purpose:** Records bidirectional electricity meter readings for each consumer per billing cycle.
- **Primary Key:** `reading_id` (or composite `consumer_id` + `billing_month`)
- **Foreign Keys:** `consumer_id` (references `Consumer.consumer_id`)
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `reading_id` | String | PK, Unique | Required | Non-empty alphanumeric string | Unique reading identifier |
  | `consumer_id` | String | FK | Required | Must match valid `Consumer.consumer_id` | Linked consumer |
  | `billing_year` | Integer | - | Required | $2000 \le \text{Year} \le 2099$ | Calendar year of reading |
  | `billing_month` | Integer | - | Required | $1 \le \text{Month} \le 12$ | Billing month (1 = Jan, 12 = Dec) |
  | `import_kwh` | Float | - | Required | Numeric $\ge 0.0$ | Electricity drawn from grid in kWh |
  | `export_kwh` | Float | - | Required | Numeric $\ge 0.0$ | Solar electricity sent to grid in kWh |
  | `is_valid` | Boolean | - | Required | Derived via `BR-10` | True if passed 0.25 plant factor check |
  | `is_estimated` | Boolean | - | Required | Derived | True if values were estimated from prior 3 months |
  | `effective_export_kwh` | Float | - | Required | Derived via `BR-05` | Export eligible for netting after capacity cap |
  | `forfeited_kwh` | Float | - | Required | Derived via `BR-05` | Export forfeited due to capacity cap breach |
- **Relationships:**
  - Belongs to `Consumer`.
  - Processed into `MonthlyBillLedger`.

---

### 4. `MonthlyBillLedger`
- **Purpose:** Stores comprehensive monthly accounting, banking, tariff, and billing results.
- **Primary Key:** `ledger_id`
- **Foreign Keys:** `consumer_id` (references `Consumer.consumer_id`), `reading_id` (references `MeterReading.reading_id`)
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `ledger_id` | String | PK, Unique | Required | Non-empty alphanumeric string | Unique ledger entry identifier |
  | `consumer_id` | String | FK | Required | Valid `Consumer` | Linked consumer |
  | `billing_month` | Integer | - | Required | 1 to 12 | Billing month |
  | `billing_year` | Integer | - | Required | Valid year | Billing year |
  | `opening_bank_kwh`| Float | - | Required | $\ge 0.0$ | Bank balance at start of month |
  | `net_units_kwh` | Float | - | Required | Numeric | $\text{Import} - \text{Effective Export}$ |
  | `bank_drawn_kwh` | Float | - | Required | $\ge 0.0$ | Banked energy drawn to offset positive net |
  | `surplus_banked_kwh`| Float | - | Required | $\ge 0.0$ | Surplus energy deposited into bank |
  | `closing_bank_kwh`| Float | - | Required | $\ge 0.0$ | Bank balance at end of month |
  | `net_billed_units`| Float | - | Required | $\ge 0.0$ | Units billed under tariff slabs ($\text{Net} - \text{Drawn}$) |
  | `fixed_charge_rs` | Float | - | Required | $\ge 0.0$ | Fixed charge on $\max(\text{Load}, \text{Capacity})$ |
  | `energy_charge_rs`| Float | - | Required | $\ge 0.0$ | Telescopic slab or flat energy charge |
  | `duty_rs` | Float | - | Required | $\ge 0.0$ | Statutory electricity duty (9% or 6%) |
  | `total_bill_rs` | Float | - | Required | $\ge 0.0$ | $\text{Fixed} + \text{Energy} + \text{Duty}$ |
  | `credit_offset_rs`| Float | - | Required | $\ge 0.0$ | Offset applied from annual credit note |
  | `net_payable_rs` | Float | - | Required | $\ge 0.0$ | Final amount payable by consumer |
  | `bill_date` | Date | - | Required | Valid Date | Date bill is issued |
  | `due_date` | Date | - | Required | Valid Date | Date bill is due ($\text{Bill Date} + 15\text{ days}$) |
- **Relationships:**
  - References `Consumer` and `MeterReading`.
  - Linked to `PaymentRecord`.

---

### 5. `AnnualSettlementRecord`
- **Purpose:** Records annual settlement of banked units at feed-in tariff in March and tracks credit note utilization.
- **Primary Key:** `settlement_id`
- **Foreign Keys:** `consumer_id` (references `Consumer.consumer_id`)
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `settlement_id` | String | PK, Unique | Required | Non-empty alphanumeric string | Unique settlement identifier |
  | `consumer_id` | String | FK | Required | Valid `Consumer` | Linked consumer |
  | `settlement_year` | String | - | Required | e.g. `'2026-2027'` | Financial settlement year |
  | `march_bank_kwh` | Float | - | Required | $\ge 0.0$ | Banked units remaining at end of March |
  | `feed_in_tariff_rate`| Float | - | Required | Constant Rs 3.00 | Feed-in rate per kWh |
  | `credit_note_amount`| Float | - | Required | $\ge 0.0$ | $\text{March Bank} \times \text{Rs } 3.00$ |
  | `credit_balance_remaining`| Float | - | Required | $\ge 0.0$ | Remaining unexhausted credit note balance |
  | `settlement_date` | Date | - | Required | 31 March of settlement year | Date of settlement |
- **Relationships:**
  - Belongs to `Consumer`.
  - Offsets future `MonthlyBillLedger` entries.

---

### 6. `SubsidyRecord`
- **Purpose:** Tracks government subsidy computation, inspection compliance, lapse penalties, and disbursement schedules.
- **Primary Key:** `subsidy_id`
- **Foreign Keys:** `consumer_id` (references `Consumer.consumer_id`), `installation_id` (references `SolarInstallation.installation_id`)
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `subsidy_id` | String | PK, Unique | Required | Non-empty alphanumeric string | Unique subsidy record ID |
  | `installation_id` | String | FK | Required | Valid `SolarInstallation` | Linked solar installation |
  | `consumer_id` | String | FK | Required | Valid `Consumer` | Linked consumer |
  | `solar_capacity_kwp`| Float | - | Required | $> 0.0$ | Capacity in kWp |
  | `base_subsidy_rs` | Float | - | Required | $\ge 0.0$, max Rs 78,000 | Base subsidy under BR-08 |
  | `commissioning_date`| Date | - | Required | Valid Date | Commissioning date |
  | `inspection_date` | Date | - | Optional | Valid Date | Date physical inspection was held |
  | `inspection_result` | String (Enum)| - | Optional | `'PASS'`, `'FAIL'`, or `'PENDING'` | Result of technical inspection |
  | `days_to_inspection`| Integer | - | Optional | $\ge 0$ | $\text{Inspection Date} - \text{Commissioning Date}$ |
  | `is_lapsed` | Boolean | - | Required | True if days $> 90$ | Whether application lapsed |
  | `penalty_deduction_rs`| Float | - | Required | $\ge 0.0$ | 10% penalty if re-filed after lapse |
  | `final_subsidy_rs` | Float | - | Required | $\ge 0.0$ | Final approved subsidy amount |
  | `disbursement_date` | Date | - | Optional | $\text{Inspection Date} + 30\text{ days}$ | Scheduled release date |
  | `disbursement_status`| String (Enum)| - | Required | `'SCHEDULED'`, `'DISBURSED'`, `'LAPSED'`, `'REJECTED'` | Disbursement state |
- **Relationships:**
  - Linked to `SolarInstallation` and `Consumer`.

---

### 7. `PaymentRecord`
- **Purpose:** Records billing payments, delay durations, late interest calculations, and credit note offsets.
- **Primary Key:** `payment_id`
- **Foreign Keys:** `consumer_id` (references `Consumer.consumer_id`), `ledger_id` (references `MonthlyBillLedger.ledger_id`)
- **Fields:**
  | Field Name | Data Type | Constraint | Required / Optional | Validation Rule | Description |
  |---|---|---|---|---|---|
  | `payment_id` | String | PK, Unique | Required | Non-empty alphanumeric string | Unique payment transaction ID |
  | `ledger_id` | String | FK | Required | Valid `MonthlyBillLedger` | Linked monthly bill |
  | `consumer_id` | String | FK | Required | Valid `Consumer` | Linked consumer |
  | `payment_date` | Date | - | Required | Valid Date | Date payment was received |
  | `amount_paid` | Float | - | Required | $\ge 0.0$ | Amount paid by consumer |
  | `days_late` | Integer | - | Required | $\ge 0$ | $\max(0, \text{Payment Date} - \text{Due Date})$ |
  | `late_interest_rs` | Float | - | Required | $\ge 0.0$ | 1.5%/month prorated simple interest |
  | `credit_applied_rs` | Float | - | Required | $\ge 0.0$ | Credit note applied to principal charges |
- **Relationships:**
  - References `MonthlyBillLedger` and `Consumer`.

---

## 3. Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    CONSUMER ||--o| SOLAR_INSTALLATION : owns
    CONSUMER ||--o{ METER_READING : generates
    CONSUMER ||--o{ MONTHLY_BILL_LEDGER : billed_to
    CONSUMER ||--o{ ANNUAL_SETTLEMENT : receives
    CONSUMER ||--o{ SUBSIDY_RECORD : entitled_to
    CONSUMER ||--o{ PAYMENT_RECORD : makes

    SOLAR_INSTALLATION ||--o| SUBSIDY_RECORD : qualifies_for

    METER_READING ||--|| MONTHLY_BILL_LEDGER : processed_into
    MONTHLY_BILL_LEDGER ||--o{ PAYMENT_RECORD : settled_by
    ANNUAL_SETTLEMENT ||--o{ MONTHLY_BILL_LEDGER : offsets

    CONSUMER {
        string consumer_id PK
        string consumer_name
        string category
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
        float feed_in_tariff_rate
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
        string inspection_result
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

## 4. Explicit Design Assumptions

1. **One Solar Installation per Consumer:** In the assignment scope (15 consumers, 10 solar installations), each prosumer has at most one rooftop solar system.
2. **Monthly Grain:** Meter readings occur exactly once per calendar month per consumer.
3. **Settlement Year Cycle:** The financial settlement cycle runs strictly from April (Month 4) to March (Month 3 of subsequent calendar year).
4. **Credit Note Non-Expiry:** Unused credit note balances carry forward indefinitely to offset subsequent energy bills until fully exhausted, but can never be converted into cash.

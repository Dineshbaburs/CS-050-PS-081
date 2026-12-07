# Module 2 — Annual Settlement, Subsidy and Payment Engine (`modules/module_2_settlement_subsidy/`)

**Project:** CS-050 · PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Module Owner:** **Edwin Sam Liju (`2460362`)** (`edwin.sam@btech.christuniversity.in`)  
**Milestone:** `M3 — Module 2 Implementation`  
**Contract Implemented:** `shared.interfaces.SettlementSubsidyProtocol`

---

## 1. Purpose & Functional Structure

Module 2 independently implements annual March energy-bank settlement, non-cash credit-note rollover and bill-principal offsets, central capital subsidy eligibility/tiers/90-day inspection timelines, cash payment tracking with simple late-payment interest, and calculation-free financial reporting specified in the official PS-081 assignment brief — strictly isolated from Module 1 (`module_1_metering_billing`) and importing only from `shared/`.

```text
modules/module_2_settlement_subsidy/
├── __init__.py                         # Exports Module2SettlementSubsidyEngine & boundary validators
├── boundary_validator.py               # Strict Module 1 DTO contract validation (never recalculates bills)
├── engine.py                           # Facade implementing SettlementSubsidyProtocol + atomic commit
├── annual_settlement/                  # BR-06 March settlement @ Rs 3.00/kWh, EC-07 zero suppression, history
├── credits/                            # BR-06/BR-12 non-cash ledger, EC-08 rollover, EC-12 interest offset ban
├── subsidy/                            # BR-08 tiers (30k/18k/78k cap, 2.5 kW -> 69k), BR-09 90d/10%/+30d tranche
├── payments/                           # BR-11 payment validation, duplicate guards, 15d grace, 1.5%/mo simple interest
├── reports/                            # Calculation-free Credit Note, Subsidy Schedule & Decimal summary formatters
├── tests/                              # Standalone Module 2 pytest suite (24 tests) + sample_inputs.json
└── README.md                           # Module documentation, contract inputs, sample usage & viva notes
```

---

## 2. Official Business Rules Implemented

| Rule | Responsibility | Implementation Location |
|---|---|---|
| **`BR-06` / `EC-07`** | March remaining `closing_bank_kwh * Rs 3.00/kWh` non-cash Credit Note; suppressed when zero bank; confirms `1 April` reset | `annual_settlement/{calculator.py,repository.py,manager.py}` |
| **`BR-08` / `EC-03` / `EC-05` / `EC-14`** | Domestic subsidy (`<=2 kW @ 30k`, `2..3 @ 18k`, cap `78k`, `2.5 kW -> 69k`); commercial & non-solar excluded (`Rs 0.00`); `31 March` & flag ambiguity hooks isolated cleanly | `subsidy/{eligibility.py,calculator.py}` |
| **`BR-09` / `EC-04`** | Technical inspection within `90` days (`PASS -> 100%`, single tranche `+30` days); Day `91+` (`LAPSED`, re-file `10%` deduction); `FAIL -> REJECTED` | `subsidy/{inspection.py,repository.py,manager.py}` |
| **`BR-11` / `EC-11` / `EC-12`** | `15`-day grace (`Day 15` Rs `0`, `Day 16+` `1.5%/mo` prorated simple interest on `fixed + energy` excluding duty); duplicate guards & proration/start hooks | `payments/{interest.py,repository.py,manager.py}` |
| **`BR-12` / `EC-08`** | Non-cash credit notes offset bill principal (`gross_bill_rs`) only, roll remainder across April–March bills, and never offset late interest (`EC-12`) | `credits/{repository.py,manager.py}` |
| **Reports** | Calculation-free Credit Note (omitting `EC-07` zero-bank notes), Subsidy Disbursement Schedule, and exact `Decimal` summary reports | `reports/{credit_note_report.py,subsidy_schedule_report.py,summary_report.py}` |

**Separation from Module 1 & Billing Logic:** Module 2 validates incoming `MonthlyBillRecord`, `ConsumerRecord`, `SolarInstallationRecord`, `InspectionEventInput`, and `PaymentInput` DTOs through `boundary_validator.py` and `shared.validators`, never recalculates tariff slabs, net units, or electricity duty, and stores money values strictly in `decimal.Decimal`.

---

## 3. Sample Input & Output

Sample standalone contract fixture file: [tests/sample_inputs.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_2_settlement_subsidy/tests/sample_inputs.json) (covers domestic prosumer `C201` with `2.5 kWp` Day-90 subsidy + March bank settlement + April/May credit rollover & late fee, commercial `C202`, and non-solar `C203`).

### Usage Example

```python
from datetime import date
from decimal import Decimal
import json
from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig
from shared.models import (
    ConsumerCategory,
    ConsumerRecord,
    InspectionEventInput,
    InspectionResult,
    MonthlyBillRecord,
    PaymentInput,
    SolarInstallationRecord,
)
from modules.module_2_settlement_subsidy import Module2SettlementSubsidyEngine

raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
raw["payment"]["proration_denominator_policy"] = "30_days"
raw["payment"]["late_day_count_start_policy"] = "from_due_date"
engine = Module2SettlementSubsidyEngine(config=EngineConfig.from_mapping(raw))

consumer = ConsumerRecord("C201", "Lakshmi Menon", ConsumerCategory.DOMESTIC, Decimal("3.0"), date(2024, 5, 1), has_solar=True)
installation = SolarInstallationRecord("SOL-201", "C201", Decimal("2.5"), date(2025, 4, 1), True)
inspection = InspectionEventInput("C201", "SOL-201", date(2025, 6, 30), InspectionResult.PASS)
subsidy = engine.evaluate_subsidy(consumer, installation, inspection)

march_bill = MonthlyBillRecord(
    "BILL:C201:2026-03", "C201", "C201:2026-03", 2026, 3, "2025-2026",
    Decimal("600"), Decimal("-100"), Decimal("0"), Decimal("100"), Decimal("500"),
    Decimal("0"), Decimal("3.0"), Decimal("150.00"), Decimal("0.00"), Decimal("0.00"),
    Decimal("0.00"), Decimal("150.00"), date(2026, 3, 1), date(2026, 3, 16), True,
)
settlement = engine.process_march_settlement(march_bill)

apr_bill = MonthlyBillRecord(
    "BILL:C201:2026-04", "C201", "C201:2026-04", 2026, 4, "2026-2027",
    Decimal("0"), Decimal("150"), Decimal("0"), Decimal("0"), Decimal("0"),
    Decimal("150"), Decimal("3.0"), Decimal("150.00"), Decimal("600.00"), Decimal("600.00"),
    Decimal("50.00"), Decimal("800.00"), date(2026, 4, 1), date(2026, 4, 16), False,
)
engine.apply_bill_credit_offset(apr_bill)

may_bill = MonthlyBillRecord(
    "BILL:C201:2026-05", "C201", "C201:2026-05", 2026, 5, "2026-2027",
    Decimal("0"), Decimal("200"), Decimal("0"), Decimal("0"), Decimal("0"),
    Decimal("200"), Decimal("3.0"), Decimal("150.00"), Decimal("850.00"), Decimal("850.00"),
    Decimal("90.00"), Decimal("1090.00"), date(2026, 5, 1), date(2026, 5, 16), False,
)
engine.record_payment(may_bill, PaymentInput("PAY-201-MAY", "C201", "BILL:C201:2026-05", date(2026, 5, 26), Decimal("395.00")))

print(engine.format_credit_note_report(settlement))
print(engine.format_subsidy_schedule_report([subsidy]))
print(engine.format_settlement_summary_report("C201"))
```

### Sample Output (`C201` — Credit Note, Subsidy Schedule & Payment Summary)

```text
==============================================================
ANNUAL SETTLEMENT CREDIT NOTE — SET:C201:2025-2026
Consumer           : C201
Settlement Year    : 2025-2026
Settlement Date    : 2026-03-31
March Bank Balance : 500 kWh
Feed-in Tariff     : Rs 3.00/kWh
Credit Note Amount : Rs 1,500.00
Settlement Mode    : NON-CASH CREDIT NOTE (Future Bill Offset Only)
April 1 Bank Reset : YES (Effective 1 April)
==============================================================
======================================================================================
SUBSIDY DISBURSEMENT SCHEDULE (CS-050 · PS-081)
--------------------------------------------------------------------------------------
SUB:C201:SOL-201 | C201 | SOL-201 | 2.5 kWp | Comm: 2025-04-01 | Insp: 2025-06-30 (PASS, d=90) | Status: APPROVED_SCHEDULED | Base: Rs 69,000.00 | Penalty: Rs 0.00 | Final: Rs 69,000.00 | Payout: 2025-07-30
--------------------------------------------------------------------------------------
Total Records: 1 | Base Total: Rs 69,000.00 | Penalty Total: Rs 0.00 | Final Disbursement: Rs 69,000.00
======================================================================================
==============================================================
MODULE 2 SETTLEMENT & PAYMENT SUMMARY — C201
Annual Settlements : 1 (Credits Issued: Rs 1,500.00)
Credit Ledger Rows : 3 | Active Credit Balance: Rs 0.00
Bills Tracked      : 2
  Gross Bills Sum  : Rs 1,890.00
  Credit Offsets   : Rs 1,500.00
  Late Interest    : Rs 5.00
  Total Payable    : Rs 395.00
  Amount Paid      : Rs 395.00
  Outstanding Bal. : Rs 0.00
==============================================================
```

---

## 4. Running Module 2 Tests

```powershell
# Run Module 2 independent test suite only
.\.venv\Scripts\python.exe -m pytest modules/module_2_settlement_subsidy/tests -v

# Run all currently implemented tests (shared + Module 1 + Module 2)
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 5. Viva Defense Quick Notes (`10 SECONDS` Rubric)

1. **Why must Credit Notes never offset late-payment interest (`EC-12`)?**  
   PS-081 `BR-11` requires overdue bills (`> 15` days post `bill_date`) to accrue `1.5%/mo` simple interest on unpaid energy and fixed charges while prohibiting credit notes from absorbing late interest. `credits/manager.py` caps credit deductions strictly at `gross_bill_rs` (`bill_principal_after_credit_rs`), leaving `late_interest_rs` payable in cash.
2. **Why does Module 2 read `fixed_charge_rs` and `energy_charge_rs` separately instead of recalculating from tariffs?**  
   Late interest accrues strictly on `(fixed_charge_rs + energy_charge_rs)` excluding `electricity_duty_rs`. Consuming Module 1's itemized `MonthlyBillRecord` fields directly prevents duplicating `BR-02`/`BR-04`/`BR-07` rules inside Module 2.

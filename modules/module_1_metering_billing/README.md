# Module 1 — Solar Metering and Billing Engine (`modules/module_1_metering_billing/`)

**Project:** CS-050 · PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Module Owner:** **Dinesh Babu R S (`2460360`)** (`dinesh.babu@btech.christuniversity.in`)  
**Milestone:** `M2 — Module 1 Implementation`  
**Contract Implemented:** `shared.interfaces.MeteringBillingProtocol`

---

## 1. Purpose & Functional Structure

Module 1 independently implements all consumer registration, rooftop solar linking, monthly meter reading validation/estimation, capacity capping, energy banking, and monthly electricity billing rules specified in the official PS-081 assignment brief — strictly isolated from Module 2 (`module_2_settlement_subsidy`) and importing only from `shared/`.

```text
modules/module_1_metering_billing/
├── __init__.py                         # Exports Module1MeteringBillingEngine
├── engine.py                           # Facade implementing MeteringBillingProtocol + atomic state commit
├── consumer/                           # Consumer registration, category/load checks & lookup
├── installation/                       # Solar installation linking (0 or 1 plant per consumer)
├── meter_readings/                     # Validation, duplicate/missing checks, BR-10 (0.25 PF & 3-mo avg)
├── net_metering/                       # BR-05 capacity cap (FORFEITED), BR-01/03 netting & banking, Apr 1 reset
├── billing/                            # BR-04 fixed charge, BR-02 slabs/flat, BR-07 duty, statement formatter
├── tests/                              # Standalone Module 1 pytest suite + sample_inputs.json
└── README.md                           # Module documentation, samples & viva notes
```

---

## 2. Official Business Rules Implemented

| Rule | Responsibility | Implementation Location |
|---|---|---|
| **`BR-01`** | Monthly netting ($\text{import} - \text{effective\_export}$), surplus banking & April–March carry-forward | `net_metering/banking.py` |
| **`BR-02`** | Domestic progressive slabs (`0–100 @ 4.00`, `101–200 @ 5.50`, `201–300 @ 7.00`, `>300 @ 8.00`) & commercial flat `9.00/kWh` strictly on **net billed units** | `billing/tariff_slabs.py` |
| **`BR-03`** | Banked units drawn first (capped at positive net) **before** progressive tariff slabs evaluate | `net_metering/banking.py` |
| **`BR-04` / `EC-09`** | Fixed charge on `max(sanctioned_load_kw, solar_capacity_kwp)` (`Rs 50/kW` domestic, `Rs 150/kW` commercial) | `billing/fixed_charge.py` |
| **`BR-05` / `EC-10`** | If `solar_kwp > sanctioned_load_kw`, exports exceeding `100%` of import are barred from banking & logged as `FORFEITED` | `net_metering/capacity_cap.py` |
| **`BR-06` (Boundary)** | Preserves March pre-reset `closing_bank_kwh` for Module 2; resets April opening bank to `0` | `net_metering/banking.py` |
| **`BR-07` / `EC-01` / `EC-02`** | Statutory electricity duty (`9%` domestic, `6%` commercial) on energy charge only; minimum bill = fixed + zero duty (`EC-02` isolated via config hook) | `billing/electricity_duty.py` |
| **`BR-10` / `EC-06`** | Plausibility envelope ($\text{kWp} \times 24 \times \text{days\_in\_month} \times 0.25$); `REJECTED_IMPLAUSIBLE` logged and estimated using last `3` strictly `ACCEPTED` months | `meter_readings/{plausibility.py,estimator.py}` |

**Separation of Formulas from I/O:** Pure domain math functions accept frozen dataclasses & `EngineConfig` (`Decimal` only) inside `plausibility.py`, `estimator.py`, `capacity_cap.py`, `banking.py`, `fixed_charge.py`, `tariff_slabs.py`, and `electricity_duty.py`. Formatting lives separately inside `billing/formatter.py`, while `engine.py` commits state atomically only after full validation passes.

---

## 3. Sample Input & Output

Sample standalone input file: [tests/sample_inputs.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/tests/sample_inputs.json) (covers normal prosumer `C101` with July implausible estimation, capacity-capped prosumer `C102` with `FORFEITED` export, and grid-only consumer `C103`).

### Usage Example

```python
from datetime import date
from decimal import Decimal
import json
from shared.config import DEFAULT_RULES_CONFIG_PATH, EngineConfig
from shared.models import ConsumerCategory, ConsumerRegistrationInput, MonthlyReadingInput, SolarInstallationInput
from modules.module_1_metering_billing import Module1MeteringBillingEngine

raw = json.loads(DEFAULT_RULES_CONFIG_PATH.read_text(encoding="utf-8"))
raw["precision"]["bill_date_derivation_policy"] = "month_end"
engine = Module1MeteringBillingEngine(config=EngineConfig.from_mapping(raw))

engine.register_consumer(
    ConsumerRegistrationInput("C102", "Vikram Rao", ConsumerCategory.DOMESTIC, Decimal("2.0"), date(2024, 6, 1))
)
engine.register_solar_installation(
    SolarInstallationInput("SOL-102", "C102", Decimal("4.0"), date(2025, 4, 1), True)
)
reading, bill = engine.process_monthly_reading(
    MonthlyReadingInput("C102", 2025, 4, Decimal("200"), Decimal("350"))
)
print(engine.format_monthly_statement("C102", 2025, 4))
```

### Sample Output (`C102` — April 2025 Capacity Cap & Fixed Override)

```text
==============================================================
MODULE 1 BILLING STATEMENT — BILL:C102:2025-04 (2025-04)
Consumer         : C102 | Vikram Rao (domestic)
Settlement Year  : 2025-2026 | Billing Capacity: 4.0 kW
Reading Status   : ACCEPTED
  Imported       : 200 kWh (raw: 200)
  Exported       : 350 kWh -> Effective: 200 kWh
  Forfeited Export : 150 kWh [FORFEITED]
  Net Units      : 0 kWh
  Energy Bank    : Open=0 | Drawn=0 | Added=0 | Close=0 kWh
  Billed Units   : 0 kWh
  Fixed Charge   : Rs 200.00
  Energy Charge  : Rs 0.00
  Elec. Duty     : Rs 0.00 (base: Rs 0.00)
  Gross Bill     : Rs 200.00
  Bill Date/Due  : 2025-04-30 / 2025-05-15
==============================================================
```

---

## 4. Running Module 1 Tests

```powershell
# Run Module 1 independent test suite only
.\.venv\Scripts\python.exe -m pytest modules/module_1_metering_billing/tests -v

# Run all currently implemented tests (shared + Module 1)
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 5. Viva Defense Quick Notes (`10 SECONDS` Rubric)

1. **Why must bank drawdown precede progressive tariff slab calculation (`BR-03`)?**  
   Domestic slabs are non-linear (`4.00` → `5.50` → `7.00` → `8.00 Rs/kWh`). Drawing banked kWh from positive net consumption *before* slicing into slabs lowers the highest-priced incremental units first (so net billed units fall in cheaper lower slabs), matching DISCOM net-metering accounting.
2. **How does the capacity cap limit banking (`BR-05`)?**  
   When installed solar `capacity_kwp > sanctioned_load_kw`, eligible monthly export is capped at `100%` of that month's grid import (`effective_export = min(export, import)`). Because `net = import - effective_export >= 0`, surplus banking becomes `0` and any excess `(export - import)` is explicitly flagged as `FORFEITED`.

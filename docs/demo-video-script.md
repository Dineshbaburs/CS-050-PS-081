# 5-Minute Capstone Demo Video Script — CS-050 · PS-081

**Project Title:** Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Team CS-050 (2 Contributors Only):** Dinesh Babu R S (`2460360`) & Edwin Sam Liju (`2460362`)  
**Target Duration:** 5 Minutes (`05:00`)  
**Uploaded Video Link:** *[Insert 5-Minute Demo Video URL Here]*

---

## Segment Breakdown (`0:00` – `5:00`)

### `0:00 – 0:45` | Introduction, Problem Scope & 2-Member Architecture *(Dinesh Babu R S)*
- **Visual:** Terminal at repository root `CS-050-PS-081/` + `docs/design-document.pdf` architecture diagram (`02_system_architecture.png`).
- **Talking Points:**
  - Introduce **CS-050 · PS-081**, a strictly CLI/command-file Python `3.11` engine (`decimal.Decimal` precision, zero binary floats, zero UI).
  - Explain the strict 4-layer acyclic split:
    - `shared/` (contracts, frozen DTOs, validators, `ps081_rules.json` configuration)
    - Module 1 (`modules/module_1_metering_billing/`) owned by **Dinesh Babu R S**
    - Module 2 (`modules/module_2_settlement_subsidy/`) owned by **Edwin Sam Liju**
    - `application/main.py` orchestrating both without duplicating business formulas.

---

### `0:45 – 2:00` | Live CLI Demo & Module 1 Pipeline Walkthrough *(Dinesh Babu R S)*
- **Terminal Commands to Run Live:**
  ```powershell
  .\.venv\Scripts\python.exe application/main.py --input data/input/sample_discom_commands.txt --output-dir data/output --ledger C301:2026-04 --strict
  ```
- **Visual:** Live console ledger, March settlement credit note, subsidy schedule, and generated files in `data/output/`.
- **Talking Points:**
  - Walk through [command_parser.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/command_parser.py) & [plausibility.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/meter_readings/plausibility.py) (`BR-10`: `kWp * 24 * days * 0.25`, `ESTIMATED` 3-month `ACCEPTED` average).
  - Highlight `BR-05` capacity cap (`C > L` forfeits export above `100%` of import -> `FORFEITED`), `BR-04` fixed charge on `max(sanctioned_load, solar_capacity)`, and `BR-03` priority bank drawdown **before** domestic progressive slabs (`4.00 / 5.50 / 7.00 / 8.00`).

---

### `2:00 – 3:15` | Module 2 Settlement, Subsidy, Payments & Multi-Month Batch *(Edwin Sam Liju)*
- **Terminal Commands to Run Live:**
  ```powershell
  .\.venv\Scripts\python.exe -m application.main --input data/sample/sample_discom_batch.json --config data/sample/sample_runtime_config.json --output-dir data/output --ledger C101:2026-04 --strict
  ```
- **Visual:** Open generated `data/output/credit_notes.txt`, `data/output/subsidy_schedule.txt`, and `data/output/monthly_ledgers.txt`.
- **Talking Points:**
  - Show `C101` (`2.5 kWp` domestic): base subsidy `2*30,000 + 0.5*18,000 = Rs 69,000.00`, Day `90` inspection (`PASS`) approved `100%`, payout `+30` days (`2025-07-30`).
  - Show `C102` (`4.0 kWp`, `2.0 kW` load): Day `91` lapse + `10%` re-file deduction (`Rs 78,000 - 7,800 = Rs 70,200`) + `FORFEITED` audit logging + `28`-day February `BR-10` estimation.
  - Show `BR-06` March settlement at `Rs 3.00/kWh`, strict April `1` bank reset to `0`, non-cash credit rollover (`EC-08`), and `C103` commercial (`Rs 0` subsidy, `1.5%/mo` simple late interest excluding duty & credit offsets).

---

### `3:15 – 4:30` | Complete `tests/validation/` & Full Automated Test Execution *(Edwin Sam Liju)*
- **Terminal Commands to Run Live:**
  ```powershell
  .\.venv\Scripts\python.exe -m pytest tests/validation -v
  .\.venv\Scripts\python.exe -m pytest -q
  ```
- **Visual:** `22 passed` in `tests/validation/` and **`112 passed`** across the complete repository suite.
- **Talking Points:**
  - Highlight [test_business_rules_validation.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/tests/validation/test_business_rules_validation.py) (`BR-01`–`BR-12`), [test_edge_cases_validation.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/tests/validation/test_edge_cases_validation.py) (all `8` mandatory edge cases including `EC-02` zero billed / nonzero duty base & `31 March` prior-year guard), and [test_sample_batch_validation.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/tests/validation/test_sample_batch_validation.py) (`15` consumers, `10` installations, `180` readings, `6` implausible).

---

### `4:30 – 5:00` | Design Deliverables, Weekly Audit & Sign-Off *(Dinesh Babu R S & Edwin Sam Liju)*
- **Visual:** Open `docs/design-document.pdf`, `docs/weekly-logs/`, and GitHub repository contributors view (`Dinesh Babu R S` & `Edwin Sam Liju`).
- **Closing:** Summarize strict clean `main` merges, zero open bugs, and readiness for 10 SECONDS evaluation & viva defense.

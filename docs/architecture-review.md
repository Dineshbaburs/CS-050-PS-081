# Architecture & Consistency Review — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Team Members (Strictly 2):**
1. **Dinesh Babu R S** (`2460360`) — Module 1 Owner (`module_1_metering_billing`)
2. **Edwin Sam Liju** (`2460362`) — Module 2 Owner (`module_2_settlement_subsidy`)
- *(Evan Devanand P A – `2460365` officially removed; zero responsibilities assigned.)*

**Documents Reviewed:**
1. [module-division.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md)
2. [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md)
3. [development-roadmap.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md)
*(Cross-checked against the official PS-081 PDF brief, [module-1-design.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-1-design.md), [module-2-design.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-2-design.md), and legacy Week 1 docs.)*

**Review Status:** Historical Week 1 Design Review — **All 12 findings (`AR-01`–`AR-12`) reconciled in Milestones `M1`–`M6`** (`shared/config/`, `shared/interfaces/`, `application/main.py`, `tests/{shared,integration,end_to_end}/`, split `apply_bill_credit_offset` + `record_payment`, reconciled `data-dictionary.md`).

---

## 1. Executive Summary & 10-Point Verification Matrix

The updated two-module architecture cleanly partitions business domain rules between Dinesh Babu R S (Module 1) and Edwin Sam Liju (Module 2) with dependency inversion through `shared/`. However, **12 concrete structural, contract, and documentation inconsistencies (`AR-01`–`AR-12`)** were identified across the three reviewed documents (including an internal phase-numbering mismatch in `development-roadmap.md`, duplicate test-path definitions, a reporting overlap between `module_2/reports/` and `application/report_formatter.py`, a March settlement execution-order hazard, and `application/cli.py` vs `application/main.py` naming). All findings are documented below with zero invented business rules.

| # | Review Question | Assessment | Key Finding / Reference |
|---|---|---|---|
| **1** | Are the two modules properly separated? | **PASS** | `module_1_metering_billing` and `module_2_settlement_subsidy` reside in separate folders and depend exclusively on `shared/` with zero cross-module imports (`integration-contract.md:L20-L24`). |
| **2** | Are all responsibilities clearly assigned? | **PARTIAL** | All brief rules (`BR-01`–`BR-11` + `EC-01`–`EC-08`) map cleanly to Dinesh or Edwin, **except** formatting of Credit Notes & Subsidy Schedules (`AR-03`) and batch error handling (`AR-10`), plus minor doc-vs-entry filename drift (`AR-05`). |
| **3** | Are there any overlapping responsibilities? | **NEEDS FIX (`AR-03`, `AR-07`)** | **Yes:** (1) Both `module_2/reports/` and `application/report_formatter.py` claim Credit Note & Subsidy Schedule formatting (`module-division.md:L99, L205-L206` vs `L108, L220`); (2) `settlement_year` derivation and `due_date` logic need single placement in `shared/` (`AR-07`); (3) March credit note vs March bill offset sequence (`AR-04`). |
| **4** | Does Module 1 provide all required data to Module 2? | **PARTIAL (`AR-04`, `AR-09`, `AR-12`)** | Core fields (`energy_charge_rs`, `fixed_charge_rs`, `electricity_duty_rs`, `closing_bank_kwh`, `bill_date`, `due_date`, `settlement_year`) are present on `MonthlyBillRecord`, **but** `bill_date` derivation from optional input (`AR-12`) and March pre-reset vs post-bill ordering (`AR-04`) need explicit contract locks. |
| **5** | Are the shared data models clearly defined? | **PARTIAL (`AR-03`, `AR-09`)** | Input & Module 1/2 DTOs use frozen dataclasses and `Decimal`, **but** consolidated `MonthlyConsumerLedger` omits billing period/estimation/late-day columns (`AR-03`), `SubsidyRecord` lacks multi-attempt re-inspection history (`AR-09`), and legacy `data-dictionary.md` still shows `Float` (`AR-11`). |
| **6** | Are the input and output formats consistent? | **INCOMPLETE (`UQ-01`, `AR-03`, `AR-05`)** | Internal DTOs consistently use `Decimal` and `datetime.date`. External command-file syntax (`CSV`/`JSON`/text lines) and output table/file formats remain undefined pending Week 2 DISCOM sample files (`UQ-01`, `UQ-15`). |
| **7** | Are error-handling responsibilities defined? | **PARTIAL (`AR-10`)** | Module-level exceptions (`ValidationError`, `DuplicateRecordError`, `EntityNotFoundError`, `ChronologyError`, `IntegrationContractError`, `UnresolvedRuleError`) are well defined (`integration-contract.md:L121-L130`), **but** `application/`'s batch failure strategy (fail-fast vs skip invalid consumer without state corruption) is undefined (`AR-10`). |
| **8** | Can both modules be independently developed and tested? | **PARTIAL (`AR-02`)** | Structurally yes — `Module 2` can be developed & tested purely with synthetic `shared/` fixtures without `Module 1` runtime. **However**, test folder locations conflict between `modules/.../tests/` and `tests/unit/module_*/` across docs (`AR-02`). |
| **9** | Can both modules run together through one main application? | **PARTIAL (`AR-04`, `AR-05`)** | Workflow fits cleanly under one orchestrator, **except** entry point is named `application/cli.py` in two docs vs `application/main.py` (`AR-05`), `SettlementSubsidyProtocol` misses reporting/re-payment separation hooks (`AR-03`, `AR-04`), and March settlement order needs explicit sequence (`AR-04`). |
| **10** | Does the roadmap match official project requirements? | **NEEDS FIX (`AR-01`, `AR-11`)** | Covers core rules, viva topics, PDF doc, and 5-minute video, **but** Section 2 diagram (`Phase 0–6`) contradicts Section 3 text (`Phase 0–7`), and Week 2 GitHub repo link submission sits inside Phase 6 instead of Week 2 (`AR-01`, `AR-11`). |

---

## 2. Detailed Issues Identified & Suggested Corrections

### [AR-01] Internal Phase Numbering Mismatch in `docs/development-roadmap.md` *(Severity: High)*
- **Where Found:** [development-roadmap.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L27-L47) vs [lines 54–171](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L54-L171).
- **Issue:** The overview ASCII diagram lists 7 stages (`Phase 0` through `Phase 6`), placing Module 2 in `Phase 4`, Application/Integration in `Phase 5`, and Final QA in `Phase 6`. In contrast, Section 3 and Section 4 define **8 stages** (`Phase 0` through `Phase 7`), making `Phase 4` the *Inter-Module Interface Verification Checkpoint*, `Phase 5` *Module 2*, `Phase 6` *Application & Integration*, and `Phase 7` *Final QA*.
- **Suggested Correction:** Align Section 2's ASCII flowchart to show all **8 phases (`Phase 0` through `Phase 7`)** matching Section 3 and Section 4 (making `[Phase 4: Inter-Module Interface Verification Checkpoint]` an explicit phase box rather than an unnumbered arrow label).

---

### [AR-02] Conflicting Unit Test Directory Paths Across Docs *(Severity: High)*
- **Where Found:**
  - [module-division.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L90-L122): defines BOTH `modules/module_1_metering_billing/tests/` + `modules/module_2_settlement_subsidy/tests/` **AND** `tests/unit/module_1/` + `tests/unit/module_2/`.
  - [development-roadmap.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L68-L70): puts module unit tests inside `modules/module_*/tests/`, yet [line 122](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L122) says *"Freeze contract fixtures inside `tests/unit/module_2/`"* and [lines 181–182](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L181-L182) reference `tests/unit/module_1/` and `tests/unit/module_2/`.
  - [module-division.md:L139](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L139) & [L185](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L185): describe a mixed split (`module_1/tests/` plus `tests/unit/`).
- **Issue:** Having two parallel unit test trees (`modules/.../tests/` and `tests/unit/module_*/`) causes developers to duplicate or misplace unit tests and breaks `pytest` path consistency.
- **Suggested Correction:** Standardize on ONE clear rule across all docs:
  - `modules/module_1_metering_billing/tests/` — all Module 1 unit & standalone tests (Dinesh)
  - `modules/module_2_settlement_subsidy/tests/` — all Module 2 unit & standalone tests + frozen shared contract fixtures (Edwin)
  - `tests/unit/shared/`, `tests/unit/application/`, and `tests/integration/` — shared, orchestrator, and cross-module integration tests (Shared).
  Remove `tests/unit/module_1/` and `tests/unit/module_2/` from `module-division.md` and `development-roadmap.md`.

---

### [AR-03] Overlapping Reporting Responsibility & Incomplete Report Contracts *(Severity: High)*
- **Where Found:**
  - [module-division.md:L99, L205-L206](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L205-L206) (`modules/module_2_settlement_subsidy/reports/` formats Annual Settlement Credit Notes & Subsidy Disbursement Schedules)
  - [module-division.md:L108, L220](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L220) (`application/report_formatter.py` ALSO says it assembles Annual Settlement Credit Notes & Subsidy Disbursement Schedules)
  - [integration-contract.md:L267-L276](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L267-L276) & [`SettlementSubsidyProtocol` L296-L318](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L296-L318)
- **Issues:**
  1. Overlapping formatting responsibility risks duplicate report formatting code for Credit Notes and Subsidy Schedules in both Module 2 and `application/`.
  2. `SettlementSubsidyProtocol` exposes calculation and history methods, **but omits report-formatting methods** for `module_2/reports/`.
  3. `MonthlyConsumerLedger` ([L269-L275](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L269-L275)) omits `billing_year`, `billing_month`, `settlement_year`, `raw_import_kwh`, `raw_export_kwh`, `bill_date`, `due_date`, and `days_late`, and does not define the contract shape for Credit Note or Subsidy Schedule outputs.
- **Suggested Correction:**
  - Clarify strict ownership: **`module_2/reports/`** owns the formatting/text generation of Module 2's domain reports (*Annual Settlement Credit Notes*, *Subsidy Disbursement Schedules*, *Settlement/Payment Financial Summaries*) and exposes report methods on `SettlementSubsidyProtocol`; **`application/report_formatter.py`** invokes those Module 2 report formatters directly without re-implementing them, while assembling cross-module views (*Monthly Consumer Ledger* merging Module 1 + Module 2 DTOs, and *Batch Audit Logs*).
  - Expand `MonthlyConsumerLedger` in `integration-contract.md` to explicitly include billing period keys, `raw_import`/`raw_export` vs validated units, `bill_date`, `due_date`, and `days_late`.

---

### [AR-04] March Settlement Execution Order & Idempotent Payment/Credit Risk *(Severity: High)*
- **Where Found:** [integration-contract.md:L308-L343](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L308-L343) and [module-division.md:L219](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L219).
- **Issues:**
  1. **March Credit Note Timing Hazard:** Neither doc states the required call sequence within the **March (`billing_month == 3`)** cycle. If `application/` calls `module_2.process_march_settlement(bill, ...)` *before* `module_2.apply_monthly_settlement_and_payment(march_bill, ...)` finishes billing March, March's newly created Credit Note could falsely offset **March's own bill** instead of waiting for **future bills (April onward)** per `BR-06` and `EC-08`.
  2. **Double-Credit Hazard Across Delayed Payments:** `apply_monthly_settlement_and_payment(bill, payment=None)` bundles initial monthly credit offset and payment settlement in one method. If `application/` calls it once at bill generation (`payment=None`) to record credit offset, and then calls it again weeks later when a `PaymentInput` arrives, the method lacks an explicit split/idempotency rule preventing a second credit deduction on the same `bill_id`.
- **Suggested Correction:**
  - Document the mandatory **March Cycle Sequence** in `integration-contract.md` Section 5.1:
    1. Module 1 computes March `MonthlyBillRecord` (emitting pre-reset `closing_bank_kwh`).
    2. Module 2 settles March's bill (`apply_bill_credit_offset` / `record_payment`) using prior credit balance only.
    3. Module 2 executes `process_march_settlement(march_bill, ...)` creating next year's Credit Note + setting `bank_reset_confirmed = True`.
    4. Module 1 opens next `April` (`month == 4`) with `opening_bank_kwh = Decimal("0")`.
  - Split `SettlementSubsidyProtocol.apply_monthly_settlement_and_payment` cleanly into two explicit idempotent steps (or explicitly specify per-`bill_id` credit-offset idempotency): (a) `apply_bill_credit_offset(bill)` executed once per bill (`DuplicateRecordError` if repeated), and (b) `record_payment(bill, payment)` linking payment to existing adjusted bill & settlement context.

---

### [AR-05] Entry-Point Filename Mismatch & Missing *"Print Ledger for Any Month"* Spec *(Severity: High)*
- **Where Found:** [module-division.md:L109, L221](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L109) and [development-roadmap.md:L149](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L149).
- **Issues:**
  1. Both documents name the CLI entry point `application/cli.py`, conflicting with the project integration requirement specifying **`application/main.py`**.
  2. Official brief Core Requirement 6 states: *"Print the consumer ledger for any month showing units imported, exported, banked, billed and amount"*. `module-division.md` describes batch execution but does not explicitly state how `application/main.py` supports querying/filtering output for *any specific consumer and month*.
- **Suggested Correction:** Rename `application/cli.py` to **`application/main.py`** across `module-division.md`, `development-roadmap.md`, and `02_system_architecture` diagram (`scripts/gen_02_arch.py`), and add month/consumer query orchestration to `orchestrator.py` / `report_formatter.py` (`UQ-15` covers exact command syntax).

---

### [AR-06] Stale Sub-Module Names Remaining Inside `docs/integration-contract.md` *(Severity: Medium)*
- **Where Found:** [integration-contract.md:L47-L53](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L47-L53) and [lines 379–387](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L379-L387).
- **Issue:** Section 2.2 still cites deprecated names (`Module 1 (registry)`, `Module 1 (meter_validator)`, `Module 1 (billing_engine)`, `Module 2 (subsidy_engine)`, `Module 2 (payment_engine)`), and Section 7 cites `meter_validator`, `net_metering`, `billing_engine`, `subsidy_engine`, `payment_engine`. Meanwhile `module-division.md` uses the finalized subpackages (`consumer/`, `installation/`, `meter_readings/`, `net_metering/`, `billing/`, `annual_settlement/`, `subsidy/`, `payments/`, `credits/`, `reports/`, `services/`).
- **Suggested Correction:** Update Section 2.2 and Section 7 labels in `integration-contract.md` to reference the exact finalized subpackages.

---

### [AR-07] Shared Calendar / Settlement-Year Helper Missing from `shared/` *(Severity: Medium)*
- **Where Found:** [integration-contract.md:L60-L62](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L60-L62) and [module-division.md:L70-L78](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L70-L78).
- **Issue:** Both Module 1 (`MonthlyBillRecord.settlement_year`) and Module 2 (`AnnualSettlementRecord.settlement_year`, `PaymentAdjustmentRecord.settlement_year`) use the April–March financial settlement year string `f"{Y}-{Y+1}"` and `due_date = bill_date + 15 days`. Neither `module-division.md` nor `integration-contract.md` places `derive_settlement_year(year, month)` inside `shared/` (`shared/validators.py` or `shared/precision.py`), risking duplicated logic.
- **Suggested Correction:** Explicitly assign `get_settlement_year(billing_year: int, billing_month: int) -> str` and `days_in_month(billing_year: int, billing_month: int) -> int` as pure calendar helper utilities in `shared/` (no business rates involved).

---

### [AR-08] Non-Solar Consumers Omitted From Module 2 Payment Flow Coverage *(Severity: Medium)*
- **Where Found:** [module-division.md:L36, L165, L197](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L165) and [integration-contract.md:L360](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L360).
- **Issue:** `5` of the `15` sample consumers have no solar plant (`has_solar = False`). While the docs explicitly exclude them from `subsidy/`, they do not state how those consumers flow through `Module 2`'s **`payments/`** (`BR-11` late interest on `fixed + energy`) or **`annual_settlement/`** (March `closing_bank_kwh == 0` -> no credit note per `EC-07`).
- **Suggested Correction:** Clarify in `integration-contract.md` and `IT-02` that non-solar consumers skip `subsidy/` (`INELIGIBLE_NO_SOLAR`, Rs `0`) and earn Rs `0` March settlement (no credit note issued), **but still pass normally through Module 2 `payments/`** (`15`-day grace & `1.5%` late interest) for their monthly grid bills.

---

### [AR-09] Subsidy Re-Filing History & March `settlement_date` Validation Gaps *(Severity: Medium)*
- **Where Found:** [integration-contract.md:L219, L230-L244, L303-L307](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L219-L244).
- **Issues:**
  1. `SubsidyRecord` only stores one singular inspection tuple (`inspection_date`, `inspection_result`, `days_to_inspection`). If an installation undergoes an initial `FAIL` or `LAPSED` event (>90 days) followed by a re-filed `PASS` event, single fields overwrite prior state without preserving the audit trail.
  2. `process_march_settlement(bill, settlement_date)` accepts an external `settlement_date`, whereas `AnnualSettlementRecord` documents `settlement_date` as *"31 March of settlement year"*. Contract does not state whether Module 2 validates `settlement_date == date(bill.billing_year, 3, 31)` or derives it automatically.
- **Suggested Correction:** Add `original_lapse_date: Optional[date]` / `inspection_history: tuple[InspectionEventInput, ...]` (or multi-record history list per `installation_id`) once re-filing input format (`M2-UQ-02`) is verified in Week 2; clarify `settlement_date` validation in `SettlementSubsidyProtocol`.

---

### [AR-10] Missing Application-Level Batch Error Handling & State-Integrity Policy *(Severity: Medium)*
- **Where Found:** [module-division.md:L215-L222](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-division.md#L215-L222) and [integration-contract.md:L121-L130](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L121-L130).
- **Issue:** Module 1 and Module 2 define exceptions when invalid records arrive, **but `application/orchestrator.py` does not specify error-handling behavior** when processing a batch file (e.g., if consumer #3 of 15 has a duplicate reading or negative value, does `application/main.py` abort the whole run, or isolate consumer #3 into an error report while leaving consumer #1 and #2 intact without corrupting saved state?).
- **Suggested Correction:** Add an explicit **Application Error-Handling & Non-Corruption Contract** section to `integration-contract.md` specifying that failed commands/records never partially mutate bank, credit, or payment repositories (atomic per operation) and surface structured `SolarEngineError` diagnostics (`UQ-14` / `M2-UQ-09` pending exact batch continue vs abort rule).

---

### [AR-11] Week 2 Repo-Share Timing & Legacy Doc Alignment in `development-roadmap.md` *(Severity: Medium)*
- **Where Found:** [development-roadmap.md:L90-L96, L156, L164](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/development-roadmap.md#L90-L96) and official PS-081 PDF (`HOW TO SUBMIT`).
- **Issues:**
  1. Official brief requires replying on the 10 SECONDS email thread with the `CS-050-PS-081` GitHub link *"by the Week 2 checkpoint"*. `development-roadmap.md` placed sharing the repo link in `Phase 6` (`L156`) alongside final E2E dataset completion, rather than in `Phase 2` (Week 2 checkpoint). *(Note: GitHub repo already exists.)*
  2. Legacy root [README.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/README.md#L99-L125) and Week 1 docs (`architecture.md`, `data-dictionary.md`, `module-ownership.md`, `test-matrix.md`) still refer to `src/` and `Float`, which would conflict with the PDF Design Document exported in Week 4 (`Phase 7`, `L164`) unless reconciled.
- **Suggested Correction:** Move *"Share GitHub repo link on 10 SECONDS email thread"* to **Phase 2 (Week 2)**, add explicit Week 1–4 milestone labels to Phases 0–7, and add a documentation-reconciliation step before generating the Week 4 PDF Design Document.

---

### [AR-12] Minor Type & Signature Inconsistencies (`Protocol` & `Optional[bill_date]`) *(Severity: Low)*
- **Where Found:** [integration-contract.md:L141, L197, L289](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L289) vs [module-1-design.md:L179](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-1-design.md#L179).
- **Issues:**
  1. `MeteringBillingProtocol.detect_missing_readings` uses `tuple[tuple[int, int], ...]` in `integration-contract.md` vs `Sequence[tuple[int, int]]` in `module-1-design.md`.
  2. `MonthlyReadingInput.bill_date` is `Optional[date]` (`None` allowed on input) while `MonthlyBillRecord.bill_date` is required `date`, without stating how `bill_date` is derived when omitted (`M1-UQ-04`).
- **Suggested Correction:** Standardize `detect_missing_readings` on `Sequence[tuple[int, int]]` (more flexible for callers) and explicitly mark `MonthlyBillRecord.bill_date` derivation rule on `M1-UQ-04` / `UQ-02`.

---

## 3. Consolidated Unresolved Questions (No Invention Applied)

All business rules, dates, formats, and edge formulas absent from the PS-081 brief remain open and are consolidated from [integration-contract.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/integration-contract.md#L374-L391), [module-1-design.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-1-design.md#L211-L224), and [module-2-design.md](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/docs/module-2-design.md#L194-L208):

| Group | Open Questions | Must Be Answered Before Coding Which Component? |
|---|---|---|
| **Formats, Entry & Dates** | **`UQ-01`**, **`UQ-02`**, **`UQ-03`**, **`UQ-15`** (`M1-UQ-04`, `M2-UQ-08`): Exact DISCOM command-file format (`CSV`/`JSON`/lines), ledger & report column/output schemas, `bill_date` rule (`BR-11`), dataset calendar years (leap-year check), and `"print consumer ledger for any month"` CLI syntax. | `application/`, `module_2/reports/`, `module_1/billing/` |
| **Rounding Precision** | **`UQ-13`** (`M1-UQ-07`, `M2-UQ-07`): `Decimal` rounding scale (`0.01` vs whole Rupees/kWh) and mode (`ROUND_HALF_UP` vs `ROUND_HALF_EVEN`) expected in DISCOM outputs, plus `/ 3` estimation decimals. | `shared/precision.py` |
| **Meter Validation & Missing Data** | **`UQ-04`**, **`UQ-05`**, **`UQ-06`**, **`UQ-14`** (`M1-UQ-02`, `M1-UQ-03`, `M1-UQ-05`, `M1-UQ-06`): Whether `BR-10` replaces both import & export or export only; `< 3`-month early fallback; missing monthly reading rule; exclusion of `ESTIMATED` months from later 3-mo windows; `BR-05` on estimated export; non-solar non-zero export handling; batch error halt vs quarantine. | `module_1/meter_readings/`, `module_1/net_metering/`, `application/` |
| **Duty & Billing Boundary** | **`UQ-07`** (`M1-UQ-01`), **`M1-UQ-06`**, **`M1-UQ-08`**: Formula for `EC-02` *"slab base nonzero for duty"* when bank eliminates billed units; mid-month fixed-charge handling; April 1 auto-reset vs explicit orchestrator reset call. | `module_1/billing/`, `module_1/net_metering/` |
| **Subsidy, Interest & Credits** | **`UQ-08`**, **`UQ-09`**, **`UQ-10`**, **`UQ-11`**, **`UQ-12`** (`M2-UQ-01`..`06`, `M2-UQ-09`): Prior-year subsidy rate (`31 March` `EC-05`); re-filing deadline & `FAIL` re-inspection rules (`BR-09`); `subsidy_eligible` flag precedence; `1.5%/mo` denominator (`30` vs calendar days) & Day 16 accrued day count; unpaid end-of-run cutoff; partial vs duplicate payments; multi-year credit rollover & missing March record handling. | `module_2/subsidy/`, `module_2/payments/`, `module_2/credits/` |
| **Stretch Goals Scope** | **`UQ-16`**: Virtual net metering across 3 flats & time-of-day export rates (exclude from core Phase 1–6 unless approved post-core). | Deferred Post-Core |

---

## 4. Items Requiring Joint Approval From Both Team Members Before Implementation

Before applying edits to lock Week 1 docs and authorizing `Phase 1` (`shared/` scaffolding), **Dinesh Babu R S (`2460360`)** and **Edwin Sam Liju (`2460362`)** should review and approve the following architectural decisions:

1. **Approve Canonical Test Layout (`AR-02`):** Place Module 1 unit tests strictly in `modules/module_1_metering_billing/tests/`, Module 2 unit tests strictly in `modules/module_2_settlement_subsidy/tests/`, and shared + end-to-end integration tests in `tests/` at root (eliminating `tests/unit/module_1/` and `tests/unit/module_2/`).
2. **Approve Entry Point Naming & Ledger Command Scope (`AR-05`):** Rename `application/cli.py` → **`application/main.py`** across all docs and diagrams, supporting batch execution plus printing consumer ledgers for any specified month (`Req 6`).
3. **Approve Report Formatting Split (`AR-03`):** **`module_2/reports/`** exclusively formats Annual Settlement Credit Notes, Subsidy Disbursement Schedules, and Payment/Settlement Totals (exposed via `SettlementSubsidyProtocol`), while **`application/report_formatter.py`** invokes those formatters directly and owns unified `MonthlyConsumerLedger` + batch audit-log output.
4. **Approve March Execution Sequence & Split/Idempotent Payment Contract (`AR-04`):** Lock March ordering (`March Monthly Bill -> March Bill Offset/Payment -> March Annual Settlement -> April 1 Bank Reset`) and separate initial bill credit offset (`apply_bill_credit_offset`, once per `bill_id`) from payment recording (`record_payment`) so delayed payments never double-deduct credits.
5. **Approve `shared/` Calendar Helper Utilities (`AR-07`):** Centralize `get_settlement_year(year, month)` and `days_in_month(year, month)` in `shared/` so neither module duplicates date logic.
6. **Approve Roadmap Phase Re-Numbering & Week 2 Checkpoint Alignment (`AR-01`, `AR-11`):** Sync `development-roadmap.md` Section 2 & 3 to `Phase 0`–`Phase 7`, move Week 2 GitHub repo sharing into `Phase 2`, and update legacy `README.md` / diagram references before Week 4 PDF export.
7. **Approve Batch Error-Handling & Non-Solar Payment Coverage (`AR-08`, `AR-10`):** Confirm that non-solar consumers execute through Module 2 `payments/` (`BR-11`), and decide between **fail-fast** vs **atomic per-consumer skip + error log** in `application/main.py` for malformed/missing batch records.
8. **Confirm Plan for Unresolved Brief Questions (`UQ-01`–`UQ-16`):** Confirm keeping unresolved rules behind isolated configuration hooks raising `UnresolvedRuleError` until Week 2 DISCOM sample files / 10 SECONDS email clarifications arrive, and explicitly defer `UQ-16` (stretch goals) until core completion.

---

**Stop Condition Confirmed:** Week 1 architectural review complete (`docs/architecture-review.md` created). **Zero application code generated; Week 2 has not started.** Awaiting team approval on Section 4 before updating the planning documents or authorizing Phase 1.

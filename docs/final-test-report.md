# Final Quality Assurance Test Report — CS-050 · PS-081

**Project ID:** CS-050  
**Problem Statement:** PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine  
**Organization:** 10 SECONDS – Placement Training Team  
**Team Members:**
1. **Dinesh Babu R S (`2460360`)** — Module 1 Owner (`modules/module_1_metering_billing/`)  
2. **Edwin Sam Liju (`2460362`)** — Module 2 Owner (`modules/module_2_settlement_subsidy/`)  
*(Evan Devanand P A – `2460365` officially removed; zero code, test, or documentation ownership.)*

**Automated Suite Summary:** **`73 Passed / 0 Failed / 0 Skipped`** (`.\.venv\Scripts\python.exe -m pytest -v`)  
**Release Readiness Verdict:** **All Implemented Engineering & Integration Tests Passed (`73/73`) · Final Official Benchmark Submission Conditionally Blocked Pending External 10 SECONDS Sample Files (`B-02` / `B-03`)**

---

## 1. QA Scope vs. Official PS-081 Assignment Brief

Verified directly against [Capstone Project Assignment – Team CS-050 – PS-081.pdf](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/Capstone%20Project%20Assignment%20%E2%80%93%20Team%20CS-050%20%E2%80%93%20PS-081_%20Rooftop%20Solar%20Net-Metering%20and%20Subsidy%20Settlement%20Engine.pdf):

| QA Verification Area | Coverage Status | Primary Verification Suites |
|---|---|---|
| **1. Required Business Rules (`BR-01`–`BR-12`)** | Verified | `modules/module_1_metering_billing/tests/`, `modules/module_2_settlement_subsidy/tests/`, `tests/end_to_end/test_qa_complete.py` |
| **2. Monthly Billing (`BR-02`, `BR-04`, `BR-07`, `EC-01`, `EC-02`, `EC-09`)** | Verified | `test_billing.py`, `test_qa_complete.py` |
| **3. Annual Settlement (`BR-06`, `EC-07`, `1 April` Reset)** | Verified | `test_annual_settlement.py`, `test_module_handoffs.py`, `test_qa_complete.py` |
| **4. Subsidy Eligibility & Timeline (`BR-08`, `BR-09`, `EC-03`–`EC-05`, `EC-14`)** | Verified | `test_subsidy.py`, `test_module_handoffs.py`, `test_qa_complete.py` |
| **5. Payment & Credit Processing (`BR-11`, `BR-12`, `EC-08`, `EC-11`, `EC-12`)** | Verified | `test_credits.py`, `test_payments.py`, `test_module_handoffs.py` |
| **6. Invalid & Missing Inputs (`EC-13`, `EC-15`, Malformed Inputs, Gaps)** | Verified | `test_consumer.py`, `test_installation.py`, `test_meter_readings.py`, `test_contract_validation.py`, `test_error_resilience.py`, `test_qa_complete.py` |
| **7. Duplicate Processing (`EC-16`, Billing, Settlements, Payments, Credits)** | Verified | `test_consumer.py`, `test_historical_and_contract.py`, `test_annual_settlement.py`, `test_credits.py`, `test_payments.py`, `test_error_resilience.py` |
| **8. Cross-Module Data Consistency & Isolation** | Verified | `tests/shared/`, `test_historical_and_contract.py`, `test_contract_validation.py`, `test_module_2_standalone.py`, `tests/integration/` |
| **9. Integration & End-to-End CLI Workflows** | Verified | `tests/integration/`, `tests/end_to_end/test_cli_and_workflow.py`, `tests/end_to_end/test_qa_complete.py` (15 consumers / 180 readings / 6 implausible simulation) |
| **10. Report Accuracy (`EC-07` Omission, Ledgers, Schedules, Totals, Audit Logs)** | Verified | `test_reports.py`, `test_cli_and_workflow.py`, `test_qa_complete.py` |

---

## 2. Detailed QA Test Execution Ledger (All 73 Automated Cases + CLI Checks)

### 2.1 Shared Foundation Suite (`tests/shared/` — 17/17 Passed)

| Test ID | Test Description | Expected Result | Actual Result | Pass/Fail | Defect Details | Resolution Status |
|---|---|---|---|---|---|---|
| `SH-01` | Exception hierarchy & metadata (`test_exception_hierarchy_and_metadata`) | All 7 domain exceptions inherit `SolarEngineError` cleanly | Matches `code` & `details` across all 7 subclasses | **PASS** | None | — |
| `SH-02` | Externalized PS-081 brief defaults (`test_default_ps081_config_matches_official_brief_values`) | Brief tariff slabs, duty, `0.25` PF, `Rs 3.00`, subsidy `30k/18k/78k`, `15d`/`1.5%` match `ps081_rules.json` | Exact `Decimal` & int match across all sections | **PASS** | None | — |
| `SH-03` | Unresolved brief policy guards (`test_unresolved_brief_policies_raise_explicit_error_when_unset`) | Unset `null` rules raise `UnresolvedRuleError` via `require_resolved_policy` | Raised explicitly for `EC-02`, `EC-05`, `BR-11` | **PASS** | None | — |
| `SH-04` | Invalid config guards (`test_invalid_config_raises_configuration_error`) | Missing file, malformed JSON, bad slab order raise `ConfigurationError` | All 3 failure modes rejected explicitly | **PASS** | None | — |
| `SH-05` | External config override (`test_custom_external_config_override`) | Modified config JSON overrides defaults without touching formulas | Override reflected cleanly | **PASS** | None | — |
| `SH-06` | Canonical ID formatting (`test_canonical_identifier_generation_and_validation`) | Deterministic keys (`BILL:...`, `SET:...`, `SUB:...`, `PAY:...`) & invalid ID rejection | All ID formats & guards passed | **PASS** | None | — |
| `SH-07` | DTO immutability & `Decimal` fields (`test_dto_immutability_and_decimal_fields`) | Shared dataclasses reject mutation (`FrozenInstanceError`) & store exact `Decimal` | Passed on all DTOs | **PASS** | None | — |
| `SH-08` | `to_decimal` strict conversion (`test_to_decimal_accepts_exact_types_and_rejects_float_bool_nan`) | Accepts `Decimal`/`int`/`str`; rejects `float`, `bool`, `NaN`, non-numeric | Exact enforcement verified | **PASS** | None | — |
| `SH-09` | Currency & kWh quantization (`test_quantize_currency_and_kwh`) | Configurable precision (`ROUND_HALF_UP`/`ROUND_HALF_EVEN`) | Rounded identically to config | **PASS** | None | — |
| `SH-10` | Calendar days incl. leap Feb (`test_days_in_month_handles_standard_and_leap_february`) | 2026 Feb `= 28`; 2024 Feb `= 29`; 30/31-day months accurate | Exact calendar counts | **PASS** | None | — |
| `SH-11` | Settlement year Apr–Mar (`test_settlement_year_april_to_march_mapping`) | Apr 2025..Mar 2026 -> `"2025-2026"`; Jan..Mar map to `Y-1..Y` | All boundaries verified | **PASS** | None | — |
| `SH-12` | BillingPeriod sequence (`test_billing_period_navigation_and_sequence`) | 12 periods Apr–Mar navigate sequentially without skipping | `expected_settlement_periods` exact | **PASS** | None | — |
| `SH-13` | ISO date, due date (+15d) & elapsed days (`test_date_parsing_due_date_and_elapsed_days`) | Rejects `datetime`/bad formats; `due_date = bill + 15d`; rejects backward elapsed | Passed | **PASS** | None | — |
| `SH-14` | Primitive validators (`test_primitive_validators`) | Positive/non-negative/rate/chronological checks enforce errors | All assertions passed | **PASS** | None | — |
| `SH-15` | Contract DTO validators (`test_contract_validators_enforce_boundary_invariants`) | Enforces `gross == fixed+energy+duty`, due date, linkage, date order | Invalid DTOs raised `IntegrationContractError`/`ChronologyError` | **PASS** | None | — |
| `SH-16` | Runtime Protocol checks (`test_protocols_are_runtime_checkable_for_module_facades`) | `MeteringBillingProtocol` and `SettlementSubsidyProtocol` checkable at runtime | Passed | **PASS** | None | — |
| `SH-17` | Subpackage acyclic imports (`test_shared_subpackages_import_independently_and_from_module_contexts`) | `shared/*` imports cleanly from both isolated module contexts | All subprocess checks exit `0` | **PASS** | None | — |

### 2.2 Module 1 Standalone Suite (`modules/module_1_metering_billing/tests/` — 21/21 Passed)

| Test ID | Test Description | Expected Result | Actual Result | Pass/Fail | Defect Details | Resolution Status |
|---|---|---|---|---|---|---|
| `M1-01` | Consumer registration (`test_register_valid_domestic_and_commercial_consumers`) | Registers valid domestic/commercial accounts (`has_solar=False` initially) | Registered & listed accurately | **PASS** | None | — |
| `M1-02` | Consumer validation (`test_reject_invalid_consumer_records`) | Rejects bad category, `<=0` load, empty/float ID/name | Raises `ValidationError` | **PASS** | None | — |
| `M1-03` | Duplicate/unknown consumer (`test_duplicate_consumer_and_unknown_lookup`) | Rejects duplicate ID & missing lookup | Raises `DuplicateRecordError` / `EntityNotFoundError` | **PASS** | None | — |
| `M1-04` | Solar linking & non-solar lookup (`test_register_solar_installation_and_nonsolar_support`) | Updates consumer `has_solar=True`; returns `None` for non-solar | Passed | **PASS** | None | — |
| `M1-05` | Installation validation (`test_installation_validation_failures`) | Blocks unknown consumer, duplicate plant, `<=0` capacity, `comm < conn` | All rejected cleanly | **PASS** | None | — |
| `M1-06` | `BR-10` & Feb 28 plausibility (`test_plausibility_check_and_february_28_vs_29_thresholds`) | 28d Feb `4 * 24 * 28 * 0.25 = 672`; `700` -> `REJECTED_IMPLAUSIBLE` -> `ESTIMATED` | Exact threshold & audit note | **PASS** | None | — |
| `M1-07` | Rolling 3-month `ACCEPTED` window (`test_three_month_estimation_excludes_prior_estimated_months`) | Excludes prior `ESTIMATED` months from rolling 3-month mean | Reused strictly last 3 `ACCEPTED` months | **PASS** | None | — |
| `M1-08` | Negative/orphan/dup/missing checks (`test_invalid_duplicate_and_missing_readings_handling`) | Rejects `<0`, unknown consumer, duplicate month, gap; lists missing periods | All 5 guards passed | **PASS** | None | — |
| `M1-09` | Unresolved & explicit missing policies (`test_explicit_missing_reading_policies_and_unresolved_guards`) | Unset raises `UnresolvedRuleError`; `estimate_from_history` works when set | Passed | **PASS** | None | — |
| `M1-10` | Non-solar positive export (`test_nonsolar_consumer_positive_export_rejected`) | Rejects positive export when consumer has no solar under `"reject"` policy | Raises `ValidationError` | **PASS** | None | — |
| `M1-11` | Surplus bank & `BR-03` priority draw (`test_surplus_banking_and_priority_drawdown`) | Surplus banks monthly; draws before slabs capped at positive net | Exact balances | **PASS** | None | — |
| `M1-12` | `BR-05` cap & `FORFEITED` (`test_capacity_cap_forfeiture_when_solar_exceeds_load`) | `C > L` & `E > I` forfeits excess & prints `FORFEITED`; `E <= I` allowed | Passed (`FORFEITED` verified) | **PASS** | None | — |
| `M1-13` | `EC-01` Net=0 & `BR-06` Apr 1 reset (`test_net_zero_and_march_preservation_to_april_1_reset`) | Preserves March `closing_bank_kwh`, resets April opening bank to `0` | Passed | **PASS** | None | — |
| `M1-14` | Non-solar bank/cap bypass (`test_nonsolar_consumer_bypasses_banking_and_cap`) | Grid-only consumer pays slabs directly with `NOT_APPLICABLE` cap | Passed | **PASS** | None | — |
| `M1-15` | Domestic slab tiers & boundaries (`test_domestic_progressive_slab_tiers_and_boundaries`) | Exact telescopic slabs across 80/100/150/200/250/300/350 kWh | Exact Rupee & duty totals | **PASS** | None | — |
| `M1-16` | Commercial tariff & `BR-04`/`EC-09` override (`test_commercial_flat_tariff_and_solar_capacity_fixed_override`) | Fixed billed on `max(load, solar)`; commercial flat Rs `9/kWh` + `6%` duty | Passed | **PASS** | None | — |
| `M1-17` | `BR-03` economic slab effect (`test_bank_drawdown_precedes_slabs_economic_effect`) | Drawing 150 bank before slabs drops 300 -> 150 billed (`Rs 675`) | Exact `Decimal("675.00")` | **PASS** | None | — |
| `M1-18` | `EC-02` zero-billed duty hook (`test_ec02_bank_equals_positive_net_duty_handling`) | Supports `pre_drawdown_slab_charge` vs `zero_duty`; `None` raises `UnresolvedRuleError` | Passed | **PASS** | None | — |
| `M1-19` | Atomicity & anti-dup billing (`test_history_preservation_chronology_and_atomic_rollback_on_error`) | Mid-calculation error leaves bank/reading/bill history untouched | Passed | **PASS** | None | — |
| `M1-20` | DTO contract & zero Module 2 AST check (`test_output_contract_and_module_1_zero_module_2_dependency`) | `validate_monthly_bill_record` passes; 0 Module 2 / `application` imports | Passed | **PASS** | None | — |
| `M1-21` | Standalone Module 1 fixture run (`test_module_1_standalone_sample_batch`) | Processes `sample_inputs.json` & statement/audit formatting accurately | Passed | **PASS** | None | — |

### 2.3 Module 2 Standalone Suite (`modules/module_2_settlement_subsidy/tests/` — 24/24 Passed)

| Test ID | Test Description | Expected Result | Actual Result | Pass/Fail | Defect Details | Resolution Status |
|---|---|---|---|---|---|---|
| `M2-01` | Valid March settlement (`test_march_settlement_positive_bank_issues_non_cash_credit_note_tc_r06_01`) | `500 * 3.00 = Rs 1,500.00`, `is_non_cash=True`, `bank_reset_confirmed=True` | Passed | **PASS** | None | — |
| `M2-02` | Zero-bank March `EC-07` (`test_march_settlement_zero_bank_suppresses_credit_note_ec07_tc_r06_02`) | `closing_bank_kwh=0` sets `credit_note_issued=False`, balance `0.00` | Passed | **PASS** | None | — |
| `M2-03` | Non-March, bad date & dup settlement (`test_non_march_bill_duplicate_settlement_and_invalid_date_rejected`) | Rejects non-March bill, pre-March date, duplicate year, missing year | Passed | **PASS** | None | — |
| `M2-04` | Multi-year settlement history (`test_multi_year_settlement_history_preserved_chronologically`) | Chronological settlements queryable cleanly without collision | Passed | **PASS** | None | — |
| `M2-05` | Corrupt bill sum invariant (`test_reject_corrupted_bill_sum_invariant_without_recalculation`) | Rejects `gross != fixed + energy + duty` immediately | Raises `IntegrationContractError` | **PASS** | None | — |
| `M2-06` | Bad bill fields/drawdown/due date (`test_reject_invalid_bill_fields_dates_and_bank_drawdown`) | Rejects bad bank draw, due date, settlement year, non-DTO input | Passed | **PASS** | None | — |
| `M2-07` | Installation/inspection linkage (`test_reject_missing_solar_installation_and_id_or_date_mismatches`) | Rejects `has_solar=True` w/o plant, orphan inspection, `insp < comm` | Passed | **PASS** | None | — |
| `M2-08` | Payment linkage & dates (`test_reject_mismatched_payment_link_and_invalid_payment_date`) | Rejects mismatched consumer/bill, negative amount, `pay < bill` | Passed | **PASS** | None | — |
| `M2-09` | Credit rollover `EC-08` (`test_credit_rollover_across_april_and_may_ec08_tc_r12_01`) | `1500` credit offsets `800` Apr bill -> carries `700` to `1200` May bill (`500` due) | Passed | **PASS** | None | — |
| `M2-10` | Duplicate offset & self-year lock (`test_duplicate_bill_offset_blocked_and_same_year_march_not_self_offset`) | Blocks repeat offset (`DUPLICATE_CREDIT_OFFSET`); March credit skips same March bill | Passed | **PASS** | None | — |
| `M2-11` | `EC-12` interest offset ban (`test_credit_note_prohibited_from_offsetting_late_interest_ec12_tc_r11_03`) | Credit pays `500` principal only (`100` remains); consumer pays `50` late interest in cash | Passed | **PASS** | None | — |
| `M2-12` | Non-cash & multi-year rollover (`test_non_cash_requirement_and_multi_year_credit_rollover_policy_hook`) | Rejects `non_cash=False`; unset Year+2 credit triggers `UnresolvedRuleError` | Passed | **PASS** | None | — |
| `M2-13` | `BR-08` & `EC-03` subsidy tiers (`test_tiered_subsidy_calculations_and_cap_br08_ec03`) | `1.5kW -> 45k`, `2.0 -> 60k`, `2.5 -> 69k`, `3.0+ -> 78k` cap, `+30d` tranche | Exact match | **PASS** | None | — |
| `M2-14` | Commercial & non-solar exclusions (`test_commercial_and_non_solar_exclusions_ec14_tc_r08_04`) | Commercial -> `INELIGIBLE_COMMERCIAL (0)`; Non-solar -> `INELIGIBLE_NO_SOLAR (0)` | Passed | **PASS** | None | — |
| `M2-15` | Day 90 vs 91 lapse & `FAIL` (`test_inspection_day90_vs_day91_lapse_refiling_penalty_and_fail_ec04`) | Day 90 `100%`; Day 91 `LAPSED` -> re-file `10%` deduction; `FAIL -> REJECTED` | Passed | **PASS** | None | — |
| `M2-16` | `EC-05` Mar 31 & flag hooks (`test_subsidy_unresolved_hooks_for_march31_and_eligibility_flag_and_guards`) | Unset Mar 31 / `eligible=False` raise `UnresolvedRuleError`; blocks bad dates & dup approval | Passed | **PASS** | None | — |
| `M2-17` | `BR-11` Day 15 vs Day 25 grace (`test_day15_grace_period_boundary_and_duty_exclusion_ec11_tc_r11_01_02`) | Day 15 `0` interest; Day 25 accues `1000*(0.015/30)*10 = Rs 5.00` excl. duty | Exact `Decimal("5.00")` | **PASS** | None | — |
| `M2-18` | Duplicate payment & bill lock (`test_duplicate_payment_id_and_duplicate_bill_payment_rejected`) | Duplicate `payment_id` or second payment on settled bill raises `DuplicateRecordError` | Passed | **PASS** | None | — |
| `M2-19` | Partial/overpayment & atomicity (`test_partial_overpayment_and_atomic_rollback_on_late_unresolved_hook`) | Rejects overpayment & credit-settled cash; failed late check preserves credit balance | Passed | **PASS** | None | — |
| `M2-20` | Credit Note report & `EC-07` (`test_credit_note_report_printing_and_ec07_zero_suppression`) | Formats non-cash note when `> 0`; returns `None` when March bank is `0` | Passed | **PASS** | None | — |
| `M2-21` | Schedule & Summary report math (`test_subsidy_schedule_and_settlement_summary_reports_exact_decimal_totals`) | Exact formatted INR totals across multi-record schedules & summaries | Passed | **PASS** | None | — |
| `M2-22` | Calculation-free `reports/` AST (`test_reports_package_contains_zero_business_calculation_logic`) | Zero references to calculation functions inside `reports/` | Passed | **PASS** | None | — |
| `M2-23` | Standalone Module 2 sample batch (`test_module_2_standalone_sample_batch_and_protocol_isolation`) | Processes `sample_inputs.json` & matches `SettlementSubsidyProtocol` | Passed | **PASS** | None | — |
| `M2-24` | Module 2 import & float audit (`test_module_2_has_zero_module_1_or_application_imports_and_zero_floats`) | Zero `module_1`/`application` imports and zero `float` literals | Passed | **PASS** | None | — |

### 2.4 Integration Suite (`tests/integration/` — 5/5 Passed)

| Test ID | Test Description | Expected Result | Actual Result | Pass/Fail | Defect Details | Resolution Status |
|---|---|---|---|---|---|---|
| `INT-01` | `IT-01` & `IT-02` Subsidy transfer & non-solar continuity (`test_it01_it02_subsidy_transfer_and_nonsolar_continuity`) | Domestic solar Day-90 subsidy `Rs 69,000`; commercial `Rs 0`; non-solar billed + paid late `Rs 779.40` (`Rs 3.60` interest on `Rs 720` excl. duty) | Initial fixture mismatch (`783.00` vs `779.40`) corrected in test; engine calculation exact | **PASS** | Test fixture expectation typo (`783` instead of `779.40`) | Fixed in test fixture |
| `INT-02` | `IT-03` & `IT-04` 12-mo banking -> March settlement -> Apr 1 reset (`test_it03_it04_annual_banking_march_settlement_reset_and_zero_bank`) | 1200 banked -> Rs 3600 credit -> Apr opening bank = 0 + credit applied; zero bank note omitted | Passed | **PASS** | None | — |
| `INT-03` | `IT-05`–`IT-07` Late interest, `FORFEITED` cap & estimation handoff (`test_it05_it06_it07_late_interest_cap_forfeiture_and_estimation_handoff`) | Feb 28 estimation `(220,250)` + `FORFEITED 30`; EC-12 keeps remaining Rs 64 credit untouched when paying Rs 5 interest | Passed | **PASS** | None | — |
| `INT-04` | Resilient mixed-error batch (`test_resilient_error_handling_never_discards_errors_or_corrupts_valid_consumers`) | Bad category, dup consumer/reading/payment, negative, text, orphan inspection/payment, missing month all logged without corrupting valid user | Test originally asserted `DUPLICATE_READING`; Module 1 checks billing collision first (`DUPLICATE_BILLING`) | **PASS** | Expectation aligned to `DUPLICATE_BILLING` (`DuplicateRecordError`) | Resolved cleanly |
| `INT-05` | Strict unset config guard (`test_default_unresolved_config_raises_explicit_error_code_never_invents_rules`) | Omitted `bill_date` with default `ps081_rules.json` logs `UNRESOLVED_RULE` without guessing | Passed | **PASS** | None | — |

### 2.5 End-to-End & Full QA Verification Suite (`tests/end_to_end/` — 6/6 Passed)

| Test ID | Test Description | Expected Result | Actual Result | Pass/Fail | Defect Details | Resolution Status |
|---|---|---|---|---|---|---|
| `E2E-01` | JSON sample batch outputs (`test_e2e_sample_discom_batch_generates_exact_ledgers_and_reports`) | Generates 24 ledgers, 4 settlements (`SET:C101 Rs 1,710.00`), suppresses zero banks, Subsidy `Rs 139,200.00`, `FORFEITED` & `REJECTED_IMPLAUSIBLE` logs | Initial test comment miscounted `520` vs exact `570 kWh` (`Rs 1,710.00`); corrected oracle | **PASS** | Hand-count typo in test assertion (`1,560` vs `1,710`); engine exact | Fixed in test assertion |
| `E2E-02` | CLI script & module entry + pipe commands + exit codes (`test_e2e_cli_entry_points_both_module_and_script_and_pipe_commands`) | Both `python -m application.main` and `python application/main.py` run cleanly; `--strict` returns exit `2` on batch error; missing input exits `1` | Initial run showed `runpy RuntimeWarning` from `application/__init__.py` importing `main` (`DEF-03b`) | **PASS** | Removed premature `application.main` import in `application/__init__.py` | **Fixed & Verified** |
| `E2E-03` | Application layer isolation & float scan (`test_application_package_has_no_module_internals_or_hardcoded_floats`) | Zero floats & zero imports into private module subpackages | Passed | **PASS** | None | — |
| `QA-01` | Billing & plausibility boundaries + leap Feb + `EC-02` (`test_qa01_all_billing_and_plausibility_boundaries_including_leap_feb_and_ec02`) | Leap Feb 29d allows `690 <= 696`; `EC-01` net 0 yields `150.00`; `EC-02` yields `energy=0`, `duty=60.75` | Exact `Decimal` match across all boundary assertions | **PASS** | None | — |
| `QA-02` | Full 15-consumer / 10-solar / 180-reading (`6` implausible) April–March simulation (`test_qa02_15_consumer_10_solar_180_reading_6_implausible_realistic_benchmark`) | `15` accounts, `10` solar, `183` ledgers, `6` implausible estimated, `0` errors, April–May rollover `Rs 30.00` rem, `Subsidy Base Rs 408,000 / Penalty Rs 7,800 / Final Rs 262,200`, deterministic across runs | Test initially assumed `270,000` base excluding pending `C02` (`78k`) & failed `C07` (`60k`); schedule total `408,000` is exact | **PASS** | Test assertion corrected from `270,000` to full `408,000.00` base | **Verified Exact** |
| `QA-03` | Defect regressions (`test_qa03_defect_regressions_nonlist_sections_padded_bill_id_and_policy_guard`) | Handles non-array JSON sections (`INVALID_SECTION_TYPE`), padded `bill_id`, deduplicated `--ledger` printouts, and invalid `missing_reading_policy` (`INVALID_POLICY`) | Caught & fixed 3 confirmed source defects (`DEF-01`, `DEF-02`, `DEF-03a`, `DEF-04`) before passing | **PASS** | Confirmed source bugs in `command_parser.py`, `orchestrator.py`, `main.py`, `meter_readings/manager.py` | **All Fixed & Verified** |

---

## 3. Defects Discovered & Resolution Registry

| Defect ID | Severity | File / Component | Defect Details | Fix Applied | Resolution Status |
|---|---|---|---|---|---|
| **`DEF-01`** | High | [application/command_parser.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/command_parser.py) | Non-array JSON sections (e.g. `"consumers": "bad"`, `"readings": 123`) iterated strings or threw uncaught `TypeError`; `payments` JSON rows lacked `"year"` / `"month"` aliases. | Added `_iter_section_rows()` emitting `INVALID_SECTION_TYPE` errors safely and unified `"year"`/`"month"` handling for payment rows. | **Resolved (`QA-03` Passing)** |
| **`DEF-02`** | Medium | [application/orchestrator.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/orchestrator.py) | `payments_by_bill` indexed raw `pay.bill_id` without stripping whitespace, causing padded IDs like `" BILL:C1:2026-03 "` to miss bills and misclassify as `ORPHAN_PAYMENT`. | Indexed `payments_by_bill[pay.bill_id.strip()]` consistently with Module 1 trimmed IDs. | **Resolved (`QA-03` Passing)** |
| **`DEF-03`** | Low | [application/main.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/main.py), [application/__init__.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/application/__init__.py) | (a) Supplying the same consumer/month in both file `PRINT_LEDGER`/`ledger_queries` and CLI `--ledger` printed duplicate ledger output; (b) `application/__init__.py` importing `application.main` triggered `runpy` `RuntimeWarning` during `python -m application.main`. | Added `_dedupe_queries()` in `main.py` and removed premature `main` import from `application/__init__.py`. | **Resolved (`QA-03` + Live CLI Passing)** |
| **`DEF-04`** | Medium | [modules/module_1_metering_billing/meter_readings/manager.py](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/modules/module_1_metering_billing/meter_readings/manager.py) | In `prepare_reading()`, unsupported non-null `missing_reading_policy` config strings silently allowed skipped periods instead of rejecting invalid config strings like `resolve_missing_reading()` did. | Validated allowed policy values (`raise_error`, `allow_gap`, `zero_consumption`, `estimate_from_history`), raising `ValidationError(code="INVALID_POLICY")`. | **Resolved (`QA-03` Passing)** |

---

## 4. Remaining External Blockers (Open Items Preserved Honestly)

1. **`B-02` / `M4-INT-01` & `M5-QA-01` (Official 10 SECONDS Dataset):** The official **10 SECONDS** 15-consumer / 10-solar / 180-reading command dataset and 10 reference outputs have not yet been supplied on the assignment thread. Our team's independent 15-consumer / 180-reading simulation (`QA-02`) verifies all PS-081 rules cleanly, while official reference-output byte matching remains gated on dataset receipt.
2. **`B-03` (Open Unconfirmed Policies `UQ-01`–`UQ-15`):** Default [shared/config/ps081_rules.json](file:///c:/Users/rsddi/Desktop/OneDrive%20-%20CHRIST%20UNIVERSITY/Capstone%20Project/CS-050-PS-081/shared/config/ps081_rules.json) leaves unconfirmed brief edge policies as `null` (`UnresolvedRuleError` verified cleanly in `SH-03`, `M1-09`, `M1-18`, `M2-16`, `M2-19`, `INT-05`) rather than inventing unapproved formulas (`EC-02` duty base, `EC-05` prior-year `31 March` rate, `BR-10` early fallback/target fields, `BR-11` proration denominator/Day 16 count, `bill_date` derivation).

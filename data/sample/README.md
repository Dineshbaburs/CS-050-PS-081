# Sample Datasets & Runtime Demo Configuration (`data/`)

**Project:** CS-050 · PS-081 — Rooftop Solar Net-Metering and Subsidy Settlement Engine

## Directory Contents

- `data/input/sample_discom_commands.txt` — Pipe-delimited DISCOM command-file example (`REGISTER_CONSUMER`, `REGISTER_SOLAR`, `INSPECTION`, `READING`, `PRINT_LEDGER`) with explicit `bill_date` values that runs directly against `shared/config/ps081_rules.json`.
- `data/sample/sample_discom_batch.json` — Standalone 4-consumer JSON batch (`C101` 14-month surplus prosumer + Day 90 subsidy + March settlement + April/May credit rollover, `C102` capacity-capped `C > L` prosumer with `FORFEITED` exports + Feb 28 `BR-10` estimation + Day 91 re-filed subsidy, `C103` commercial prosumer with excluded subsidy + Day 25 late interest excluding duty, and `C104` non-solar grid-only domestic consumer).
- `data/sample/sample_runtime_config.json` — Explicit test/demo configuration supplying temporary policy selections (`bill_date_derivation_policy="month_end"`, `proration_denominator_policy="30_days"`, etc.) for unconfirmed PS-081 ambiguities (`UQ-01`–`UQ-15`).
- `data/output/` — Generated runtime reports (`monthly_ledgers.txt`, `credit_notes.txt`, `subsidy_schedule.txt`, `settlement_summaries.txt`, `audit_and_errors.txt`, `requested_ledgers.txt`, and `batch_summary.json`).

## Pending Official Dataset (`M4-INT-01` / `M5-QA-01`)

Official **10 SECONDS** 15-consumer / 10-solar-installation / 180-reading input files and 10 expected ledger reference outputs have not yet been supplied. When received, place them in `data/input/` and `data/sample/` to close `B-02` and `B-03` and execute the `M5` exact-output verification suite.

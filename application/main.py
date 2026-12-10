"""Single CLI application entry point for CS-050 PS-081 integrated execution."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence

if __package__ in (None, ""):
    _REPO_ROOT = str(Path(__file__).resolve().parents[1])
    if _REPO_ROOT not in sys.path:
        sys.path.insert(0, _REPO_ROOT)

from shared.config import load_engine_config
from shared.exceptions import SolarEngineError
from application.command_parser import LedgerQuery, parse_command_file
from application.orchestrator import BatchExecutionResult, SolarApplicationRunner
from application.report_formatter import (
    format_audit_and_error_report,
    format_credit_notes_section,
    format_monthly_consumer_ledger,
    format_subsidy_section,
    write_batch_outputs,
)


def _parse_ledger_arg(raw_arg: str) -> LedgerQuery:
    """Parse CLI '--ledger CONSUMER:YYYY-MM' into a validated LedgerQuery."""
    if ":" not in raw_arg:
        raise ValueError(f"Expected CONSUMER_ID:YYYY-MM for --ledger, got {raw_arg!r}.")
    cid, period_part = raw_arg.rsplit(":", 1)
    cleaned_period = period_part.strip()
    if not re.fullmatch(r"\d{4}-\d{1,2}", cleaned_period):
        raise ValueError(f"Expected YYYY-MM period in --ledger, got {raw_arg!r}.")
    yr_str, mo_str = cleaned_period.split("-")
    return LedgerQuery(consumer_id=cid.strip(), billing_year=int(yr_str), billing_month=int(mo_str))


def _dedupe_queries(queries: Sequence[LedgerQuery]) -> tuple[LedgerQuery, ...]:
    """Deduplicate requested ledger queries while preserving first-seen print order."""
    seen: set[tuple[str, int, int]] = set()
    ordered: list[LedgerQuery] = []
    for q in queries:
        key = (q.consumer_id.strip(), q.billing_year, q.billing_month)
        if key not in seen:
            seen.add(key)
            ordered.append(LedgerQuery(key[0], key[1], key[2]))
    return tuple(ordered)


def execute_pipeline(
    *,
    input_path: str | Path,
    config_path: str | Path | None = None,
    output_dir: str | Path | None = None,
    scheme_effective_year: int | None = None,
    cli_ledger_queries: Sequence[LedgerQuery] = (),
) -> tuple[SolarApplicationRunner, BatchExecutionResult]:
    """Load command file, execute integrated M1 -> M2 pipeline, and persist optional outputs."""
    config = load_engine_config(config_path)
    parsed = parse_command_file(input_path)
    runner = SolarApplicationRunner(config=config, scheme_effective_year=scheme_effective_year)
    result = runner.run_batch(parsed)

    all_queries = _dedupe_queries([*result.ledger_queries, *cli_ledger_queries])
    requested = []
    extra_errors = list(result.errors)
    extra_audits = list(result.audit_events)
    for query in all_queries:
        try:
            requested.append(result.get_ledger(query.consumer_id, query.billing_year, query.billing_month))
        except SolarEngineError as exc:
            ref = f"{query.consumer_id}:{query.billing_year:04d}-{query.billing_month:02d}"
            from application.command_parser import BatchErrorRecord

            extra_errors.append(
                BatchErrorRecord("cli:ledger_query", ref, type(exc).__name__, exc.code, str(exc))
            )
            extra_audits.append(f"ERROR [cli:ledger_query] ({ref}): {exc}")

    if extra_errors != list(result.errors):
        result = BatchExecutionResult(
            consumers=result.consumers,
            installations=result.installations,
            ledgers=result.ledgers,
            settlements=result.settlements,
            subsidies=result.subsidies,
            missing_periods_by_consumer=result.missing_periods_by_consumer,
            audit_events=tuple(extra_audits),
            errors=tuple(extra_errors),
            ledger_queries=result.ledger_queries,
        )

    if output_dir is not None:
        write_batch_outputs(output_dir, result, runner.module2, requested_ledgers=requested)

    return runner, result


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cs050-ps081",
        description="CS-050 PS-081 Rooftop Solar Net-Metering and Subsidy Settlement Engine CLI.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to input batch file (.json or pipe-delimited .txt/.cmd).",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Optional path to external PS-081 rules JSON (defaults to shared/config/ps081_rules.json).",
    )
    parser.add_argument(
        "--output-dir",
        default="data/output",
        help="Directory where generated ledgers, credit notes, schedules & logs are written.",
    )
    parser.add_argument(
        "--scheme-year",
        type=int,
        default=None,
        help="Optional scheme financial start year (e.g. 2025 for >= 2025-04-01 subsidy rule).",
    )
    parser.add_argument(
        "--ledger",
        action="append",
        default=[],
        metavar="CONSUMER:YYYY-MM",
        help="Print consumer ledger for a specific consumer and month (can be repeated).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with non-zero status code (2) if any batch validation/integration error occurs.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI main entry point returning POSIX exit code."""
    parser = build_arg_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        cli_queries = [_parse_ledger_arg(item) for item in args.ledger]
        runner, result = execute_pipeline(
            input_path=args.input,
            config_path=args.config,
            output_dir=args.output_dir,
            scheme_effective_year=args.scheme_year,
            cli_ledger_queries=cli_queries,
        )
    except (SolarEngineError, ValueError) as exc:
        print(f"FATAL ERROR: {exc}", file=sys.stderr)
        return 1

    print(format_audit_and_error_report(result))
    print()
    print(format_credit_notes_section(result, runner.module2))
    print()
    print(format_subsidy_section(result, runner.module2))

    queries_to_print = _dedupe_queries([*result.ledger_queries, *cli_queries])
    for query in queries_to_print:
        key = (query.consumer_id.strip(), query.billing_year, query.billing_month)
        if key in result.ledgers:
            print()
            print(format_monthly_consumer_ledger(result.ledgers[key]))

    if args.strict and result.errors:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Integrated command-file application coordinating Module 1 and Module 2."""

from application.command_parser import (
    BatchErrorRecord,
    LedgerQuery,
    ParsedBatchInput,
    parse_command_file,
)
from application.orchestrator import BatchExecutionResult, SolarApplicationRunner
from application.report_formatter import (
    format_all_ledgers,
    format_audit_and_error_report,
    format_consumer_summaries_section,
    format_credit_notes_section,
    format_monthly_consumer_ledger,
    format_subsidy_section,
    write_batch_outputs,
)

__all__ = [
    "BatchErrorRecord",
    "BatchExecutionResult",
    "LedgerQuery",
    "ParsedBatchInput",
    "SolarApplicationRunner",
    "format_all_ledgers",
    "format_audit_and_error_report",
    "format_consumer_summaries_section",
    "format_credit_notes_section",
    "format_monthly_consumer_ledger",
    "format_subsidy_section",
    "parse_command_file",
    "write_batch_outputs",
]

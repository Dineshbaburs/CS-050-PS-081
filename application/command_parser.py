"""Command-file parser for CS-050 PS-081 supporting structured JSON and command-line files."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping

from shared.config import BillingPeriod, parse_iso_date, to_decimal
from shared.exceptions import SolarEngineError, ValidationError
from shared.models import (
    ConsumerCategory,
    ConsumerRegistrationInput,
    InspectionEventInput,
    InspectionResult,
    MonthlyReadingInput,
    PaymentInput,
    SolarInstallationInput,
    make_bill_id,
)


@dataclass(frozen=True)
class BatchErrorRecord:
    """Structured error entry preserving failed input/stage diagnostics without silent skips."""

    stage: str
    record_ref: str
    error_type: str
    code: str | None
    message: str


@dataclass(frozen=True)
class LedgerQuery:
    """Target (consumer_id, billing_year, billing_month) requested for ledger printout."""

    consumer_id: str
    billing_year: int
    billing_month: int


@dataclass(frozen=True)
class ParsedBatchInput:
    """Parsed command-file inputs paired with any row-level parse/schema errors."""

    consumers: tuple[ConsumerRegistrationInput, ...]
    installations: tuple[SolarInstallationInput, ...]
    readings: tuple[MonthlyReadingInput, ...]
    inspections: tuple[InspectionEventInput, ...]
    payments: tuple[PaymentInput, ...]
    expected_periods: tuple[BillingPeriod, ...] = ()
    ledger_queries: tuple[LedgerQuery, ...] = ()
    parse_errors: tuple[BatchErrorRecord, ...] = ()


def _parse_bool(value: Any, field_name: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        norm = value.strip().lower()
        if norm in {"true", "1", "yes"}:
            return True
        if norm in {"false", "0", "no"}:
            return False
    raise ValidationError(
        f"Field '{field_name}' must be a boolean, got {value!r}.",
        code="INVALID_BOOLEAN",
    )


def _parse_category(value: Any) -> ConsumerCategory:
    if isinstance(value, ConsumerCategory):
        return value
    if not isinstance(value, str):
        raise ValidationError(
            f"Consumer category must be a string, got {type(value).__name__}.",
            code="INVALID_CATEGORY",
        )
    try:
        return ConsumerCategory(value.strip().lower())
    except ValueError as exc:
        raise ValidationError(
            f"Invalid consumer category {value!r}; expected 'domestic' or 'commercial'.",
            code="INVALID_CATEGORY",
        ) from exc


def _parse_inspection_result(value: Any) -> InspectionResult:
    if isinstance(value, InspectionResult):
        return value
    if not isinstance(value, str):
        raise ValidationError(
            f"Inspection result must be a string, got {type(value).__name__}.",
            code="INVALID_INSPECTION_RESULT",
        )
    try:
        return InspectionResult(value.strip().upper())
    except ValueError as exc:
        raise ValidationError(
            f"Invalid inspection result {value!r}; expected PASS, FAIL, or PENDING.",
            code="INVALID_INSPECTION_RESULT",
        ) from exc


def _require_key(row: Mapping[str, Any], *keys: str, label: str) -> Any:
    for key in keys:
        if key in row and row[key] is not None:
            return row[key]
    raise ValidationError(
        f"Missing required field '{keys[0]}' in {label}.",
        code="MISSING_REQUIRED_FIELD",
        details={"field": keys[0], "label": label},
    )


def _require_str_field(row: Mapping[str, Any], *keys: str, label: str) -> str:
    val = _require_key(row, *keys, label=label)
    if not isinstance(val, str):
        raise ValidationError(
            f"Field '{keys[0]}' in {label} must be a string, got {type(val).__name__}.",
            code="INVALID_STRING_TYPE",
            details={"field": keys[0], "label": label},
        )
    return val


def _optional_str_field(value: Any, field_name: str, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(
            f"Field '{field_name}' in {label} must be a string, got {type(value).__name__}.",
            code="INVALID_STRING_TYPE",
            details={"field": field_name, "label": label},
        )
    return value


def _parse_int_field(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"Field '{field_name}' must be integer, got bool.", code="INVALID_INT")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    raise ValidationError(f"Field '{field_name}' must be an integer, got {value!r}.", code="INVALID_INT")


def _record_parse_error(stage: str, ref: str, exc: Exception) -> BatchErrorRecord:
    code = exc.code if isinstance(exc, SolarEngineError) else "PARSE_ERROR"
    return BatchErrorRecord(
        stage=stage,
        record_ref=ref,
        error_type=type(exc).__name__,
        code=code,
        message=str(exc),
    )


def _iter_section_rows(data: Mapping[str, Any], key: str, errors: list[BatchErrorRecord]) -> tuple[Any, ...]:
    section = data.get(key)
    if section is None:
        return ()
    if not isinstance(section, list):
        errors.append(
            BatchErrorRecord(
                stage=f"parse:{key}",
                record_ref=key,
                error_type="ValidationError",
                code="INVALID_SECTION_TYPE",
                message=f"Section '{key}' must be a JSON array, got {type(section).__name__}.",
            )
        )
        return ()
    return tuple(section)


def _parse_json_mapping(data: Mapping[str, Any]) -> ParsedBatchInput:
    consumers: list[ConsumerRegistrationInput] = []
    installations: list[SolarInstallationInput] = []
    readings: list[MonthlyReadingInput] = []
    inspections: list[InspectionEventInput] = []
    payments: list[PaymentInput] = []
    expected_periods: list[BillingPeriod] = []
    ledger_queries: list[LedgerQuery] = []
    errors: list[BatchErrorRecord] = []

    for idx, row in enumerate(_iter_section_rows(data, "consumers", errors), start=1):
        ref = f"consumers[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Consumer entry must be an object.", code="INVALID_ROW_TYPE")
            cid = _require_str_field(row, "consumer_id", label=ref)
            ref = cid
            consumers.append(
                ConsumerRegistrationInput(
                    consumer_id=cid,
                    consumer_name=_require_str_field(row, "consumer_name", label=ref),
                    category=_parse_category(_require_key(row, "category", label=ref)),
                    sanctioned_load_kw=to_decimal(
                        _require_key(row, "sanctioned_load_kw", label=ref),
                        "sanctioned_load_kw",
                    ),
                    connection_date=parse_iso_date(
                        _require_key(row, "connection_date", label=ref),
                        "connection_date",
                    ),
                )
            )
        except Exception as exc:
            errors.append(_record_parse_error("parse:consumer", ref, exc))

    for idx, row in enumerate(_iter_section_rows(data, "installations", errors), start=1):
        ref = f"installations[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Installation entry must be an object.", code="INVALID_ROW_TYPE")
            iid = _require_str_field(row, "installation_id", label=ref)
            ref = iid
            installations.append(
                SolarInstallationInput(
                    installation_id=iid,
                    consumer_id=_require_str_field(row, "consumer_id", label=ref),
                    capacity_kwp=to_decimal(
                        _require_key(row, "capacity_kwp", label=ref),
                        "capacity_kwp",
                    ),
                    commissioning_date=parse_iso_date(
                        _require_key(row, "commissioning_date", label=ref),
                        "commissioning_date",
                    ),
                    subsidy_eligible=_parse_bool(
                        _require_key(row, "subsidy_eligible", label=ref),
                        "subsidy_eligible",
                    ),
                )
            )
        except Exception as exc:
            errors.append(_record_parse_error("parse:installation", ref, exc))

    for idx, row in enumerate(_iter_section_rows(data, "readings", errors), start=1):
        ref = f"readings[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Reading entry must be an object.", code="INVALID_ROW_TYPE")
            cid = _require_str_field(row, "consumer_id", label=ref)
            yr = _parse_int_field(_require_key(row, "billing_year", "year", label=ref), "billing_year")
            mo = _parse_int_field(_require_key(row, "billing_month", "month", label=ref), "billing_month")
            ref = f"{cid}:{yr:04d}-{mo:02d}"
            raw_rdate = row.get("reading_date")
            raw_bdate = row.get("bill_date")
            raw_rid = _optional_str_field(row.get("reading_id"), "reading_id", ref)
            readings.append(
                MonthlyReadingInput(
                    consumer_id=cid,
                    billing_year=yr,
                    billing_month=mo,
                    import_kwh=to_decimal(_require_key(row, "import_kwh", "import", label=ref), "import_kwh"),
                    export_kwh=to_decimal(_require_key(row, "export_kwh", "export", label=ref), "export_kwh"),
                    reading_date=None if raw_rdate is None else parse_iso_date(raw_rdate, "reading_date"),
                    bill_date=None if raw_bdate is None else parse_iso_date(raw_bdate, "bill_date"),
                    reading_id=raw_rid,
                )
            )
        except Exception as exc:
            errors.append(_record_parse_error("parse:reading", ref, exc))

    for idx, row in enumerate(_iter_section_rows(data, "inspections", errors), start=1):
        ref = f"inspections[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Inspection entry must be an object.", code="INVALID_ROW_TYPE")
            iid = _require_str_field(row, "installation_id", label=ref)
            ref = iid
            inspections.append(
                InspectionEventInput(
                    consumer_id=_require_str_field(row, "consumer_id", label=ref),
                    installation_id=iid,
                    inspection_date=parse_iso_date(
                        _require_key(row, "inspection_date", label=ref),
                        "inspection_date",
                    ),
                    result=_parse_inspection_result(_require_key(row, "result", label=ref)),
                    is_refiled=_parse_bool(row.get("is_refiled", False), "is_refiled"),
                )
            )
        except Exception as exc:
            errors.append(_record_parse_error("parse:inspection", ref, exc))

    for idx, row in enumerate(_iter_section_rows(data, "payments", errors), start=1):
        ref = f"payments[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Payment entry must be an object.", code="INVALID_ROW_TYPE")
            pid = _require_str_field(row, "payment_id", label=ref)
            cid = _require_str_field(row, "consumer_id", label=ref)
            ref = pid
            bill_id_val = _optional_str_field(row.get("bill_id"), "bill_id", ref)
            if bill_id_val is None and any(k in row for k in ("billing_year", "year")) and any(k in row for k in ("billing_month", "month")):
                yr = _parse_int_field(_require_key(row, "billing_year", "year", label=ref), "billing_year")
                mo = _parse_int_field(_require_key(row, "billing_month", "month", label=ref), "billing_month")
                bill_id_val = make_bill_id(cid, yr, mo)
            if bill_id_val is None:
                raise ValidationError(
                    "Payment row must provide bill_id or (billing_year, billing_month).",
                    code="MISSING_BILL_ID",
                )
            payments.append(
                PaymentInput(
                    payment_id=pid,
                    consumer_id=cid,
                    bill_id=bill_id_val,
                    payment_date=parse_iso_date(
                        _require_key(row, "payment_date", label=ref),
                        "payment_date",
                    ),
                    amount_paid_rs=to_decimal(
                        _require_key(row, "amount_paid_rs", label=ref),
                        "amount_paid_rs",
                    ),
                )
            )
        except Exception as exc:
            errors.append(_record_parse_error("parse:payment", ref, exc))

    for idx, row in enumerate(_iter_section_rows(data, "expected_periods", errors), start=1):
        ref = f"expected_periods[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Period entry must be an object.", code="INVALID_ROW_TYPE")
            yr = _parse_int_field(_require_key(row, "billing_year", "year", label=ref), "year")
            mo = _parse_int_field(_require_key(row, "billing_month", "month", label=ref), "month")
            expected_periods.append(BillingPeriod(year=yr, month=mo))
        except Exception as exc:
            errors.append(_record_parse_error("parse:expected_period", ref, exc))

    for idx, row in enumerate(_iter_section_rows(data, "ledger_queries", errors), start=1):
        ref = f"ledger_queries[{idx}]"
        try:
            if not isinstance(row, Mapping):
                raise ValidationError("Ledger query entry must be an object.", code="INVALID_ROW_TYPE")
            cid = _require_str_field(row, "consumer_id", label=ref)
            yr = _parse_int_field(_require_key(row, "billing_year", "year", label=ref), "year")
            mo = _parse_int_field(_require_key(row, "billing_month", "month", label=ref), "month")
            period = BillingPeriod(year=yr, month=mo)
            ledger_queries.append(LedgerQuery(cid, period.year, period.month))
        except Exception as exc:
            errors.append(_record_parse_error("parse:ledger_query", ref, exc))

    return ParsedBatchInput(
        consumers=tuple(consumers),
        installations=tuple(installations),
        readings=tuple(readings),
        inspections=tuple(inspections),
        payments=tuple(payments),
        expected_periods=tuple(expected_periods),
        ledger_queries=tuple(ledger_queries),
        parse_errors=tuple(errors),
    )


def _parse_pipe_command_lines(raw_text: str) -> ParsedBatchInput:
    consumers: list[ConsumerRegistrationInput] = []
    installations: list[SolarInstallationInput] = []
    readings: list[MonthlyReadingInput] = []
    inspections: list[InspectionEventInput] = []
    payments: list[PaymentInput] = []
    ledger_queries: list[LedgerQuery] = []
    errors: list[BatchErrorRecord] = []

    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        verb = parts[0].upper()
        ref = f"line:{line_no}"
        try:
            if verb == "REGISTER_CONSUMER" and len(parts) == 6:
                consumers.append(
                    ConsumerRegistrationInput(
                        consumer_id=parts[1],
                        consumer_name=parts[2],
                        category=_parse_category(parts[3]),
                        sanctioned_load_kw=to_decimal(parts[4], "sanctioned_load_kw"),
                        connection_date=parse_iso_date(parts[5], "connection_date"),
                    )
                )
            elif verb == "REGISTER_SOLAR" and len(parts) == 6:
                installations.append(
                    SolarInstallationInput(
                        installation_id=parts[1],
                        consumer_id=parts[2],
                        capacity_kwp=to_decimal(parts[3], "capacity_kwp"),
                        commissioning_date=parse_iso_date(parts[4], "commissioning_date"),
                        subsidy_eligible=_parse_bool(parts[5], "subsidy_eligible"),
                    )
                )
            elif verb == "READING" and len(parts) in {6, 7, 8}:
                r_date: date | None = parse_iso_date(parts[6], "reading_date") if len(parts) >= 7 and parts[6] else None
                b_date: date | None = parse_iso_date(parts[7], "bill_date") if len(parts) == 8 and parts[7] else None
                readings.append(
                    MonthlyReadingInput(
                        consumer_id=parts[1],
                        billing_year=_parse_int_field(parts[2], "billing_year"),
                        billing_month=_parse_int_field(parts[3], "billing_month"),
                        import_kwh=to_decimal(parts[4], "import_kwh"),
                        export_kwh=to_decimal(parts[5], "export_kwh"),
                        reading_date=r_date,
                        bill_date=b_date,
                    )
                )
            elif verb == "INSPECTION" and len(parts) in {5, 6}:
                is_ref = _parse_bool(parts[5], "is_refiled") if len(parts) == 6 and parts[5] else False
                inspections.append(
                    InspectionEventInput(
                        consumer_id=parts[1],
                        installation_id=parts[2],
                        inspection_date=parse_iso_date(parts[3], "inspection_date"),
                        result=_parse_inspection_result(parts[4]),
                        is_refiled=is_ref,
                    )
                )
            elif verb == "PAYMENT" and len(parts) == 6:
                payments.append(
                    PaymentInput(
                        payment_id=parts[1],
                        consumer_id=parts[2],
                        bill_id=parts[3],
                        payment_date=parse_iso_date(parts[4], "payment_date"),
                        amount_paid_rs=to_decimal(parts[5], "amount_paid_rs"),
                    )
                )
            elif verb == "PRINT_LEDGER" and len(parts) == 4:
                period = BillingPeriod(
                    year=_parse_int_field(parts[2], "billing_year"),
                    month=_parse_int_field(parts[3], "billing_month"),
                )
                ledger_queries.append(LedgerQuery(parts[1], period.year, period.month))
            else:
                raise ValidationError(
                    f"Unknown command or invalid field count at line {line_no}: {line!r}.",
                    code="INVALID_COMMAND_LINE",
                )
        except Exception as exc:
            errors.append(_record_parse_error("parse:command_line", ref, exc))

    return ParsedBatchInput(
        consumers=tuple(consumers),
        installations=tuple(installations),
        readings=tuple(readings),
        inspections=tuple(inspections),
        payments=tuple(payments),
        ledger_queries=tuple(ledger_queries),
        parse_errors=tuple(errors),
    )


def parse_command_file(path: str | Path) -> ParsedBatchInput:
    """Load and parse a JSON or pipe-delimited command batch file using exact Decimal parsing."""
    file_path = Path(path)
    if not file_path.exists():
        raise ValidationError(
            f"Input command file not found: '{file_path}'.",
            code="INPUT_FILE_NOT_FOUND",
        )
    if file_path.is_dir():
        raise ValidationError(
            f"Input path is a directory, expected a command file: '{file_path}'.",
            code="INVALID_INPUT_PATH",
        )
    try:
        raw_text = file_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ValidationError(
            f"Unable to read input command file '{file_path}': {exc}",
            code="UNREADABLE_INPUT_FILE",
        ) from exc

    stripped = raw_text.lstrip()
    if file_path.suffix.lower() == ".json" or stripped.startswith("{"):
        try:
            loaded = json.loads(raw_text, parse_float=Decimal)
        except json.JSONDecodeError as exc:
            raise ValidationError(
                f"Malformed JSON in command file '{file_path}': {exc}",
                code="INVALID_INPUT_JSON",
            ) from exc
        if not isinstance(loaded, Mapping):
            raise ValidationError("Root JSON input must be an object.", code="INVALID_INPUT_ROOT")
        return _parse_json_mapping(loaded)

    return _parse_pipe_command_lines(raw_text)

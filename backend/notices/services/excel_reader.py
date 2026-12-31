from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from notices.models import MailLog
from notices.services.template_renderer import normalize_variable_name


MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_ROWS = 500


class ExcelValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedRecipient:
    row_number: int
    email: str
    status: str
    error_message: str = ""
    values: dict | None = None


@dataclass(frozen=True)
class ParsedRecipients:
    rows: list[ParsedRecipient]
    columns: list[str]

    @property
    def total_count(self):
        return len(self.rows)

    @property
    def invalid_count(self):
        return sum(row.status == MailLog.Status.INVALID for row in self.rows)

    @property
    def duplicate_count(self):
        return sum(row.status == MailLog.Status.DUPLICATE for row in self.rows)

    @property
    def sendable_count(self):
        return sum(row.status == MailLog.Status.NOT_SENT for row in self.rows)


def _email_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip().lower()


def _cell_text(value):
    if pd.isna(value):
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return str(value).strip()


def read_recipients(uploaded_file):
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in {".xlsx", ".csv"}:
        raise ExcelValidationError("Upload an Excel .xlsx or CSV file.")
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ExcelValidationError("The recipient file must be 5 MB or smaller.")

    try:
        uploaded_file.seek(0)
        if suffix == ".csv":
            frame = pd.read_csv(uploaded_file, dtype=object)
        else:
            frame = pd.read_excel(uploaded_file, sheet_name=0, engine="openpyxl", dtype=object)
    except (BadZipFile, ValueError, OSError, KeyError, UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise ExcelValidationError("The recipient file could not be read. Upload a valid .xlsx or UTF-8 CSV file.") from exc
    finally:
        uploaded_file.seek(0)

    normalized_columns = [normalize_variable_name(column) for column in frame.columns]
    if normalized_columns.count("email") != 1:
        raise ExcelValidationError('The recipient file must contain one column named "email".')
    if len(set(normalized_columns)) != len(normalized_columns):
        raise ExcelValidationError("Column names must be unique after spaces and letter case are normalized.")
    if any(not column for column in normalized_columns):
        raise ExcelValidationError("Every recipient file column must have a name.")
    if any("{{" in column or "}}" in column for column in normalized_columns):
        raise ExcelValidationError("Column names cannot contain curly braces.")
    if frame.empty:
        raise ExcelValidationError("The recipient file does not contain any student rows.")
    if len(frame.index) > MAX_ROWS:
        raise ExcelValidationError(f"The recipient file can contain at most {MAX_ROWS} student rows.")

    frame.columns = normalized_columns
    seen = set()
    rows = []
    for index, record in enumerate(frame.to_dict(orient="records"), start=2):
        values = {column: _cell_text(record.get(column)) for column in normalized_columns}
        email = _email_text(record.get("email"))
        values["email"] = email
        try:
            validate_email(email)
        except ValidationError:
            rows.append(ParsedRecipient(index, email, MailLog.Status.INVALID, "Invalid email address.", values))
            continue
        if email in seen:
            rows.append(ParsedRecipient(index, email, MailLog.Status.DUPLICATE, "Duplicate email address.", values))
            continue
        seen.add(email)
        rows.append(ParsedRecipient(index, email, MailLog.Status.NOT_SENT, values=values))

    return ParsedRecipients(rows=rows, columns=normalized_columns)

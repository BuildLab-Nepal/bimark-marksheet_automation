from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from marksheets.models import MarksheetLog
from notices.services.template_renderer import normalize_variable_name


MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_ROWS = 500


class MarksheetValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedMarksheet:
    row_number: int
    email: str
    apu_number: str
    student_name: str
    status: str
    error_message: str = ""
    values: dict | None = None
    marksheet: dict | None = None


@dataclass(frozen=True)
class ParsedMarksheets:
    rows: list[ParsedMarksheet]
    columns: list[str]

    @property
    def total_count(self):
        return len(self.rows)

    @property
    def invalid_count(self):
        return sum(row.status == MarksheetLog.Status.INVALID for row in self.rows)

    @property
    def duplicate_count(self):
        return sum(row.status == MarksheetLog.Status.DUPLICATE for row in self.rows)

    @property
    def sendable_count(self):
        return sum(row.status == MarksheetLog.Status.NOT_SENT for row in self.rows)


def _cell_text(value):
    if pd.isna(value):
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return str(value).strip()


def _normalize_mark(value):
    text = _cell_text(value)
    if not text:
        return "MISSING", None, ""
    if text.upper() == "AB":
        return "AB", None, ""
    try:
        number = float(text)
    except ValueError:
        return text, None, "Mark must be a number, AB, or blank."
    if number < 0 or number > settings.MARKSHEET_MAX_MARK:
        return text, number, f"Mark must be between 0 and {settings.MARKSHEET_MAX_MARK}."
    display = str(int(number)) if number.is_integer() else str(number)
    return display, number, ""


def _result_for(subjects, supplied_result):
    if supplied_result:
        return supplied_result
    if any(subject["mark"] in {"AB", "MISSING"} for subject in subjects):
        return "AB"
    return "Pass" if all(subject["numeric_mark"] >= settings.MARKSHEET_PASS_MARK for subject in subjects) else "Fail"


def _display_total(total):
    return str(int(total)) if total.is_integer() else str(total)


def read_marksheets(uploaded_file):
    if Path(uploaded_file.name).suffix.lower() != ".xlsx":
        raise MarksheetValidationError("Upload the marksheet Excel file in .xlsx format.")
    if uploaded_file.size > MAX_FILE_SIZE:
        raise MarksheetValidationError("The marksheet file must be 5 MB or smaller.")

    try:
        uploaded_file.seek(0)
        frame = pd.read_excel(uploaded_file, sheet_name="Marks", engine="openpyxl", dtype=object)
    except (BadZipFile, ValueError, OSError, KeyError) as exc:
        raise MarksheetValidationError(
            'The workbook could not be read. Upload a valid .xlsx file containing a sheet named "Marks".'
        ) from exc
    finally:
        uploaded_file.seek(0)

    columns = [normalize_variable_name(column) for column in frame.columns]
    if any(not column for column in columns):
        raise MarksheetValidationError("Every marksheet column must have a name.")
    if len(set(columns)) != len(columns):
        raise MarksheetValidationError("Column names must be unique after spaces and letter case are normalized.")

    id_headings = settings.MARKSHEET_STUDENT_ID_COLUMNS
    id_label = id_headings[0]
    id_variable = normalize_variable_name(id_label)
    id_aliases = {normalize_variable_name(heading) for heading in id_headings}
    subject_names = settings.MARKSHEET_SUBJECTS

    apu_columns = [column for column in columns if column in id_aliases]
    required = {"student name", "email"}
    missing = sorted(required - set(columns))
    if len(apu_columns) != 1:
        missing.append(" or ".join(id_headings))
    subject_keys = [normalize_variable_name(subject) for subject in subject_names]
    missing.extend(subject for subject, key in zip(subject_names, subject_keys) if key not in columns)
    if missing:
        raise MarksheetValidationError(f"Missing required marksheet columns: {', '.join(missing)}.")
    if frame.empty:
        raise MarksheetValidationError("The marksheet file does not contain any student rows.")
    if len(frame.index) > MAX_ROWS:
        raise MarksheetValidationError(f"The marksheet file can contain at most {MAX_ROWS} student rows.")

    frame.columns = columns
    apu_column = apu_columns[0]
    seen_emails = set()
    seen_apu_numbers = set()
    rows = []

    for row_number, record in enumerate(frame.to_dict(orient="records"), start=2):
        values = {column: _cell_text(record.get(column)) for column in columns}
        if not any(values.values()):
            continue

        student_name = values.get("student name", "")
        apu_number = values.get(apu_column, "")
        email = values.get("email", "").lower()
        values["email"] = email
        values[id_variable] = apu_number
        values["student name"] = student_name

        errors = []
        if not student_name:
            errors.append("Missing student name.")
        if not apu_number:
            errors.append(f"Missing {id_label}.")
        elif apu_number in seen_apu_numbers:
            errors.append(f"Duplicate {id_label}.")

        try:
            validate_email(email)
        except ValidationError:
            errors.append("Invalid email address.")

        subjects = []
        for subject_name, subject_key in zip(subject_names, subject_keys):
            mark, numeric_mark, mark_error = _normalize_mark(record.get(subject_key))
            subjects.append({"name": subject_name, "mark": mark, "numeric_mark": numeric_mark})
            if mark_error:
                errors.append(f"{subject_name}: {mark_error}")

        semester = values.get("semester") or settings.MARKSHEET_DEFAULT_SEMESTER
        intake = values.get("intake") or settings.MARKSHEET_DEFAULT_INTAKE
        total = sum(subject["numeric_mark"] or 0 for subject in subjects)
        total_display = _display_total(float(total))
        result = _result_for(subjects, values.get("result", ""))
        values.update(
            {
                "semester": semester,
                "intake": intake,
                "total": total_display,
                "calculated result": result,
            }
        )
        marksheet = {
            "student_name": student_name,
            "apu_number": apu_number,
            "semester": semester,
            "intake": intake,
            "subjects": [{"name": subject["name"], "mark": subject["mark"]} for subject in subjects],
            "total": total_display,
            "result": result,
        }

        if errors:
            status = MarksheetLog.Status.INVALID
            error_message = " ".join(errors)
        elif email in seen_emails:
            status = MarksheetLog.Status.DUPLICATE
            error_message = "Duplicate email address."
        else:
            status = MarksheetLog.Status.NOT_SENT
            error_message = ""

        if email:
            seen_emails.add(email)
        if apu_number:
            seen_apu_numbers.add(apu_number)
        rows.append(
            ParsedMarksheet(
                row_number=row_number,
                email=email,
                apu_number=apu_number,
                student_name=student_name,
                status=status,
                error_message=error_message,
                values=values,
                marksheet=marksheet,
            )
        )

    if not rows:
        raise MarksheetValidationError("The marksheet file does not contain any student rows.")

    available_columns = list(columns)
    for extra in (id_variable, "semester", "intake", "total", "calculated result"):
        if extra not in available_columns:
            available_columns.append(extra)
    return ParsedMarksheets(rows=rows, columns=available_columns)


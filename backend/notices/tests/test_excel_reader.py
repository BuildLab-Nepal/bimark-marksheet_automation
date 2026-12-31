from io import BytesIO

import pandas as pd
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from notices.models import MailLog
from notices.services.excel_reader import ExcelValidationError, read_recipients


def workbook(data, filename="students.xlsx"):
    buffer = BytesIO()
    pd.DataFrame(data).to_excel(buffer, index=False, engine="openpyxl")
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def csv_file(content, filename="students.csv"):
    return SimpleUploadedFile(filename, content.encode("utf-8"), content_type="text/csv")


class ExcelReaderTests(SimpleTestCase):
    def test_normalizes_valid_addresses_and_marks_duplicates_and_invalid_rows(self):
        parsed = read_recipients(
            workbook({" Email ": [" STUDENT@Example.com ", "student@example.com", None, "bad"]})
        )
        self.assertEqual(parsed.total_count, 4)
        self.assertEqual(parsed.rows[0].email, "student@example.com")
        self.assertEqual(parsed.rows[0].status, MailLog.Status.NOT_SENT)
        self.assertEqual(parsed.rows[1].status, MailLog.Status.DUPLICATE)
        self.assertEqual(parsed.invalid_count, 2)

    def test_requires_email_column(self):
        with self.assertRaisesMessage(ExcelValidationError, "column named"):
            read_recipients(workbook({"name": ["Student"]}))

    def test_rejects_empty_workbook(self):
        with self.assertRaisesMessage(ExcelValidationError, "does not contain"):
            read_recipients(workbook({"email": []}))

    def test_rejects_more_than_500_rows(self):
        with self.assertRaisesMessage(ExcelValidationError, "at most 500"):
            read_recipients(workbook({"email": [f"student{i}@example.com" for i in range(501)]}))

    def test_rejects_corrupt_workbook(self):
        upload = SimpleUploadedFile("students.xlsx", b"not an excel file")
        with self.assertRaisesMessage(ExcelValidationError, "could not be read"):
            read_recipients(upload)

    def test_reads_csv_with_the_same_validation_rules(self):
        parsed = read_recipients(
            csv_file("email\nStudent@Example.com\nstudent@example.com\nbad-address\n")
        )
        self.assertEqual(parsed.total_count, 3)
        self.assertEqual(parsed.sendable_count, 1)
        self.assertEqual(parsed.duplicate_count, 1)
        self.assertEqual(parsed.invalid_count, 1)

    def test_preserves_extra_columns_as_normalized_template_values(self):
        parsed = read_recipients(
            workbook(
                {
                    "Email": ["one@example.com"],
                    " Name ": ["Asha Tamang"],
                    "Math Marks": [95.0],
                    "Section": ["A"],
                }
            )
        )
        self.assertEqual(parsed.columns, ["email", "name", "math marks", "section"])
        self.assertEqual(
            parsed.rows[0].values,
            {
                "email": "one@example.com",
                "name": "Asha Tamang",
                "math marks": "95",
                "section": "A",
            },
        )

    def test_rejects_duplicate_normalized_column_names(self):
        with self.assertRaisesMessage(ExcelValidationError, "must be unique"):
            read_recipients(
                workbook({"email": ["one@example.com"], "Name": ["Asha"], " name ": ["Other"]})
            )

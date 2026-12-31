from io import BytesIO
import smtplib
import tempfile
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from marksheets.models import MarksheetBatch, MarksheetLog
from marksheets.services.pdf_generator import PDFGenerationError


SUBJECTS = [
    "English",
    "Mathematics",
    "Science",
    "Computer Science",
    "Social Studies",
]


def marks_workbook(rows, apu_column="Roll Number"):
    buffer = BytesIO()
    frame = pd.DataFrame(rows)
    if apu_column != "Roll Number":
        frame = frame.rename(columns={"Roll Number": apu_column})
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(writer, sheet_name="Marks", index=False)
    return SimpleUploadedFile(
        "Marks.xlsx",
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def student(name="Asha", apu="S001", email="asha@example.com", marks=None):
    marks = marks or [20, 21, 22, 23, 24]
    row = {
        "Student Name": name,
        "Roll Number": apu,
        "Email": email,
        "Semester": "1",
        "Intake": "Spring 2025",
    }
    row.update(dict(zip(SUBJECTS, marks)))
    return row


@override_settings(MAIL_SEND_DELAY_SECONDS=0)
class MarksheetApiTests(APITestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(username="staff", password="password", is_staff=True)
        self.client.force_authenticate(self.staff)

    def payload(self, rows=None, **overrides):
        data = {
            "sender_email": "results@example.com",
            "app_password": "abcd efgh ijkl mnop",
            "subject": "Result for {{ student name }}",
            "message": "Hello {{ student name }}, your total is {{ total }}.",
            "signature": "Sample College",
            "file": marks_workbook(rows or [student()]),
        }
        data.update(overrides)
        return data

    @patch("marksheets.services.email_sender.smtplib.SMTP_SSL")
    def test_preview_returns_email_and_marksheet_data_without_sending(self, smtp_ssl):
        payload = self.payload(rows=[student(), student("Bikash", "S002", "asha@example.com")])
        payload.pop("app_password")
        response = self.client.post("/api/marksheets/preview/", payload, format="multipart")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["sendable_count"], 1)
        self.assertEqual(response.data["duplicate_count"], 1)
        self.assertEqual(response.data["rendered_subject"], "Result for Asha")
        self.assertEqual(response.data["rows"][0]["marksheet"]["total"], "110")
        self.assertEqual(response.data["rows"][0]["marksheet"]["result"], "Pass")
        self.assertIn("calculated result", response.data["available_variables"])
        self.assertNotIn("app_password", response.data)
        smtp_ssl.assert_not_called()
        self.assertFalse(MarksheetBatch.objects.exists())

    @patch("marksheets.services.document_store.generate_marksheet_pdf", return_value=b"%PDF-test")
    @patch("marksheets.services.email_sender.smtplib.SMTP_SSL")
    def test_send_personalizes_each_email_and_attaches_own_pdf(self, smtp_ssl, generate_pdf):
        rows = [student(), student("Bikash", "S002", "bikash@example.com", [16, 17, 18, 19, 20])]
        response = self.client.post("/api/marksheets/send/", self.payload(rows=rows), format="multipart")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["sent_count"], 2)
        messages = [call.args[0] for call in smtp_ssl.return_value.send_message.call_args_list]
        self.assertEqual([message["Subject"] for message in messages], ["Result for Asha", "Result for Bikash"])
        self.assertEqual([message["To"] for message in messages], ["asha@example.com", "bikash@example.com"])
        self.assertEqual(messages[0].get_payload()[1].get_filename(), "S001_Asha.pdf")
        self.assertEqual(messages[1].get_payload()[1].get_filename(), "S002_Bikash.pdf")
        self.assertEqual(generate_pdf.call_count, 2)
        self.assertEqual(MarksheetLog.objects.filter(status=MarksheetLog.Status.SENT).count(), 2)

    @patch("marksheets.services.document_store.generate_marksheet_pdf", return_value=b"%PDF-test")
    @patch("marksheets.services.email_sender.smtplib.SMTP_SSL")
    def test_gmail_message_rejection_returns_actionable_batch_result(self, smtp_ssl, generate_pdf):
        smtp_ssl.return_value.send_message.side_effect = smtplib.SMTPDataError(
            550,
            b"5.7.1 Message rejected by policy",
        )

        response = self.client.post("/api/marksheets/send/", self.payload(), format="multipart")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], MarksheetBatch.Status.FAILED)
        self.assertIn("No marksheet emails were sent", response.data["error_message"])
        self.assertIn("550", response.data["error_message"])
        self.assertIn("rejected by policy", response.data["error_message"])
        log = MarksheetLog.objects.get()
        self.assertIn("Gmail rejected the message", log.error_message)
        self.assertIn("550", log.error_message)

    @patch(
        "marksheets.services.document_store.generate_marksheet_pdf",
        side_effect=PDFGenerationError(
            "Marksheet PDF support is unavailable: ModuleNotFoundError: No module named 'weasyprint'"
        ),
    )
    @patch("marksheets.services.email_sender.smtplib.SMTP_SSL")
    def test_pdf_generation_failure_returns_actionable_batch_result(self, smtp_ssl, generate_pdf):
        response = self.client.post("/api/marksheets/send/", self.payload(), format="multipart")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], MarksheetBatch.Status.FAILED)
        self.assertIn("No marksheet emails were sent", response.data["error_message"])
        self.assertIn("PDF support is unavailable", response.data["error_message"])
        smtp_ssl.return_value.send_message.assert_not_called()

    @patch(
        "marksheets.views.pdf_runtime_error",
        return_value="Marksheet PDF support is unavailable: ModuleNotFoundError: No module named 'weasyprint'",
    )
    @patch("marksheets.views.send_batch")
    def test_missing_pdf_runtime_is_rejected_before_batch_creation(self, send_batch_mock, runtime_error):
        response = self.client.post("/api/marksheets/send/", self.payload(), format="multipart")

        self.assertEqual(response.status_code, 503, response.data)
        self.assertEqual(response.data["code"], "PDF_UNAVAILABLE")
        self.assertIn("No module named 'weasyprint'", response.data["detail"])
        send_batch_mock.assert_not_called()
        self.assertFalse(MarksheetBatch.objects.exists())

    def test_demo_workbook_has_required_marksheet_columns(self):
        response = self.client.get("/api/marksheets/demo/")
        self.assertEqual(response.status_code, 200)
        workbook = pd.read_excel(BytesIO(response.content), sheet_name="Marks")
        self.assertIn("Student Name", workbook.columns)
        self.assertIn("Roll Number", workbook.columns)
        self.assertIn("Computer Science", workbook.columns)

    @patch("marksheets.services.document_store.generate_marksheet_pdf", return_value=b"%PDF-prepared")
    def test_prepare_creates_downloadable_zip_and_records_filenames(self, generate_pdf):
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            payload = self.payload(rows=[student(), student("Bikash", "S002", "bikash@example.com")])
            payload.pop("app_password")
            response = self.client.post("/api/marksheets/prepare/", payload, format="multipart")

            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["prepared_count"], 2)
            self.assertEqual(response.data["rows"][0]["marksheet_filename"], "S001_Asha.pdf")
            batch_id = response.data["batch_id"]
            zip_response = self.client.get(f"/api/marksheets/{batch_id}/download-pdfs/")
            self.assertEqual(zip_response.status_code, 200)
            with ZipFile(BytesIO(zip_response.content)) as archive:
                self.assertEqual(sorted(archive.namelist()), ["S001_Asha.pdf", "S002_Bikash.pdf"])
                self.assertEqual(archive.read("S001_Asha.pdf"), b"%PDF-prepared")

    @patch(
        "marksheets.services.document_store.generate_marksheet_pdf",
        side_effect=[b"%PDF-old", b"%PDF-replaced", b"%PDF-name-replaced"],
    )
    def test_prepare_replaces_older_pdf_with_same_apu_or_student_name(self, generate_pdf):
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            first_payload = self.payload(rows=[student()])
            first_payload.pop("app_password")
            first_response = self.client.post("/api/marksheets/prepare/", first_payload, format="multipart")
            first_log = MarksheetLog.objects.get(batch_id=first_response.data["batch_id"])
            old_path = Path(first_log.marksheet_file.path)
            self.assertTrue(old_path.exists())

            second_payload = self.payload(rows=[student("Asha", "S001", "new@example.com")])
            second_payload.pop("app_password")
            second_response = self.client.post("/api/marksheets/prepare/", second_payload, format="multipart")
            first_log.refresh_from_db()
            second_log = MarksheetLog.objects.get(batch_id=second_response.data["batch_id"])

            self.assertFalse(first_log.marksheet_file)
            self.assertEqual(first_log.marksheet_filename, "S001_Asha.pdf")
            self.assertEqual(old_path.read_bytes(), b"%PDF-replaced")
            self.assertTrue(Path(second_log.marksheet_file.path).exists())

            third_payload = self.payload(rows=[student("Asha", "S999", "third@example.com")])
            third_payload.pop("app_password")
            third_response = self.client.post("/api/marksheets/prepare/", third_payload, format="multipart")
            second_log.refresh_from_db()
            third_log = MarksheetLog.objects.get(batch_id=third_response.data["batch_id"])
            self.assertFalse(second_log.marksheet_file)
            self.assertFalse(old_path.exists())
            self.assertTrue(third_log.marksheet_file)

    @patch("marksheets.services.email_sender.smtplib.SMTP_SSL")
    @patch("marksheets.services.document_store.generate_marksheet_pdf", return_value=b"%PDF-prepared")
    def test_send_prepared_uses_stored_pdf_and_log_includes_filename(self, generate_pdf, smtp_ssl):
        with tempfile.TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            payload = self.payload()
            payload.pop("app_password")
            prepared = self.client.post("/api/marksheets/prepare/", payload, format="multipart")
            response = self.client.post(
                "/api/marksheets/send-prepared/",
                {"batch_id": prepared.data["batch_id"], "app_password": "abcd efgh ijkl mnop"},
                format="json",
            )

            self.assertEqual(response.status_code, 200, response.data)
            message = smtp_ssl.return_value.send_message.call_args.args[0]
            attachment = list(message.iter_attachments())[0]
            self.assertEqual(attachment.get_filename(), "S001_Asha.pdf")
            self.assertEqual(attachment.get_payload(decode=True), b"%PDF-prepared")
            log_response = self.client.get(response.data["download_url"])
            log_text = log_response.content.decode("utf-8-sig")
            self.assertIn("marksheet_filename", log_text)
            self.assertIn("S001_Asha.pdf", log_text)

    def test_alternative_student_id_heading_is_accepted(self):
        payload = self.payload(file=marks_workbook([student()], apu_column="Roll No"))
        payload.pop("app_password")
        response = self.client.post("/api/marksheets/preview/", payload, format="multipart")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["rows"][0]["apu_number"], "S001")

    def test_out_of_range_mark_is_invalid_and_not_sendable(self):
        payload = self.payload(rows=[student(marks=[31, 20, 20, 20, 20])])
        payload.pop("app_password")
        response = self.client.post("/api/marksheets/preview/", payload, format="multipart")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["invalid_count"], 1)
        self.assertEqual(response.data["sendable_count"], 0)
        self.assertIn("between 0 and 30", response.data["rows"][0]["error_message"])

    def test_unknown_email_variable_is_rejected_before_batch_creation(self):
        response = self.client.post(
            "/api/marksheets/send/",
            self.payload(message="Hello {{ unknown field }}"),
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "INVALID_TEMPLATE")
        self.assertFalse(MarksheetBatch.objects.exists())

    @override_settings(
        MARKSHEET_INSTITUTION_NAME="Example Academy",
        MARKSHEET_TITLE="Final Result",
        MARKSHEET_STUDENT_ID_COLUMNS=["Campus ID", "Campus No"],
        MARKSHEET_SUBJECTS=["Art", "Music"],
        MARKSHEET_PASS_MARK=40,
        MARKSHEET_MAX_MARK=100,
    )
    def test_institution_settings_control_columns_marks_and_branding(self):
        def preview(art, music):
            row = {"Student Name": "Asha", "Campus No": "C1", "Email": "asha@example.com", "Art": art, "Music": music}
            payload = self.payload(file=marks_workbook([row]), subject="{{ campus id }}")
            payload.pop("app_password")
            response = self.client.post("/api/marksheets/preview/", payload, format="multipart")
            self.assertEqual(response.status_code, 200, response.data)
            return response.data

        passed = preview(40, 95)
        self.assertEqual(passed["rendered_subject"], "C1")
        self.assertEqual(passed["rows"][0]["marksheet"]["result"], "Pass")
        self.assertEqual(passed["rows"][0]["marksheet"]["total"], "135")
        self.assertEqual(passed["branding"]["institution_name"], "Example Academy")
        self.assertEqual(passed["branding"]["title"], "Final Result")
        self.assertEqual(passed["branding"]["student_id_label"], "Campus ID")
        self.assertTrue(passed["branding"]["logo_uri"].startswith("data:image/png;base64,"))
        self.assertEqual(preview(39, 95)["rows"][0]["marksheet"]["result"], "Fail")
        rejected = preview(101, 95)["rows"][0]
        self.assertEqual(rejected["status"], "INVALID")
        self.assertIn("between 0 and 100", rejected["error_message"])

    def test_demo_workbook_can_be_uploaded_unchanged(self):
        demo = self.client.get("/api/marksheets/demo/")
        payload = self.payload(file=SimpleUploadedFile("demo.xlsx", demo.content))
        payload.pop("app_password")
        response = self.client.post("/api/marksheets/preview/", payload, format="multipart")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["sendable_count"], 1)

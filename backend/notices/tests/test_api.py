import smtplib
from io import BytesIO
from unittest.mock import MagicMock, patch

import pandas as pd
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from notices.models import MailBatch, MailLog


def workbook(emails, column="email"):
    buffer = BytesIO()
    pd.DataFrame({column: emails}).to_excel(buffer, index=False, engine="openpyxl")
    return SimpleUploadedFile(
        "students.xlsx",
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def data_workbook(data):
    buffer = BytesIO()
    pd.DataFrame(data).to_excel(buffer, index=False, engine="openpyxl")
    return SimpleUploadedFile(
        "students.xlsx",
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def csv_upload(emails, column="email"):
    content = column + "\n" + "\n".join(emails) + "\n"
    return SimpleUploadedFile("students.csv", content.encode("utf-8"), content_type="text/csv")


@override_settings(MAIL_SEND_DELAY_SECONDS=0)
class NoticeApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(username="staff", password="password", is_staff=True)
        self.other_staff = user_model.objects.create_user(username="other", password="password", is_staff=True)
        self.client.force_authenticate(self.staff)

    def payload(self, emails=None, **overrides):
        data = {
            "sender_email": "school.notice@example.com",
            "app_password": "abcd efgh ijkl mnop",
            "subject": "School notice",
            "message": "School is closed tomorrow.",
            "signature": "Regards,\nSchool Administration",
            "file": workbook(emails or ["one@example.com"]),
        }
        data.update(overrides)
        return data

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_preview_validates_rows_without_sending_or_creating_logs(self, smtp_ssl):
        payload = self.payload(["One@Example.com", "one@example.com", "bad", "two@example.com"])
        payload.pop("app_password")
        response = self.client.post("/api/notices/preview/", payload, format="multipart")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["sendable_count"], 2)
        self.assertEqual(response.data["duplicate_count"], 1)
        self.assertEqual(response.data["invalid_count"], 1)
        self.assertEqual(len(response.data["rows"]), 4)
        self.assertEqual(response.data["rows"][0]["status"], MailLog.Status.NOT_SENT)
        self.assertNotIn("app_password", response.data)
        smtp_ssl.assert_not_called()
        self.assertFalse(MailBatch.objects.exists())
        self.assertFalse(MailLog.objects.exists())

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_preview_and_send_personalize_each_student_from_sheet_columns(self, smtp_ssl):
        student_file = data_workbook(
            {
                "email": ["asha@example.com", "bikash@example.com"],
                "name": ["Asha", "Bikash"],
                "math marks": [95, 81],
                "class": ["10A", "10B"],
            }
        )
        payload = self.payload(
            file=student_file,
            subject="Result for {{ name }}",
            message="Hello {{ name }}, your math mark is {{ math marks }}.",
            signature="Class {{ class }}",
        )
        preview_payload = payload.copy()
        preview_payload.pop("app_password")
        preview_response = self.client.post("/api/notices/preview/", preview_payload, format="multipart")

        self.assertEqual(preview_response.status_code, 200, preview_response.data)
        self.assertEqual(preview_response.data["available_variables"], ["email", "name", "math marks", "class"])
        self.assertEqual(preview_response.data["used_variables"], ["class", "math marks", "name"])
        self.assertEqual(preview_response.data["rendered_subject"], "Result for Asha")
        self.assertEqual(preview_response.data["rows"][1]["values"]["math marks"], "81")
        smtp_ssl.assert_not_called()

        send_response = self.client.post(
            "/api/notices/send/",
            self.payload(
                file=data_workbook(
                    {
                        "email": ["asha@example.com", "bikash@example.com"],
                        "name": ["Asha", "Bikash"],
                        "math marks": [95, 81],
                        "class": ["10A", "10B"],
                    }
                ),
                subject="Result for {{ name }}",
                message="Hello {{ name }}, your math mark is {{ math marks }}.",
                signature="Class {{ class }}",
            ),
            format="multipart",
        )
        self.assertEqual(send_response.status_code, 200, send_response.data)
        sent_messages = [call.args[0] for call in smtp_ssl.return_value.send_message.call_args_list]
        self.assertEqual([message["Subject"] for message in sent_messages], ["Result for Asha", "Result for Bikash"])
        self.assertIn("your math mark is 95", sent_messages[0].get_content())
        self.assertIn("your math mark is 81", sent_messages[1].get_content())
        self.assertIn("Class 10B", sent_messages[1].get_content())
        self.assertEqual(MailLog.objects.get(recipient_email="asha@example.com").template_data["name"], "Asha")

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_unknown_template_variable_is_rejected_before_smtp_or_batch_creation(self, smtp_ssl):
        response = self.client.post(
            "/api/notices/send/",
            self.payload(message="Hello {{ missing column }}"),
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "INVALID_TEMPLATE")
        smtp_ssl.assert_not_called()
        self.assertFalse(MailBatch.objects.exists())

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_preview_and_send_accept_csv_recipient_files(self, smtp_ssl):
        preview_payload = self.payload(file=csv_upload(["one@example.com", "two@example.com"]))
        preview_payload.pop("app_password")
        preview_response = self.client.post("/api/notices/preview/", preview_payload, format="multipart")
        self.assertEqual(preview_response.status_code, 200)
        self.assertEqual(preview_response.data["sendable_count"], 2)

        send_response = self.client.post(
            "/api/notices/send/",
            self.payload(file=csv_upload(["one@example.com", "two@example.com"])),
            format="multipart",
        )
        self.assertEqual(send_response.status_code, 200, send_response.data)
        self.assertEqual(send_response.data["sent_count"], 2)
        self.assertEqual(smtp_ssl.return_value.send_message.call_count, 2)

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_sends_one_message_per_unique_valid_recipient(self, smtp_ssl):
        client = smtp_ssl.return_value
        response = self.client.post(
            "/api/notices/send/",
            self.payload([" One@Example.com ", "one@example.com", "bad", "two@example.com"]),
            format="multipart",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], MailBatch.Status.COMPLETED)
        self.assertEqual(response.data["sent_count"], 2)
        self.assertEqual(response.data["invalid_count"], 1)
        self.assertEqual(response.data["duplicate_count"], 1)
        self.assertEqual(client.send_message.call_count, 2)
        recipients = []
        for call in client.send_message.call_args_list:
            message = call.args[0]
            recipients.append(message["To"])
            self.assertIsNone(message["Cc"])
            self.assertIsNone(message["Bcc"])
        self.assertEqual(recipients, ["one@example.com", "two@example.com"])

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_wrong_app_password_returns_clear_error_and_keeps_logs(self, smtp_ssl):
        smtp_ssl.return_value.login.side_effect = smtplib.SMTPAuthenticationError(535, b"bad credentials")
        secret = "very secret app password"
        response = self.client.post(
            "/api/notices/send/",
            self.payload(["one@example.com", "two@example.com"], app_password=secret),
            format="multipart",
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.data["code"], "SMTP_AUTH_FAILED")
        batch = MailBatch.objects.get()
        self.assertEqual(batch.status, MailBatch.Status.FAILED)
        self.assertEqual(batch.logs.filter(status=MailLog.Status.NOT_SENT).count(), 2)
        persisted = " ".join(
            [batch.sender_email, batch.subject, batch.message, batch.signature, batch.error_message]
            + list(batch.logs.values_list("error_message", flat=True))
        )
        self.assertNotIn(secret, persisted)
        self.assertNotIn(secret, str(response.data))

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_recipient_failure_does_not_stop_later_recipients(self, smtp_ssl):
        smtp_ssl.return_value.send_message.side_effect = [
            None,
            smtplib.SMTPRecipientsRefused({"two@example.com": (550, b"rejected")}),
            None,
        ]
        response = self.client.post(
            "/api/notices/send/",
            self.payload(["one@example.com", "two@example.com", "three@example.com"]),
            format="multipart",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], MailBatch.Status.PARTIAL)
        self.assertEqual(response.data["sent_count"], 2)
        self.assertEqual(response.data["failed_count"], 1)
        self.assertEqual(smtp_ssl.return_value.send_message.call_count, 3)

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_unexpected_midway_failure_preserves_completed_and_pending_logs(self, smtp_ssl):
        smtp_ssl.return_value.send_message.side_effect = [None, RuntimeError("process failure")]
        response = self.client.post(
            "/api/notices/send/",
            self.payload(["one@example.com", "two@example.com", "three@example.com"]),
            format="multipart",
        )
        self.assertEqual(response.status_code, 500)
        batch = MailBatch.objects.get()
        self.assertEqual(batch.status, MailBatch.Status.PARTIAL)
        self.assertEqual(batch.logs.filter(status=MailLog.Status.SENT).count(), 1)
        self.assertEqual(batch.logs.filter(status=MailLog.Status.NOT_SENT).count(), 2)

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_connection_failure_before_sending_returns_502(self, smtp_ssl):
        smtp_ssl.side_effect = OSError("network unavailable")
        response = self.client.post("/api/notices/send/", self.payload(), format="multipart")
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.data["code"], "SMTP_UNAVAILABLE")
        self.assertEqual(MailBatch.objects.get().status, MailBatch.Status.FAILED)

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_all_invalid_rows_are_logged_without_opening_smtp(self, smtp_ssl):
        response = self.client.post(
            "/api/notices/send/",
            self.payload(["bad", "also bad"]),
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["invalid_count"], 2)
        self.assertEqual(response.data["sent_count"], 0)
        smtp_ssl.assert_not_called()

    @patch("notices.services.email_sender.smtplib.SMTP_SSL")
    def test_exactly_500_rows_are_accepted(self, smtp_ssl):
        emails = [f"student{i}@example.com" for i in range(500)]
        response = self.client.post("/api/notices/send/", self.payload(emails), format="multipart")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_count"], 500)
        self.assertEqual(smtp_ssl.return_value.send_message.call_count, 500)

    @patch("notices.views.send_batch")
    def test_501_rows_are_rejected_before_smtp_service(self, send_batch_mock):
        emails = [f"student{i}@example.com" for i in range(501)]
        response = self.client.post("/api/notices/send/", self.payload(emails), format="multipart")
        self.assertEqual(response.status_code, 400)
        send_batch_mock.assert_not_called()
        self.assertFalse(MailBatch.objects.exists())

    def test_missing_file_subject_and_message_are_rejected(self):
        cases = [
            self.payload(file=None),
            self.payload(subject=""),
            self.payload(message=""),
        ]
        for payload in cases:
            with self.subTest(payload=payload.keys()):
                if payload.get("file") is None:
                    payload.pop("file")
                response = self.client.post("/api/notices/send/", payload, format="multipart")
                self.assertEqual(response.status_code, 400)
        self.assertFalse(MailBatch.objects.exists())

    def test_invalid_workbook_does_not_create_batch(self):
        response = self.client.post(
            "/api/notices/send/",
            self.payload(file=workbook(["Student"], column="name")),
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(MailBatch.objects.exists())

    def test_status_and_download_are_limited_to_batch_owner(self):
        batch = MailBatch.objects.create(
            created_by=self.staff,
            sender_email="sender@example.com",
            subject="Notice",
            message="Message",
            total_count=1,
            status=MailBatch.Status.COMPLETED,
        )
        MailLog.objects.create(
            batch=batch,
            row_number=2,
            recipient_email="=danger@example.com",
            status=MailLog.Status.INVALID,
            error_message="Invalid email address.",
        )

        status_response = self.client.get(f"/api/notices/{batch.id}/status/")
        download_response = self.client.get(f"/api/notices/{batch.id}/download-log/")
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(download_response.status_code, 200)
        self.assertIn("'=danger@example.com", download_response.content.decode("utf-8-sig"))

        self.client.force_authenticate(self.other_staff)
        self.assertEqual(self.client.get(f"/api/notices/{batch.id}/status/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/notices/{batch.id}/download-log/").status_code, 404)

    def test_app_password_is_not_a_model_field(self):
        batch_fields = {field.name for field in MailBatch._meta.get_fields()}
        log_fields = {field.name for field in MailLog._meta.get_fields()}
        self.assertNotIn("app_password", batch_fields)
        self.assertNotIn("app_password", log_fields)

    def test_demo_workbook_has_email_and_personalization_columns(self):
        response = self.client.get("/api/notices/demo/")
        self.assertEqual(response.status_code, 200)
        frame = pd.read_excel(BytesIO(response.content), engine="openpyxl")
        self.assertEqual(list(frame.columns), ["email", "name", "class", "section"])

from pathlib import Path

from django.test import SimpleTestCase, override_settings

from marksheets.services.pdf_generator import generate_marksheet_pdf, pdf_runtime_error


class MarksheetPdfTests(SimpleTestCase):
    def test_generates_a_real_pdf_with_the_marksheet_assets(self):
        pdf = generate_marksheet_pdf(
            {
                "student_name": "Asha",
                "apu_number": "S001",
                "semester": "1",
                "intake": "Spring 2025",
                "subjects": [{"name": "Computer Science", "mark": "23"}],
                "total": "23",
                "result": "Pass",
            }
        )

        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 10_000)

    @override_settings(MARKSHEET_LOGO_PATH=Path("/nonexistent/logo.png"))
    def test_missing_configured_logo_is_reported(self):
        self.assertIn("logo.png", pdf_runtime_error())

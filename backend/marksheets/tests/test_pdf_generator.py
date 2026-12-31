from django.test import SimpleTestCase

from marksheets.services.pdf_generator import generate_marksheet_pdf


class MarksheetPdfTests(SimpleTestCase):
    def test_generates_a_real_pdf_with_the_marksheet_assets(self):
        pdf = generate_marksheet_pdf(
            {
                "student_name": "Asha",
                "apu_number": "NP001",
                "semester": "1",
                "intake": "Spring 2025",
                "subjects": [{"name": "Python Programming", "mark": "23"}],
                "total": "23",
                "result": "Pass",
            }
        )

        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 10_000)

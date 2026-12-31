from django.test import SimpleTestCase

from notices.services.template_renderer import (
    TemplateValidationError,
    render_subject,
    render_template,
    validate_templates,
)


class TemplateRendererTests(SimpleTestCase):
    def test_validates_and_renders_case_insensitive_column_variables(self):
        used = validate_templates(
            ["email", "name", "math marks"],
            "Result for {{ NAME }}",
            "Hello {{ name }}, your score is {{ math marks }}.",
        )
        self.assertEqual(used, ["math marks", "name"])
        values = {"name": "Asha", "math marks": "95"}
        self.assertEqual(render_template("Hello {{ name }}: {{ math marks }}", values), "Hello Asha: 95")

    def test_unknown_or_malformed_variables_are_rejected(self):
        with self.assertRaisesMessage(TemplateValidationError, "do not match"):
            validate_templates(["email", "name"], "Hello {{ class }}")
        with self.assertRaisesMessage(TemplateValidationError, "unmatched curly braces"):
            validate_templates(["email", "name"], "Hello {{ name")

    def test_subject_removes_line_breaks_from_sheet_values(self):
        self.assertEqual(render_subject("Result: {{ name }}", {"name": "Asha\nInjected"}), "Result: Asha Injected")

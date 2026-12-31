from django.core.checks import Error, Tags, register

from marksheets.services.pdf_generator import pdf_runtime_error


@register(Tags.compatibility)
def check_marksheet_pdf_runtime(app_configs, **kwargs):
    error = pdf_runtime_error()
    if error is None:
        return []
    return [
        Error(
            error,
            hint="Install backend/requirements.txt with the same Python interpreter used to run Django.",
            id="marksheets.E001",
        )
    ]

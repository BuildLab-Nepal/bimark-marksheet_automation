import base64
import mimetypes
from datetime import date
from io import BytesIO

from django.conf import settings
from django.template.loader import render_to_string


class PDFGenerationError(RuntimeError):
    pass


def _missing_assets():
    required = (settings.MARKSHEET_LOGO_PATH, settings.MARKSHEET_SIGNATURE_PATH)
    return [path.name for path in required if not path.is_file()]


def _data_uri(path):
    if not path.is_file():
        return ""
    mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime_type};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def branding():
    """Text shared by the PDF and the browser preview."""
    return {
        "institution_name": settings.MARKSHEET_INSTITUTION_NAME,
        "title": settings.MARKSHEET_TITLE,
        "student_id_label": settings.MARKSHEET_STUDENT_ID_COLUMNS[0],
        "signatory": settings.MARKSHEET_SIGNATORY,
    }


def preview_branding():
    return {
        **branding(),
        "logo_uri": _data_uri(settings.MARKSHEET_LOGO_PATH),
        "signature_uri": _data_uri(settings.MARKSHEET_SIGNATURE_PATH),
    }


def pdf_runtime_error():
    try:
        from weasyprint import HTML  # noqa: F401
    except Exception as exc:
        return f"Marksheet PDF support is unavailable: {type(exc).__name__}: {exc}"

    missing_assets = _missing_assets()
    if missing_assets:
        return f"Marksheet PDF assets are missing: {', '.join(missing_assets)}"
    return None


def generate_marksheet_pdf(marksheet):
    try:
        from weasyprint import HTML
    except Exception as exc:
        raise PDFGenerationError(
            f"Marksheet PDF support is unavailable: {type(exc).__name__}: {exc}"
        ) from exc

    missing_assets = _missing_assets()
    if missing_assets:
        raise PDFGenerationError(f"Marksheet PDF assets are missing: {', '.join(missing_assets)}")

    try:
        html = render_to_string(
            "marksheets/marksheet.html",
            {
                **marksheet,
                **branding(),
                "generation_date": date.today().isoformat(),
                "logo_uri": settings.MARKSHEET_LOGO_PATH.as_uri(),
                "signature_uri": settings.MARKSHEET_SIGNATURE_PATH.as_uri(),
            },
        )
        output = BytesIO()
        HTML(string=html, base_url=str(settings.MARKSHEET_ASSET_DIR)).write_pdf(output)
        return output.getvalue()
    except PDFGenerationError:
        raise
    except Exception as exc:
        raise PDFGenerationError(
            f"Marksheet PDF generation failed: {type(exc).__name__}: {exc}"
        ) from exc

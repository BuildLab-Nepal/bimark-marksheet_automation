from datetime import date
from io import BytesIO
from pathlib import Path

from django.template.loader import render_to_string


ASSET_DIR = Path(__file__).resolve().parent.parent / "templates" / "marksheets" / "assets"
REQUIRED_ASSETS = (ASSET_DIR / "marksheet_logo.png", ASSET_DIR / "signature.png")


class PDFGenerationError(RuntimeError):
    pass


def pdf_runtime_error():
    try:
        from weasyprint import HTML  # noqa: F401
    except Exception as exc:
        return f"Marksheet PDF support is unavailable: {type(exc).__name__}: {exc}"

    missing_assets = [path.name for path in REQUIRED_ASSETS if not path.is_file()]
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

    missing_assets = [path.name for path in REQUIRED_ASSETS if not path.is_file()]
    if missing_assets:
        raise PDFGenerationError(f"Marksheet PDF assets are missing: {', '.join(missing_assets)}")

    try:
        html = render_to_string(
            "marksheets/marksheet.html",
            {
                **marksheet,
                "generation_date": date.today().isoformat(),
                "logo_uri": (ASSET_DIR / "marksheet_logo.png").as_uri(),
                "signature_uri": (ASSET_DIR / "signature.png").as_uri(),
            },
        )
        output = BytesIO()
        HTML(string=html, base_url=str(ASSET_DIR)).write_pdf(output)
        return output.getvalue()
    except PDFGenerationError:
        raise
    except Exception as exc:
        raise PDFGenerationError(
            f"Marksheet PDF generation failed: {type(exc).__name__}: {exc}"
        ) from exc

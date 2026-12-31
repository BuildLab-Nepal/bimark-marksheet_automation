import re

from django.core.files.base import ContentFile
from django.db.models import Q

from marksheets.models import MarksheetLog
from marksheets.services.pdf_generator import generate_marksheet_pdf


def safe_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("_")
    return cleaned or "student"


def marksheet_filename(apu_number, student_name):
    return f"{safe_filename(apu_number)}_{safe_filename(student_name)}.pdf"


def _replacement_logs(log):
    identity = Q()
    if log.apu_number:
        identity |= Q(apu_number__iexact=log.apu_number)
    if log.student_name:
        identity |= Q(student_name__iexact=log.student_name)
    if not identity:
        return MarksheetLog.objects.none()
    return (
        MarksheetLog.objects.filter(batch__created_by=log.batch.created_by)
        .filter(identity)
        .exclude(pk=log.pk)
        .exclude(marksheet_file="")
    )


def prepare_log_marksheet(log):
    pdf = generate_marksheet_pdf(log.marksheet_data)
    filename = marksheet_filename(log.apu_number, log.student_name)

    for previous in _replacement_logs(log):
        previous.marksheet_file.delete(save=False)
        previous.marksheet_file = ""
        previous.save(update_fields=["marksheet_file"])

    if log.marksheet_file:
        log.marksheet_file.delete(save=False)
    storage_name = f"user_{log.batch.created_by_id}/{filename}"
    log.marksheet_file.save(storage_name, ContentFile(pdf), save=False)
    log.marksheet_filename = filename
    log.save(update_fields=["marksheet_file", "marksheet_filename"])
    return pdf


def prepare_batch_marksheets(batch):
    prepared = 0
    for log in batch.logs.filter(status=MarksheetLog.Status.NOT_SENT).order_by("row_number", "id"):
        try:
            prepare_log_marksheet(log)
            prepared += 1
        except Exception as exc:
            log.status = MarksheetLog.Status.FAILED
            log.error_message = f"Marksheet preparation failed: {type(exc).__name__}: {exc}"
            log.save(update_fields=["status", "error_message"])
            batch.failed_count += 1

    if batch.failed_count:
        batch.status = batch.Status.PARTIAL if prepared else batch.Status.FAILED
        batch.error_message = (
            f"Prepared {prepared} marksheet(s); {batch.failed_count} could not be generated."
            if prepared
            else "No marksheets could be prepared. Check the batch log for details."
        )
    else:
        batch.status = batch.Status.PENDING
        batch.error_message = ""
    batch.save(update_fields=["failed_count", "status", "error_message", "updated_at"])
    return prepared

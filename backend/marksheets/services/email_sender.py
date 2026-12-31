import smtplib
import ssl
import time
import logging
from email.message import EmailMessage

from django.conf import settings
from django.utils import timezone

from marksheets.models import MarksheetBatch, MarksheetLog
from marksheets.services.document_store import prepare_log_marksheet
from marksheets.services.pdf_generator import PDFGenerationError
from notices.services.template_renderer import render_subject, render_template


class SMTPAuthenticationFailure(Exception):
    pass


class SMTPConnectionFailure(Exception):
    pass


logger = logging.getLogger(__name__)


def _safe_close(client):
    if client is None:
        return
    try:
        client.quit()
    except (smtplib.SMTPException, OSError):
        try:
            client.close()
        except (smtplib.SMTPException, OSError):
            pass


def _connect(sender_email, app_password):
    client = None
    try:
        client = smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=settings.MAIL_SMTP_TIMEOUT_SECONDS,
            context=ssl.create_default_context(),
        )
        client.login(sender_email, app_password)
        return client
    except smtplib.SMTPAuthenticationError as exc:
        _safe_close(client)
        raise SMTPAuthenticationFailure("Gmail rejected the sender address or App Password.") from exc
    except (smtplib.SMTPException, OSError) as exc:
        _safe_close(client)
        raise SMTPConnectionFailure("Gmail could not be reached. Please try again later.") from exc


def _smtp_response_text(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").strip()
    return str(value or "").strip()


def _smtp_error_message(exc):
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        details = []
        for recipient, response in exc.recipients.items():
            code, message = response
            details.append(f"{recipient}: {code} {_smtp_response_text(message)}")
        suffix = "; ".join(details)
        return f"Gmail rejected the recipient address. {suffix}" if suffix else "Gmail rejected the recipient address."
    if isinstance(exc, smtplib.SMTPSenderRefused):
        response = _smtp_response_text(exc.smtp_error)
        return f"Gmail rejected the sender address ({exc.smtp_code}). {response}".strip()
    if isinstance(exc, smtplib.SMTPDataError):
        response = _smtp_response_text(exc.smtp_error)
        return f"Gmail rejected the message ({exc.smtp_code}). {response}".strip()
    response = _smtp_response_text(getattr(exc, "smtp_error", ""))
    return f"Gmail could not send this marksheet email. {response}".strip()


def _mark_failed(batch, log, message):
    log.status = MarksheetLog.Status.FAILED
    log.error_message = message
    log.save(update_fields=["status", "error_message"])
    batch.failed_count += 1
    batch.save(update_fields=["failed_count", "updated_at"])


def _build_message(batch, log):
    email = EmailMessage()
    email["From"] = batch.sender_email
    email["To"] = log.recipient_email
    email["Subject"] = render_subject(batch.subject, log.template_data)
    body = render_template(batch.message, log.template_data)
    if batch.signature:
        body = f"{body}\n\n{render_template(batch.signature, log.template_data)}"
    email.set_content(body)

    if log.marksheet_file:
        with log.marksheet_file.open("rb") as attachment:
            pdf = attachment.read()
    else:
        pdf = prepare_log_marksheet(log)
    email.add_attachment(
        pdf,
        maintype="application",
        subtype="pdf",
        filename=log.marksheet_filename,
    )
    return email


def _finish_batch(batch):
    if batch.failed_count and batch.sent_count:
        batch.status = MarksheetBatch.Status.PARTIAL
    elif batch.failed_count:
        batch.status = MarksheetBatch.Status.FAILED
    else:
        batch.status = MarksheetBatch.Status.COMPLETED
    if batch.failed_count:
        latest_failure = (
            batch.logs.filter(status=MarksheetLog.Status.FAILED)
            .order_by("-row_number", "-id")
            .values_list("error_message", flat=True)
            .first()
        )
        if batch.sent_count:
            batch.error_message = (
                f"{batch.failed_count} marksheet email(s) failed and {batch.sent_count} were sent."
            )
        else:
            batch.error_message = f"No marksheet emails were sent. {latest_failure or 'Check the delivery log for details.'}"
    else:
        batch.error_message = ""
    batch.save(update_fields=["status", "error_message", "updated_at"])


def send_batch(batch, app_password):
    password = "".join(app_password.split())
    pending_logs = list(batch.logs.filter(status=MarksheetLog.Status.NOT_SENT).order_by("row_number", "id"))
    if not pending_logs:
        _finish_batch(batch)
        return batch

    batch.status = MarksheetBatch.Status.SENDING
    batch.error_message = ""
    batch.save(update_fields=["status", "error_message", "updated_at"])
    client = None
    try:
        client = _connect(batch.sender_email, password)
        for position, log in enumerate(pending_logs):
            try:
                message = _build_message(batch, log)
            except PDFGenerationError as exc:
                logger.exception("PDF generation failed for marksheet row %s", log.row_number)
                _mark_failed(
                    batch,
                    log,
                    str(exc),
                )
                continue
            except Exception as exc:
                logger.exception("Unexpected message construction failure for marksheet row %s", log.row_number)
                _mark_failed(
                    batch,
                    log,
                    f"The marksheet email could not be constructed: {type(exc).__name__}: {exc}",
                )
                continue

            try:
                refused = client.send_message(message)
                if isinstance(refused, dict) and refused:
                    details = "; ".join(
                        f"{recipient}: {code} {_smtp_response_text(response)}"
                        for recipient, (code, response) in refused.items()
                    )
                    _mark_failed(batch, log, f"Gmail rejected the recipient address. {details}")
                    continue
            except smtplib.SMTPServerDisconnected:
                _safe_close(client)
                client = _connect(batch.sender_email, password)
                try:
                    refused = client.send_message(message)
                    if isinstance(refused, dict) and refused:
                        details = "; ".join(
                            f"{recipient}: {code} {_smtp_response_text(response)}"
                            for recipient, (code, response) in refused.items()
                        )
                        _mark_failed(batch, log, f"Gmail rejected the recipient address. {details}")
                        continue
                except smtplib.SMTPException as exc:
                    _mark_failed(batch, log, _smtp_error_message(exc))
                    continue
                except OSError:
                    _mark_failed(batch, log, "Gmail disconnected while sending this marksheet email.")
                    continue
            except smtplib.SMTPException as exc:
                _mark_failed(batch, log, _smtp_error_message(exc))
                continue
            except OSError:
                _mark_failed(batch, log, "The network connection failed while sending this marksheet email.")
                continue

            log.status = MarksheetLog.Status.SENT
            log.error_message = ""
            log.sent_at = timezone.now()
            log.save(update_fields=["status", "error_message", "sent_at"])
            batch.sent_count += 1
            batch.save(update_fields=["sent_count", "updated_at"])
            if position < len(pending_logs) - 1 and settings.MAIL_SEND_DELAY_SECONDS > 0:
                time.sleep(settings.MAIL_SEND_DELAY_SECONDS)

        _finish_batch(batch)
        return batch
    except SMTPAuthenticationFailure:
        batch.status = MarksheetBatch.Status.FAILED
        batch.error_message = "Gmail sign-in failed. Check the Gmail address and App Password."
        batch.save(update_fields=["status", "error_message", "updated_at"])
        raise
    except SMTPConnectionFailure:
        batch.status = MarksheetBatch.Status.PARTIAL if batch.sent_count else MarksheetBatch.Status.FAILED
        batch.error_message = "Gmail could not be reached. Please try again later."
        batch.save(update_fields=["status", "error_message", "updated_at"])
        raise
    finally:
        _safe_close(client)

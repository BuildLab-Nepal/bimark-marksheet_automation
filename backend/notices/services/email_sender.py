import smtplib
import ssl
import time
from email.message import EmailMessage

from django.conf import settings
from django.utils import timezone

from notices.models import MailBatch, MailLog
from notices.services.template_renderer import render_subject, render_template


class SMTPAuthenticationFailure(Exception):
    pass


class SMTPConnectionFailure(Exception):
    pass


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


def _build_message(batch, log):
    email = EmailMessage()
    email["From"] = batch.sender_email
    email["To"] = log.recipient_email
    email["Subject"] = render_subject(batch.subject, log.template_data)
    body = render_template(batch.message, log.template_data)
    if batch.signature:
        body = f"{body}\n\n{render_template(batch.signature, log.template_data)}"
    email.set_content(body)
    return email


def _finish_batch(batch):
    if batch.failed_count and batch.sent_count:
        batch.status = MailBatch.Status.PARTIAL
    elif batch.failed_count:
        batch.status = MailBatch.Status.FAILED
    else:
        batch.status = MailBatch.Status.COMPLETED
    batch.save(update_fields=["status", "updated_at"])


def send_batch(batch, app_password):
    normalized_password = "".join(app_password.split())
    pending_logs = list(batch.logs.filter(status=MailLog.Status.NOT_SENT).order_by("row_number", "id"))

    if not pending_logs:
        _finish_batch(batch)
        return batch

    batch.status = MailBatch.Status.SENDING
    batch.error_message = ""
    batch.save(update_fields=["status", "error_message", "updated_at"])

    client = None
    try:
        client = _connect(batch.sender_email, normalized_password)
        for position, log in enumerate(pending_logs):
            message = _build_message(batch, log)
            connection_lost = False
            try:
                client.send_message(message)
            except smtplib.SMTPServerDisconnected:
                connection_lost = True
            except smtplib.SMTPException:
                log.status = MailLog.Status.FAILED
                log.error_message = "Gmail could not send this email."
                log.save(update_fields=["status", "error_message"])
                batch.failed_count += 1
                batch.save(update_fields=["failed_count", "updated_at"])
                continue
            except OSError:
                connection_lost = True

            if connection_lost:
                _safe_close(client)
                client = None
                try:
                    client = _connect(batch.sender_email, normalized_password)
                    client.send_message(message)
                except (SMTPAuthenticationFailure, SMTPConnectionFailure):
                    log.status = MailLog.Status.FAILED
                    log.error_message = "Sending stopped because the Gmail connection was lost."
                    log.save(update_fields=["status", "error_message"])
                    batch.failed_count += 1
                    batch.error_message = "Sending stopped because Gmail could not be reconnected."
                    batch.status = MailBatch.Status.PARTIAL if batch.sent_count else MailBatch.Status.FAILED
                    batch.save(update_fields=["failed_count", "error_message", "status", "updated_at"])
                    raise SMTPConnectionFailure(batch.error_message)
                except (smtplib.SMTPException, OSError):
                    log.status = MailLog.Status.FAILED
                    log.error_message = "Gmail could not send this email."
                    log.save(update_fields=["status", "error_message"])
                    batch.failed_count += 1
                    batch.save(update_fields=["failed_count", "updated_at"])
                    continue

            log.status = MailLog.Status.SENT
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
        batch.status = MailBatch.Status.FAILED
        batch.error_message = "Gmail sign-in failed. Check the Gmail address and App Password."
        batch.save(update_fields=["status", "error_message", "updated_at"])
        raise
    except SMTPConnectionFailure:
        if batch.status == MailBatch.Status.SENDING:
            batch.status = MailBatch.Status.PARTIAL if batch.sent_count else MailBatch.Status.FAILED
            batch.error_message = "Gmail could not be reached. Please try again later."
            batch.save(update_fields=["status", "error_message", "updated_at"])
        raise
    finally:
        _safe_close(client)
        normalized_password = ""

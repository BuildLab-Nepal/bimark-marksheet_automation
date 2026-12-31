import csv
import logging
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from notices.permissions import IsActiveStaff
from notices.services.template_renderer import (
    TemplateValidationError,
    render_subject,
    render_template,
    validate_templates,
)

from .models import MarksheetBatch, MarksheetLog
from .serializers import (
    MarksheetBatchSerializer,
    PrepareMarksheetSerializer,
    PreviewMarksheetSerializer,
    SendPreparedMarksheetSerializer,
    SendMarksheetSerializer,
)
from .services.email_sender import (
    SMTPAuthenticationFailure,
    SMTPConnectionFailure,
    send_batch,
)
from .services.excel_reader import MarksheetValidationError, read_marksheets
from .services.pdf_generator import pdf_runtime_error
from .services.document_store import prepare_batch_marksheets


logger = logging.getLogger(__name__)


def _owned_batch(user, batch_id):
    return MarksheetBatch.objects.filter(pk=batch_id, created_by=user).first()


def _escape_csv(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{text}"
    return text


def _parse_and_validate(serializer):
    parsed = read_marksheets(serializer.validated_data["file"])
    used_variables = validate_templates(
        parsed.columns,
        serializer.validated_data["subject"],
        serializer.validated_data["message"],
        serializer.validated_data.get("signature", ""),
    )
    return parsed, used_variables


def _create_batch(user, data, parsed, used_variables):
    batch = MarksheetBatch.objects.create(
        created_by=user,
        sender_email=data["sender_email"],
        subject=data["subject"],
        message=data["message"],
        signature=data.get("signature", ""),
        total_count=parsed.total_count,
        invalid_count=parsed.invalid_count,
        duplicate_count=parsed.duplicate_count,
    )
    MarksheetLog.objects.bulk_create(
        [
            MarksheetLog(
                batch=batch,
                row_number=row.row_number,
                recipient_email=row.email,
                apu_number=row.apu_number,
                student_name=row.student_name,
                template_data={
                    variable: (row.values or {}).get(variable, "")
                    for variable in used_variables
                },
                marksheet_data=row.marksheet or {},
                status=row.status,
                error_message=row.error_message,
            )
            for row in parsed.rows
        ]
    )
    return batch


def _preview_payload(serializer, parsed, used_variables, batch=None):
    sample_row = next(
        (row for row in parsed.rows if row.status == MarksheetLog.Status.NOT_SENT),
        parsed.rows[0],
    )
    sample_values = sample_row.values or {}
    prepared_logs = {}
    if batch is not None:
        prepared_logs = {log.row_number: log for log in batch.logs.all()}
    payload = {
        "sender_email": serializer.validated_data["sender_email"],
        "subject": serializer.validated_data["subject"],
        "message": serializer.validated_data["message"],
        "signature": serializer.validated_data.get("signature", ""),
        "file_name": serializer.validated_data["file"].name,
        "available_variables": parsed.columns,
        "used_variables": used_variables,
        "sample_row_number": sample_row.row_number,
        "rendered_subject": render_subject(serializer.validated_data["subject"], sample_values),
        "rendered_message": render_template(serializer.validated_data["message"], sample_values),
        "rendered_signature": render_template(
            serializer.validated_data.get("signature", ""), sample_values
        ),
        "total_count": parsed.total_count,
        "sendable_count": parsed.sendable_count,
        "invalid_count": parsed.invalid_count,
        "duplicate_count": parsed.duplicate_count,
        "rows": [
            {
                "row_number": row.row_number,
                "recipient_email": row.email,
                "apu_number": row.apu_number,
                "student_name": row.student_name,
                "status": prepared_logs.get(row.row_number, row).status,
                "error_message": prepared_logs.get(row.row_number, row).error_message,
                "marksheet_filename": getattr(
                    prepared_logs.get(row.row_number), "marksheet_filename", ""
                ),
                "values": row.values or {},
                "marksheet": row.marksheet or {},
            }
            for row in parsed.rows
        ],
    }
    if batch is not None:
        batch_data = MarksheetBatchSerializer(batch).data
        payload.update(
            {
                "batch_id": batch.pk,
                "prepared_count": batch_data["prepared_count"],
                "sendable_count": batch_data["not_sent_count"],
                "bulk_download_url": batch_data["bulk_download_url"],
            }
        )
    return payload


class DownloadMarksheetDemoView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Marks"
        sheet.append(
            [
                "Student Name",
                "APU Number",
                "Email",
                "Semester",
                "Intake",
                "Introduction to Database",
                "Digital Thinking and Innovation",
                "Introduction to Networking",
                "Python Programming",
                "System Software and Computing Concepts",
                "Result",
            ]
        )
        sheet.append(
            [
                "Asha Sharma",
                "NP071701",
                "asha@example.com",
                "1",
                "Spring 2025",
                22,
                20,
                18,
                24,
                21,
                "",
            ]
        )
        output = BytesIO()
        workbook.save(output)
        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="marksheet-demo.xlsx"'
        return response


class PreviewMarksheetView(APIView):
    permission_classes = [IsActiveStaff]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = PreviewMarksheetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            parsed, used_variables = _parse_and_validate(serializer)
        except MarksheetValidationError as exc:
            return Response(
                {"code": "INVALID_MARKSHEET_FILE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except TemplateValidationError as exc:
            return Response(
                {"code": "INVALID_TEMPLATE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(_preview_payload(serializer, parsed, used_variables))


class PrepareMarksheetView(APIView):
    permission_classes = [IsActiveStaff]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = PrepareMarksheetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            parsed, used_variables = _parse_and_validate(serializer)
        except MarksheetValidationError as exc:
            return Response(
                {"code": "INVALID_MARKSHEET_FILE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except TemplateValidationError as exc:
            return Response(
                {"code": "INVALID_TEMPLATE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        runtime_error = pdf_runtime_error()
        if runtime_error:
            return Response(
                {"code": "PDF_UNAVAILABLE", "detail": runtime_error},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        batch = _create_batch(request.user, serializer.validated_data, parsed, used_variables)
        prepare_batch_marksheets(batch)
        batch.refresh_from_db()
        return Response(_preview_payload(serializer, parsed, used_variables, batch))


class SendMarksheetView(APIView):
    permission_classes = [IsActiveStaff]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = SendMarksheetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            parsed, used_variables = _parse_and_validate(serializer)
        except MarksheetValidationError as exc:
            return Response(
                {"code": "INVALID_MARKSHEET_FILE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except TemplateValidationError as exc:
            return Response(
                {"code": "INVALID_TEMPLATE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        runtime_error = pdf_runtime_error()
        if runtime_error:
            return Response(
                {"code": "PDF_UNAVAILABLE", "detail": runtime_error},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        app_password = serializer.validated_data["app_password"]
        batch = _create_batch(request.user, serializer.validated_data, parsed, used_variables)
        prepare_batch_marksheets(batch)

        try:
            send_batch(batch, app_password)
        except SMTPAuthenticationFailure:
            batch.refresh_from_db()
            payload = MarksheetBatchSerializer(batch).data
            payload.update({"code": "SMTP_AUTH_FAILED", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except SMTPConnectionFailure:
            batch.refresh_from_db()
            payload = MarksheetBatchSerializer(batch).data
            payload.update({"code": "SMTP_UNAVAILABLE", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_502_BAD_GATEWAY)
        except Exception:
            logger.exception("Unexpected error while sending marksheet batch %s", batch.pk)
            batch.refresh_from_db()
            batch.status = (
                MarksheetBatch.Status.PARTIAL
                if batch.sent_count
                else MarksheetBatch.Status.FAILED
            )
            batch.error_message = "An unexpected error stopped sending. Already processed rows remain saved."
            batch.save(update_fields=["status", "error_message", "updated_at"])
            payload = MarksheetBatchSerializer(batch).data
            payload.update({"code": "SEND_FAILED", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        finally:
            app_password = ""

        batch.refresh_from_db()
        batch_data = MarksheetBatchSerializer(batch).data

        # The request completed even if Gmail rejected one or more recipients.
        # Delivery status and per-recipient errors are represented in the batch payload.
        return Response(batch_data, status=status.HTTP_200_OK)


class SendPreparedMarksheetView(APIView):
    permission_classes = [IsActiveStaff]

    def post(self, request):
        serializer = SendPreparedMarksheetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        batch = _owned_batch(request.user, serializer.validated_data["batch_id"])
        if batch is None:
            return Response(
                {"detail": "Prepared marksheet batch not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not batch.logs.filter(status=MarksheetLog.Status.NOT_SENT).exists():
            return Response(
                {"detail": "This batch has no prepared marksheets waiting to be sent."},
                status=status.HTTP_409_CONFLICT,
            )

        app_password = serializer.validated_data["app_password"]
        try:
            send_batch(batch, app_password)
        except SMTPAuthenticationFailure:
            batch.refresh_from_db()
            payload = MarksheetBatchSerializer(batch).data
            payload.update({"code": "SMTP_AUTH_FAILED", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except SMTPConnectionFailure:
            batch.refresh_from_db()
            payload = MarksheetBatchSerializer(batch).data
            payload.update({"code": "SMTP_UNAVAILABLE", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_502_BAD_GATEWAY)
        finally:
            app_password = ""

        batch.refresh_from_db()
        return Response(MarksheetBatchSerializer(batch).data)


class MarksheetStatusView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request, batch_id):
        batch = _owned_batch(request.user, batch_id)
        if batch is None:
            return Response(
                {"detail": "Marksheet batch not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(MarksheetBatchSerializer(batch).data)


class DownloadMarksheetLogView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request, batch_id):
        batch = _owned_batch(request.user, batch_id)
        if batch is None:
            return Response(
                {"detail": "Marksheet batch not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="marksheet-batch-{batch.id}-log.csv"'
        )
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(
            [
                "row_number",
                "apu_number",
                "student_name",
                "recipient_email",
                "marksheet_filename",
                "status",
                "error_message",
                "sent_at",
            ]
        )
        for log in batch.logs.all():
            writer.writerow(
                [
                    log.row_number,
                    _escape_csv(log.apu_number),
                    _escape_csv(log.student_name),
                    _escape_csv(log.recipient_email),
                    _escape_csv(log.marksheet_filename),
                    log.status,
                    _escape_csv(log.error_message),
                    log.sent_at.isoformat() if log.sent_at else "",
                ]
            )
        return response


class DownloadMarksheetPdfsView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request, batch_id):
        batch = _owned_batch(request.user, batch_id)
        if batch is None:
            return Response(
                {"detail": "Marksheet batch not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        logs = list(batch.logs.exclude(marksheet_file="").order_by("row_number", "id"))
        if not logs:
            return Response(
                {"detail": "This batch has no prepared PDF files to download."},
                status=status.HTTP_404_NOT_FOUND,
            )

        output = BytesIO()
        with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
            for log in logs:
                with log.marksheet_file.open("rb") as pdf:
                    archive.writestr(log.marksheet_filename, pdf.read())
        response = HttpResponse(output.getvalue(), content_type="application/zip")
        response["Content-Disposition"] = (
            f'attachment; filename="marksheet-batch-{batch.pk}-pdfs.zip"'
        )
        return response

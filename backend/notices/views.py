import csv
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MailBatch, MailLog
from .permissions import IsActiveStaff
from .serializers import MailBatchSerializer, PreviewNoticeSerializer, SendNoticeSerializer
from .services.email_sender import SMTPAuthenticationFailure, SMTPConnectionFailure, send_batch
from .services.excel_reader import ExcelValidationError, read_recipients
from .services.template_renderer import TemplateValidationError, render_subject, render_template, validate_templates


def _owned_batch(user, batch_id):
    return MailBatch.objects.filter(pk=batch_id, created_by=user).first()


def _escape_csv(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{text}"
    return text


class DownloadNoticeDemoView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Recipients"
        sheet.append(["email", "name", "class", "section"])
        sheet.append(["asha@example.com", "Asha Sample", "BSc IT", "A"])
        sheet.append(["bikash@example.com", "Bikash Sample", "BSc IT", "B"])
        output = BytesIO()
        workbook.save(output)
        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="notice-recipients-demo.xlsx"'
        return response


class SendNoticeView(APIView):
    permission_classes = [IsActiveStaff]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = SendNoticeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            parsed = read_recipients(serializer.validated_data["file"])
        except ExcelValidationError as exc:
            return Response(
                {"code": "INVALID_EXCEL", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            used_variables = validate_templates(
                parsed.columns,
                serializer.validated_data["subject"],
                serializer.validated_data["message"],
                serializer.validated_data.get("signature", ""),
            )
        except TemplateValidationError as exc:
            return Response(
                {"code": "INVALID_TEMPLATE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        app_password = serializer.validated_data.pop("app_password")
        uploaded_file = serializer.validated_data.pop("file")
        del uploaded_file
        batch = MailBatch.objects.create(
            created_by=request.user,
            sender_email=serializer.validated_data["sender_email"],
            subject=serializer.validated_data["subject"],
            message=serializer.validated_data["message"],
            signature=serializer.validated_data.get("signature", ""),
            total_count=parsed.total_count,
            invalid_count=parsed.invalid_count,
            duplicate_count=parsed.duplicate_count,
        )
        MailLog.objects.bulk_create(
            [
                MailLog(
                    batch=batch,
                    row_number=row.row_number,
                    recipient_email=row.email,
                    template_data={
                        variable: (row.values or {}).get(variable, "")
                        for variable in used_variables
                    },
                    status=row.status,
                    error_message=row.error_message,
                )
                for row in parsed.rows
            ]
        )

        try:
            send_batch(batch, app_password)
        except SMTPAuthenticationFailure:
            batch.refresh_from_db()
            payload = MailBatchSerializer(batch).data
            payload.update({"code": "SMTP_AUTH_FAILED", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except SMTPConnectionFailure:
            batch.refresh_from_db()
            payload = MailBatchSerializer(batch).data
            payload.update({"code": "SMTP_UNAVAILABLE", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_502_BAD_GATEWAY)
        except Exception:
            batch.refresh_from_db()
            batch.status = MailBatch.Status.PARTIAL if batch.sent_count else MailBatch.Status.FAILED
            batch.error_message = "An unexpected error stopped sending. Already processed rows remain saved."
            batch.save(update_fields=["status", "error_message", "updated_at"])
            payload = MailBatchSerializer(batch).data
            payload.update({"code": "SEND_FAILED", "detail": batch.error_message})
            return Response(payload, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        finally:
            app_password = ""

        batch.refresh_from_db()
        return Response(MailBatchSerializer(batch).data, status=status.HTTP_200_OK)


class PreviewNoticeView(APIView):
    permission_classes = [IsActiveStaff]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = PreviewNoticeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            parsed = read_recipients(serializer.validated_data["file"])
        except ExcelValidationError as exc:
            return Response(
                {"code": "INVALID_RECIPIENT_FILE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            used_variables = validate_templates(
                parsed.columns,
                serializer.validated_data["subject"],
                serializer.validated_data["message"],
                serializer.validated_data.get("signature", ""),
            )
        except TemplateValidationError as exc:
            return Response(
                {"code": "INVALID_TEMPLATE", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sample_row = next(
            (row for row in parsed.rows if row.status == MailLog.Status.NOT_SENT),
            parsed.rows[0],
        )
        sample_values = sample_row.values or {}

        return Response(
            {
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
                "rendered_signature": render_template(serializer.validated_data.get("signature", ""), sample_values),
                "total_count": parsed.total_count,
                "sendable_count": parsed.sendable_count,
                "invalid_count": parsed.invalid_count,
                "duplicate_count": parsed.duplicate_count,
                "rows": [
                    {
                        "row_number": row.row_number,
                        "recipient_email": row.email,
                        "status": row.status,
                        "error_message": row.error_message,
                        "values": row.values or {},
                    }
                    for row in parsed.rows
                ],
            }
        )


class NoticeStatusView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request, batch_id):
        batch = _owned_batch(request.user, batch_id)
        if batch is None:
            return Response({"detail": "Notice batch not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(MailBatchSerializer(batch).data)


class DownloadLogView(APIView):
    permission_classes = [IsActiveStaff]

    def get(self, request, batch_id):
        batch = _owned_batch(request.user, batch_id)
        if batch is None:
            return Response({"detail": "Notice batch not found."}, status=status.HTTP_404_NOT_FOUND)

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="notice-batch-{batch.id}-log.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(["row_number", "recipient_email", "status", "error_message", "sent_at"])
        for log in batch.logs.all():
            writer.writerow(
                [
                    log.row_number,
                    _escape_csv(log.recipient_email),
                    log.status,
                    _escape_csv(log.error_message),
                    log.sent_at.isoformat() if log.sent_at else "",
                ]
            )
        return response

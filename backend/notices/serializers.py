from pathlib import Path

from rest_framework import serializers

from .models import MailBatch, MailLog


class NoticeContentSerializer(serializers.Serializer):
    sender_email = serializers.EmailField()
    subject = serializers.CharField(max_length=255, trim_whitespace=True)
    message = serializers.CharField(trim_whitespace=True)
    signature = serializers.CharField(
        required=False, allow_blank=True, trim_whitespace=True, default=""
    )
    file = serializers.FileField()

    def validate_sender_email(self, value):
        normalized = value.strip().lower()
        return normalized

    def validate_file(self, value):
        if Path(value.name).suffix.lower() not in {".xlsx", ".csv"}:
            raise serializers.ValidationError("Upload an Excel .xlsx or CSV file.")
        return value


class PreviewNoticeSerializer(NoticeContentSerializer):
    pass


class SendNoticeSerializer(NoticeContentSerializer):
    app_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_app_password(self, value):
        if not "".join(value.split()):
            raise serializers.ValidationError("Enter your Gmail App Password.")
        return value


class MailBatchSerializer(serializers.ModelSerializer):
    not_sent_count = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = MailBatch
        fields = (
            "id",
            "sender_email",
            "subject",
            "total_count",
            "sent_count",
            "failed_count",
            "invalid_count",
            "duplicate_count",
            "not_sent_count",
            "status",
            "error_message",
            "created_at",
            "updated_at",
            "download_url",
        )

    def get_not_sent_count(self, obj):
        return obj.logs.filter(status=MailLog.Status.NOT_SENT).count()

    def get_download_url(self, obj):
        return f"/api/notices/{obj.pk}/download-log/"

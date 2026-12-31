from pathlib import Path

from rest_framework import serializers

from .models import MarksheetBatch, MarksheetLog


class MarksheetContentSerializer(serializers.Serializer):
    sender_email = serializers.EmailField()
    subject = serializers.CharField(max_length=255, trim_whitespace=True)
    message = serializers.CharField(trim_whitespace=True)
    signature = serializers.CharField(
        required=False, allow_blank=True, trim_whitespace=True, default=""
    )
    file = serializers.FileField()

    def validate_sender_email(self, value):
        return value.strip().lower()

    def validate_file(self, value):
        if Path(value.name).suffix.lower() != ".xlsx":
            raise serializers.ValidationError("Upload the marksheet Excel file in .xlsx format.")
        return value


class PreviewMarksheetSerializer(MarksheetContentSerializer):
    pass


class PrepareMarksheetSerializer(MarksheetContentSerializer):
    pass


class SendMarksheetSerializer(MarksheetContentSerializer):
    app_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_app_password(self, value):
        if not "".join(value.split()):
            raise serializers.ValidationError("Enter your Gmail App Password.")
        return value


class SendPreparedMarksheetSerializer(serializers.Serializer):
    batch_id = serializers.IntegerField(min_value=1)
    app_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_app_password(self, value):
        if not "".join(value.split()):
            raise serializers.ValidationError("Enter your Gmail App Password.")
        return value


class MarksheetBatchSerializer(serializers.ModelSerializer):
    not_sent_count = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()
    bulk_download_url = serializers.SerializerMethodField()
    prepared_count = serializers.SerializerMethodField()

    class Meta:
        model = MarksheetBatch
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
            "prepared_count",
            "status",
            "error_message",
            "created_at",
            "updated_at",
            "download_url",
            "bulk_download_url",
        )

    def get_not_sent_count(self, obj):
        return obj.logs.filter(status=MarksheetLog.Status.NOT_SENT).count()

    def get_download_url(self, obj):
        return f"/api/marksheets/{obj.pk}/download-log/"

    def get_bulk_download_url(self, obj):
        return f"/api/marksheets/{obj.pk}/download-pdfs/"

    def get_prepared_count(self, obj):
        return obj.logs.exclude(marksheet_file="").count()

from django.conf import settings
from django.db import models


class MarksheetBatch(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SENDING = "SENDING", "Sending"
        COMPLETED = "COMPLETED", "Completed"
        PARTIAL = "PARTIAL", "Partial"
        FAILED = "FAILED", "Failed"

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="marksheet_batches",
    )
    sender_email = models.EmailField()
    subject = models.CharField(max_length=255)
    message = models.TextField()
    signature = models.TextField(blank=True)
    total_count = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    invalid_count = models.PositiveIntegerField(default=0)
    duplicate_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Marksheet batch {self.pk}: {self.subject}"


class MarksheetLog(models.Model):
    class Status(models.TextChoices):
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"
        INVALID = "INVALID", "Invalid"
        DUPLICATE = "DUPLICATE", "Duplicate"
        NOT_SENT = "NOT_SENT", "Not sent"

    batch = models.ForeignKey(MarksheetBatch, on_delete=models.CASCADE, related_name="logs")
    row_number = models.PositiveIntegerField()
    recipient_email = models.CharField(max_length=320, blank=True)
    apu_number = models.CharField(max_length=100, blank=True)
    student_name = models.CharField(max_length=255, blank=True)
    template_data = models.JSONField(default=dict, blank=True)
    marksheet_data = models.JSONField(default=dict, blank=True)
    marksheet_filename = models.CharField(max_length=255, blank=True)
    marksheet_file = models.FileField(upload_to="marksheets/", blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_SENT)
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["row_number", "id"]
        indexes = [models.Index(fields=["batch", "status"], name="marksheet_log_batch_status_idx")]

    def __str__(self):
        return f"{self.apu_number or self.recipient_email}: {self.status}"

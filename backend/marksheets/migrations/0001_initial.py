import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="MarksheetBatch",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sender_email", models.EmailField(max_length=254)),
                ("subject", models.CharField(max_length=255)),
                ("message", models.TextField()),
                ("signature", models.TextField(blank=True)),
                ("total_count", models.PositiveIntegerField(default=0)),
                ("sent_count", models.PositiveIntegerField(default=0)),
                ("failed_count", models.PositiveIntegerField(default=0)),
                ("invalid_count", models.PositiveIntegerField(default=0)),
                ("duplicate_count", models.PositiveIntegerField(default=0)),
                ("status", models.CharField(choices=[("PENDING", "Pending"), ("SENDING", "Sending"), ("COMPLETED", "Completed"), ("PARTIAL", "Partial"), ("FAILED", "Failed")], default="PENDING", max_length=20)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="marksheet_batches", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="MarksheetLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("row_number", models.PositiveIntegerField()),
                ("recipient_email", models.CharField(blank=True, max_length=320)),
                ("apu_number", models.CharField(blank=True, max_length=100)),
                ("student_name", models.CharField(blank=True, max_length=255)),
                ("template_data", models.JSONField(blank=True, default=dict)),
                ("marksheet_data", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("SENT", "Sent"), ("FAILED", "Failed"), ("INVALID", "Invalid"), ("DUPLICATE", "Duplicate"), ("NOT_SENT", "Not sent")], default="NOT_SENT", max_length=20)),
                ("error_message", models.TextField(blank=True)),
                ("sent_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("batch", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="logs", to="marksheets.marksheetbatch")),
            ],
            options={"ordering": ["row_number", "id"]},
        ),
        migrations.AddIndex(
            model_name="marksheetlog",
            index=models.Index(fields=["batch", "status"], name="marksheet_log_batch_status_idx"),
        ),
    ]


from django.contrib import admin

from .models import MailBatch, MailLog


class MailLogInline(admin.TabularInline):
    model = MailLog
    extra = 0
    readonly_fields = ("row_number", "recipient_email", "template_data", "status", "error_message", "sent_at", "created_at")
    can_delete = False


@admin.register(MailBatch)
class MailBatchAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "sender_email", "status", "sent_count", "failed_count", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("subject", "sender_email", "created_by__username")
    readonly_fields = ("created_at", "updated_at")
    inlines = (MailLogInline,)


@admin.register(MailLog)
class MailLogAdmin(admin.ModelAdmin):
    list_display = ("batch", "row_number", "recipient_email", "status", "sent_at")
    list_filter = ("status",)
    search_fields = ("recipient_email", "batch__subject")

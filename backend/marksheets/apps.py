from django.apps import AppConfig


class MarksheetsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "marksheets"

    def ready(self):
        from . import checks  # noqa: F401

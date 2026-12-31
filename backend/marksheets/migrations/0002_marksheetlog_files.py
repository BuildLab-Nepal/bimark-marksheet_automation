from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("marksheets", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="marksheetlog",
            name="marksheet_file",
            field=models.FileField(blank=True, upload_to="marksheets/"),
        ),
        migrations.AddField(
            model_name="marksheetlog",
            name="marksheet_filename",
            field=models.CharField(blank=True, max_length=255),
        ),
    ]

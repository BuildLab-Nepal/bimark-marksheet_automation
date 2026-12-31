from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("notices", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="maillog",
            name="template_data",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]

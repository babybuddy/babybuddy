from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0063_child_diaper_brand_limits")]

    operations = [
        migrations.AddField(
            model_name="diaperchange",
            name="reusable",
            field=models.BooleanField(default=False, verbose_name="Reusable diaper"),
        ),
    ]

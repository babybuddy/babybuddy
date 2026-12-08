from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("careplans", "0002_medicationtreatment")]

    operations = [
        migrations.AlterField(
            model_name="medicationtreatment",
            name="instructions",
            field=models.TextField(blank=True, verbose_name="Instructions"),
        ),
    ]

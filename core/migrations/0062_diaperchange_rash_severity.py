from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0061_offlineoperation")]
    operations = [
        migrations.AddField(
            model_name="diaperchange",
            name="rash_severity",
            field=models.CharField(
                max_length=8,
                blank=True,
                default="",
                choices=[
                    ("mild", "Mild"),
                    ("moderate", "Moderate"),
                    ("severe", "Severe"),
                ],
                verbose_name="Diaper rash",
            ),
        ),
        migrations.AddConstraint(
            model_name="diaperchange",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    rash_severity__in=("", "mild", "moderate", "severe")
                ),
                name="diaper_valid_rash_severity",
            ),
        ),
    ]

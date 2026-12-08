from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="pdfreport",
            name="theme",
            field=models.CharField(
                choices=[("current", "Current"), ("blue", "Blue"), ("pink", "Pink")],
                default="current",
                max_length=16,
            ),
        ),
        migrations.RemoveConstraint(model_name="pdfreport", name="pdf_report_period"),
        migrations.AddConstraint(
            model_name="pdfreport",
            constraint=models.CheckConstraint(
                condition=models.Q(days__gte=1, days__lte=365), name="pdf_report_period"
            ),
        ),
        migrations.AddConstraint(
            model_name="pdfreport",
            constraint=models.CheckConstraint(
                condition=models.Q(theme__in=["current", "blue", "pink"]),
                name="pdf_report_theme",
            ),
        ),
    ]

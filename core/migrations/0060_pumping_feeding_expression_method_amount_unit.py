from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("core", "0059_diaperinventoryalert")]
    operations = [
        migrations.AddField(
            model_name="pumping",
            name="feeding",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="milk_expression",
                to="core.feeding",
                verbose_name="Associated breastfeeding",
            ),
        ),
        migrations.AddField(
            model_name="pumping",
            name="expression_method",
            field=models.CharField(
                blank=True,
                default="",
                max_length=7,
                verbose_name="Expression method",
                choices=[
                    ("", "Unknown"),
                    ("active", "Active expression"),
                    ("passive", "Passive expression"),
                ],
            ),
        ),
        migrations.AddField(
            model_name="pumping",
            name="amount_unit",
            field=models.CharField(
                blank=True,
                default="",
                max_length=2,
                verbose_name="Amount unit",
                choices=[("", "Unit not specified"), ("ml", "mL")],
            ),
        ),
    ]

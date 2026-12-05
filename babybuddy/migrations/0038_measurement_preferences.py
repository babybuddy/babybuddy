from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("babybuddy", "0037_alter_settings_language_alter_settings_timezone")
    ]
    operations = [
        migrations.AddField(
            model_name="settings",
            name="length_unit",
            field=models.CharField(
                max_length=2,
                default="cm",
                choices=[("cm", "cm"), ("in", "in")],
                verbose_name="Preferred length unit",
            ),
        ),
        migrations.AddField(
            model_name="settings",
            name="weight_unit",
            field=models.CharField(
                max_length=2,
                default="kg",
                choices=[("kg", "kg"), ("g", "g"), ("lb", "lb")],
                verbose_name="Preferred weight unit",
            ),
        ),
        migrations.AddField(
            model_name="settings",
            name="temperature_unit",
            field=models.CharField(
                max_length=2,
                default="C",
                choices=[("C", "°C"), ("F", "°F"), ("K", "K")],
                verbose_name="Preferred temperature unit",
            ),
        ),
    ]

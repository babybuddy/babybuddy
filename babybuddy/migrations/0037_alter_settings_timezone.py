from django.db import migrations, models

import babybuddy.models


class Migration(migrations.Migration):
    dependencies = [
        ("babybuddy", "0036_settings_access_expires"),
    ]

    operations = [
        migrations.AlterField(
            model_name="settings",
            name="timezone",
            field=models.CharField(
                blank=True,
                choices=babybuddy.models.timezone_choices,
                default="",
                max_length=100,
                verbose_name="Timezone",
            ),
        ),
    ]

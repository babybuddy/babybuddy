import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0056_feedingfood_rating_and_more")]
    operations = [
        migrations.CreateModel(
            name="CareChangeRevision",
            fields=[
                (
                    "resource",
                    models.CharField(max_length=32, primary_key=True, serialize=False),
                ),
                ("revision", models.UUIDField(default=uuid.uuid4)),
            ],
            options={"default_permissions": ()},
        )
    ]

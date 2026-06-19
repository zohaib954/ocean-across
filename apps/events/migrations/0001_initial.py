from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Event",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=255)),
                ("description", models.TextField()),
                ("language", models.CharField(max_length=100)),
                ("location", models.CharField(max_length=255)),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("capacity", models.PositiveIntegerField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(
                    limit_choices_to={"profile__role": "Facilitator"},
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="events",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "db_table": "events",
                "ordering": ["starts_at"],
            },
        ),
        migrations.AddIndex(
            model_name="event",
            index=models.Index(fields=["starts_at"], name="idx_event_starts_at"),
        ),
        migrations.AddIndex(
            model_name="event",
            index=models.Index(fields=["language"], name="idx_event_language"),
        ),
        migrations.AddIndex(
            model_name="event",
            index=models.Index(fields=["location"], name="idx_event_location"),
        ),
        migrations.AddIndex(
            model_name="event",
            index=models.Index(fields=["created_by"], name="idx_event_created_by"),
        ),
    ]

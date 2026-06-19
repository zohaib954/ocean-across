from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("events", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Enrollment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("status", models.CharField(
                    choices=[("enrolled", "Enrolled"), ("canceled", "Canceled")],
                    default="enrolled",
                    max_length=20,
                )),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("event", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="enrollments",
                    to="events.event",
                )),
                ("seeker", models.ForeignKey(
                    limit_choices_to={"profile__role": "Seeker"},
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="enrollments",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "db_table": "enrollments",
            },
        ),
        migrations.AddConstraint(
            model_name="enrollment",
            constraint=models.UniqueConstraint(
                condition=models.Q(status="enrolled"),
                fields=["event", "seeker"],
                name="unique_active_enrollment",
            ),
        ),
        migrations.AddIndex(
            model_name="enrollment",
            index=models.Index(fields=["seeker", "status"], name="idx_enrollment_seeker_status"),
        ),
        migrations.AddIndex(
            model_name="enrollment",
            index=models.Index(fields=["event", "status"], name="idx_enrollment_event_status"),
        ),
        migrations.AddIndex(
            model_name="enrollment",
            index=models.Index(fields=["created_at"], name="idx_enrollment_created_at"),
        ),
    ]

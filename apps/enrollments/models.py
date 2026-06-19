import uuid
from django.contrib.auth.models import User
from django.db import models
from apps.events.models import Event


class EnrollmentStatus(models.TextChoices):
    ENROLLED = "enrolled", "Enrolled"
    CANCELED = "canceled", "Canceled"


class Enrollment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    seeker = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="enrollments",
        limit_choices_to={"profile__role": "Seeker"},
    )
    status = models.CharField(
        max_length=20,
        choices=EnrollmentStatus.choices,
        default=EnrollmentStatus.ENROLLED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "enrollments"
        # Prevent double-enrollment: one active enrollment per seeker per event
        constraints = [
            models.UniqueConstraint(
                fields=["event", "seeker"],
                condition=models.Q(status="enrolled"),
                name="unique_active_enrollment",
            )
        ]
        indexes = [
            models.Index(fields=["seeker", "status"], name="idx_enrollment_seeker_status"),
            models.Index(fields=["event", "status"], name="idx_enrollment_event_status"),
            models.Index(fields=["created_at"], name="idx_enrollment_created_at"),
        ]

    def __str__(self):
        return f"{self.seeker.email} → {self.event.title} ({self.status})"

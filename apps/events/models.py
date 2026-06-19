import uuid
from django.contrib.auth.models import User
from django.db import models


class Event(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    description = models.TextField()
    language = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField(null=True, blank=True)  # None = unlimited
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="events",
        limit_choices_to={"profile__role": "Facilitator"},
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "events"
        ordering = ["starts_at"]
        indexes = [
            models.Index(fields=["starts_at"], name="idx_event_starts_at"),
            models.Index(fields=["language"], name="idx_event_language"),
            models.Index(fields=["location"], name="idx_event_location"),
            models.Index(fields=["created_by"], name="idx_event_created_by"),
        ]

    def __str__(self):
        return f"{self.title} ({self.starts_at.date()})"

    @property
    def total_enrollments(self):
        return self.enrollments.filter(status="enrolled").count()

    @property
    def available_seats(self):
        if self.capacity is None:
            return None  # unlimited
        return max(0, self.capacity - self.total_enrollments)

    @property
    def is_full(self):
        if self.capacity is None:
            return False
        return self.total_enrollments >= self.capacity

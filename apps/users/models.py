import uuid
from django.contrib.auth.models import User
from django.db import models


class Role(models.TextChoices):
    SEEKER = "Seeker", "Seeker"
    FACILITATOR = "Facilitator", "Facilitator"


class UserProfile(models.Model):
    """
    Extends Django's default User model via OneToOne.
    Stores role and email verification state.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=Role.choices)
    is_email_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_profiles"

    def __str__(self):
        return f"{self.user.email} ({self.role})"

import uuid
from datetime import timedelta
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.models import UserProfile, Role
from apps.events.models import Event
from apps.enrollments.models import Enrollment, EnrollmentStatus


def make_user(email=None, password="Test1234!", role=Role.SEEKER, verified=True):
    """Create a user with profile, verified by default."""
    email = email or f"user_{uuid.uuid4().hex[:8]}@test.com"
    username = email.split("@")[0]

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
    )
    UserProfile.objects.create(
        user=user,
        role=role,
        is_email_verified=verified,
    )
    return user


def make_facilitator(email=None, verified=True):
    return make_user(email=email, role=Role.FACILITATOR, verified=verified)


def make_seeker(email=None, verified=True):
    return make_user(email=email, role=Role.SEEKER, verified=verified)


def auth_client(user):
    """Return an APIClient authenticated as the given user."""
    client = APIClient()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return client


def make_event(
    created_by,
    title="Test Event",
    language="English",
    location="Bangalore",
    capacity=None,
    starts_at=None,
    ends_at=None,
):
    """Create a future event owned by a facilitator."""
    now = timezone.now()
    starts_at = starts_at or now + timedelta(days=2)
    ends_at = ends_at or starts_at + timedelta(hours=2)

    return Event.objects.create(
        title=title,
        description="Test description",
        language=language,
        location=location,
        starts_at=starts_at,
        ends_at=ends_at,
        capacity=capacity,
        created_by=created_by,
    )


def make_enrollment(event, seeker, status=EnrollmentStatus.ENROLLED):
    return Enrollment.objects.create(
        event=event,
        seeker=seeker,
        status=status,
    )

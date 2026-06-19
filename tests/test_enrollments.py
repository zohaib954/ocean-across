from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase
from django.utils import timezone
from rest_framework import status

from apps.enrollments.models import Enrollment, EnrollmentStatus
from tests.factories import (
    make_seeker,
    make_facilitator,
    make_event,
    make_enrollment,
    auth_client,
)


class EnrollTests(TestCase):

    def setUp(self):
        self.facilitator = make_facilitator()
        self.seeker = make_seeker()
        self.client = auth_client(self.seeker)

    @patch("apps.enrollments.views.send_enrollment_followup_email.apply_async")
    @patch("apps.enrollments.views.send_event_reminder_email.apply_async")
    def test_enroll_success(self, mock_reminder, mock_followup):
        event = make_event(self.facilitator, capacity=10)
        res = self.client.post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["status"], "enrolled")
        self.assertTrue(mock_followup.called)

    @patch("apps.enrollments.views.send_enrollment_followup_email.apply_async")
    @patch("apps.enrollments.views.send_event_reminder_email.apply_async")
    def test_enroll_double_enrollment_blocked(self, mock_reminder, mock_followup):
        event = make_event(self.facilitator, capacity=10)
        self.client.post(f"/enrollments/{event.id}/enroll/")
        res = self.client.post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "already_enrolled")

    @patch("apps.enrollments.views.send_enrollment_followup_email.apply_async")
    @patch("apps.enrollments.views.send_event_reminder_email.apply_async")
    def test_enroll_after_cancel_allowed(self, mock_reminder, mock_followup):
        event = make_event(self.facilitator, capacity=10)
        enrollment = make_enrollment(event, self.seeker, status=EnrollmentStatus.CANCELED)
        res = self.client.post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    @patch("apps.enrollments.views.send_enrollment_followup_email.apply_async")
    @patch("apps.enrollments.views.send_event_reminder_email.apply_async")
    def test_enroll_full_event_blocked(self, mock_reminder, mock_followup):
        event = make_event(self.facilitator, capacity=1)
        other_seeker = make_seeker()
        make_enrollment(event, other_seeker)
        res = self.client.post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "event_full")

    def test_enroll_ended_event_blocked(self):
        now = timezone.now()
        event = make_event(
            self.facilitator,
            starts_at=now - timedelta(days=2),
            ends_at=now - timedelta(days=1),
        )
        res = self.client.post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "event_ended")

    def test_enroll_nonexistent_event(self):
        import uuid
        res = self.client.post(f"/enrollments/{uuid.uuid4()}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_facilitator_cannot_enroll(self):
        event = make_event(self.facilitator)
        client = auth_client(self.facilitator)
        res = client.post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    @patch("apps.enrollments.views.send_enrollment_followup_email.apply_async")
    @patch("apps.enrollments.views.send_event_reminder_email.apply_async")
    def test_unlimited_capacity_allows_many_enrollments(self, mock_reminder, mock_followup):
        event = make_event(self.facilitator, capacity=None)
        seekers = [make_seeker() for _ in range(5)]
        for seeker in seekers:
            client = auth_client(seeker)
            res = client.post(f"/enrollments/{event.id}/enroll/")
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_unauthenticated_cannot_enroll(self):
        from rest_framework.test import APIClient
        event = make_event(self.facilitator)
        res = APIClient().post(f"/enrollments/{event.id}/enroll/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class CancelEnrollmentTests(TestCase):

    def setUp(self):
        self.facilitator = make_facilitator()
        self.seeker = make_seeker()
        self.client = auth_client(self.seeker)

    def test_cancel_enrollment_success(self):
        event = make_event(self.facilitator)
        enrollment = make_enrollment(event, self.seeker)
        res = self.client.post(f"/enrollments/{enrollment.id}/cancel/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, EnrollmentStatus.CANCELED)

    def test_cancel_already_canceled(self):
        event = make_event(self.facilitator)
        enrollment = make_enrollment(event, self.seeker, status=EnrollmentStatus.CANCELED)
        res = self.client.post(f"/enrollments/{enrollment.id}/cancel/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data["code"], "already_canceled")

    def test_cancel_another_seekers_enrollment_blocked(self):
        other_seeker = make_seeker()
        event = make_event(self.facilitator)
        enrollment = make_enrollment(event, other_seeker)
        res = self.client.post(f"/enrollments/{enrollment.id}/cancel/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_cancel_nonexistent_enrollment(self):
        import uuid
        res = self.client.post(f"/enrollments/{uuid.uuid4()}/cancel/")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class EnrollmentListTests(TestCase):

    def setUp(self):
        self.facilitator = make_facilitator()
        self.seeker = make_seeker()
        self.client = auth_client(self.seeker)

    def test_upcoming_enrollments(self):
        now = timezone.now()
        future_event = make_event(
            self.facilitator,
            starts_at=now + timedelta(days=3),
            ends_at=now + timedelta(days=3, hours=2),
        )
        make_enrollment(future_event, self.seeker)
        res = self.client.get("/enrollments/upcoming/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)

    def test_past_enrollments(self):
        now = timezone.now()
        past_event = make_event(
            self.facilitator,
            starts_at=now - timedelta(days=3),
            ends_at=now - timedelta(days=2),
        )
        make_enrollment(past_event, self.seeker)
        res = self.client.get("/enrollments/past/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)

    def test_upcoming_excludes_past_events(self):
        now = timezone.now()
        past_event = make_event(
            self.facilitator,
            starts_at=now - timedelta(days=3),
            ends_at=now - timedelta(days=2),
        )
        make_enrollment(past_event, self.seeker)
        res = self.client.get("/enrollments/upcoming/")
        self.assertEqual(res.data["count"], 0)

    def test_past_excludes_future_events(self):
        future_event = make_event(self.facilitator)
        make_enrollment(future_event, self.seeker)
        res = self.client.get("/enrollments/past/")
        self.assertEqual(res.data["count"], 0)

    def test_my_enrollments_shows_all(self):
        now = timezone.now()
        future_event = make_event(self.facilitator)
        past_event = make_event(
            self.facilitator,
            starts_at=now - timedelta(days=3),
            ends_at=now - timedelta(days=2),
        )
        make_enrollment(future_event, self.seeker)
        make_enrollment(past_event, self.seeker, status=EnrollmentStatus.CANCELED)
        res = self.client.get("/enrollments/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 2)

    def test_enrollments_pagination_structure(self):
        res = self.client.get("/enrollments/")
        self.assertIn("count", res.data)
        self.assertIn("results", res.data)

    def test_facilitator_cannot_list_enrollments(self):
        client = auth_client(self.facilitator)
        res = client.get("/enrollments/upcoming/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class RBACTests(TestCase):
    """Cross-cutting RBAC enforcement tests."""

    def setUp(self):
        self.seeker = make_seeker()
        self.facilitator = make_facilitator()
        self.unverified = make_seeker(verified=False)

    def test_unverified_user_blocked_from_events(self):
        from rest_framework_simplejwt.tokens import RefreshToken
        from rest_framework.test import APIClient
        client = APIClient()
        refresh = RefreshToken.for_user(self.unverified)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
        res = client.get("/events/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_seeker_cannot_access_facilitator_my_events(self):
        client = auth_client(self.seeker)
        res = client.get("/events/my/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_facilitator_cannot_access_seeker_enrollments(self):
        client = auth_client(self.facilitator)
        res = client.get("/enrollments/past/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_blocked_everywhere(self):
        from rest_framework.test import APIClient
        client = APIClient()
        endpoints = [
            "/events/",
            "/events/my/",
            "/enrollments/",
            "/enrollments/upcoming/",
            "/enrollments/past/",
            "/auth/me",
        ]
        for endpoint in endpoints:
            res = client.get(endpoint)
            self.assertIn(
                res.status_code,
                [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN],
                msg=f"{endpoint} should block unauthenticated access",
            )

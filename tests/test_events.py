from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from tests.factories import (
    make_seeker,
    make_facilitator,
    make_event,
    auth_client,
)


class FacilitatorEventCRUDTests(TestCase):

    def setUp(self):
        self.facilitator = make_facilitator(email="fac@test.com")
        self.other_facilitator = make_facilitator(email="other@test.com")
        self.client = auth_client(self.facilitator)
        self.list_url = "/events/my/"

    def _future_payload(self, **kwargs):
        now = timezone.now()
        return {
            "title": kwargs.get("title", "Django Workshop"),
            "description": "Learn Django",
            "language": "English",
            "location": "Bangalore",
            "starts_at": (now + timedelta(days=2)).isoformat(),
            "ends_at": (now + timedelta(days=2, hours=3)).isoformat(),
            "capacity": kwargs.get("capacity", 30),
        }

    # ── Create ──────────────────────────────────────────────────────────────

    def test_create_event_success(self):
        res = self.client.post(self.list_url, self._future_payload())
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["title"], "Django Workshop")
        self.assertEqual(res.data["total_enrollments"], 0)

    def test_create_event_sets_created_by(self):
        res = self.client.post(self.list_url, self._future_payload())
        self.assertEqual(res.data["created_by_email"], self.facilitator.email)

    def test_create_event_ends_before_starts_rejected(self):
        now = timezone.now()
        payload = self._future_payload()
        payload["ends_at"] = (now + timedelta(days=1)).isoformat()
        payload["starts_at"] = (now + timedelta(days=2)).isoformat()
        res = self.client.post(self.list_url, payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_event_past_starts_at_rejected(self):
        now = timezone.now()
        payload = self._future_payload()
        payload["starts_at"] = (now - timedelta(days=1)).isoformat()
        payload["ends_at"] = (now + timedelta(days=1)).isoformat()
        res = self.client.post(self.list_url, payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_event_unlimited_capacity(self):
        payload = self._future_payload()
        payload["capacity"] = None
        res = self.client.post(self.list_url, data=payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(res.data["capacity"])
        self.assertIsNone(res.data["available_seats"])

    def test_seeker_cannot_create_event(self):
        seeker = make_seeker()
        client = auth_client(seeker)
        res = client.post(self.list_url, self._future_payload())
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    # ── List ────────────────────────────────────────────────────────────────

    def test_list_my_events_only(self):
        make_event(self.facilitator, title="Mine")
        make_event(self.other_facilitator, title="Not Mine")
        res = self.client.get(self.list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [e["title"] for e in res.data["results"]]
        self.assertIn("Mine", titles)
        self.assertNotIn("Not Mine", titles)

    def test_list_events_includes_enrollment_stats(self):
        event = make_event(self.facilitator, capacity=10)
        seeker = make_seeker()
        from tests.factories import make_enrollment
        make_enrollment(event, seeker)
        res = self.client.get(self.list_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        event_data = res.data["results"][0]
        self.assertEqual(event_data["total_enrollments"], 1)
        self.assertEqual(event_data["available_seats"], 9)

    # ── Retrieve ─────────────────────────────────────────────────────────────

    def test_get_own_event_detail(self):
        event = make_event(self.facilitator)
        res = self.client.get(f"/events/my/{event.id}/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["title"], event.title)

    def test_get_other_facilitators_event_forbidden(self):
        event = make_event(self.other_facilitator)
        res = self.client.get(f"/events/my/{event.id}/")
        self.assertIn(res.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

    # ── Update ───────────────────────────────────────────────────────────────

    def test_update_own_event(self):
        event = make_event(self.facilitator)
        payload = self._future_payload(title="Updated Title")
        res = self.client.put(f"/events/my/{event.id}/", payload)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["title"], "Updated Title")

    def test_patch_own_event(self):
        event = make_event(self.facilitator)
        res = self.client.patch(f"/events/my/{event.id}/", {"title": "Patched"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["title"], "Patched")

    def test_update_other_facilitators_event_forbidden(self):
        event = make_event(self.other_facilitator)
        res = self.client.put(f"/events/my/{event.id}/", self._future_payload())
        self.assertIn(res.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])

    # ── Delete ───────────────────────────────────────────────────────────────

    def test_delete_own_event(self):
        event = make_event(self.facilitator)
        res = self.client.delete(f"/events/my/{event.id}/")
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_other_facilitators_event_forbidden(self):
        event = make_event(self.other_facilitator)
        res = self.client.delete(f"/events/my/{event.id}/")
        self.assertIn(res.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND])


class EventSearchTests(TestCase):

    def setUp(self):
        self.facilitator = make_facilitator()
        self.seeker = make_seeker()
        self.client = auth_client(self.seeker)

    def test_seeker_can_search_events(self):
        make_event(self.facilitator, title="Python Meetup")
        res = self.client.get("/events/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(res.data["count"], 1)

    def test_facilitator_cannot_use_search(self):
        client = auth_client(self.facilitator)
        res = client.get("/events/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_filter_by_language(self):
        make_event(self.facilitator, language="English")
        make_event(self.facilitator, language="Hindi")
        res = self.client.get("/events/?language=English")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        for event in res.data["results"]:
            self.assertEqual(event["language"].lower(), "english")

    def test_filter_by_location(self):
        make_event(self.facilitator, location="Bangalore")
        make_event(self.facilitator, location="Mumbai")
        res = self.client.get("/events/?location=Bangalore")
        for event in res.data["results"]:
            self.assertIn("bangalore", event["location"].lower())

    def test_filter_by_q_title(self):
        make_event(self.facilitator, title="Unique Workshop XYZ")
        make_event(self.facilitator, title="Other Event")
        res = self.client.get("/events/?q=Unique Workshop XYZ")
        titles = [e["title"] for e in res.data["results"]]
        self.assertIn("Unique Workshop XYZ", titles)

    def test_filter_starts_after(self):
        from datetime import timedelta
        now = timezone.now()
        make_event(self.facilitator, starts_at=now + timedelta(days=1))
        make_event(self.facilitator, starts_at=now + timedelta(days=10))
        threshold = (now + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        res = self.client.get(f"/events/?starts_after={threshold}")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("results", res.data)

    def test_ended_events_excluded_from_search(self):
        from datetime import timedelta
        now = timezone.now()
        make_event(
            self.facilitator,
            title="Past Event",
            starts_at=now - timedelta(days=3),
            ends_at=now - timedelta(days=2),
        )
        res = self.client.get("/events/?q=Past Event")
        titles = [e["title"] for e in res.data["results"]]
        self.assertNotIn("Past Event", titles)

    def test_search_pagination_structure(self):
        for i in range(5):
            make_event(self.facilitator, title=f"Event {i}")
        res = self.client.get("/events/")
        self.assertIn("count", res.data)
        self.assertIn("next", res.data)
        self.assertIn("previous", res.data)
        self.assertIn("results", res.data)

    def test_unauthenticated_cannot_search(self):
        client = APIClient()
        res = client.get("/events/")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

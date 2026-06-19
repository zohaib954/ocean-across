from django.urls import path
from .views import (
    EnrollView,
    CancelEnrollmentView,
    UpcomingEnrollmentsView,
    PastEnrollmentsView,
    MyEnrollmentsView,
)

urlpatterns = [
    # Seeker enrollment actions
    path("", MyEnrollmentsView.as_view(), name="my-enrollments"),
    path("upcoming/", UpcomingEnrollmentsView.as_view(), name="upcoming-enrollments"),
    path("past/", PastEnrollmentsView.as_view(), name="past-enrollments"),
    path("<uuid:event_id>/enroll/", EnrollView.as_view(), name="enroll"),
    path("<uuid:enrollment_id>/cancel/", CancelEnrollmentView.as_view(), name="cancel-enrollment"),
]

from datetime import timedelta

from django.db import transaction, IntegrityError
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from apps.users.permissions import IsSeeker
from apps.events.models import Event
from apps.events.serializers import EventReadSerializer
from .models import Enrollment, EnrollmentStatus
from .serializers import EnrollmentSerializer
from .tasks import send_enrollment_followup_email, send_event_reminder_email


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


def annotate_events(queryset):
    return queryset.annotate(
        enrolled_count=Count(
            "enrollments",
            filter=Q(enrollments__status="enrolled"),
        )
    )


class EnrollView(APIView):
    """
    POST /enrollments/<event_id>/enroll
    Seeker enrolls in an event.
    - Respects capacity (select_for_update to prevent race conditions)
    - Blocks double enrollment
    - Schedules follow-up and reminder emails
    """
    permission_classes = [IsSeeker]

    def post(self, request, event_id):
        try:
            event = Event.objects.get(pk=event_id)
        except Event.DoesNotExist:
            return Response(
                {"detail": "Event not found.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Block enrollment in past/ongoing-ended events
        if event.ends_at <= timezone.now():
            return Response(
                {"detail": "This event has already ended.", "code": "event_ended"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                # Lock the event row to prevent race conditions on capacity
                event = Event.objects.select_for_update().get(pk=event_id)

                # Check for existing active enrollment
                existing = Enrollment.objects.filter(
                    event=event,
                    seeker=request.user,
                    status=EnrollmentStatus.ENROLLED,
                ).exists()

                if existing:
                    return Response(
                        {
                            "detail": "You are already enrolled in this event.",
                            "code": "already_enrolled",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # Capacity check
                if event.capacity is not None:
                    active_count = Enrollment.objects.filter(
                        event=event,
                        status=EnrollmentStatus.ENROLLED,
                    ).count()

                    if active_count >= event.capacity:
                        return Response(
                            {
                                "detail": "This event is fully booked.",
                                "code": "event_full",
                            },
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                enrollment = Enrollment.objects.create(
                    event=event,
                    seeker=request.user,
                    status=EnrollmentStatus.ENROLLED,
                )

        except IntegrityError:
            # Partial unique constraint violation — concurrent duplicate enrollment
            return Response(
                {
                    "detail": "You are already enrolled in this event.",
                    "code": "already_enrolled",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Schedule follow-up email — 1 hour after enrollment
        send_enrollment_followup_email.apply_async(
            args=[str(enrollment.id)],
            countdown=3600,
        )

        # Schedule reminder email — 1 hour before event starts
        seconds_until_reminder = (
            event.starts_at - timezone.now() - timedelta(hours=1)
        ).total_seconds()

        if seconds_until_reminder > 0:
            send_event_reminder_email.apply_async(
                args=[str(enrollment.id)],
                countdown=int(seconds_until_reminder),
            )

        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CancelEnrollmentView(APIView):
    """
    POST /enrollments/<enrollment_id>/cancel
    Seeker cancels their enrollment.
    Only the seeker who enrolled can cancel.
    """
    permission_classes = [IsSeeker]

    def post(self, request, enrollment_id):
        try:
            enrollment = Enrollment.objects.select_related(
                "event", "seeker"
            ).get(pk=enrollment_id, seeker=request.user)
        except Enrollment.DoesNotExist:
            return Response(
                {"detail": "Enrollment not found.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        if enrollment.status == EnrollmentStatus.CANCELED:
            return Response(
                {"detail": "Enrollment is already canceled.", "code": "already_canceled"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        enrollment.status = EnrollmentStatus.CANCELED
        enrollment.save(update_fields=["status", "updated_at"])

        return Response(
            {"detail": "Enrollment canceled successfully.", "id": str(enrollment.id)},
            status=status.HTTP_200_OK,
        )


class UpcomingEnrollmentsView(APIView):
    """
    GET /enrollments/upcoming
    Lists seeker's active enrollments for future events.
    Ordered by soonest event first.
    """
    permission_classes = [IsSeeker]

    def get(self, request):
        now = timezone.now()

        enrollments = Enrollment.objects.filter(
            seeker=request.user,
            status=EnrollmentStatus.ENROLLED,
            event__starts_at__gt=now,
        ).select_related("event", "event__created_by").order_by("event__starts_at")

        paginator = StandardPagination()
        page = paginator.paginate_queryset(enrollments, request)
        serializer = EnrollmentSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class PastEnrollmentsView(APIView):
    """
    GET /enrollments/past
    Lists seeker's enrollments where event has already ended.
    Ordered by most recent first.
    """
    permission_classes = [IsSeeker]

    def get(self, request):
        now = timezone.now()

        enrollments = Enrollment.objects.filter(
            seeker=request.user,
            event__ends_at__lt=now,
        ).select_related("event", "event__created_by").order_by("-event__ends_at")

        paginator = StandardPagination()
        page = paginator.paginate_queryset(enrollments, request)
        serializer = EnrollmentSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class MyEnrollmentsView(APIView):
    """
    GET /enrollments/
    Lists all seeker's enrollments (both active and canceled).
    """
    permission_classes = [IsSeeker]

    def get(self, request):
        enrollments = Enrollment.objects.filter(
            seeker=request.user,
        ).select_related("event", "event__created_by").order_by("-created_at")

        paginator = StandardPagination()
        page = paginator.paginate_queryset(enrollments, request)
        serializer = EnrollmentSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

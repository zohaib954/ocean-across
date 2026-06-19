from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from apps.users.permissions import IsSeeker, IsFacilitator, IsFacilitatorAndOwner
from .models import Event
from .serializers import EventWriteSerializer, EventReadSerializer, EventDetailSerializer
from .filters import EventFilter


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


def annotate_events(queryset):
    """Annotate queryset with enrolled_count to avoid N+1 queries."""
    return queryset.annotate(
        enrolled_count=Count(
            "enrollments",
            filter=Q(enrollments__status="enrolled"),
        )
    )


# ─── Facilitator Views ────────────────────────────────────────────────────────

class FacilitatorEventListCreateView(APIView):
    """
    GET  /events/my        → List facilitator's own events with stats
    POST /events/my        → Create a new event
    """
    permission_classes = [IsFacilitator]

    def get(self, request):
        queryset = annotate_events(
            Event.objects.filter(created_by=request.user)
        ).order_by("starts_at")

        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = EventReadSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = EventWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        event = serializer.save()

        return Response(
            EventReadSerializer(annotate_events(Event.objects.filter(pk=event.pk)).first()).data,
            status=status.HTTP_201_CREATED,
        )


class FacilitatorEventDetailView(APIView):
    """
    GET    /events/my/<id>  → Get own event detail
    PUT    /events/my/<id>  → Full update
    PATCH  /events/my/<id>  → Partial update
    DELETE /events/my/<id>  → Delete
    """
    permission_classes = [IsFacilitatorAndOwner]

    def get_object(self, pk, user):
        try:
            event = annotate_events(
                Event.objects.filter(pk=pk)
            ).select_related("created_by").first()
            if event is None:
                return None, Response(
                    {"detail": "Event not found.", "code": "not_found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            self.check_object_permissions(self.request, event)
            return event, None
        except Exception:
            return None, Response(
                {"detail": "Event not found.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

    def get(self, request, pk):
        event, error = self.get_object(pk, request.user)
        if error:
            return error
        serializer = EventDetailSerializer(event)
        return Response(serializer.data)

    def put(self, request, pk):
        event, error = self.get_object(pk, request.user)
        if error:
            return error
        serializer = EventWriteSerializer(
            event, data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            EventReadSerializer(
                annotate_events(Event.objects.filter(pk=updated.pk)).first()
            ).data
        )

    def patch(self, request, pk):
        event, error = self.get_object(pk, request.user)
        if error:
            return error
        serializer = EventWriteSerializer(
            event, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            EventReadSerializer(
                annotate_events(Event.objects.filter(pk=updated.pk)).first()
            ).data
        )

    def delete(self, request, pk):
        event, error = self.get_object(pk, request.user)
        if error:
            return error
        event.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ─── Seeker / Public Views ────────────────────────────────────────────────────

class EventSearchView(APIView):
    """
    GET /events/
    Public event search with filters, pagination, ordering.
    Accessible to authenticated Seekers.
    Filters: location, language, starts_after, starts_before, q
    Ordering: starts_at (default upcoming first)
    """
    permission_classes = [IsSeeker]

    def get(self, request):
        queryset = annotate_events(
            Event.objects.select_related("created_by").filter(
                ends_at__gte=timezone.now()  # only show events that haven't ended
            )
        )

        # Apply filters
        event_filter = EventFilter(request.GET, queryset=queryset)
        if not event_filter.is_valid():
            return Response(
                {"detail": "Invalid filter parameters.", "code": "invalid_filter"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        queryset = event_filter.qs

        # Ordering — default upcoming first
        ordering = request.GET.get("ordering", "starts_at")
        allowed_orderings = ["starts_at", "-starts_at", "title", "-title"]
        if ordering not in allowed_orderings:
            ordering = "starts_at"
        queryset = queryset.order_by(ordering)

        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = EventReadSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class EventPublicDetailView(APIView):
    """
    GET /events/<id>/
    Single event detail — accessible to Seekers.
    """
    permission_classes = [IsSeeker]

    def get(self, request, pk):
        try:
            event = annotate_events(
                Event.objects.select_related("created_by").filter(pk=pk)
            ).first()
            if event is None:
                return Response(
                    {"detail": "Event not found.", "code": "not_found"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            serializer = EventDetailSerializer(event)
            return Response(serializer.data)
        except Exception:
            return Response(
                {"detail": "Event not found.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )

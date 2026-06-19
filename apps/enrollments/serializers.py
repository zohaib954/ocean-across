from rest_framework import serializers
from django.utils import timezone
from .models import Enrollment
from apps.events.serializers import EventReadSerializer


class EnrollmentSerializer(serializers.ModelSerializer):
    """Full enrollment with nested event detail."""
    event = EventReadSerializer(read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "event", "status", "created_at", "updated_at"]


class EnrollRequestSerializer(serializers.Serializer):
    """Used for POST /enrollments/<event_id>/enroll"""
    pass  # no body needed — event_id comes from URL, seeker from JWT


class CancelEnrollmentSerializer(serializers.Serializer):
    """Used for POST /enrollments/<enrollment_id>/cancel"""
    pass  # no body needed — enrollment_id from URL

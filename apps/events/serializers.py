from rest_framework import serializers
from django.utils import timezone
from .models import Event


class EventWriteSerializer(serializers.ModelSerializer):
    """Used by Facilitator for create and update."""

    class Meta:
        model = Event
        fields = [
            "title",
            "description",
            "language",
            "location",
            "starts_at",
            "ends_at",
            "capacity",
        ]

    def validate(self, attrs):
        starts_at = attrs.get("starts_at")
        ends_at = attrs.get("ends_at")

        # On update, fall back to existing values
        if self.instance:
            starts_at = starts_at or self.instance.starts_at
            ends_at = ends_at or self.instance.ends_at

        if starts_at and ends_at:
            if ends_at <= starts_at:
                raise serializers.ValidationError(
                    {"ends_at": "ends_at must be after starts_at."}
                )

        if starts_at and starts_at <= timezone.now():
            raise serializers.ValidationError(
                {"starts_at": "starts_at must be in the future."}
            )

        return attrs

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class EventReadSerializer(serializers.ModelSerializer):
    """Used for all read operations — Seeker search + Facilitator list."""
    total_enrollments = serializers.IntegerField(read_only=True)
    available_seats = serializers.SerializerMethodField()
    created_by_email = serializers.EmailField(source="created_by.email", read_only=True)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "language",
            "location",
            "starts_at",
            "ends_at",
            "capacity",
            "total_enrollments",
            "available_seats",
            "created_by_email",
            "created_at",
            "updated_at",
        ]

    def get_available_seats(self, obj):
        if obj.capacity is None:
            return None
        # Use annotated value if available (avoids extra query)
        if hasattr(obj, "enrolled_count"):
            return max(0, obj.capacity - obj.enrolled_count)
        return obj.available_seats


class EventDetailSerializer(EventReadSerializer):
    """Extended detail view — same fields, can be extended later."""
    pass

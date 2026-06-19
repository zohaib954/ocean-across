from rest_framework.permissions import BasePermission


class IsEmailVerified(BasePermission):
    message = {"detail": "Email not verified.", "code": "email_not_verified"}

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, "profile")
            and request.user.profile.is_email_verified
        )


class IsSeeker(BasePermission):
    message = {"detail": "Only Seekers can perform this action.", "code": "forbidden"}

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, "profile")
            and request.user.profile.role == "Seeker"
            and request.user.profile.is_email_verified
        )


class IsFacilitator(BasePermission):
    message = {"detail": "Only Facilitators can perform this action.", "code": "forbidden"}

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, "profile")
            and request.user.profile.role == "Facilitator"
            and request.user.profile.is_email_verified
        )


class IsFacilitatorAndOwner(BasePermission):
    """
    Object-level: Facilitator must own the event.
    Used on update/delete.
    """
    message = {"detail": "You do not have permission to modify this resource.", "code": "forbidden"}

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, "profile")
            and request.user.profile.role == "Facilitator"
            and request.user.profile.is_email_verified
        )

    def has_object_permission(self, request, view, obj):
        return obj.created_by == request.user

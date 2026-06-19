from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "is_email_verified", "created_at"]
    list_filter = ["role", "is_email_verified"]
    search_fields = ["user__email"]
    readonly_fields = ["id", "created_at", "updated_at"]

from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from apps.users.views import MeView

urlpatterns = [
    path("admin/", admin.site.urls),

    # API v1
    path("api/", include([
        # Auth endpoints
        path("auth/", include("apps.users.urls")),

        # Users endpoints
        path("users/me/", MeView.as_view(), name="users-me"),

        # Events
        path("events/", include("apps.events.urls")),

        # Enrollments
        path("enrollments/", include("apps.enrollments.urls")),

        # API Schema & Docs
        path("schema/", SpectacularAPIView.as_view(), name="schema"),
        path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    ])),
]

from django.urls import path
from .views import (
    FacilitatorEventListCreateView,
    FacilitatorEventDetailView,
    EventSearchView,
    EventPublicDetailView,
)

urlpatterns = [
    # Seeker — search & detail
    path("", EventSearchView.as_view(), name="event-search"),
    path("<uuid:pk>/", EventPublicDetailView.as_view(), name="event-detail"),

    # Facilitator — CRUD on own events
    path("my/", FacilitatorEventListCreateView.as_view(), name="facilitator-event-list-create"),
    path("my/<uuid:pk>/", FacilitatorEventDetailView.as_view(), name="facilitator-event-detail"),
]

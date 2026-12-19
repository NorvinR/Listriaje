from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/state/", views.state_view, name="api-state"),
    path("api/lookup/", views.lookup_view, name="api-lookup"),
]

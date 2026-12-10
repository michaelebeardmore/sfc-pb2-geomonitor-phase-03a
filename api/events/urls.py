from django.urls import path
from . import views


urlpatterns = [
    path(
        "events/",
        views.event_list,
        name="event_list",
    ),

    path(
        "events/import/",
        views.event_import,
        name="event_import",
    ),

    path(
        "events/<str:usgs_id>/",
        views.event_detail,
        name="event_detail",
    ),

    path(
        "earthquakes/live/",
        views.earthquakes_live,
        name="earthquakes_live",
    ),

    path(
        "visits/",
        views.visits_collection,
        name="visits_collection",
    ),

    path(
        "visits/<int:visit_id>/",
        views.visit_detail,
        name="visit_detail",
    ),
]

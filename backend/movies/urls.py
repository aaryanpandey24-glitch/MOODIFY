from django.urls import path

from .views import health, tmdb_connection

urlpatterns = [
    path("health/", health, name="health"),
    path("tmdb/connection/", tmdb_connection, name="tmdb-connection"),
]

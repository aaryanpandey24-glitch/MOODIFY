from rest_framework.decorators import api_view
from rest_framework.response import Response

from .services.tmdb import TMDBServiceError, get_movie

@api_view(["GET"])
def health(request):
    return Response({"message": "MOODIFY backend is running"})


@api_view(["GET"])
def tmdb_connection(request):
    try:
        movie = get_movie(157336)
    except TMDBServiceError as error:
        return Response(
            {
                "connected": False,
                "error": {
                    "code": error.code,
                    "message": str(error),
                },
            },
            status=error.http_status,
        )

    return Response(
        {
            "connected": True,
            "movie": {
                "id": movie["id"],
                "title": movie["title"],
            },
        }
    )

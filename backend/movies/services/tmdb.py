from typing import Any

import requests
from django.conf import settings

TMDB_API_BASE_URL = "https://api.themoviedb.org/3"
REQUEST_TIMEOUT = (3.05, 10)


class TMDBServiceError(Exception):
    def __init__(self, code: str, message: str, http_status: int) -> None:
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def get_movie(movie_id: int) -> dict[str, Any]:
    access_token = settings.TMDB_API_READ_ACCESS_TOKEN
    if not access_token:
        raise TMDBServiceError(
            "missing_credentials",
            "TMDB access token is not configured.",
            503,
        )

    try:
        response = requests.get(
            f"{TMDB_API_BASE_URL}/movie/{movie_id}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
            params={"language": "en-US"},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.Timeout as error:
        raise TMDBServiceError(
            "timeout",
            "TMDB did not respond in time.",
            504,
        ) from error
    except requests.RequestException as error:
        raise TMDBServiceError(
            "network_error",
            "Unable to reach TMDB.",
            502,
        ) from error

    if response.status_code in (401, 403):
        raise TMDBServiceError(
            "invalid_credentials",
            "TMDB rejected the configured access token.",
            502,
        )
    if response.status_code == 404:
        raise TMDBServiceError(
            "movie_not_found",
            "TMDB did not find the requested movie.",
            404,
        )
    if response.status_code == 429:
        raise TMDBServiceError(
            "rate_limited",
            "TMDB rate limit reached. Try again later.",
            503,
        )
    if response.status_code != 200:
        raise TMDBServiceError(
            "upstream_error",
            "TMDB returned an unexpected response.",
            502,
        )

    try:
        data = response.json()
    except ValueError as error:
        raise TMDBServiceError(
            "invalid_response",
            "TMDB returned invalid JSON.",
            502,
        ) from error

    if (
        not isinstance(data, dict)
        or not isinstance(data.get("id"), int)
        or not isinstance(data.get("title"), str)
        or not data["title"].strip()
    ):
        raise TMDBServiceError(
            "invalid_response",
            "TMDB returned incomplete movie information.",
            502,
        )

    return {"id": data["id"], "title": data["title"]}

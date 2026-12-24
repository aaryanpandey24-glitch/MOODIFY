from unittest.mock import patch

import requests
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase


class HealthEndpointTests(APITestCase):
    def test_health_endpoint_returns_running_message(self):
        response = self.client.get("/api/health/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {"message": "MOODIFY backend is running"},
        )


class TMDBConnectionTests(APITestCase):
    endpoint = "/api/tmdb/connection/"

    @override_settings(TMDB_API_READ_ACCESS_TOKEN="test-read-access-token")
    @patch("movies.services.tmdb.requests.get")
    def test_connection_returns_minimal_movie_info(self, mock_get):
        mock_get.return_value.status_code = status.HTTP_200_OK
        mock_get.return_value.json.return_value = {
            "id": 157336,
            "title": "Interstellar",
            "overview": "A test overview that should not be returned.",
        }

        response = self.client.get(self.endpoint)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                "connected": True,
                "movie": {"id": 157336, "title": "Interstellar"},
            },
        )
        self.assertEqual(
            mock_get.call_args.kwargs["headers"]["Authorization"],
            "Bearer test-read-access-token",
        )
        self.assertEqual(mock_get.call_args.kwargs["timeout"], (3.05, 10))

    @override_settings(TMDB_API_READ_ACCESS_TOKEN="")
    @patch("movies.services.tmdb.requests.get")
    def test_missing_token_returns_safe_error_without_request(self, mock_get):
        response = self.client.get(self.endpoint)

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        self.assertEqual(response.json()["error"]["code"], "missing_credentials")
        mock_get.assert_not_called()

    @override_settings(TMDB_API_READ_ACCESS_TOKEN="test-read-access-token")
    @patch("movies.services.tmdb.requests.get")
    def test_invalid_token_returns_safe_error(self, mock_get):
        mock_get.return_value.status_code = status.HTTP_401_UNAUTHORIZED

        response = self.client.get(self.endpoint)

        self.assertEqual(
            response.status_code,
            status.HTTP_502_BAD_GATEWAY,
        )
        self.assertEqual(response.json()["error"]["code"], "invalid_credentials")
        self.assertNotIn("test-read-access-token", response.content.decode())

    @override_settings(TMDB_API_READ_ACCESS_TOKEN="test-read-access-token")
    @patch(
        "movies.services.tmdb.requests.get",
        side_effect=requests.Timeout,
    )
    def test_timeout_returns_gateway_timeout(self, mock_get):
        response = self.client.get(self.endpoint)

        self.assertEqual(
            response.status_code,
            status.HTTP_504_GATEWAY_TIMEOUT,
        )
        self.assertEqual(response.json()["error"]["code"], "timeout")

    @override_settings(TMDB_API_READ_ACCESS_TOKEN="test-read-access-token")
    @patch("movies.services.tmdb.requests.get")
    def test_rate_limit_returns_service_unavailable(self, mock_get):
        mock_get.return_value.status_code = status.HTTP_429_TOO_MANY_REQUESTS

        response = self.client.get(self.endpoint)

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        self.assertEqual(response.json()["error"]["code"], "rate_limited")

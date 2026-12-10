import pytest
import requests

from unittest.mock import patch
from events.models import Event


@pytest.fixture
def mock_earthquakes():
    return [
        {
            "id": "import001",
            "magnitude": 5.5,
            "place": "Test Earthquake One",
            "time": "2024-01-01T00:00:00Z",
            "longitude": 10.0,
            "latitude": 20.0,
            "detail_url": "https://example.com/import001",
            "felt": 10,
            "tsunami": 0,
            "alert": "green",
        },
        {
            "id": "import002",
            "magnitude": 6.2,
            "place": "Test Earthquake Two",
            "time": "2024-01-02T00:00:00Z",
            "longitude": 30.0,
            "latitude": 40.0,
            "detail_url": "https://example.com/import002",
            "felt": 20,
            "tsunami": 1,
            "alert": "yellow",
        },
    ]


@pytest.mark.django_db
class TestEventImport:

    @patch("events.views.fetch_live_earthquakes")
    def test_import_creates_events(
        self, mock_fetch, client, mock_earthquakes
    ):
        mock_fetch.return_value = mock_earthquakes

        response = client.post("/api/events/import/")

        assert response.status_code == 200

        data = response.json()

        assert data["created"] == 2
        assert data["existing"] == 0

        assert Event.objects.count() == 2

        event = Event.objects.get(usgs_id="import001")

        assert event.magnitude == 5.5
        assert event.place == "Test Earthquake One"

    @patch("events.views.fetch_live_earthquakes")
    def test_import_is_idempotent(
        self, mock_fetch, client, mock_earthquakes
    ):
        mock_fetch.return_value = mock_earthquakes

        first_response = client.post("/api/events/import/")

        assert first_response.status_code == 200
        assert first_response.json()["created"] == 2
        assert first_response.json()["existing"] == 0

        second_response = client.post("/api/events/import/")

        assert second_response.status_code == 200
        assert second_response.json()["created"] == 0
        assert second_response.json()["existing"] == 2

        assert Event.objects.count() == 2

    @pytest.mark.parametrize(
        "exception",
        [
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError,
        ],
    )
    @patch("events.views.fetch_live_earthquakes")
    def test_import_failure(
        self, mock_fetch, client, exception
    ):
        mock_fetch.side_effect = exception("USGS API unavailable")

        response = client.post("/api/events/import/")

        assert response.status_code == 503
        assert "error" in response.json()
        assert Event.objects.count() == 0

    @patch("events.views.fetch_live_earthquakes")
    def test_import_rejects_get(self, mock_fetch, client):
        response = client.get("/api/events/import/")

        assert response.status_code == 405
        assert Event.objects.count() == 0

        mock_fetch.assert_not_called()
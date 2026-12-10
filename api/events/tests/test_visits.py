import json

import pytest
from events.models import Event, Visit


@pytest.fixture
def sample_event(db):
    return Event.objects.create(
        usgs_id="test001",
        magnitude=5.0,
        place="Test Location",
        time="2024-01-01T00:00:00Z",
        longitude=10.0,
        latitude=20.0,
        detail_url="https://example.com/event/test001",
    )


@pytest.fixture
def visit_data(sample_event):
    return {
        "event_usgs_id": sample_event.usgs_id,
        "date": "2024-02-10",
        "transport": "train",
        "notes": "Initial field observations.",
    }


@pytest.mark.django_db
class TestVisitCRUD:

    def test_visit_lifecycle(self, client, visit_data):

        # CREATE
        response = client.post(
            "/api/visits/",
            data=json.dumps(visit_data),
            content_type="application/json",
        )

        assert response.status_code == 201

        visit = response.json()["visit"]
        visit_id = visit["id"]

        assert visit["transport"] == "train"
        assert Visit.objects.count() == 1

        # LIST
        response = client.get("/api/visits/")

        assert response.status_code == 200
        assert len(response.json()["visits"]) == 1

        # READ
        response = client.get(f"/api/visits/{visit_id}/")

        assert response.status_code == 200
        assert response.json()["visit"]["id"] == visit_id

        # UPDATE
        response = client.patch(
            f"/api/visits/{visit_id}/",
            data=json.dumps({
                "transport": "car",
                "notes": "Updated observations.",
            }),
            content_type="application/json",
        )

        assert response.status_code == 200
        assert response.json()["visit"]["transport"] == "car"

        # VERIFY UPDATE
        response = client.get(f"/api/visits/{visit_id}/")

        assert response.status_code == 200

        updated_visit = response.json()["visit"]

        assert updated_visit["transport"] == "car"
        assert updated_visit["notes"] == "Updated observations."
        assert updated_visit["date"] == visit_data["date"]
        assert updated_visit["event_usgs_id"] == visit_data["event_usgs_id"]

        # DELETE
        response = client.delete(f"/api/visits/{visit_id}/")

        assert response.status_code == 204
        assert Visit.objects.count() == 0

        # VERIFY DELETION
        response = client.get(f"/api/visits/{visit_id}/")

        assert response.status_code == 404


@pytest.mark.django_db
class TestVisitValidation:

    @pytest.mark.parametrize(
        "field",
        ["event_usgs_id", "date", "transport"],
    )
    def test_missing_required_field(
        self, client, visit_data, field
    ):
        del visit_data[field]

        response = client.post(
            "/api/visits/",
            data=json.dumps(visit_data),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert field in response.json()["error"]
        assert Visit.objects.count() == 0

    def test_unknown_event(self, client, visit_data):
        visit_data["event_usgs_id"] = "fake123"

        response = client.post(
            "/api/visits/",
            data=json.dumps(visit_data),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert "fake123" in response.json()["error"]
        assert Visit.objects.count() == 0

    def test_empty_date(self, client, visit_data):
        visit_data["date"] = ""

        response = client.post(
            "/api/visits/",
            data=json.dumps(visit_data),
            content_type="application/json",
        )

        assert response.status_code == 400
        assert Visit.objects.count() == 0

    @pytest.mark.parametrize(
        "changes",
        [
            {"event_usgs_id": "fake123"},
            {"date": ""},
        ],
    )
    def test_patch_invalid_data(
        self, client, visit_data, changes
    ):
        response = client.post(
            "/api/visits/",
            data=json.dumps(visit_data),
            content_type="application/json",
        )

        assert response.status_code == 201

        visit_id = response.json()["visit"]["id"]

        response = client.patch(
            f"/api/visits/{visit_id}/",
            data=json.dumps(changes),
            content_type="application/json",
        )

        assert response.status_code == 400

        visit = Visit.objects.get(pk=visit_id)

        assert visit.date == visit_data["date"]
        assert visit.event_usgs_id == visit_data["event_usgs_id"]
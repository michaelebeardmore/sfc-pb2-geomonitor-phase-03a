"""Functions for communicating with the GeoMonitor Django API."""

import requests

API_BASE_URL = "http://localhost:8000/api"


# ==================================================
# EXISTING EARTHQUAKE FUNCTIONS
# ==================================================


def get_events(min_magnitude=None, keyword=None, limit=None):
    """Fetch events from the Django API."""
    params = {}

    if min_magnitude is not None:
        params["min_magnitude"] = min_magnitude
    if keyword is not None:
        params["keyword"] = keyword
    if limit is not None:
        params["limit"] = limit

    response = requests.get(
        f"{API_BASE_URL}/events/",
        params=params,
        timeout=5,
    )

    response.raise_for_status()
    return response.json().get("events", [])


def get_event(usgs_id):
    """Fetch a single event by USGS ID."""

    response = requests.get(
        f"{API_BASE_URL}/events/{usgs_id}/",
        timeout=5,
    )

    if response.status_code == 404:
        return None

    response.raise_for_status()
    return response.json().get("event")


def get_live_earthquakes(min_magnitude=None, limit=None, period=None):
    """Fetch live earthquake data via the USGS proxy."""
    params = {}

    if min_magnitude is not None:
        params["min_magnitude"] = min_magnitude
    if limit is not None:
        params["limit"] = limit
    if period is not None:
        params["period"] = period

    response = requests.get(
        f"{API_BASE_URL}/earthquakes/live/",
        params=params,
        timeout=15,
    )

    response.raise_for_status()
    return response.json().get("earthquakes", [])


# ==================================================
# PHASE III VISIT FUNCTIONS
# ==================================================


def get_visits():
    """Fetch all site visits."""

    response = requests.get(
        f"{API_BASE_URL}/visits/",
        timeout=5,
    )

    response.raise_for_status()
    return response.json().get("visits", [])


def create_visit(event_usgs_id, date, transport, notes=""):
    """Create a new site visit."""

    body = {
        "event_usgs_id": event_usgs_id,
        "date": date,
        "transport": transport,
        "notes": notes,
    }

    response = requests.post(
        f"{API_BASE_URL}/visits/",
        json=body,
        timeout=5,
    )

    response.raise_for_status()
    return response.json().get("visit")


def delete_visit(visit_id):
    """Delete an existing site visit."""

    response = requests.delete(
        f"{API_BASE_URL}/visits/{visit_id}/",
        timeout=5,
    )

    response.raise_for_status()
    return response.status_code == 204


# ==================================================
# PHASE III IMPORT FUNCTION
# ==================================================


def import_events():
    """Import live USGS earthquake data."""

    response = requests.post(
        f"{API_BASE_URL}/events/import/",
        timeout=60,
    )

    response.raise_for_status()
    return response.json()

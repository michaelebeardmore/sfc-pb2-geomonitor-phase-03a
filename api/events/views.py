"""View functions for the GeoMonitor API."""

import json
import requests.exceptions

from datetime import datetime, timezone
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Event, Visit
from .usgs_service import fetch_live_earthquakes


# ==================================================
# EXISTING EARTHQUAKE ENDPOINTS
# ==================================================


def event_list(request):
    """GET /api/events/ — list all events."""
    events = Event.objects.all()

    min_mag = request.GET.get("min_magnitude")
    if min_mag is not None:
        events = events.filter(magnitude__gte=float(min_mag))

    keyword = request.GET.get("keyword")
    if keyword is not None:
        events = events.filter(place__icontains=keyword)

    results = [e.to_dict() for e in events]

    sort_key = request.GET.get("sort")
    if sort_key in ("magnitude", "time"):
        reverse = request.GET.get("order", "desc") != "asc"
        results.sort(
            key=lambda e: e.get(sort_key, ""),
            reverse=reverse,
        )

    limit = request.GET.get("limit")
    if limit is not None:
        results = results[:int(limit)]

    return JsonResponse({"events": results})


def event_detail(request, usgs_id):
    """GET /api/events/<usgs_id>/."""
    try:
        event = Event.objects.get(usgs_id=usgs_id)
    except Event.DoesNotExist:
        return JsonResponse(
            {"error": "Event not found"},
            status=404,
        )

    return JsonResponse({"event": event.to_dict()})


def earthquakes_live(request):
    """GET /api/earthquakes/live/."""
    min_mag = request.GET.get("min_magnitude")
    if min_mag is not None:
        min_mag = float(min_mag)

    limit = request.GET.get("limit")
    if limit is not None:
        limit = int(limit)

    period = request.GET.get("period", "day")

    try:
        earthquakes = fetch_live_earthquakes(
            min_magnitude=min_mag,
            limit=limit,
            period=period,
        )

    except requests.exceptions.Timeout:
        return JsonResponse(
            {"error": "USGS API timed out. Try again shortly."},
            status=503,
        )

    except requests.exceptions.ConnectionError:
        return JsonResponse(
            {"error": "Could not connect to the USGS API."},
            status=503,
        )

    except requests.exceptions.HTTPError as e:
        return JsonResponse(
            {"error": f"USGS API error: {e}"},
            status=503,
        )

    return JsonResponse({"earthquakes": earthquakes})


# ==================================================
# VISIT VALIDATION
# ==================================================


def parse_visit_body(request):
    """Parse and validate a JSON request body."""

    try:
        data = json.loads(request.body)

    except (ValueError, UnicodeDecodeError):
        return None, JsonResponse(
            {"error": "Invalid JSON request body"},
            status=400,
        )

    if not isinstance(data, dict):
        return None, JsonResponse(
            {"error": "Request body must be a JSON object"},
            status=400,
        )

    return data, None


def validate_visit(data, creating=False):
    """Validate visit fields."""

    required_fields = [
        "event_usgs_id",
        "date",
        "transport",
    ]

    if creating:
        for field in required_fields:
            if field not in data:
                return f"Missing required field: {field}"

    if "event_usgs_id" in data:
        usgs_id = data["event_usgs_id"]

        if not isinstance(usgs_id, str):
            return "event_usgs_id must be a string."

        if not Event.objects.filter(usgs_id=usgs_id).exists():
            return f"Event with usgs_id '{usgs_id}' does not exist."

    if "date" in data:
        if not isinstance(data["date"], str):
            return "Date must be a string."

        if not data["date"].strip():
            return "Date must not be empty."

        if len(data["date"]) > 10:
            return "Date must not exceed 10 characters."

    if "transport" in data:
        if not isinstance(data["transport"], str):
            return "Transport must be a string."

        if not data["transport"].strip():
            return "Transport must not be empty."

        if len(data["transport"]) > 20:
            return "Transport must not exceed 20 characters."

    if "notes" in data:
        if not isinstance(data["notes"], str):
            return "Notes must be a string."

    return None


# ==================================================
# VISIT COLLECTION — GET AND POST
# ==================================================


@csrf_exempt
def visits_collection(request):
    """List all visits or create a new visit."""

    if request.method == "GET":
        visits = Visit.objects.all()

        return JsonResponse({
            "visits": [visit.to_dict() for visit in visits]
        })

    if request.method == "POST":
        data, error = parse_visit_body(request)

        if error is not None:
            return error

        validation_error = validate_visit(data, creating=True)

        if validation_error:
            return JsonResponse(
                {"error": validation_error},
                status=400,
            )

        visit = Visit.objects.create(
            event_usgs_id=data["event_usgs_id"],
            date=data["date"],
            transport=data["transport"],
            notes=data.get("notes", ""),
        )

        return JsonResponse(
            {"visit": visit.to_dict()},
            status=201,
        )

    return JsonResponse(
        {"error": "Method not allowed"},
        status=405,
    )


# ==================================================
# VISIT DETAIL — GET, PATCH AND DELETE
# ==================================================


@csrf_exempt
def visit_detail(request, visit_id):
    """Retrieve, update, or delete an individual visit."""

    if request.method not in ("GET", "PATCH", "DELETE"):
        return JsonResponse(
            {"error": "Method not allowed"},
            status=405,
        )

    try:
        visit = Visit.objects.get(pk=visit_id)

    except Visit.DoesNotExist:
        return JsonResponse(
            {"error": "Visit not found"},
            status=404,
        )

    if request.method == "GET":
        return JsonResponse({
            "visit": visit.to_dict()
        })

    if request.method == "PATCH":
        data, error = parse_visit_body(request)

        if error is not None:
            return error

        validation_error = validate_visit(data)

        if validation_error:
            return JsonResponse(
                {"error": validation_error},
                status=400,
            )

        if "event_usgs_id" in data:
            visit.event_usgs_id = data["event_usgs_id"]

        if "date" in data:
            visit.date = data["date"]

        if "transport" in data:
            visit.transport = data["transport"]

        if "notes" in data:
            visit.notes = data["notes"]

        visit.save()

        return JsonResponse({
            "visit": visit.to_dict()
        })

    if request.method == "DELETE":
        visit.delete()

        return HttpResponse(status=204)


# ==================================================
# USGS IMPORT ENDPOINT
# ==================================================


@csrf_exempt
def event_import(request):
    """POST /api/events/import/ — import live USGS events."""

    if request.method != "POST":
        return JsonResponse(
            {"error": "Method not allowed"},
            status=405,
        )

    try:
        earthquakes = fetch_live_earthquakes()

    except requests.exceptions.Timeout:
        return JsonResponse(
            {"error": "USGS API timed out. Try again shortly."},
            status=503,
        )

    except requests.exceptions.ConnectionError:
        return JsonResponse(
            {"error": "Could not connect to the USGS API."},
            status=503,
        )

    except requests.exceptions.HTTPError as e:
        return JsonResponse(
            {"error": f"USGS API error: {e}"},
            status=503,
        )

    created_count = 0
    existing_count = 0

    for earthquake in earthquakes:

        event_time = earthquake["time"]

        if isinstance(event_time, (int, float)):
            event_time = datetime.fromtimestamp(
                event_time / 1000,
                tz=timezone.utc,
            ).strftime("%Y-%m-%dT%H:%M:%SZ")

        event, created = Event.objects.get_or_create(
            usgs_id=earthquake["id"],
            defaults={
                "magnitude": earthquake.get("magnitude") or 0.0,
                "place": earthquake.get("place") or "Unknown",
                "time": event_time,
                "longitude": earthquake["longitude"],
                "latitude": earthquake["latitude"],
                "detail_url": earthquake.get("detail_url") or "",
                "felt": earthquake.get("felt") or 0,
                "tsunami": bool(earthquake.get("tsunami", 0)),
                "alert": earthquake.get("alert") or "",
            },
        )

        if created:
            created_count += 1
        else:
            existing_count += 1

    return JsonResponse({
        "created": created_count,
        "existing": existing_count,
    })

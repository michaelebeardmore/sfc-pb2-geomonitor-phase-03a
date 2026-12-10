"""GeoMonitor CLI — Phase III entry point."""

import sys

import requests.exceptions

from api_client import (
    get_events,
    get_event,
    get_live_earthquakes,
    get_visits,
    create_visit,
    delete_visit,
    import_events,
)

from earthquake import sort_earthquakes
from display import display_earthquakes, display_summary


# ==================================================
# EXISTING EARTHQUAKE COMMANDS
# ==================================================


def show_events(min_magnitude=None, keyword=None):
    """Fetch and display events from the Django API."""

    try:
        events = get_events(
            min_magnitude=min_magnitude,
            keyword=keyword,
        )

    except requests.exceptions.Timeout:
        print("\nThe API request timed out.")
        return

    except requests.exceptions.ConnectionError:
        print("\nCould not connect to the GeoMonitor API.")
        print("Is the Django server running? (cd api && python manage.py runserver)")
        return

    except requests.exceptions.HTTPError as e:
        print(f"\nAPI error: {e}")
        return

    events = sort_earthquakes(
        events,
        key="magnitude",
        reverse=True,
    )

    display_earthquakes(events)
    display_summary(events)


def show_live(min_magnitude=None, limit=None, period=None):
    """Fetch and display live USGS data via the proxy."""

    try:
        quakes = get_live_earthquakes(
            min_magnitude=min_magnitude,
            limit=limit,
            period=period,
        )

    except requests.exceptions.ConnectionError:
        print("\nCould not connect to the GeoMonitor API.")
        return

    except requests.exceptions.HTTPError as e:
        print(f"\nAPI error: {e}")
        return

    quakes = sort_earthquakes(
        quakes,
        key="magnitude",
        reverse=True,
    )

    display_earthquakes(quakes)
    display_summary(quakes)


# ==================================================
# PHASE III — LIST VISITS
# ==================================================


def display_visits(visits):
    """Display site visit records."""

    if not visits:
        print("\nNo site visits found.")
        return

    print("\nSite Visits")
    print("-" * 50)

    for visit in visits:
        print(f"Visit ID:   {visit['id']}")
        print(f"Event ID:   {visit['event_usgs_id']}")
        print(f"Date:       {visit['date']}")
        print(f"Transport:  {visit['transport']}")
        print(f"Notes:      {visit['notes']}")
        print("-" * 50)

    print(f"Total visits: {len(visits)}")


def show_visits():
    """Fetch and display all site visits."""

    visits = get_visits()
    display_visits(visits)


# ==================================================
# PHASE III — CREATE VISIT
# ==================================================


def show_visit_create():
    """Interactively create a site visit."""

    events = get_events()

    if not events:
        print("\nNo earthquake events available.")
        print("Import earthquake events first.")
        return

    print("\nAvailable Earthquake Events")
    print("-" * 60)

    for event in events:
        print(
            f"{event['id']} | "
            f"M{event['magnitude']} | "
            f"{event['place']}"
        )

    print("-" * 60)

    event_id = input("\nEnter the event USGS ID: ").strip()

    valid_ids = [event["id"] for event in events]

    if event_id not in valid_ids:
        print("Invalid event ID. Visit was not created.")
        return

    date = input("Enter visit date (YYYY-MM-DD): ").strip()

    if not date:
        print("Date must not be empty.")
        return

    print("\nTransport options:")
    print("car, train, plane, boat, on foot, other")

    transport = input("Enter transport method: ").strip()

    if not transport:
        print("Transport must not be empty.")
        return

    notes = input("Enter visit notes (optional): ").strip()

    visit = create_visit(
        event_usgs_id=event_id,
        date=date,
        transport=transport,
        notes=notes,
    )

    print("\nVisit successfully created!")
    display_visits([visit])


# ==================================================
# PHASE III — DELETE VISIT
# ==================================================


def show_visit_delete():
    """Interactively delete a site visit."""

    visits = get_visits()

    if not visits:
        print("\nNo visits available to delete.")
        return

    display_visits(visits)

    try:
        visit_id = int(input("\nEnter the visit ID to delete: "))

    except ValueError:
        print("Invalid visit ID.")
        return

    valid_ids = [visit["id"] for visit in visits]

    if visit_id not in valid_ids:
        print("Visit not found.")
        return

    confirm = input(
        f"Are you sure you want to delete visit {visit_id}? (y/n): "
    ).strip().lower()

    if confirm not in ("y", "yes"):
        print("Deletion cancelled.")
        return

    if delete_visit(visit_id):
        print(f"\nVisit {visit_id} successfully deleted.")


# ==================================================
# PHASE III — IMPORT EARTHQUAKES
# ==================================================


def show_import():
    """Import earthquake events from USGS."""

    print("\nImporting live earthquake data from USGS...")

    results = import_events()

    print("\nImport completed successfully!")
    print("=" * 40)
    print(f"New events created:      {results['created']}")
    print(f"Existing events skipped: {results['existing']}")
    print("=" * 40)


# ==================================================
# MAIN ENTRY POINT
# ==================================================


def run(args=None):
    """Main entry point."""

    if args is None:
        args = sys.argv[1:]

    print("GeoMonitor — Earthquake Tracker")
    print("=" * 40)

    if not args:
        print("\nCommands:")
        print("  events                         Browse earthquake events")
        print("  events --magnitude 4.0         Filter by min magnitude")
        print("  events --keyword Japan         Filter by location keyword")
        print("  live                           Fetch live USGS data")
        print("  live --magnitude 4.5           Live, filtered")
        print("  live --period week --limit 20  Live, past week")
        print("  visits                         List all site visits")
        print("  visit-create                   Create a new site visit")
        print("  visit-delete                   Delete an existing visit")
        print("  import                         Import USGS earthquake data")
        return

    command = args[0]

    if command == "events":
        mag = None
        keyword = None

        i = 1

        while i < len(args):

            if args[i] == "--magnitude" and i + 1 < len(args):
                mag = float(args[i + 1])
                i += 2

            elif args[i] == "--keyword" and i + 1 < len(args):
                keyword = args[i + 1]
                i += 2

            else:
                i += 1

        show_events(
            min_magnitude=mag,
            keyword=keyword,
        )

    elif command == "live":
        mag = None
        limit = None
        period = None

        i = 1

        while i < len(args):

            if args[i] == "--magnitude" and i + 1 < len(args):
                mag = float(args[i + 1])
                i += 2

            elif args[i] == "--limit" and i + 1 < len(args):
                limit = int(args[i + 1])
                i += 2

            elif args[i] == "--period" and i + 1 < len(args):
                period = args[i + 1]
                i += 2

            else:
                i += 1

        show_live(
            min_magnitude=mag,
            limit=limit,
            period=period,
        )

    elif command in ("visits", "visit-create", "visit-delete", "import"):

        try:

            if command == "visits":
                show_visits()

            elif command == "visit-create":
                show_visit_create()

            elif command == "visit-delete":
                show_visit_delete()

            elif command == "import":
                show_import()

        except requests.exceptions.Timeout:
            print("\nThe API request timed out.")

        except requests.exceptions.ConnectionError:
            print("\nCould not connect to the GeoMonitor API.")
            print("Is the Django server running?")

        except requests.exceptions.HTTPError as e:
            print(f"\nAPI error: {e}")

            if e.response is not None:
                try:
                    print(e.response.json().get("error", ""))
                except ValueError:
                    pass

        except requests.exceptions.RequestException as e:
            print(f"\nRequest failed: {e}")

        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")

    else:
        print(f"\nUnknown command: {command}")
        print("Run with no arguments to see available commands.")


if __name__ == "__main__":
    run()
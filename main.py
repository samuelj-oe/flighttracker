from dotenv import load_dotenv
import os
import requests
import nicegui
import asyncio

load_dotenv()
API_KEY = str(os.getenv("API_KEY"))
URL = "https://api.freeflightmap.com/v1"
ROOT = os.path.dirname(os.path.abspath(__file__))
tracked_hex = None
tracked_callsign = None
result_card = None
result_title = None
result_hex = None
result_detail_labels = {}
result_debug_label = None
loading_status_label = None

def api_request(endpoint):
    response = requests.get(f"{URL}/{endpoint}", headers={"X-API-Key": f"{API_KEY}"})
    response.raise_for_status()
    return response.json()

def show_http_error(error):
    if error.response is not None and error.response.status_code == 429:
        retry_after = error.response.headers.get("Retry-After", "30")
        try:
            alert_timeout = max(1, int(retry_after))
        except ValueError:
            alert_timeout = 30
        nicegui.ui.notification(
            f"Try again later in {retry_after} seconds",
            type="warning",
            timeout=alert_timeout,
        )
    else:
        status = error.response.status_code if error.response is not None else "unknown"
        nicegui.ui.notification(
            f"Request failed with status code {status}.",
            type="negative",
            timeout=5,
        )

def reset_result_elements():
    global result_card, result_title, result_hex, result_detail_labels, result_debug_label
    result_card = None
    result_title = None
    result_hex = None
    result_detail_labels = {}
    result_debug_label = None

def render_aircraft(callsign, aircraft):
    global result_card, result_title, result_hex, result_detail_labels, result_debug_label

    if result_card is None:
        with result_container:
            result_card = nicegui.ui.card().classes("w-full max-w-xl q-mt-lg")

        with result_card:
            with nicegui.ui.row().classes("items-center justify-between w-full"):
                result_title = nicegui.ui.label().classes("text-h6 text-bold")
                result_hex = nicegui.ui.label().classes("text-caption text-grey")

            detail_names = (
                "Aircraft Type",
                "Registration",
                "Squawk",
                "Altitude",
                "Speed",
                "Heading",
                "Latitude",
                "Longitude",
            )

            with nicegui.ui.grid(columns=2).classes("w-full gap-3 q-mt-md"):
                for label in detail_names:
                    with nicegui.ui.column().classes(
                        "gap-0 bg-grey-10 rounded-lg q-pa-sm"
                    ):
                        nicegui.ui.label(label).classes("text-caption text-grey")
                        result_detail_labels[label] = nicegui.ui.label().classes(
                            "text-body1 text-bold"
                        )

            with nicegui.ui.expansion("Debug Info", icon="bug_report").classes(
                "w-full q-mt-md"
            ):
                result_debug_label = nicegui.ui.label().classes(
                    "text-caption text-grey"
                ).style("overflow-wrap: anywhere")

    result_title.set_text(f"Flight Info - {callsign}")
    result_hex.set_text(str(aircraft.get("hex") or "Unknown ICAO24"))
    result_detail_labels["Aircraft Type"].set_text(str(aircraft.get("type") or "Unknown"))
    result_detail_labels["Registration"].set_text(str(aircraft.get("registration") or "Unknown"))
    result_detail_labels["Squawk"].set_text(str(aircraft.get("squawk") or "Unknown"))
    result_detail_labels["Altitude"].set_text(f"{aircraft.get('altitude')} ft")
    result_detail_labels["Speed"].set_text(f"{aircraft.get('groundSpeed')} knots")
    result_detail_labels["Heading"].set_text(f"{aircraft.get('track')}°")
    result_detail_labels["Latitude"].set_text(str(aircraft.get("lat")))
    result_detail_labels["Longitude"].set_text(str(aircraft.get("lon")))
    result_debug_label.set_text(str(aircraft))

async def submit_req(input):
    global tracked_hex, tracked_callsign
    callsign = input.strip().upper()
    aircraft_update_timer.deactivate()
    tracked_hex = None
    tracked_callsign = None
    submit_button.disable()
    loading_dialog.open()
    loading_status_label.set_text("Loading data...")

    try:
        positions = await nicegui.run.io_bound(api_request, "positions")
        aircraft = None
        for plane in positions.get("aircraft", []):
            scanned_callsign = (plane.get("callsign") or "").strip().upper()
            loading_status_label.set_text(
                f"Scanning: {scanned_callsign or '(no callsign)'}"
            )
            await asyncio.sleep(0.002)
            if scanned_callsign == callsign:
                aircraft = plane
                break

        if aircraft is None:
            aircraft_update_timer.deactivate()
            tracked_hex = None
            result_container.clear()
            reset_result_elements()
            with result_container:
                nicegui.ui.label(f'Kein Flugzeug mit Callsign {callsign} gefunden.')
        else:
            hex_value = aircraft.get("hex")
            if not hex_value:
                aircraft_update_timer.deactivate()
                tracked_hex = None
                tracked_callsign = None
            else:
                tracked_hex = hex_value
                tracked_callsign = aircraft.get("callsign") or callsign
                aircraft_update_timer.activate()
            render_aircraft(callsign, aircraft)
    except requests.HTTPError as error:
        show_http_error(error)
    finally:
        loading_dialog.close()
        submit_button.enable()

nicegui.ui.label("OE! flight tracker").style("font-size: 30px; font-weight: bold; margin-bottom: 20px;")
id_input = nicegui.ui.input(label="Enter FlightID", placeholder="e.g. OE1234")
submit_button = nicegui.ui.button("Get Flight Info")
result_container = nicegui.ui.column().classes("w-full")

with nicegui.ui.dialog() as loading_dialog:
    loading_dialog.props("persistent")
    with nicegui.ui.column().classes("items-center justify-center q-pa-lg"):
        nicegui.ui.spinner("dots", size="lg", color="primary")
        loading_status_label = nicegui.ui.label("Loading flight info...").style(
            "font-size: 16px"
        )

async def update_aircraft_position():
    if tracked_hex is None:
        return

    try:
        response = await nicegui.run.io_bound(api_request, f"positions/{tracked_hex}")
        aircraft = response.get("aircraft")
        if aircraft:
            render_aircraft(tracked_callsign or aircraft.get("callsign") or "", aircraft)
    except requests.HTTPError as error:
        show_http_error(error)

aircraft_update_timer = nicegui.ui.timer(
    5,
    update_aircraft_position,
    active=True,
    immediate=False,
)

async def handle_submit():
    if not submit_button.enabled:
        return
    if id_input.value.strip():
        await submit_req(id_input.value)

submit_button.on("click", handle_submit)
id_input.on("keydown.enter", handle_submit)

nicegui.ui.run(port=80, title='OE! flight lookup', favicon=os.path.join(ROOT, "favicon.ico"), dark=True)
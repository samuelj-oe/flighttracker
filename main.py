from dotenv import load_dotenv
import os
import requests
import nicegui

load_dotenv()
API_KEY = str(os.getenv("API_KEY"))
URL = "https://api.freeflightmap.com/v1"
ROOT = os.path.dirname(os.path.abspath(__file__))

def api_request(endpoint):
    response = requests.get(f"{URL}/{endpoint}", headers={"X-API-Key": f"{API_KEY}"})
    response.raise_for_status()
    return response.json()

async def submit_req(input):
    callsign = input.strip().upper()
    submit_button.disable()
    loading_dialog.open()

    try:
        positions = await nicegui.run.io_bound(api_request, "positions")
        aircraft = next(
            (
                plane for plane in positions.get('aircraft', [])
                if (plane.get('callsign') or '').strip().upper() == callsign
            ),
            None
        )

        result_container.clear()
        with result_container:
            if aircraft is None:
                nicegui.ui.label(f'Kein Flugzeug mit Callsign {callsign} gefunden.')
            else:
                nicegui.ui.label(f"Flight Info for {callsign}:").style(
                    "font-size: 20px; font-weight: bold; margin-top: 20px;"
                )
                nicegui.ui.label(f"ICAO24: {aircraft.get('hex')}")
                nicegui.ui.label(f"Aircraft Type: {aircraft.get('type')}")
                nicegui.ui.label(f"Altitude: {aircraft.get('altitude')} ft")
                nicegui.ui.label(f"Speed: {aircraft.get('groundSpeed')} knots")
                nicegui.ui.label(f"Heading: {aircraft.get('track')}°")
                nicegui.ui.label(f"Latitude: {aircraft.get('lat')}")
                nicegui.ui.label(f"Longitude: {aircraft.get('lon')}")
                nicegui.ui.label(f"Debug Info: {aircraft}").style(
                    "font-size: 12px; color: gray;"
                )
    except requests.HTTPError as error:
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
    finally:
        loading_dialog.close()
        submit_button.enable()

nicegui.ui.label("OE! flight tracker").style("font-size: 30px; font-weight: bold; margin-bottom: 20px;")
id_input = nicegui.ui.input(label="Enter FlightID", placeholder="e.g. OE1234")
submit_button = nicegui.ui.button("Get Flight Info")
result_container = nicegui.ui.column()

with nicegui.ui.dialog() as loading_dialog:
    loading_dialog.props("persistent")
    with nicegui.ui.column().classes("items-center justify-center q-pa-lg"):
        nicegui.ui.spinner("dots", size="lg", color="primary")
        nicegui.ui.label("Loading flight info...").style("font-size: 16px")

async def handle_submit():
    await submit_req(id_input.value)

submit_button.on("click", handle_submit)

nicegui.ui.run(port=80, title='OE! flight lookup', favicon=os.path.join(ROOT, "favicon.ico"), dark=True)
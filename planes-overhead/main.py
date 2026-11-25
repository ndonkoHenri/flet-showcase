import asyncio
import http.client
import json
import math
import time
import urllib.request

import flet as ft
import flet_geolocator as ftg
import flet_map as ftm

RADIUS = 40  # nautical miles around the place on the map
POLL_SECONDS = 10  # how often to ask adsb.lol again (it allows 500 requests a day per address)
CITIES = {  # airport code: (city, latitude, longitude)
    "LHR": ("London", 51.4700, -0.4543),
    "JFK": ("New York", 40.6413, -73.7781),
    "LAX": ("Los Angeles", 33.9416, -118.4085),
    "HND": ("Tokyo", 35.5494, 139.7798),
}
ME = "ME"  # the place key for the device's own location
ZOOM, FOCUS_ZOOM, FLY_ZOOM = 9.3, 10.6, 4.0  # a place, a tapped plane, the flight between places
BG, GLASS, LINE = "#070B14", "#0D1422", "#243049"
INK, MUTED, ACCENT = "#F8FAFC", "#94A3B8", "#38BDF8"
LIVE, RED, ORANGE = "#4ADE80", "#F87171", "#FB923C"
# The altitude colors at 0, 10k, 20k, 30k and 40k+ ft.
ALTITUDE_STOPS = ["#F97316", "#FACC15", "#4ADE80", "#22D3EE", "#A78BFA"]
TILES = (  # Esri's dark gray canvas: {} is "Base" (land and water) or "Reference" (place names)
    "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
    "World_Dark_Gray_{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
)
LL = ftm.MapLatitudeLongitude
BOLD, HEAVY = ft.FontWeight.W_800, ft.FontWeight.W_900


def get_flights(latitude: float, longitude: float) -> dict[str, dict]:
    """The airborne planes within RADIUS nm of a point, by their ICAO hex id; blocking.

    Each is adsb.lol's own record: "lat", "lon", "track" (degrees clockwise from north), "gs"
    (ground speed, knots), "alt_baro" (feet), "baro_rate" (feet per minute), "flight" (callsign),
    "t" (aircraft type), "r" (registration), plus "seen_at" from here.
    """
    url = f"https://api.adsb.lol/v2/point/{latitude:.4f}/{longitude:.4f}/{RADIUS}"
    request = urllib.request.Request(url, headers={"User-Agent": "flet-planes-overhead"})
    with urllib.request.urlopen(request, timeout=8) as response:
        answer = json.load(response)
    now = time.monotonic()
    flights = {}
    for a in answer.get("ac", []):
        flying = isinstance(a.get("alt_baro"), (int, float))  # it's "ground" on the ground
        if flying and {"lat", "lon", "gs", "track"} <= a.keys():
            a["seen_at"] = now - a.get("seen_pos", 0)  # time.monotonic() when it was at lat, lon
            flights[a["hex"]] = a
    return flights


def position(flight: dict, at: float) -> tuple[float, float]:
    """Where a plane is at `at` (a time.monotonic() time), flying straight on at its speed."""
    nm = flight["gs"] * (at - flight["seen_at"]) / 3600  # knots = nautical miles an hour
    track = math.radians(flight["track"])
    latitude = flight["lat"] + nm / 60 * math.cos(track)  # 1 nm = 1/60 degree of latitude
    longitude = flight["lon"] + nm / 60 * math.sin(track) / math.cos(math.radians(latitude))
    return latitude, longitude


def altitude_color(feet: float) -> str:
    """Orange near the ground, through yellow, green and cyan, to violet at 40,000 ft and up."""
    along = min(max(feet, 0), 40_000) / 10_000  # 0 to 4, along the five stops
    i = min(int(along), 3)  # between stop i and the next one
    low, high = bytes.fromhex(ALTITUDE_STOPS[i][1:]), bytes.fromhex(ALTITUDE_STOPS[i + 1][1:])
    share = along - i
    return "#" + "".join(f"{round(a + (b - a) * share):02X}" for a, b in zip(low, high))


def to_px(latitude: float, longitude: float, zoom: float) -> tuple[float, float]:
    """Web Mercator: a point's position in pixels on the whole world map at a zoom (256 px tiles)."""
    size = 256 * 2**zoom
    s = math.sin(math.radians(latitude))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * size
    return (longitude + 180) / 360 * size, y


class Plane:
    """A plane on the map: its latest flight data and the controls that draw it."""

    def __init__(self, hex_id: str, flight: dict, on_click: ft.ControlEventHandler[ft.Container]):
        self.hex_id, self.flight = hex_id, flight
        self.new = True  # pops in on its first glide step
        self.ring = ft.Container(  # shows when selected
            width=42,
            height=42,
            border_radius=21,
            border=ft.Border.all(2, INK),
            opacity=0,
            scale=0.6,
            animate_opacity=ft.Animation(200),
            animate_scale=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
        )
        shadow = ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.9, BG))
        self.icon = ft.Icon(ft.Icons.FLIGHT, size=24, shadows=shadow)
        self.body = ft.Container(  # what you tap; grows when selected
            data=hex_id,
            alignment=ft.Alignment.CENTER,
            scale=0,  # pops in
            animate_scale=ft.Animation(380, ft.AnimationCurve.EASE_OUT_BACK),
            animate_opacity=ft.Animation(250),
            on_click=on_click,
            content=ft.Stack([self.ring, self.icon], alignment=ft.Alignment.CENTER),
        )
        # move() puts the marker and its line where the plane is.
        self.marker = ftm.Marker(coordinates=LL(0, 0), width=60, height=60, content=self.body)
        self.line = ftm.PolylineMarker(coordinates=[], stroke_width=2)

    def move(self, now: float):
        """Put the plane where it is now, with its line to where it will be in a minute."""
        here = position(self.flight, now)
        self.marker.coordinates = LL(*here)
        self.line.coordinates = [LL(*here), LL(*position(self.flight, now + 60))]

    def paint(self, selected_id: str | None):
        """Turn it the way it flies, color it by altitude; ring it if selected, dim it if not."""
        selected = self.hex_id == selected_id
        color = altitude_color(self.flight["alt_baro"])
        self.icon.color, self.icon.rotate = color, math.radians(self.flight["track"])
        self.line.color = ft.Colors.with_opacity(0.55, color)
        self.ring.opacity, self.ring.scale = (1, 1) if selected else (0, 0.6)
        self.ring.bgcolor = ft.Colors.with_opacity(0.22, color)
        if not self.new:  # a new plane is still at scale 0, waiting to pop in
            self.body.scale = 1.5 if selected else 1
        self.body.opacity = 0.4 if selected_id and not selected else 1


def caption(text: str) -> ft.Text:
    """A small gray caption in capitals, like ALTITUDE."""
    return ft.Text(text, size=12, weight=BOLD, color=MUTED)


def stat(label: str, *values: ft.Text) -> ft.Column:
    """A caption over a stat's value (and any lines under it), on the plane's card."""
    return ft.Column([caption(label), *values], spacing=0, expand=True)


def stat_value(unit: str = "") -> ft.Text:
    """The big number of a stat, filled in later, with its unit after it."""
    unit_style = ft.TextStyle(size=14, weight=ft.FontWeight.W_700, color=MUTED)
    return ft.Text(size=22, weight=HEAVY, color=INK, spans=[ft.TextSpan(unit, style=unit_style)])


def city_chip(code: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A tappable airport code with its city under it."""
    return ft.Container(
        data=code,
        expand=True,
        height=52,
        border_radius=16,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        on_click=on_click,
        content=ft.Column(
            spacing=0,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(code, size=16, weight=HEAVY),
                ft.Text(CITIES[code][0], size=11, weight=ft.FontWeight.W_600, no_wrap=True),
            ],
        ),
    )


def glass(content: ft.Control, padding: ft.Padding) -> ft.Container:
    """A dark rounded panel over the map."""
    return ft.Container(
        content=content,
        padding=padding,
        bgcolor=GLASS,
        border_radius=24,
        border=ft.Border.all(1, LINE),
        shadow=ft.BoxShadow(blur_radius=20, color="#66000000"),
    )


def pinned(top: bool, content: ft.Control, offset: ft.Offset | None = None) -> ft.Column:
    """A phone-wide panel pinned to the top or bottom of the screen; `offset` moves it, animated."""
    # A Column, not a full-width Container: a Container catches the taps and drags meant for
    # the map beside a phone-wide panel on wide windows.
    return ft.Column(
        left=0,
        right=0,
        top=0 if top else None,
        bottom=None if top else 0,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        offset=offset,
        animate_offset=ft.Animation(380, ft.AnimationCurve.EASE_OUT_CUBIC),
        controls=[
            ft.SafeArea(
                avoid_intrusions_top=top,
                avoid_intrusions_bottom=not top,
                content=ft.Container(
                    content,
                    max_width=440,  # fills a phone, stays phone-shaped on wide windows
                    margin=ft.Margin.only(left=12, top=8, right=12, bottom=12),
                ),
            )
        ],
    )


def header(count: ft.Text, in_air: ft.Text, locate: ft.IconButton, chips: ft.Row) -> ft.Column:
    """The live plane count and the location button, with the city chips under them."""
    dot = ft.Container(width=8, height=8, border_radius=4, bgcolor=LIVE)
    live = ft.Text(
        f"LIVE  ·  every {POLL_SECONDS} s  ·  adsb.lol", size=12, weight=BOLD, color=LIVE
    )
    numbers = ft.Column(
        [ft.Row([dot, live], spacing=6), count, in_air], spacing=0, tight=True, expand=True
    )
    panel = glass(ft.Row([numbers, locate]), ft.Padding.symmetric(horizontal=18, vertical=12))
    return pinned(top=True, content=ft.Column([panel, chips]))


def legend() -> ft.Column:
    """The altitude colors and the credits, at the bottom of the screen."""
    gradient = ft.LinearGradient(colors=ALTITUDE_STOPS)
    bar = ft.Container(expand=True, height=8, border_radius=4, gradient=gradient)
    stops = ("0 ft", "10k", "20k", "30k", "40k ft")
    labels = [ft.Text(t, size=12, weight=ft.FontWeight.W_600, color=MUTED) for t in stops]
    credits = [
        ft.Text("Flights: adsb.lol (ODbL)", size=10, color=MUTED),
        ft.Text("Map: Esri, HERE, Garmin, © OpenStreetMap contributors", size=10, color=MUTED),
    ]
    rows = [
        ft.Row([caption("ALTITUDE"), bar], spacing=10),
        ft.Row(labels, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        *credits,
    ]
    panel = ft.Column(rows, spacing=6, tight=True)
    return pinned(top=False, content=glass(panel, ft.Padding.symmetric(horizontal=16, vertical=10)))


def plane_card(
    badge: ft.Container,
    callsign: ft.Text,
    kind: ft.Text,
    *stats: ft.Column,
    on_close: ft.ControlEventHandler[ft.IconButton],
) -> ft.Column:
    """The tapped plane's card: its callsign, type and stats, hidden below the screen at first."""
    close = ft.IconButton(
        ft.Icons.CLOSE, icon_color=MUTED, tooltip="Back to the whole area", on_click=on_close
    )
    names = ft.Column([callsign, kind], spacing=0, tight=True, expand=True)
    content = ft.Column(
        spacing=12,
        tight=True,
        controls=[
            ft.Row([badge, names, close], spacing=14),
            ft.Divider(height=1, color=LINE),
            ft.Row(list(stats), margin=ft.Margin.only(right=8)),
        ],
    )
    panel = glass(content, ft.Padding.only(left=16, right=8, top=10, bottom=16))
    return pinned(top=False, content=panel, offset=ft.Offset(0, 1.3))


def trip_pill(icon: ft.Icon, text: ft.Text) -> ft.TransparentPointer:
    """The "To London" pill, shown while the map flies there; taps go through it to the map."""
    pill = glass(
        ft.Row([icon, text], spacing=10, tight=True),
        ft.Padding.symmetric(horizontal=20, vertical=12),
    )
    return ft.TransparentPointer(
        opacity=0,
        animate_opacity=ft.Animation(250),
        content=ft.Container(pill, alignment=ft.Alignment.CENTER),
    )


def tile_layers() -> list[ftm.TileLayer]:
    """Esri's dark gray map: land and water, then place names over them."""
    return [
        ftm.TileLayer(
            url_template=TILES.format(layer),
            user_agent_package_name="com.example.planes_overhead",
            max_native_zoom=16,
        )
        for layer in ("Base", "Reference")
    ]


def area_circle(center: ftm.MapLatitudeLongitude) -> ftm.CircleMarker:
    """A faint circle around the RADIUS nm that adsb.lol answers for."""
    return ftm.CircleMarker(
        coordinates=center,
        radius=RADIUS * 1852,  # meters
        use_radius_in_meter=True,
        color=ft.Colors.with_opacity(0.04, ACCENT),
        border_color=ft.Colors.with_opacity(0.35, ACCENT),
        border_stroke_width=1,
    )


async def main(page: ft.Page):
    page.title = "Planes overhead"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed=ACCENT,
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        ),
    )

    gps = ftg.Geolocator(  # a service: kept here so Flet doesn't drop it
        configuration=ftg.GeolocatorConfiguration(time_limit=ft.Duration(seconds=20))
    )
    places = dict(CITIES)  # plus ME once the device says where it is
    planes: dict[str, Plane] = {}  # by ICAO hex id
    _, lat0, lon0 = CITIES["LHR"]
    state = {
        "place": "LHR",
        "selected": None,  # hex id of the tapped plane
        "camera": (lat0, lon0, ZOOM),  # the map's center and zoom, from on_position_change
        "flying": False,  # between places: nothing to ask or tap meanwhile
        "asked_at": 0.0,
        "online": True,
        "closed": False,
    }

    def paint_chips():
        """Fill the chosen city's chip with the accent color, or the location button for ME."""
        for chip in chips.controls:
            on = chip.data == state["place"]
            chip.bgcolor = ACCENT if on else GLASS
            chip.border = ft.Border.all(1, ACCENT if on else LINE)
            code, city = chip.content.controls
            code.color, city.color = (BG, BG) if on else (INK, MUTED)
        on = state["place"] == ME
        locate_button.bgcolor = ACCENT if on else ft.Colors.with_opacity(0.15, ACCENT)
        locate_button.icon_color = BG if on else ACCENT

    def count_in_view(now: float):
        """Count the planes inside the map's window right now."""
        latitude, longitude, zoom = state["camera"]
        cx, cy = to_px(latitude, longitude, zoom)
        half_width, half_height = (page.width or 400) / 2, (page.height or 800) / 2
        n = 0
        for plane in planes.values():
            x, y = to_px(*position(plane.flight, now), zoom)
            n += abs(x - cx) <= half_width and abs(y - cy) <= half_height
        count.value = str(n)
        count_unit.text = " plane in view" if n == 1 else " planes in view"

    def show(flights: dict[str, dict]):
        """Put a new answer on the map: move known planes, add new ones, drop those that left."""
        now = time.monotonic()
        for hex_id, flight in flights.items():
            if hex_id in planes:
                planes[hex_id].flight = flight
            else:
                planes[hex_id] = Plane(hex_id, flight, handle_plane_click)
        for hex_id in planes.keys() - flights.keys():
            del planes[hex_id]
        if state["selected"] not in planes:  # it landed or flew out of range
            close_card()
        for plane in planes.values():
            plane.move(now)
            plane.paint(state["selected"])
        aircraft.markers = [plane.marker for plane in planes.values()]
        lines.polylines = [plane.line for plane in planes.values()]
        count_in_view(now)
        in_air.value = f"of {len(flights)} within {RADIUS} nm of {places[state['place']][0]}"
        in_air.color = MUTED
        fill_card()
        page.update()

    async def fetch(code: str) -> dict[str, dict] | None:
        """The planes around a place, from adsb.lol; None (and a message) when there's no answer."""
        state["asked_at"] = time.monotonic()
        try:
            return await asyncio.to_thread(get_flights, *places[code][1:])
        except (OSError, ValueError, http.client.HTTPException):
            in_air.value, in_air.color = "Can't reach adsb.lol right now. Retrying...", RED
            page.update()
            return None

    async def glide():
        """Four times a second: every plane a little further along its track; new planes pop in."""
        while not state["closed"]:
            await asyncio.sleep(0.25)
            if not state["online"] or not page.app_visible:  # nobody is looking
                continue
            now = time.monotonic()
            for plane in planes.values():
                plane.move(now)
                if plane.new:
                    plane.new = False
                    plane.paint(state["selected"])
            if not state["flying"]:  # keeps "--" while asking for a new place
                count_in_view(now)
            page.update()

    async def poll():
        """Ask adsb.lol for the place's planes every POLL_SECONDS, while someone is looking."""
        while not state["closed"]:
            due = time.monotonic() - state["asked_at"] >= POLL_SECONDS
            looking = state["online"] and page.app_visible  # saves the day's requests
            if due and looking and not state["flying"]:
                code = state["place"]
                flights = await fetch(code)
                if flights is not None and code == state["place"] and not state["flying"]:
                    show(flights)
            await asyncio.sleep(1)

    async def go_to(code: str):
        """Fly the map to a place and show its planes."""
        name, latitude, longitude = places[code]
        x0, y0 = to_px(*state["camera"][:2], 0)
        x1, y1 = to_px(latitude, longitude, 0)
        state.update(place=code, flying=True)
        close_card()
        planes.clear()
        aircraft.markers, lines.polylines = [], []
        area.coordinates = LL(latitude, longitude)
        count.value, count_unit.text = "--", " planes in view"
        in_air.value, in_air.color = "Asking adsb.lol...", MUTED
        paint_chips()
        trip_icon.rotate = math.atan2(x1 - x0, y0 - y1)  # the icon points up: turn it our way
        trip_text.value = "Near you" if code == ME else f"To {name}"
        trip.opacity = 1
        page.update()
        answer = asyncio.create_task(fetch(code))  # ask while flying
        ease_in, ease_out = ft.AnimationCurve.EASE_IN, ft.AnimationCurve.EASE_OUT
        await the_map.zoom_to(FLY_ZOOM, animation_duration=600, animation_curve=ease_in)
        await the_map.move_to(LL(latitude, longitude), zoom=FLY_ZOOM, animation_duration=900)
        await the_map.zoom_to(ZOOM, animation_duration=900, animation_curve=ease_out)
        flights = await answer
        state["flying"], trip.opacity = False, 0
        page.update()
        if flights is not None and code == state["place"]:
            show(flights)

    async def back_to_place():
        """Close the card and ease back out to the whole place."""
        close_card()
        page.update()
        _, latitude, longitude = places[state["place"]]
        await the_map.move_to(LL(latitude, longitude), zoom=ZOOM, animation_duration=900)

    async def handle_chip_click(e: ft.Event[ft.Container]):
        if state["flying"]:
            return
        if e.control.data == state["place"]:  # tapped again: back to the whole area
            await back_to_place()
        else:
            await go_to(e.control.data)

    async def handle_locate_click(e: ft.Event[ft.IconButton]):
        if state["flying"]:
            return
        e.control.icon, e.control.disabled = ft.Icons.LOCATION_SEARCHING, True
        page.update()
        where = None
        try:
            await gps.request_permission()  # asks once; get_current_position() says if refused
            where = await gps.get_current_position()
        except RuntimeError as error:  # location is off or not allowed, or no answer in 20 s
            page.show_dialog(ft.SnackBar(ft.Text(f"Can't get your location. {error}")))
        e.control.icon, e.control.disabled = ft.Icons.MY_LOCATION, False
        page.update()
        if where and not state["flying"]:  # unless a city was picked meanwhile
            places[ME] = ("you", where.latitude, where.longitude)
            await go_to(ME)

    def close_card():
        """Hide the plane's card and undim the other planes."""
        state["selected"] = None
        card.offset = ft.Offset(0, 1.3)
        for plane in planes.values():
            plane.paint(None)

    def fill_card():
        """Show the selected plane's latest numbers on its card."""
        if (plane := planes.get(state["selected"])) is None:
            return
        flight = plane.flight
        # No callsign (small planes often send none): show the registration instead.
        callsign.value = (flight.get("flight") or "").strip() or flight.get("r") or flight["hex"]
        registration = flight.get("r") if flight.get("r") != callsign.value else None
        kind.value = "  ·  ".join(x for x in (flight.get("t"), registration) if x) or "Unknown type"
        color = altitude_color(flight["alt_baro"])
        card_icon.color, card_icon.rotate = color, math.radians(flight["track"])
        badge.bgcolor = ft.Colors.with_opacity(0.16, color)
        altitude.value, speed.value = f"{flight['alt_baro']:,.0f}", f"{flight['gs']:.0f}"
        heading.value = f"{flight['track']:.0f}°"
        climb_rate = flight.get("baro_rate") or 0
        if climb_rate > 300:
            climb.value, climb.color = "Climbing", LIVE
        elif climb_rate < -300:
            climb.value, climb.color = "Descending", ORANGE
        else:
            climb.value, climb.color = "Level", MUTED

    async def handle_plane_click(e: ft.Event[ft.Container]):
        hex_id = e.control.data
        if hex_id not in planes or state["flying"]:
            return
        state["selected"] = hex_id
        for plane in planes.values():
            plane.paint(hex_id)
        fill_card()
        card.offset = ft.Offset(0, 0)
        page.update()
        await the_map.move_to(  # to where the plane will be when the move ends
            LL(*position(planes[hex_id].flight, time.monotonic() + 1.2)),
            zoom=max(FOCUS_ZOOM, state["camera"][2]),
            animation_duration=1200,
        )

    def handle_map_move(e: ftm.MapPositionChangeEvent):
        state["camera"] = (e.camera.center.latitude, e.camera.center.longitude, e.camera.zoom)

    unit_style = ft.TextStyle(size=17, weight=ft.FontWeight.W_700, color=MUTED)
    flags = ftm.InteractionFlag  # no rotation: "in view" is then a plain rectangle
    page.add(
        ft.Stack(
            expand=True,
            fit=ft.StackFit.EXPAND,  # the map fills the screen, under the panels
            controls=[
                the_map := ftm.Map(
                    initial_center=LL(lat0, lon0),
                    initial_zoom=ZOOM,
                    bgcolor="#1B1B1F",
                    animation_curve=ft.AnimationCurve.EASE_IN_OUT,  # for move_to()
                    interaction_configuration=ftm.InteractionConfiguration(
                        flags=flags.DRAG | flags.PINCH_ZOOM | flags.SCROLL_WHEEL_ZOOM
                    ),
                    on_position_change=handle_map_move,
                    on_tap=close_card,
                    layers=[
                        *tile_layers(),
                        ftm.CircleLayer([area := area_circle(LL(lat0, lon0))]),
                        lines := ftm.PolylineLayer(polylines=[]),
                        aircraft := ftm.MarkerLayer(markers=[]),
                    ],
                ),
                header(
                    count := ft.Text(
                        "--",
                        size=34,
                        weight=HEAVY,
                        color=INK,
                        spans=[count_unit := ft.TextSpan(" planes in view", style=unit_style)],
                    ),
                    in_air := ft.Text("Asking adsb.lol...", size=14, color=MUTED, max_lines=2),
                    locate_button := ft.IconButton(
                        ft.Icons.MY_LOCATION, tooltip="Planes near me", on_click=handle_locate_click
                    ),
                    chips := ft.Row(
                        [city_chip(code, handle_chip_click) for code in CITIES], spacing=8
                    ),
                ),
                legend(),
                card := plane_card(
                    badge := ft.Container(
                        width=56,
                        height=56,
                        border_radius=18,
                        alignment=ft.Alignment.CENTER,
                        content=(card_icon := ft.Icon(ft.Icons.FLIGHT, size=30)),
                    ),
                    callsign := ft.Text(size=26, weight=HEAVY, color=INK),
                    kind := ft.Text(size=15, color=MUTED),
                    stat(
                        "ALTITUDE",
                        altitude := stat_value(" ft"),
                        climb := ft.Text(size=13, weight=BOLD),
                    ),
                    stat("SPEED", speed := stat_value(" kt")),
                    stat("HEADING", heading := stat_value()),
                    on_close=back_to_place,
                ),
                trip := trip_pill(
                    trip_icon := ft.Icon(ft.Icons.FLIGHT, size=24, color=ACCENT),
                    trip_text := ft.Text(size=20, weight=BOLD, color=INK),
                ),
            ],
        )
    )
    paint_chips()
    page.update()

    # The loops outlive a closed browser tab, so pause them while the user is away
    # and stop them when the session ends.
    page.on_disconnect = lambda: state.update(online=False)
    page.on_connect = lambda: state.update(online=True)
    page.on_close = lambda: state.update(closed=True)
    page.run_task(glide)
    page.run_task(poll)  # asks for London's planes at once


if __name__ == "__main__":
    ft.run(main)

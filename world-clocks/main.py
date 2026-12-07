import asyncio
import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import flet as ft
import flet.canvas as cv

BG, INK, MUTED, ACCENT, SECOND = "#ECEFF6", "#0F172A", "#64748B", "#6366F1", "#F97316"
FPS = 30
DAY_MINUTES = 24 * 60
FEWEST, MOST = 2, 6  # how many clocks can be on screen


@dataclass(frozen=True)
class City:
    name: str
    zone: ZoneInfo


# Well-known cities, west to east. zoneinfo knows each zone's offset and daylight saving rules.
CITIES = [
    City(name, ZoneInfo(zone))
    for name, zone in [
        ("Honolulu", "Pacific/Honolulu"),
        ("Los Angeles", "America/Los_Angeles"),
        ("Mexico City", "America/Mexico_City"),
        ("New York", "America/New_York"),
        ("São Paulo", "America/Sao_Paulo"),
        ("London", "Europe/London"),
        ("Douala", "Africa/Douala"),
        ("Berlin", "Europe/Berlin"),
        ("Cairo", "Africa/Cairo"),
        ("Nairobi", "Africa/Nairobi"),
        ("Moscow", "Europe/Moscow"),
        ("Dubai", "Asia/Dubai"),
        ("Mumbai", "Asia/Kolkata"),
        ("Kathmandu", "Asia/Kathmandu"),
        ("Bangkok", "Asia/Bangkok"),
        ("Singapore", "Asia/Singapore"),
        ("Beijing", "Asia/Shanghai"),
        ("Tokyo", "Asia/Tokyo"),
        ("Sydney", "Australia/Sydney"),
        ("Auckland", "Pacific/Auckland"),
    ]
]
FIRST_CITIES = ["Douala", "Berlin", "New York", "Tokyo"]
FIRST_REFERENCE = "Berlin"
HOURS = [0, 6, 12, 18, 24]  # labeled under the time slider


# A clock card's colors as (at night, by day): dawn and dusk mix the two.
CARD_TOP, CARD_BOTTOM = ("#24305A", "#FFFFFF"), ("#0C132B", "#F4F6FB")
BORDER, FACE, RIM = ("#2B375F", "#E3E8F1"), ("#18224A", "#FFFFFF"), ("#33416C", "#E2E8F0")
TICK, DOT = ("#D5DCEA", "#334155"), ("#4F5E86", "#B6C0CF")
TEXT, SOFT_TEXT = ("#F1F5F9", "#0F172A"), ("#A3AECB", "#64748B")


def mix(a: str, b: str, k: float) -> str:
    """The color k of the way from a to b (#RRGGBB)."""
    ca, cb = int(a[1:], 16), int(b[1:], 16)
    parts = [
        round(((ca >> s) & 255) + (((cb >> s) & 255) - ((ca >> s) & 255)) * k) for s in (16, 8, 0)
    ]
    return "#{:02X}{:02X}{:02X}".format(*parts)


def shade(colors: tuple[str, str], light: float) -> str:
    """A card color for a daylight value: its night color at 0, its day color at 1."""
    return mix(*colors, light)


def daylight(local: datetime) -> float:
    """1 by day, 0 at night, with a soft dawn (6-7) and dusk (19-20)."""
    hour = local.hour + local.minute / 60 + local.second / 3600

    def ramp(x: float) -> float:
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)

    return ramp(hour - 6) * ramp(20 - hour)


# The 60 marks around a face as unit vectors, clockwise from 12.
MARKS = [(math.sin(i * math.pi / 30), -math.cos(i * math.pi / 30)) for i in range(60)]
STARS = [(-0.42, -0.38), (-0.2, -0.56), (0.3, -0.5), (0.46, -0.24), (-0.5, 0.12), (0.52, 0.2)]


def face_shapes(w: float, h: float, light: float) -> list[cv.Shape]:
    """The still part of a clock: face, rim, ticks, minute dots, the sun by day, moon and stars by night."""
    face = shade(FACE, light)
    cx, cy, r = w / 2, h / 2, min(w, h) / 2 - 6
    ticks, quarters = [], []
    for i in range(0, 60, 5):
        ux, uy = MARKS[i]
        inner = 0.72 if i % 15 == 0 else 0.78
        (quarters if i % 15 == 0 else ticks).extend(
            [
                cv.Path.MoveTo(cx + ux * r * inner, cy + uy * r * inner),
                cv.Path.LineTo(cx + ux * r * 0.88, cy + uy * r * 0.88),
            ]
        )
    dots = [(cx + ux * r * 0.88, cy + uy * r * 0.88) for i, (ux, uy) in enumerate(MARKS) if i % 5]
    sx, sy, sr = cx, cy + 0.4 * r, 0.1 * r  # the sun or moon, under the center

    def stroke(color: str, width: float) -> ft.Paint:
        return ft.Paint(
            color=color,
            style=ft.PaintingStyle.STROKE,
            stroke_width=width,
            stroke_cap=ft.StrokeCap.ROUND,
        )

    return [
        cv.Shadow(
            [cv.Path.Oval(cx - r, cy - r, 2 * r, 2 * r)],
            color=ft.Colors.with_opacity(0.35, "#0B1226"),
            elevation=6,
        ),
        cv.Circle(cx, cy, r, paint=ft.Paint(color=face)),
        cv.Circle(cx, cy, r * 0.98, paint=stroke(shade(RIM, light), 0.04 * r)),
        cv.Points(
            dots,
            point_mode=cv.PointMode.POINTS,
            paint=stroke(shade(DOT, light), max(1.5, 0.022 * r)),
        ),
        cv.Path(ticks, paint=stroke(shade(TICK, light), max(1.5, 0.025 * r))),
        cv.Path(quarters, paint=stroke(shade(TICK, light), max(2.5, 0.045 * r))),
        cv.Points(
            [(cx + x * r, cy + y * r) for x, y in STARS],
            point_mode=cv.PointMode.POINTS,
            paint=stroke(ft.Colors.with_opacity(0.85 * (1 - light), "#FFFFFF"), max(1.8, 0.03 * r)),
        ),
        # The moon: a light disc with a face-colored disc over one side, a crescent.
        cv.Circle(sx, sy, sr, paint=ft.Paint(color=ft.Colors.with_opacity(1 - light, "#F1E9C9"))),
        cv.Circle(sx + 0.45 * sr, sy - 0.3 * sr, sr * 0.88, paint=ft.Paint(color=face)),
        # The sun: a soft glow and a disc, both fading out at dusk.
        cv.Circle(
            sx, sy, sr * 1.8, paint=ft.Paint(color=ft.Colors.with_opacity(0.3 * light, "#FDBA3B"))
        ),
        cv.Circle(sx, sy, sr, paint=ft.Paint(color=ft.Colors.with_opacity(light, "#FBBF24"))),
    ]


def hand_shapes(w: float, h: float, local: datetime, light: float) -> list[cv.Shape]:
    """The moving part: hour, minute and second hands for one local time."""
    cx, cy, r = w / 2, h / 2, min(w, h) / 2 - 6
    color = shade(TEXT, light)
    seconds = local.second + local.microsecond / 1e6
    minutes = local.minute + seconds / 60
    hours = local.hour % 12 + minutes / 60

    def hand(turns: float, length: float, tail: float, width: float, hand_color: str) -> cv.Line:
        ux, uy = math.sin(turns * 2 * math.pi), -math.cos(turns * 2 * math.pi)
        return cv.Line(
            cx - ux * tail * r,
            cy - uy * tail * r,
            cx + ux * length * r,
            cy + uy * length * r,
            paint=ft.Paint(color=hand_color, stroke_width=width, stroke_cap=ft.StrokeCap.ROUND),
        )

    return [
        hand(hours / 12, 0.5, 0.08, max(3.5, 0.075 * r), color),
        hand(minutes / 60, 0.76, 0.1, max(2.5, 0.05 * r), color),
        hand(seconds / 60, 0.84, 0.2, max(1.4, 0.018 * r), SECOND),
        cv.Circle(cx, cy, max(3.5, 0.055 * r), paint=ft.Paint(color=SECOND)),
        cv.Circle(cx, cy, max(1.4, 0.02 * r), paint=ft.Paint(color=shade(FACE, light))),
    ]


def clock_text(local: datetime, hour24: bool) -> str:
    """17:05 on a 24-hour clock, 5:05 PM on a 12-hour one."""
    if hour24:
        return f"{local.hour}:{local.minute:02d}"
    return f"{(local.hour - 1) % 12 + 1}:{local.minute:02d} {'AM' if local.hour < 12 else 'PM'}"


def hour_text(hour: int, hour24: bool) -> str:
    """A label under the slider: 18:00, or 6 PM."""
    if hour24:
        return f"{hour}:00"
    return f"{(hour - 1) % 12 + 1} {'AM' if hour % 24 < 12 else 'PM'}"


def offset_text(local: datetime, ref: datetime) -> str:
    """How far a city is ahead of or behind the reference: +7 h, −5.5 h."""
    hours = (local.utcoffset() - ref.utcoffset()).total_seconds() / 3600
    if hours == 0:
        return "Same time"
    return f"{'+' if hours > 0 else '−'}{abs(hours):g} h"


def day_text(local: datetime, ref: datetime) -> str:
    """Whether the city is already on the next day, or still on the last one."""
    return {1: "Tomorrow", -1: "Yesterday"}.get((local.date() - ref.date()).days, "Today")


def hour_mark(hour: int) -> ft.Container:
    """A label under the slider, placed at its hour of the day."""
    return ft.Container(
        left=12,
        right=12,
        top=0,
        bottom=0,
        data=hour,
        alignment=ft.Alignment(-1 + hour / 12, 0),
        content=ft.Text(hour_text(hour, True), size=12, weight=ft.FontWeight.W_600, color=MUTED),
    )


def slider_track(slider: ft.Slider) -> ft.Stack:
    """The time slider over a track that shows the day: night, dawn, day, dusk, night."""
    night, day = CARD_BOTTOM[0], "#FFE7A3"
    return ft.Stack(
        height=44,
        controls=[
            ft.Container(
                left=12,
                right=12,
                top=17,
                height=10,
                border_radius=5,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.CENTER_LEFT,
                    end=ft.Alignment.CENTER_RIGHT,
                    colors=[night, night, day, day, night, night],
                    stops=[0, 6 / 24, 7 / 24, 19 / 24, 20 / 24, 1],
                ),
            ),
            ft.Container(left=0, right=0, top=0, bottom=0, content=slider),
        ],
    )


def screen(phone: bool, *controls: ft.Control) -> ft.SafeArea:
    """The app's column: the whole screen on a phone, phone-shaped and centered on wide windows."""
    return ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            width=None if phone else 440,
            padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
            content=ft.Column(
                expand=True,
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=list(controls),
            ),
        ),
    )


class Clock:
    """One city's card: a face Canvas under a hands Canvas, its name, time and offset."""

    def __init__(self, city: City, on_pick: Callable[["Clock"], None]):
        self.city = city
        self.size: tuple[float, float] | None = None  # the Canvas reports it once laid out
        self.light: float | None = None  # the daylight the face was last drawn for
        self.face = cv.Canvas(expand=True)
        self.hands = cv.Canvas(expand=True, on_resize=self.handle_resize)
        self.name = ft.Text(
            city.name,
            size=16,
            weight=ft.FontWeight.W_800,
            expand=True,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.time = ft.Text(size=16, weight=ft.FontWeight.W_800)
        self.offset = ft.Text(size=13, weight=ft.FontWeight.W_700, expand=True, no_wrap=True)
        self.day = ft.Text(size=13, weight=ft.FontWeight.W_600, no_wrap=True)
        self.card = ft.Container(
            expand=True,
            border_radius=24,
            padding=ft.Padding.only(left=10, right=10, top=8, bottom=10),
            on_click=lambda: on_pick(self),
            content=ft.Column(
                spacing=2,
                controls=[
                    ft.Stack(expand=True, controls=[self.face, self.hands]),
                    ft.Row(spacing=4, controls=[self.name, self.time]),
                    ft.Row(spacing=4, controls=[self.offset, self.day]),
                ],
            ),
        )

    def handle_resize(self, e: cv.CanvasResizeEvent):
        """Remember the Canvas size and ask for a fresh face."""
        self.size, self.light = (e.width, e.height), None  # None: redraw the face at the new size

    def draw(self, local: datetime, is_reference: bool):
        """Move the hands to this local time; redraw the face only when its daylight changed."""
        light = round(daylight(local), 2)
        if light != self.light:
            self.light = light
            self.face.shapes = face_shapes(*self.size, light)
            self.paint(is_reference)
        self.hands.shapes = hand_shapes(*self.size, local, light)

    def paint(self, is_reference: bool):
        """Color the card for its daylight, with an accent border on the reference."""
        if self.light is None:
            return  # not drawn yet: draw() paints it
        light = self.light
        self.card.gradient = ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,
            colors=[shade(CARD_TOP, light), shade(CARD_BOTTOM, light)],
        )
        self.card.border = ft.Border.all(2.5, ACCENT if is_reference else shade(BORDER, light))
        self.name.color = self.time.color = shade(TEXT, light)
        self.day.color = shade(SOFT_TEXT, light)
        # A lighter indigo on a night card.
        self.offset.color = mix("#A5B4FC", ACCENT, light) if is_reference else self.day.color


async def main(page: ft.Page):
    page.title = "World clocks"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    phone = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    loop = asyncio.get_running_loop()

    # One shared moment: now + offset (seconds). Every clock derives its time from it.
    state = {
        "offset": 0.0,
        "live": True,  # following the real time
        "back": None,  # (offset, started) while easing back to the real time
        "day": None,  # midnight of the reference city's day: the slider's 0
        "hour24": True,
        "minute": None,  # the minute the texts show
        "online": True,  # False while a web visitor's tab is away
        "closed": False,
    }
    clocks: list[Clock] = []  # on screen, in the order they were added

    def moment() -> float:
        """The shared moment as a Unix timestamp: now, moved by the slider's offset."""
        return time.time() + state["offset"]

    def local(city: City, ts: float) -> datetime:
        """The city's local date and time at this timestamp (daylight saving included)."""
        return datetime.fromtimestamp(ts, city.zone)

    def start_of_day(city: City, ts: float) -> datetime:
        """Midnight at the start of the city's local day."""
        return local(city, ts).replace(hour=0, minute=0, second=0, microsecond=0)

    def minutes_into_day(city: City, ts: float) -> float:
        """How many minutes of the city's local day have passed."""
        here = local(city, ts)
        return here.hour * 60 + here.minute + here.second / 60

    def show_texts(ts: float):
        """Every card's time and offset, the reference's time and the sentence under the slider."""
        reference, hour24 = state["reference"], state["hour24"]
        ref_local = local(reference.city, ts)
        for clock in clocks:
            here = local(clock.city, ts)
            clock.time.value = clock_text(here, hour24)
            clock.offset.value = "Reference" if clock is reference else offset_text(here, ref_local)
            clock.day.value = "" if clock is reference else day_text(here, ref_local)
        # The sentence names the city furthest from the reference in time.
        other = max(
            (c for c in clocks if c is not reference),
            key=lambda c: abs(local(c.city, ts).utcoffset() - ref_local.utcoffset()),
        )
        there = local(other.city, ts)
        when = {1: ", the next day", -1: ", the day before"}.get(
            (there.date() - ref_local.date()).days, ""
        )
        bold = ft.TextStyle(weight=ft.FontWeight.W_900, color=ACCENT)
        sentence.spans = [
            ft.TextSpan(clock_text(ref_local, hour24), style=bold),
            ft.TextSpan(f" in {reference.city.name} is "),
            ft.TextSpan(clock_text(there, hour24), style=bold),
            ft.TextSpan(f" in {other.city.name}{when}"),
        ]
        ref_label.value = f"Time in {reference.city.name}"
        ref_day.value = ref_local.strftime("%a")
        ref_time.value = clock_text(ref_local, hour24)

    def make_reference(clock: Clock):
        """The slider now spans this clock's day, its thumb at the clock's time."""
        old, ts = state.get("reference"), moment()
        state["reference"], state["day"] = clock, start_of_day(clock.city, ts)
        time_slider.value = minutes_into_day(clock.city, ts)
        if old is not None:
            old.paint(False)
        clock.paint(True)

    def handle_pick(clock: Clock):
        """A tapped clock becomes the reference."""
        if clock is not state["reference"]:
            make_reference(clock)
            show_texts(moment())
            page.update()

    def show_clocks():
        """Two cards a row (an odd one keeps its half width), the chips and the texts."""
        cards = [clock.card for clock in clocks]
        if len(cards) % 2:
            cards.append(ft.Container(expand=True))
        grid.controls = [
            ft.Row(
                expand=True,
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=cards[i : i + 2],
            )
            for i in range(0, len(cards), 2)
        ]
        subtitle.value = f"{len(clocks)} cities, one moment"
        shown = {clock.city for clock in clocks}
        for chip in city_chips.controls:
            chip.selected = chip.data in shown
            # Keep between FEWEST and MOST clocks on screen.
            chip.disabled = len(shown) <= FEWEST if chip.selected else len(shown) >= MOST
        show_texts(moment())
        page.update()

    def handle_city_select(e: ft.Event[ft.Chip]):
        """Add the city's clock, or remove it (the next one becomes the reference if needed)."""
        city = e.control.data
        clock = next((c for c in clocks if c.city == city), None)
        if clock is None:
            clocks.append(Clock(city, handle_pick))
        else:
            clocks.remove(clock)
            if clock is state["reference"]:
                make_reference(clocks[0])
        show_clocks()

    def handle_time(e: ft.Event[ft.Slider]):
        """The slider sets the reference city's time of day: the shared moment moves, every clock follows."""
        target = state["day"] + timedelta(minutes=round(e.control.value))
        state["offset"] = target.timestamp() - time.time()
        state["live"], state["back"] = False, None
        paint_pill()

    def handle_hours_change(e: ft.Event[ft.SegmentedButton]):
        state["hour24"] = e.control.selected == ["24"]
        for mark in hour_marks:
            mark.content.value = hour_text(mark.data, state["hour24"])
        show_texts(moment())
        page.update()

    def paint_pill():
        """The pill reads "Live" while the clocks follow the real time, else "Now"."""
        live = state["live"] and state["back"] is None
        pill.bgcolor = "#DCFCE7" if live else ACCENT
        pill_icon.icon = ft.Icons.CIRCLE if live else ft.Icons.UPDATE_ROUNDED
        pill_icon.size, pill_icon.color = (10, "#22C55E") if live else (18, ft.Colors.WHITE)
        pill_text.value, pill_text.color = ("Live", "#15803D") if live else ("Now", ft.Colors.WHITE)

    def back_to_now():
        """Back to the real time: the offset eases to zero, so every hand sweeps home."""
        if not state["live"]:
            state["back"] = (state["offset"], loop.time())
            paint_pill()
            page.update()

    def draw_frame():
        """The shared moment -> every clock, the slider's thumb and (each minute) the texts."""
        now = loop.time()
        if state["back"] is not None:  # easing back to the real time over 1 s
            start_offset, started = state["back"]
            f = min(1.0, now - started)
            state["offset"] = start_offset * (1 - f * f * f * (f * (6 * f - 15) + 10))
            if f >= 1:
                state["offset"], state["back"], state["live"] = 0.0, None, True
                paint_pill()
        ts = moment()
        reference = state["reference"]
        if state["live"]:
            state["day"] = start_of_day(reference.city, ts)  # live past midnight: the next day
        for clock in clocks:
            if clock.size is not None:
                clock.draw(local(clock.city, ts), clock is reference)
        if state["live"] or state["back"] is not None:
            time_slider.value = minutes_into_day(reference.city, ts)
        if int(ts // 60) != state["minute"]:
            state["minute"] = int(ts // 60)
            show_texts(ts)
        page.update()

    async def run_frames():
        """About 30 frames a second while someone is looking; stops when the session ends."""
        next_frame = loop.time()
        while not state["closed"]:
            if state["online"]:
                draw_frame()
            next_frame = max(next_frame + 1 / FPS, loop.time() - 0.05)
            await asyncio.sleep(max(0.004, next_frame - loop.time()))

    cities_sheet = ft.BottomSheet(
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, top=20, bottom=28),
            content=ft.Column(
                tight=True,
                spacing=12,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Text("Cities", size=22, weight=ft.FontWeight.W_900, color=INK),
                    ft.Text(f"Show {FEWEST} to {MOST} clocks.", size=15, color=MUTED),
                    city_chips := ft.Row(
                        wrap=True,
                        spacing=8,
                        run_spacing=8,
                        controls=[
                            ft.Chip(label=city.name, data=city, on_select=handle_city_select)
                            for city in CITIES
                        ],
                    ),
                ],
            ),
        )
    )

    page.add(
        screen(
            phone,
            ft.Row(
                spacing=10,
                controls=[
                    ft.Column(
                        spacing=0,
                        expand=True,
                        controls=[
                            ft.Text("World clocks", size=28, weight=ft.FontWeight.W_900, color=INK),
                            subtitle := ft.Text(size=15, color=MUTED),
                        ],
                    ),
                    pill := ft.Container(
                        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        border_radius=20,
                        animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
                        on_click=back_to_now,
                        content=ft.Row(
                            spacing=6,
                            tight=True,
                            controls=[
                                pill_icon := ft.Icon(ft.Icons.CIRCLE),
                                pill_text := ft.Text(size=14, weight=ft.FontWeight.W_800),
                            ],
                        ),
                    ),
                ],
            ),
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.FilledTonalButton(
                        "Cities",
                        icon=ft.Icons.ADD_LOCATION_ALT_ROUNDED,
                        on_click=lambda: page.show_dialog(cities_sheet),
                    ),
                    ft.SegmentedButton(
                        show_selected_icon=False,
                        selected=["24"],
                        on_change=handle_hours_change,
                        segments=[
                            ft.Segment(value="12", label="12 h"),
                            ft.Segment(value="24", label="24 h"),
                        ],
                    ),
                ],
            ),
            grid := ft.Column(expand=True, spacing=10),
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                border_radius=24,
                border=ft.Border.all(1, "#E3E8F1"),
                padding=ft.Padding.only(left=14, right=14, top=12, bottom=12),
                content=ft.Column(
                    spacing=2,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.TRAVEL_EXPLORE_ROUNDED, size=20, color=ACCENT),
                                ref_label := ft.Text(
                                    size=15,
                                    weight=ft.FontWeight.W_700,
                                    color=INK,
                                    expand=True,
                                    no_wrap=True,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ref_day := ft.Text(
                                    size=15, weight=ft.FontWeight.W_700, color=MUTED
                                ),
                                ref_time := ft.Text(size=28, weight=ft.FontWeight.W_900, color=INK),
                            ],
                        ),
                        slider_track(
                            time_slider := ft.Slider(
                                min=0,
                                max=DAY_MINUTES,
                                on_change=handle_time,
                                padding=ft.Padding.symmetric(horizontal=12),
                                active_color=ft.Colors.TRANSPARENT,
                                inactive_color=ft.Colors.TRANSPARENT,
                                thumb_color=ACCENT,
                                overlay_color=ft.Colors.with_opacity(0.12, ACCENT),
                            )
                        ),
                        ft.Stack(height=16, controls=(hour_marks := [hour_mark(h) for h in HOURS])),
                        ft.Container(
                            height=52,
                            alignment=ft.Alignment.CENTER_LEFT,
                            padding=ft.Padding.only(top=6),
                            content=(sentence := ft.Text(size=16, color=INK, max_lines=2)),
                        ),
                    ],
                ),
            ),
        )
    )
    clocks.extend(Clock(c, handle_pick) for name in FIRST_CITIES for c in CITIES if c.name == name)
    make_reference(next(c for c in clocks if c.city.name == FIRST_REFERENCE))
    paint_pill()
    show_clocks()

    # The loop outlives a closed browser tab: pause it while the visitor is away, stop it at the end.
    page.on_disconnect = lambda: state.update(online=False)
    page.on_connect = lambda: state.update(online=True)
    page.on_close = lambda: state.update(closed=True)
    page.run_task(run_frames)


if __name__ == "__main__":
    ft.run(main)

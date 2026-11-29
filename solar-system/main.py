import asyncio
import math
import random
from datetime import date, datetime, timedelta

import flet as ft
import flet.canvas as cv

BG, PANEL, LINE, INK, MUTED, GOLD = "#05060C", "#0E111C", "#1B2033", "#F8FAFC", "#8A93A8", "#FFC857"
J2000 = datetime(2000, 1, 1, 12)  # the date astronomers measure planet positions from
YEAR_DAYS = 365.25
FIRST, LAST = 1900, 2200  # the slider's years
SPEEDS = {"3 mo/s": 0.25, "1 yr/s": 1.0, "5 yr/s": 5.0}  # years per second
FPS = 30
TRAIL_SECONDS, TRAIL_PIECES = 0.3, 8  # each trail covers the last 0.3 s, in 8 fading pieces

# name, distance from the Sun (AU), orbital period (years), mean longitude at J2000 (degrees),
# dot radius, color
PLANETS = [
    ("Mercury", 0.387, 0.2408, 252.25, 3.2, "#C9C1B6"),
    ("Venus", 0.723, 0.6152, 181.98, 4.6, "#F4D9A0"),
    ("Earth", 1.000, 1.0000, 100.46, 4.8, "#4FA3FF"),
    ("Mars", 1.524, 1.8808, 355.45, 3.9, "#FF6B4A"),
    ("Jupiter", 5.203, 11.862, 34.40, 8.6, "#E8B27D"),
    ("Saturn", 9.537, 29.457, 49.94, 7.4, "#F1D58A"),
    ("Uranus", 19.19, 84.011, 313.23, 5.8, "#7FE0E6"),
    ("Neptune", 30.07, 164.79, 304.88, 5.8, "#6F8BFF"),
]
LABELED = {"Jupiter", "Saturn", "Uranus", "Neptune"}  # the outer ones move slowly enough to read


def years_since_j2000(day: date) -> float:
    """How many years `day` is after J2000 (negative before it)."""
    return (datetime(day.year, day.month, day.day) - J2000).total_seconds() / 86400 / YEAR_DAYS


def calendar_date(years: float) -> datetime:
    """The date `years` after J2000."""
    return J2000 + timedelta(days=years * YEAR_DAYS)


def orbit_radius(au: float, inner: float, outer: float) -> float:
    """Log-scaled distance: Mercury at `inner` px, Neptune at `outer` px."""
    lo, hi = math.log(PLANETS[0][1]), math.log(PLANETS[-1][1])
    return inner + (math.log(au) - lo) / (hi - lo) * (outer - inner)


def fade(color: str, opacity: float) -> str:
    """The color at an opacity kept between 0 and 1."""
    return ft.Colors.with_opacity(max(0.0, min(1.0, opacity)), color)


def glow(
    x: float, y: float, radius: float, colors: list[str], stops: list[float] | None = None
) -> cv.Circle:
    """A circle filled with a radial gradient (3 or more colors need `stops` on phones)."""
    gradient = ft.PaintRadialGradient(
        center=ft.Offset(x, y), radius=radius, colors=colors, color_stops=stops
    )
    return cv.Circle(x, y, radius, paint=ft.Paint(gradient=gradient))


def stroke(color: str, width: float, cap: ft.StrokeCap = ft.StrokeCap.ROUND) -> ft.Paint:
    """Paint for lines and arcs."""
    return ft.Paint(color=color, stroke_width=width, style=ft.PaintingStyle.STROKE, stroke_cap=cap)


def ring(
    x: float,
    y: float,
    radius: float,
    paint: ft.Paint,
    start: float = 0.0,
    sweep: float = 2 * math.pi,
) -> cv.Arc:
    """A circle around (x, y), or the part of it from `start` over `sweep` radians."""
    return cv.Arc(x - radius, y - radius, 2 * radius, 2 * radius, start, sweep, paint=paint)


def layout(size: tuple[float, float]) -> tuple[float, float, float, float]:
    """The Sun's center, and Mercury's and Neptune's orbit radius, for a canvas size."""
    w, h = size
    outer = min(w, h) / 2 - 24  # room for Neptune's name under it
    return w / 2, h / 2, outer * 0.22, outer


def backdrop_shapes(size: tuple[float, float]) -> list[cv.Shape]:
    """The stars, the orbits and the Sun: they only change when the canvas resizes."""
    w, h = size
    cx, cy, inner, outer = layout(size)
    rng = random.Random(256)  # the same stars every time
    faint, bright = ([(rng.uniform(0, w), rng.uniform(0, h)) for _ in range(n)] for n in (110, 34))
    sun = inner * 0.36
    return [
        glow(cx, cy, max(w, h) * 0.7, ["#121a38", fade(BG, 0)]),
        cv.Points(
            points=faint,
            point_mode=cv.PointMode.POINTS,
            paint=ft.Paint(color=fade(INK, 0.35), stroke_width=1.3, stroke_cap=ft.StrokeCap.ROUND),
        ),
        cv.Points(
            points=bright,
            point_mode=cv.PointMode.POINTS,
            paint=ft.Paint(color=fade(INK, 0.8), stroke_width=2, stroke_cap=ft.StrokeCap.ROUND),
        ),
        *(
            ring(cx, cy, orbit_radius(au, inner, outer), stroke(fade(color, 0.16), 1))
            for _, au, _, _, _, color in PLANETS
        ),
        glow(
            cx,
            cy,
            sun * 4.2,
            [fade("#FFB703", 0.55), fade("#FB8500", 0.18), fade("#FB8500", 0)],
            [0, 0.35, 1],
        ),
        glow(cx, cy, sun, ["#FFFBEA", "#FFE08A", "#FFB703"], [0, 0.5, 1]),
    ]


def planet_shapes(years: float, speed: float, canvas: tuple[float, float]) -> list[cv.Shape]:
    """Trails, dots and names of the planets `years` after J2000, moving `speed` years a second."""
    cx, cy, inner, outer = layout(canvas)
    shapes, labels = [], []
    for name, au, period, lon0, size, color in PLANETS:
        r = orbit_radius(au, inner, outer)  # log scale
        a = math.radians(lon0 + 360 * years / period)  # counterclockwise from the right
        x, y = cx + r * math.cos(a), cy - r * math.sin(a)
        covered = abs(2 * math.pi * speed / period) * TRAIL_SECONDS  # radians in the trail's time
        blur = max(0.0, min(1.0, (covered - 5.0) / 4.0))  # how much it has become a ring
        if blur > 0:
            shapes.append(ring(cx, cy, r, stroke(fade(color, 0.45 * blur), size * 1.1)))
        trail = min(covered, 5.4)
        if trail > 0.02:
            piece = trail / TRAIL_PIECES
            for i in range(TRAIL_PIECES):  # brightest and widest next to the planet
                k = i / TRAIL_PIECES
                # Screen angles run clockwise; the trail lies behind the planet's direction.
                start = -a + i * piece if speed > 0 else -a - (i + 1) * piece
                opacity = 0.6 * (1 - k) ** 1.6 * (1 - 0.6 * blur)
                paint = stroke(fade(color, opacity), size * (1.5 - 0.8 * k), ft.StrokeCap.BUTT)
                shapes.append(ring(cx, cy, r, paint, start, piece))
        shapes.append(glow(x, y, size * 3, [fade(color, 0.45 * (1 - 0.6 * blur)), fade(color, 0)]))
        lit = ft.PaintRadialGradient(  # lit from the top left
            center=ft.Offset(x - size * 0.35, y - size * 0.35),
            radius=size * 1.4,
            colors=[fade("#FFFFFF", 0.9), color, fade(color, 0.85)],
            color_stops=[0, 0.45, 1],
        )
        shapes.append(cv.Circle(x, y, size, paint=ft.Paint(gradient=lit)))
        if name == "Saturn":
            rings = stroke(fade("#F6E7B8", 0.85), 1.6)
            shapes.append(cv.Oval(x - size * 1.9, y - size * 0.6, size * 3.8, size * 1.2, rings))
        if name in LABELED:
            style = ft.TextStyle(size=11, weight=ft.FontWeight.W_700, color=fade(INK, 0.75))
            labels.append(cv.Text(x, y + size + 10, name, style, alignment=ft.Alignment.CENTER))
    return shapes + labels  # names on top of every trail


@ft.control(isolated=True)
class Backdrop(cv.Canvas):
    """A Canvas that page.update() skips: the stars, orbits and Sun, sent only when they change."""


def speed_chip(label: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A chip that sets how fast the date runs."""
    return ft.Container(
        data=label,
        expand=True,
        height=44,
        border_radius=14,
        alignment=ft.Alignment.CENTER,
        on_click=on_click,
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(label, size=15, weight=ft.FontWeight.W_800, no_wrap=True),
    )


def legend_cell(name: str, period: float, color: str) -> ft.Row:
    """A planet's color, name and orbital period."""
    digits = 2 if period < 2 else 1 if period < 100 else 0
    clip = {"max_lines": 1, "overflow": ft.TextOverflow.ELLIPSIS}
    return ft.Row(
        expand=True,
        spacing=6,
        controls=[
            ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    ft.Text(name, size=13, weight=ft.FontWeight.W_700, color=INK, **clip),
                    ft.Text(f"{period:.{digits}f} yr", size=12, color=MUTED, **clip),
                ],
            ),
        ],
    )


def year_label(year: int) -> ft.Text:
    """A small year at one end of the slider."""
    return ft.Text(str(year), size=12, weight=ft.FontWeight.W_700, color=MUTED)


def icon_button(
    icon: ft.IconData, on_click: ft.ControlEventHandler[ft.IconButton]
) -> ft.IconButton:
    """A square button next to the speed chips."""
    return ft.IconButton(
        icon,
        on_click=on_click,
        icon_color=INK,
        icon_size=24,
        width=44,
        height=44,
        bgcolor="#1A2034",
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)),
    )


async def main(page: ft.Page):
    page.title = "Solar system"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=GOLD)
    page.theme = ft.Theme(
        system_overlay_style=ft.SystemOverlayStyle(  # light status bar icons on the dark page
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        )
    )
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 430, 860  # phone-shaped

    today = years_since_j2000(date.today())
    state = {
        "years": today,  # the date shown, in years after J2000
        "drawn_years": today,  # the date on the last frame, to see how fast it moves
        "speed": SPEEDS["3 mo/s"],
        "shown_speed": SPEEDS["3 mo/s"],  # how fast the date really moves, smoothed: the trails
        "playing": True,
        "scrubbing": False,
        "size": None,  # the planets' canvas size, once it reports it
        "online": True,
        "closed": False,
    }
    loop = asyncio.get_running_loop()

    def show(years: float):
        """Put the planets, the date and the slider at `years` after J2000."""
        state["years"] = years
        if state["size"]:
            planets.shapes = planet_shapes(years, state["shown_speed"], state["size"])
        date_text.value = calendar_date(years).strftime("%b %d, %Y").replace(" 0", " ")
        span = years - today
        offset_text.value = f"{span:+.1f} years" if abs(span) >= 0.05 else "Today"
        if not state["scrubbing"]:
            slider.value = min(LAST, max(FIRST, 2000 + years))

    def handle_resize(e: cv.CanvasResizeEvent):
        state["size"] = (e.width, e.height)
        backdrop.shapes = backdrop_shapes(state["size"])
        backdrop.update()  # isolated: page.update() skips it
        show(state["years"])
        page.update()

    async def run_clock():
        """30 times a second: move the date on, and redraw the planets."""
        last, next_frame = loop.time(), loop.time()
        while not state["closed"]:
            now = loop.time()
            dt, last = now - last, now
            if state["online"]:  # nobody is looking while a web tab is closed
                years = state["years"]
                if state["playing"] and not state["scrubbing"]:
                    years = min(LAST - 2000, years + state["speed"] * dt)
                    if years >= LAST - 2000:  # the end of the slider
                        set_playing(False)
                moving = (years - state["drawn_years"]) / dt if dt > 0 else 0.0  # scrubbing too
                state["drawn_years"] = years
                state["shown_speed"] += (moving - state["shown_speed"]) * min(1.0, dt / 0.12)
                show(years)
                page.update()
            next_frame = max(next_frame + 1 / FPS, loop.time() - 0.05)  # no rush after a hiccup
            await asyncio.sleep(max(0.004, next_frame - loop.time()))

    def set_playing(on: bool):
        """Run or pause the clock, and show it on the play button."""
        state["playing"] = on
        play_button.icon = ft.Icons.PAUSE_ROUNDED if on else ft.Icons.PLAY_ARROW_ROUNDED

    def handle_play_click(e: ft.Event[ft.IconButton]):
        if not state["playing"] and state["years"] >= LAST - 2000:  # at the end: start over today
            jump(today)
        set_playing(not state["playing"])
        page.update()

    def jump(years: float):
        """Move straight to a date, without a trail across the years in between."""
        state["years"] = state["drawn_years"] = years

    def handle_speed_click(e: ft.Event[ft.Container]):
        state["speed"] = SPEEDS[e.control.data]
        paint_chips(e.control.data)
        if state["years"] >= LAST - 2000:
            jump(today)
        set_playing(True)
        page.update()

    def paint_chips(selected: str):
        """Highlight the chip of the speed in use."""
        for chip in chips.controls:
            on = chip.data == selected
            chip.bgcolor = GOLD if on else PANEL
            chip.border = ft.Border.all(1, GOLD if on else LINE)
            chip.content.color = BG if on else MUTED

    def handle_scrub(e: ft.Event[ft.Slider]):
        state["years"] = e.control.value - 2000

    def handle_scrub_end(e: ft.Event[ft.Slider]):
        state["years"] = e.control.value - 2000
        state["scrubbing"] = False

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=420,  # phone-shaped, centered on wide windows
                expand=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text("Solar system", size=28, weight=ft.FontWeight.W_900, color=INK),
                            ft.Text(
                                "Real orbital periods, log-scaled distances",
                                size=15,
                                color=MUTED,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                    ),
                    ft.Stack(
                        expand=True,
                        fit=ft.StackFit.EXPAND,
                        controls=[
                            backdrop := Backdrop(),
                            planets := cv.Canvas(on_resize=handle_resize),
                        ],
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=22,
                        border=ft.Border.all(1, LINE),
                        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                        content=ft.Column(
                            spacing=6,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                ft.Row(
                                    vertical_alignment=ft.CrossAxisAlignment.END,
                                    controls=[
                                        date_text := ft.Text(
                                            size=26,
                                            weight=ft.FontWeight.W_800,
                                            color=INK,
                                            no_wrap=True,
                                            expand=True,
                                        ),
                                        offset_text := ft.Text(
                                            size=20,
                                            weight=ft.FontWeight.W_800,
                                            color=GOLD,
                                            no_wrap=True,
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        year_label(FIRST),
                                        slider := ft.Slider(
                                            min=FIRST,
                                            max=LAST,
                                            value=2000 + today,
                                            expand=True,
                                            padding=ft.Padding.symmetric(horizontal=12),
                                            active_color=GOLD,
                                            inactive_color="#252C44",
                                            thumb_color=INK,
                                            on_change_start=lambda: state.update(scrubbing=True),
                                            on_change=handle_scrub,
                                            on_change_end=handle_scrub_end,
                                        ),
                                        year_label(LAST),
                                    ],
                                ),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        play_button := icon_button(
                                            ft.Icons.PAUSE_ROUNDED, handle_play_click
                                        ),
                                        icon_button(ft.Icons.TODAY_ROUNDED, lambda: jump(today)),
                                        chips := ft.Row(
                                            expand=True,
                                            spacing=8,
                                            controls=[
                                                speed_chip(s, handle_speed_click) for s in SPEEDS
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=18,
                        border=ft.Border.all(1, LINE),
                        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                        content=ft.Column(
                            spacing=8,
                            controls=[
                                ft.Row(
                                    spacing=6,
                                    controls=[legend_cell(n, p, c) for n, _, p, _, _, c in row],
                                )
                                for row in (PLANETS[:4], PLANETS[4:])  # four planets a row
                            ],
                        ),
                    ),
                ],
            ),
        )
    )
    paint_chips("3 mo/s")
    show(today)
    page.update()

    # The clock outlives a closed browser tab, so pause it while the visitor is away
    # and stop it when the session ends.
    page.on_disconnect = lambda: state.update(online=False)
    page.on_connect = lambda: state.update(online=True)
    page.on_close = lambda: state.update(closed=True)
    page.run_task(run_clock)


if __name__ == "__main__":
    ft.run(main)

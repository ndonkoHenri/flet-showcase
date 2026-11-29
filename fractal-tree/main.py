import asyncio
import math
import random
import time
from dataclasses import dataclass, replace

import flet as ft
import flet.canvas as cv

BG, PANEL, LINE, INK, MUTED = "#F4F1EA", "#FFFFFF", "#E6E0D3", "#1E2A22", "#6B7368"
MAX_DEPTH = 11  # 2**11 - 1 = 2,047 branches
RATIO = 0.72  # a branch is 72% as long as its parent
LIFT = 0.12  # how much each branch turns back toward straight up
MIN_ANGLE, MAX_ANGLE = 10, 50  # the angle slider, degrees
FPS = 30
GROW_SPEED = 8  # levels a second, as the tree follows the depth slider
HILL = 64  # px from the canvas bottom to the foot of the trunk


@dataclass
class Season:
    sky: tuple[str, str]  # top, bottom
    hill: str
    sun: str
    bark: str  # the trunk
    twig: str  # the thinnest branches
    leaves: tuple[str, str, str]
    leaf_size: float  # x the usual leaf size (frost is small)
    accent: str  # chips, sliders and switch
    falling: str | None = None  # "leaf", "petal" or "snow"


SEASONS = {
    "Spring": Season(("#CFE7FF", "#FFF0F6"), "#9ED58A", "#FFE9A8", "#5A4234", "#9A7462",
                     ("#F9A8D4", "#F472B6", "#FDE2F0"), 1.0, "#E0559A", "petal"),
    "Summer": Season(("#A9D8FF", "#EAF6FF"), "#74BF62", "#FFD54A", "#4A3526", "#6E5440",
                     ("#4ADE80", "#22C55E", "#15803D"), 1.0, "#16A34A"),
    "Autumn": Season(("#FFD3A8", "#FFF3E4"), "#C8A465", "#FFB067", "#47301F", "#7C5436",
                     ("#F97316", "#EF4444", "#FACC15"), 1.0, "#EA580C", "leaf"),
    "Winter": Season(("#8FA9C9", "#E6EDF6"), "#F3F6FA", "#F8FAFC", "#3F4752", "#8A97A8",
                     ("#FFFFFF", "#F1F5F9", "#E2E8F0"), 0.55, "#3B82F6", "snow"),
}  # fmt: skip
FALLING = {"leaf": (5.5, 40.0), "petal": (4.5, 26.0), "snow": (4.0, 30.0)}  # dot size, px/s


@dataclass
class Twists:
    """Every branch's own small, fixed irregularity, so the tree looks grown rather than mirrored."""

    bend: list[list[float]]  # x the branch angle, per level and branch
    short: list[list[float]]  # x the branch length
    phase: list[list[float]]  # where the branch is in the wind's sway
    tone: list[int]  # which of the season's three leaf colors each tip gets


def random_twists(seed: int | None = None) -> Twists:
    """A new set of twists; the same seed always grows the same tree."""
    rng = random.Random(seed)

    def per_branch(low: float, high: float) -> list[list[float]]:
        return [[rng.uniform(low, high) for _ in range(2**level)] for level in range(MAX_DEPTH)]

    return Twists(
        bend=per_branch(0.75, 1.25),
        short=per_branch(0.88, 1.06),
        phase=per_branch(-0.7, 0.7),
        tone=[rng.randrange(3) for _ in range(2 ** (MAX_DEPTH - 1))],
    )


Segment = tuple[float, float, float, float]  # x, y, x2, y2


def grow(
    spread: float, depth: int, twists: Twists, wind: float = 0.0, t: float = 0.0
) -> list[list[Segment]]:
    """A tree with a trunk 1 long, standing at (0, 0), y up: the segments of each level.

    `spread` is the branch angle (radians), `wind` 0 (calm) to 1 and `t` the time, for the sway."""
    levels: list[list[Segment]] = [[] for _ in range(depth)]
    gust = 0.75 + 0.25 * math.sin(0.7 * t)

    def branch(x: float, y: float, angle: float, length: float, level: int, i: int):
        """Branch `i` of `level`: a line from (x, y), then two shorter branches from its tip."""
        x2 = x + length * math.cos(angle)
        y2 = y + length * math.sin(angle)
        levels[level].append((x, y, x2, y2))
        if level + 1 < depth:  # two smaller trees grow here
            # The wind turns the branches growing here, the thin ones most.
            wave = math.sin(1.9 * t - 0.55 * level + twists.phase[level][i])
            sway = -wind * gust * (0.018 + 0.016 * level + (0.02 + 0.011 * level) * wave)
            for child in (2 * i, 2 * i + 1):
                turn = (1 if child % 2 else -1) * spread * twists.bend[level + 1][child]
                turn += LIFT * (math.pi / 2 - angle)  # branches reach a little toward the light
                shorter = length * RATIO * twists.short[level + 1][child]
                branch(x2, y2, angle + turn + sway, shorter, level + 1, child)

    branch(0.0, 0.0, math.pi / 2, 1.0, 0, 0)
    return levels


def fit_scale(width: float, height: float, twists: Twists) -> float:
    """Pixels per trunk length, so the full tree fits at every angle (with room for the wind)."""
    scale = math.inf
    for degrees in range(MIN_ANGLE, MAX_ANGLE + 1, 5):
        levels = grow(math.radians(degrees), MAX_DEPTH, twists)
        xs = [x for seg in levels[-1] for x in (seg[0], seg[2])]
        top = max(seg[3] for level in levels for seg in level)
        scale = min(scale, width / 2 / max(-min(xs), max(xs)), height / top)
    return scale * 0.93


def mix(a: str, b: str, k: float) -> str:
    """The color k of the way from a to b (#RRGGBB)."""
    ca, cb = int(a[1:], 16), int(b[1:], 16)
    parts = [round(((ca >> s) & 255) * (1 - k) + ((cb >> s) & 255) * k) for s in (16, 8, 0)]
    return "#{:02X}{:02X}{:02X}".format(*parts)


def blend(a: Season, b: Season, k: float) -> Season:
    """A season k of the way from a to b, for a smooth recolor (the sky animates by itself)."""
    return replace(
        b,
        hill=mix(a.hill, b.hill, k),
        sun=mix(a.sun, b.sun, k),
        bark=mix(a.bark, b.bark, k),
        twig=mix(a.twig, b.twig, k),
        leaves=tuple(mix(x, y, k) for x, y in zip(a.leaves, b.leaves)),
        leaf_size=a.leaf_size + (b.leaf_size - a.leaf_size) * k,
    )


def dots(points: list[tuple[float, float]], color: str, size: float) -> cv.Points:
    """Round dots of one color: leaves, blossom, frost, snowflakes."""
    paint = ft.Paint(color=color, stroke_width=size, stroke_cap=ft.StrokeCap.ROUND)
    return cv.Points(points=points, point_mode=cv.PointMode.POINTS, paint=paint)


@dataclass
class Flake:
    """A falling leaf, petal or snowflake, in canvas pixels."""

    kind: str
    x: float
    y: float
    speed: float
    phase: float


def scene_shapes(
    levels: list[list[Segment]],
    twists: Twists,
    shown: float,
    season: Season,
    flakes: list[Flake],
    scale: float,
    w: float,
    h: float,
) -> tuple[list[cv.Shape], list[tuple[float, float]]]:
    """Sun, hill, one shape per level (the newest `shown`'s fraction grown), leaves and flakes.

    Also returns the leaves' positions: falling leaves start there."""
    cx, ground = w / 2, h - HILL
    sun_x, sun_y = w * 0.8, h * 0.16
    hill = [
        cv.Path.MoveTo(-10, ground + 22),
        cv.Path.QuadraticTo(cx, ground - 26, w + 10, ground + 22),
        cv.Path.LineTo(w + 10, h + 10),
        cv.Path.LineTo(-10, h + 10),
        cv.Path.Close(),
    ]
    glow = ft.PaintRadialGradient(
        center=ft.Offset(sun_x, sun_y),
        radius=70,
        colors=[ft.Colors.with_opacity(0.55, season.sun), ft.Colors.with_opacity(0, season.sun)],
    )
    shapes: list[cv.Shape] = [
        cv.Circle(sun_x, sun_y, 70, paint=ft.Paint(gradient=glow)),
        cv.Circle(sun_x, sun_y, 22, paint=ft.Paint(color=season.sun)),
        cv.Path(hill, paint=ft.Paint(color=season.hill)),
    ]
    trunk = max(3.0, scale * 0.1)
    last = len(levels) - 1
    tips: list[tuple[float, float]] = []
    for k, segments in enumerate(levels):
        grown = min(1.0, shown - k)  # a new level grows out of the tips instead of popping in
        if grown <= 0:
            break
        points = []
        for x, y, x2, y2 in segments:
            ex, ey = cx + scale * (x + grown * (x2 - x)), ground - scale * (y + grown * (y2 - y))
            points += [(cx + scale * x, ground - scale * y), (ex, ey)]
            if k == last:  # the leaves sit on the newest level's tips and ride out as it grows
                tips.append((ex, ey))
        paint = ft.Paint(
            color=mix(season.bark, season.twig, k / (MAX_DEPTH - 1)),
            stroke_width=max(0.9, trunk * 0.68**k),  # thinner as it goes up
            stroke_cap=ft.StrokeCap.ROUND,
        )
        shapes.append(cv.Points(points=points, point_mode=cv.PointMode.LINES, paint=paint))
    leaf = max(4.5, min(16.0, scale * RATIO ** (shown - 1) * 1.15)) * season.leaf_size
    for tone, color in enumerate(season.leaves):
        tone_tips = [p for p, n in zip(tips, twists.tone) if n == tone]
        shapes.append(dots(tone_tips, color, leaf * (1.1 - 0.12 * tone)))
    for kind in {f.kind for f in flakes}:
        color = "#FFFFFF" if kind == "snow" else season.leaves[0]
        shapes.append(dots([(f.x, f.y) for f in flakes if f.kind == kind], color, FALLING[kind][0]))
    return shapes, tips


def season_chip(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A season button; `paint_season` colors it."""
    return ft.Container(
        data=name,
        expand=True,
        height=42,
        border_radius=14,
        alignment=ft.Alignment.CENTER,
        on_click=on_click,
        animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(name, size=14, weight=ft.FontWeight.W_800, no_wrap=True),
    )


def setting(icon: ft.IconData, name: str, value: ft.Control) -> ft.Row:
    """An icon, a setting's name and its value (or switch) on the right."""
    return ft.Row(
        spacing=8,
        controls=[
            ft.Icon(icon, size=18, color=MUTED),
            ft.Text(name, size=15, weight=ft.FontWeight.W_700, color=INK, expand=True),
            value,
        ],
    )


def value_text(value: str) -> ft.Text:
    """The number shown next to a slider's name."""
    return ft.Text(value, size=16, weight=ft.FontWeight.W_800)


def slider(
    value: float,
    low: float,
    high: float,
    on_change: ft.ControlEventHandler[ft.Slider],
    divisions: int | None = None,
) -> ft.Slider:
    """A slider in the panel's style."""
    return ft.Slider(
        min=low,
        max=high,
        value=value,
        divisions=divisions,
        on_change=on_change,
        padding=ft.Padding.symmetric(horizontal=12),
        inactive_color="#E8E3D7",
        thumb_color=INK,
    )


def header(on_new_tree: ft.ControlEventHandler[ft.FilledTonalButton]) -> ft.Row:
    """The title, and the button that grows a new tree."""
    return ft.Row(
        controls=[
            ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    ft.Text("Fractal tree", size=28, weight=ft.FontWeight.W_900, color=INK),
                    ft.Text("One recursive function, one Canvas", size=15, color=MUTED),
                ],
            ),
            ft.FilledTonalButton("New tree", icon=ft.Icons.PARK_ROUNDED, on_click=on_new_tree),
        ]
    )


def badge(*lines: ft.Text) -> ft.Container:
    """A frosted label in the sky's top-left corner."""
    return ft.Container(
        left=12,
        top=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=7),
        border_radius=14,
        bgcolor=ft.Colors.with_opacity(0.78, ft.Colors.WHITE),
        content=ft.Column(spacing=0, tight=True, controls=list(lines)),
    )


def card(*controls: ft.Control) -> ft.Container:
    """The white card that holds the settings."""
    return ft.Container(
        bgcolor=PANEL,
        border_radius=22,
        border=ft.Border.all(1, LINE),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        content=ft.Column(
            spacing=4, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=list(controls)
        ),
    )


async def main(page: ft.Page):
    page.title = "Fractal tree"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=SEASONS["Summer"].accent)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 420, 860  # phone-shaped

    state = {
        "spread": math.radians(25),
        "depth": 2,  # the slider's depth
        "shown": 2.0,  # the depth on screen, which follows it level by level
        "wind": 0.0,  # eases toward 1 while the switch is on, back to 0 when it's off
        "wind_on": False,
        "season": "Summer",
        "from": SEASONS["Summer"],  # the colors a recolor starts from
        "mixing": 1.0,  # how far the recolor has come
        "twists": random_twists(263),
        "size": None,  # the canvas's size, once it reports it
        "scale": 1.0,
        "tips": [],
        "dirty": True,  # redraw on the next frame
        "online": True,  # a browser tab is open (web)
        "closed": False,
    }
    flakes: list[Flake] = []
    rng = random.Random()
    wake = asyncio.Event()  # set when there's something new to draw

    def wake_loop(**changes):
        """Change the loop's state and wake it if it sleeps."""
        state.update(changes)
        wake.set()

    def redraw():
        """Draw the next frame."""
        wake_loop(dirty=True)

    def season_now() -> Season:
        """The colors on screen: the chosen season, or a mix while it recolors."""
        target = SEASONS[state["season"]]
        k = state["mixing"]
        return target if k >= 1 else blend(state["from"], target, k * k * (3 - 2 * k))

    def moving() -> bool:
        """Whether the next frame differs from this one."""
        settled = state["shown"] == state["depth"] and state["mixing"] == 1 and state["wind"] == 0
        still = settled and not state["wind_on"] and not flakes and not season_now().falling
        return state["dirty"] or not still

    def ease(dt: float):
        """Move the wind, the growth and the recolor one frame toward where they're going."""
        target = 1.0 if state["wind_on"] else 0.0
        wind = state["wind"] + (target - state["wind"]) * min(1.0, dt * 2.2)
        state["wind"] = target if abs(wind - target) < 0.002 else wind
        gap = state["depth"] - state["shown"]
        step = GROW_SPEED * dt
        state["shown"] = (
            state["depth"] if abs(gap) <= step else state["shown"] + math.copysign(step, gap)
        )
        state["mixing"] = min(1.0, state["mixing"] + dt / 0.7)  # a recolor takes 0.7 s

    def move_flakes(dt: float, t: float):
        """Leaves and petals fall from the crown, snow from the top; the wind blows them sideways."""
        w, h = state["size"]
        kind = season_now().falling
        rate = {"leaf": 4 + 9 * state["wind"], "petal": 3 + 7 * state["wind"], "snow": 16}
        if kind and (kind == "snow" or state["tips"]) and rng.random() < rate[kind] * dt:
            x, y = (rng.uniform(0, w), -6.0) if kind == "snow" else rng.choice(state["tips"])
            speed = FALLING[kind][1] * rng.uniform(0.75, 1.3)
            flakes.append(Flake(kind, x, y, speed, rng.uniform(0, 6.3)))
        for f in flakes:
            f.y += f.speed * dt
            f.x += (70 * state["wind"] + 14 * math.sin(2.2 * t + f.phase)) * dt
        flakes[:] = [f for f in flakes if f.y < h - 40 and -10 < f.x < w + 10]

    def draw(t: float):
        """Grow the tree as it is at time t and put it on the canvas."""
        w, h = state["size"]
        depth = math.ceil(state["shown"] - 1e-6)
        levels = grow(state["spread"], depth, state["twists"], state["wind"], t)
        canvas.shapes, state["tips"] = scene_shapes(
            levels, state["twists"], state["shown"], season_now(), flakes, state["scale"], w, h
        )
        state["dirty"] = False
        page.update()

    async def run_frames():
        """About 30 frames a second while something moves; asleep while the tree stands still."""
        start = last = time.monotonic()
        while not state["closed"]:
            # Sleep while nothing moves, while a web tab is closed, or until the canvas has a size.
            if not (state["online"] and state["size"] and moving()):
                wake.clear()
                await wake.wait()
                last = time.monotonic()
                continue
            now = time.monotonic()
            dt, last = min(0.1, now - last), now
            ease(dt)
            move_flakes(dt, now - start)
            draw(now - start)
            await asyncio.sleep(max(0.0, last + 1 / FPS - time.monotonic()))

    def refit():
        """Scale the tree so it fits the canvas at any angle and depth."""
        w, h = state["size"]
        state["scale"] = fit_scale(max(120.0, w - 24), max(120.0, h - HILL - 70), state["twists"])
        redraw()

    def handle_resize(e: cv.CanvasResizeEvent):
        state["size"] = (e.width, e.height)
        refit()

    def show_counts():
        """The badge: how many branches and leaf tips the chosen depth has."""
        depth = state["depth"]
        count_text.value = f"{2**depth - 1:,} branches"
        tips_text.value = f"depth {depth} · {2 ** (depth - 1):,} tips"

    def handle_angle(e: ft.Event[ft.Slider]):
        state["spread"] = math.radians(e.control.value)
        angle_text.value = f"{round(e.control.value)}°"
        redraw()

    def handle_depth(e: ft.Event[ft.Slider]):
        state["depth"] = round(e.control.value)
        depth_text.value = str(state["depth"])
        show_counts()
        redraw()

    def handle_wind(e: ft.Event[ft.Switch]):
        state["wind_on"] = e.control.value
        redraw()

    def new_tree():
        """New random twists, and the tree grows again from its trunk."""
        state["twists"] = random_twists()
        state["shown"] = 1.0
        if state["size"]:
            refit()

    def paint_season():
        """Color the sky, the chips, the sliders and the switch for the chosen season."""
        season = SEASONS[state["season"]]
        sky.gradient = ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER, colors=list(season.sky)
        )
        for chip in season_chips.controls:
            on = chip.data == state["season"]
            chip.bgcolor = season.accent if on else "#F6F3EC"
            chip.border = ft.Border.all(1, season.accent if on else LINE)
            chip.content.color = ft.Colors.WHITE if on else MUTED
        angle_slider.active_color = depth_slider.active_color = season.accent
        angle_text.color = depth_text.color = season.accent
        wind_switch.active_track_color = season.accent

    def handle_season(e: ft.Event[ft.Container]):
        if e.control.data != state["season"]:
            state["from"], state["season"], state["mixing"] = season_now(), e.control.data, 0.0
            paint_season()
            redraw()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                spacing=12,
                margin=ft.Margin.only(left=16, right=16, top=8, bottom=12),
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    header(new_tree),
                    ft.Stack(
                        expand=True,
                        fit=ft.StackFit.EXPAND,
                        controls=[
                            sky := ft.Container(
                                border_radius=24,
                                border=ft.Border.all(1, LINE),
                                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                animate=ft.Animation(700),
                                content=(canvas := cv.Canvas(expand=True, on_resize=handle_resize)),
                            ),
                            badge(
                                count_text := ft.Text(
                                    size=17, weight=ft.FontWeight.W_900, color=INK
                                ),
                                tips_text := ft.Text(
                                    size=13, weight=ft.FontWeight.W_600, color=MUTED
                                ),
                            ),
                        ],
                    ),
                    card(
                        setting(
                            ft.Icons.CALL_SPLIT_ROUNDED,
                            "Branch angle",
                            angle_text := value_text("25°"),
                        ),
                        angle_slider := slider(25, MIN_ANGLE, MAX_ANGLE, handle_angle),
                        setting(
                            ft.Icons.ACCOUNT_TREE_ROUNDED, "Depth", depth_text := value_text("2")
                        ),
                        depth_slider := slider(2, 1, MAX_DEPTH, handle_depth, MAX_DEPTH - 1),
                        setting(
                            ft.Icons.AIR_ROUNDED,
                            "Wind",
                            wind_switch := ft.Switch(on_change=handle_wind),
                        ),
                        season_chips := ft.Row(
                            spacing=6,
                            margin=ft.Margin.only(top=4),
                            controls=[season_chip(name, handle_season) for name in SEASONS],
                        ),
                    ),
                ],
            ),
        )
    )
    paint_season()
    show_counts()
    page.update()

    # The loop outlives a closed browser tab: it sleeps while the user is away, ends with the app.
    page.on_disconnect = lambda: wake_loop(online=False)
    page.on_connect = lambda: wake_loop(online=True)
    page.on_close = lambda: wake_loop(closed=True)
    page.run_task(run_frames)


if __name__ == "__main__":
    ft.run(main)

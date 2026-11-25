import asyncio
import time
from collections import deque

import flet as ft
import flet.canvas as cv
import numpy as np

G = 9.81  # m/s²; both arms are 1 m long and both bobs weigh the same
START = 120.0  # start angle of both arms, in degrees from straight down
GAPS = ["0.001", "0.01", "0.1", "1"]  # how much further out the pink one starts, in degrees
DT = 1 / 240  # RK4 time step, in seconds
MAX_STEPS = 24  # most steps in one frame, so a slow device lags instead of freezing
TRAIL = 120  # positions kept behind each lower bob (4 s at 30 frames a second)
CHART_SECONDS = 15  # the chart shows the last 15 s
CHART_HEIGHT = 100
SPLIT_GAP = 0.25  # meters between the lower bobs that count as "split"

BG, CARD, GUIDE = "#060912", "#0E1426", "#18213A"
CYAN, PINK = "#22D3EE", "#F472B6"
INK, MUTED = "#F8FAFC", "#94A3B8"
# Each row of the state: its color, rod width, and middle and lower bob radius.
# Cyan is drawn wide under a thin pink, so you see both while they overlap.
PENDULUMS = ((CYAN, 6, 8, 12), (PINK, 2.5, 4.5, 7))


def derivs(s: np.ndarray) -> np.ndarray:
    """How each row [θ1, θ2, ω1, ω2] changes per second (equal masses, equal arms)."""
    t1, t2, w1, w2 = s.T
    d = t1 - t2
    den = 3 - np.cos(2 * d)
    a1 = (
        -3 * G * np.sin(t1) - G * np.sin(t1 - 2 * t2) - 2 * np.sin(d) * (w2**2 + w1**2 * np.cos(d))
    ) / den
    a2 = 2 * np.sin(d) * (2 * w1**2 + 2 * G * np.cos(t1) + w2**2 * np.cos(d)) / den
    return np.column_stack([w1, w2, a1, a2])


def rk4(s: np.ndarray, h: float) -> np.ndarray:
    """One Runge-Kutta step of `h` seconds, for both pendulums at once."""
    k1 = derivs(s)
    k2 = derivs(s + h / 2 * k1)
    k3 = derivs(s + h / 2 * k2)
    k4 = derivs(s + h * k3)
    return s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def start_state(upper: float, lower: float, gap: float) -> np.ndarray:
    """Both pendulums at rest at these arm angles (degrees), the pink upper arm `gap` further."""
    state = np.radians([[upper, lower, 0.0, 0.0]] * 2)
    state[1, 0] += np.radians(gap)
    return state


def joints(s: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Middle and lower bob of both pendulums, in meters from the pivot (x right, y down)."""
    middle = np.column_stack([np.sin(s[:, 0]), np.cos(s[:, 0])])
    return middle, middle + np.column_stack([np.sin(s[:, 1]), np.cos(s[:, 1])])


def gap_between(s: np.ndarray) -> float:
    """Distance between the two lower bobs, in meters."""
    lower = joints(s)[1]
    return float(np.hypot(*(lower[0] - lower[1])))


def format_gap(meters: float) -> str:
    """A distance in mm, cm or m, whichever reads best."""
    if meters < 0.01:
        return f"{meters * 1000:.3f} mm" if meters < 0.001 else f"{meters * 1000:.1f} mm"
    return f"{meters * 100:.1f} cm" if meters < 1 else f"{meters:.2f} m"


def stroke(color: str, width: float, opacity: float = 1.0) -> ft.Paint:
    """Paint for round-ended lines."""
    return ft.Paint(
        color=ft.Colors.with_opacity(opacity, color),
        stroke_width=width,
        style=ft.PaintingStyle.STROKE,
        stroke_cap=ft.StrokeCap.ROUND,
        stroke_join=ft.StrokeJoin.ROUND,
    )


def fill(color: str, opacity: float = 1.0, blur: float | None = None) -> ft.Paint:
    """Paint for filled shapes, blurred into a glow when `blur` is set."""
    return ft.Paint(color=ft.Colors.with_opacity(opacity, color), blur_image=blur)


def view_of(size: tuple[float, float]) -> tuple[float, float, float]:
    """The pivot's position and the pixels per meter on a canvas of this size."""
    width, height = size
    return width / 2, height / 2, min(width, height) * 0.235


def pendulum_shapes(state: np.ndarray, trail: deque, size: tuple[float, float]) -> list[cv.Shape]:
    """One frame: reach circle, fading trails, then the rods and bobs of both pendulums."""
    cx, cy, scale = view_of(size)

    def px(p: np.ndarray) -> tuple[float, float]:
        """A point in meters as canvas pixels."""
        return cx + p[0] * scale, cy + p[1] * scale

    shapes: list[cv.Shape] = [cv.Circle(x=cx, y=cy, radius=2 * scale, paint=stroke(GUIDE, 1.5))]
    for row, (color, *_) in enumerate(PENDULUMS):
        points = [px(lower[row]) for lower in trail]
        # Pieces of 15 frames, newest first, each thinner and fainter than the one before.
        for i, end in enumerate(range(len(points), 1, -15)):
            age = i * 15 / TRAIL
            (x0, y0), *rest = points[max(0, end - 16) : end]
            shapes.append(
                cv.Path(
                    elements=[cv.Path.MoveTo(x=x0, y=y0)]
                    + [cv.Path.LineTo(x=x, y=y) for x, y in rest],
                    paint=stroke(color, 3 - 1.8 * age, 0.9 * (1 - age) ** 1.5),
                )
            )
    middle, lower = joints(state)
    for row, (color, rod, r1, r2) in enumerate(PENDULUMS):
        (x1, y1), (x2, y2) = px(middle[row]), px(lower[row])
        shapes += [
            cv.Circle(x=x2, y=y2, radius=r2 + 10, paint=fill(color, 0.22, blur=8)),
            cv.Points(
                points=[(cx, cy), (x1, y1), (x2, y2)],
                point_mode=cv.PointMode.POLYGON,
                paint=stroke(color, rod),
            ),
            cv.Circle(x=x1, y=y1, radius=r1, paint=fill(color)),
            cv.Circle(x=x2, y=y2, radius=r2, paint=fill(color)),
        ]
    shapes.append(cv.Circle(x=cx, y=cy, radius=5, paint=fill(INK)))
    return shapes


def chart_shapes(history: deque, width: float, height: float) -> list[cv.Shape]:
    """The gap over time, on a log scale from 0.01 mm to 4 m: exponential growth is straight."""
    low, high = -5.0, np.log10(4.0)
    t_from = max(0.0, history[-1][0] - CHART_SECONDS) if history else 0.0

    def y_of(meters: float) -> float:
        """The chart height of a gap, in pixels from the top."""
        return height - (np.log10(max(meters, 1e-5)) - low) / (high - low) * height

    shapes: list[cv.Shape] = []
    for meters, label in (
        (0.0001, "0.1 mm"),
        (0.001, "1 mm"),
        (0.01, "1 cm"),
        (0.1, "10 cm"),
        (1.0, "1 m"),
    ):
        y = y_of(meters)
        shapes += [
            cv.Line(x1=48, y1=y, x2=width, y2=y, paint=stroke(GUIDE, 1)),
            cv.Text(
                x=0,
                y=y,
                value=label,
                alignment=ft.Alignment.CENTER_LEFT,
                style=ft.TextStyle(size=11, color=MUTED),
            ),
        ]
    if len(history) > 1:
        points = [
            (48 + (t - t_from) / CHART_SECONDS * (width - 56), y_of(gap))
            for t, gap in history
            if t >= t_from
        ]
        line = stroke(CYAN, 2.5)
        line.gradient = ft.PaintLinearGradient(begin=(48, 0), end=(width, 0), colors=[CYAN, PINK])
        shapes += [
            cv.Points(points=points, point_mode=cv.PointMode.POLYGON, paint=line),
            cv.Circle(x=points[-1][0], y=points[-1][1], radius=4.5, paint=fill(INK)),
        ]
    return shapes


def legend(color: str, value: ft.Text) -> ft.Row:
    """A colored dot next to a pendulum's start angle."""
    return ft.Row(
        spacing=7,
        tight=True,
        controls=[ft.Container(width=12, height=12, border_radius=6, bgcolor=color), value],
    )


def bold(value: str, size: float) -> ft.Text:
    """White bold text."""
    return ft.Text(value, size=size, weight=ft.FontWeight.W_800, color=INK)


def stat(label: str, value: ft.Text) -> ft.Column:
    """A small gray label over a big number."""
    return ft.Column(spacing=0, controls=[ft.Text(label, size=13, color=MUTED), value])


def button(
    label: str,
    icon: ft.IconData,
    on_click: ft.ControlEventHandler[ft.Button],
    kind: type[ft.Button] = ft.FilledTonalButton,
) -> ft.Button:
    """One of the big buttons at the bottom."""
    return kind(
        label,
        icon=icon,
        on_click=on_click,
        expand=True,
        height=52,
        style=ft.ButtonStyle(text_style=ft.TextStyle(size=16, weight=ft.FontWeight.W_700)),
    )


async def main(page: ft.Page):
    page.title = "Double pendulum"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=CYAN)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 420, 860  # phone-shaped

    pose = {"upper": START, "lower": START, "gap": float(GAPS[0])}  # the start, in degrees
    sim = {
        "state": start_state(START, START, pose["gap"]),
        "t": 0.0,
        "split_at": None,
        "running": False,
        "online": True,
        "closed": False,
    }
    sizes = {"pendulums": (368.0, 400.0), "chart": 336.0}  # as the canvases report them
    trail = deque(maxlen=TRAIL)  # the lower bobs of both pendulums, one (2, 2) array a frame
    history = deque(maxlen=CHART_SECONDS * 30)  # (time, gap) once a frame
    dragged = {"joint": 0}  # 0: the middle bob, 1: the lower bob

    def set_status(text: str, color: str):
        """Show a line under the title."""
        status.value, status.color = text, color

    def redraw():
        """Draw the pendulums, the chart and the numbers."""
        pendulums.shapes = pendulum_shapes(sim["state"], trail, sizes["pendulums"])
        chart.shapes = chart_shapes(history, sizes["chart"], CHART_HEIGHT)
        time_text.value = f"{sim['t']:.1f} s"
        gap_text.value = format_gap(gap_between(sim["state"]))
        page.update()

    def record():
        """Remember this frame for the trails and the chart, and spot the split."""
        trail.append(joints(sim["state"])[1])
        gap = gap_between(sim["state"])
        history.append((sim["t"], gap))
        if sim["split_at"] is None and gap > SPLIT_GAP:
            sim["split_at"] = sim["t"]
            set_status(f"Split apart after {sim['t']:.1f} s", PINK)

    def set_running(running: bool):
        """Swing or hold still, and switch the main button."""
        sim["running"] = running
        if running:
            release_button.content, release_button.icon = "Pause", ft.Icons.PAUSE_ROUNDED
            if sim["split_at"] is None:
                set_status("Moving as one", CYAN)
        else:
            release_button.content = "Resume" if sim["t"] else "Release"
            release_button.icon = ft.Icons.PLAY_ARROW_ROUNDED
        restart_button.disabled = not sim["t"] and not running

    def reset(running: bool = False):
        """Put both pendulums back at the start pose, swinging or not, and redraw."""
        start = start_state(pose["upper"], pose["lower"], pose["gap"])
        sim.update(state=start, t=0.0, split_at=None)
        trail.clear()
        history.clear()
        set_status("Drag a bob to pose them, then release", MUTED)
        set_running(running)
        cyan_angle.value = f"{pose['upper']:.3f}°"
        pink_angle.value = f"{pose['upper'] + pose['gap']:.3f}°"
        redraw()

    def handle_release(e: ft.Event[ft.FilledButton]):
        set_running(not sim["running"])
        page.update()

    def handle_gap_change(e: ft.Event[ft.SegmentedButton]):
        pose["gap"] = float(e.control.selected[0])
        reset()

    def to_meters(point: ft.Offset) -> np.ndarray:
        """A point of the pendulum canvas in meters from the pivot."""
        cx, cy, scale = view_of(sizes["pendulums"])
        return np.array([(point.x - cx) / scale, (point.y - cy) / scale])

    def handle_pan_down(e: ft.DragDownEvent):
        # Grab the cyan bob nearest to the finger (a drag starts a few pixels later).
        finger = to_meters(e.local_position)
        middle, lower = joints(sim["state"])
        dragged["joint"] = int(np.hypot(*(lower[0] - finger)) < np.hypot(*(middle[0] - finger)))

    def pose_at(point: ft.Offset):
        """Point the grabbed arm at this point of the canvas and hold both pendulums there."""
        # The arm points from its pivot (the top, or the middle bob) to the finger.
        x, y = to_meters(point)
        if dragged["joint"]:  # measure from the middle bob
            upper = np.radians(pose["upper"])
            x, y = x - np.sin(upper), y - np.cos(upper)
        pose["lower" if dragged["joint"] else "upper"] = round(float(np.degrees(np.arctan2(x, y))))
        reset()

    def handle_pan_start(e: ft.DragStartEvent):
        # Catch the pendulums where they are: that's the new pose, in whole degrees.
        upper, lower = (np.degrees(sim["state"][0, :2]) + 180) % 360 - 180
        pose.update(upper=round(float(upper)), lower=round(float(lower)))
        pose_at(e.local_position)

    def handle_pan_update(e: ft.DragUpdateEvent):
        pose_at(e.local_position)

    def handle_pendulums_resize(e: cv.CanvasResizeEvent):
        sizes["pendulums"] = (e.width, e.height)
        redraw()

    def handle_chart_resize(e: cv.CanvasResizeEvent):
        sizes["chart"] = e.width
        redraw()

    async def swing_loop():
        """About 30 times a second: move both pendulums by the time that passed and redraw."""
        last, owed = time.monotonic(), 0.0
        while not sim["closed"]:
            now = time.monotonic()
            next_frame = now + 1 / 30
            if sim["running"] and sim["online"]:  # paused while a web tab is closed
                owed += now - last
                # Fixed DT steps keep the motion the same on every device.
                steps = min(int(owed / DT), MAX_STEPS)
                owed = owed - steps * DT if steps < MAX_STEPS else 0.0
                for _ in range(steps):
                    sim["state"] = rk4(sim["state"], DT)
                sim["t"] += steps * DT
                record()
                redraw()
            last = now
            await asyncio.sleep(next_frame - time.monotonic())  # the rest of this frame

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
                    ft.Column(
                        spacing=0,
                        controls=[
                            bold("Double pendulum", 28),
                            status := ft.Text(size=16, weight=ft.FontWeight.W_600),
                        ],
                    ),
                    ft.Container(
                        bgcolor=CARD,
                        border_radius=16,
                        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                        content=ft.Column(
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                ft.Row(
                                    spacing=16,
                                    controls=[
                                        legend(CYAN, cyan_angle := bold("", 15)),
                                        legend(PINK, pink_angle := bold("", 15)),
                                        ft.Text(
                                            "upper arms",
                                            size=13,
                                            color=MUTED,
                                            expand=True,
                                            text_align=ft.TextAlign.RIGHT,
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Text("Apart by", size=13, color=MUTED),
                                        ft.SegmentedButton(
                                            expand=True,
                                            selected=[GAPS[0]],
                                            show_selected_icon=False,
                                            on_change=handle_gap_change,
                                            segments=[
                                                ft.Segment(value=gap, label=f"{gap}°")
                                                for gap in GAPS
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                    pendulums := cv.Canvas(
                        expand=True,
                        on_resize=handle_pendulums_resize,
                        content=ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.GRAB,
                            drag_interval=16,  # at most one update every 16 ms, about 60 a second
                            on_pan_down=handle_pan_down,
                            on_pan_start=handle_pan_start,
                            on_pan_update=handle_pan_update,
                        ),
                    ),
                    ft.Container(
                        bgcolor=CARD,
                        border_radius=16,
                        padding=14,
                        content=ft.Column(
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                ft.Row(
                                    vertical_alignment=ft.CrossAxisAlignment.END,
                                    controls=[
                                        ft.Container(
                                            width=96,
                                            content=stat("Time", time_text := bold("", 24)),
                                        ),
                                        ft.Container(
                                            expand=True,
                                            content=stat(
                                                "Gap between the bobs", gap_text := bold("", 24)
                                            ),
                                        ),
                                        ft.Text("log scale", size=13, color=MUTED),
                                    ],
                                ),
                                chart := cv.Canvas(
                                    height=CHART_HEIGHT, on_resize=handle_chart_resize
                                ),
                            ],
                        ),
                    ),
                    ft.Row(
                        spacing=10,
                        controls=[
                            release_button := button(
                                "Release",
                                ft.Icons.PLAY_ARROW_ROUNDED,
                                handle_release,
                                ft.FilledButton,
                            ),
                            restart_button := button(
                                "Restart", ft.Icons.REPLAY_ROUNDED, lambda: reset(running=True)
                            ),
                        ],
                    ),
                ],
            ),
        )
    )
    reset()

    # The loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends.
    page.on_disconnect = lambda e: sim.update(online=False)
    page.on_connect = lambda e: sim.update(online=True)
    page.on_close = lambda e: sim.update(closed=True)
    page.run_task(swing_loop)


if __name__ == "__main__":
    ft.run(main)

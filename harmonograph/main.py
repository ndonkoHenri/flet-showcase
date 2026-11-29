import asyncio
import math

import flet as ft
import flet.canvas as cv
import numpy as np

DESK, PANEL, EDGE = "#14110E", "#201B16", "#342B22"
TEXT, MUTED = "#F4EDDD", "#A3957F"
PAPER, PAPER_EDGE, GRAIN = "#F6F0E1", "#E7DCC4", "#D9CCB0"
# Swings of the x and y pendulums, the ink, and a brighter tone of it for the dark panels.
FIGURES = {
    "2:3": (2, 3, "#1E3A5F", "#7DB4F0"),
    "3:4": (3, 4, "#9F1239", "#FB7185"),
    "1:2": (1, 2, "#0F5E57", "#2DD4BF"),
    "5:4": (5, 4, "#4C1D95", "#B39DFA"),
}
LAPS, DETUNE, ROTOR = 16, 0.012, 0.6  # swings drawn, second-sine detune, second-sine size
FRICTION = (0.6, 4.0, 2.4)  # the Friction slider: lowest, highest, start
FPS, DRAW_SECONDS = 30, 3.6
FRAMES = round(FPS * DRAW_SECONDS)  # the pen draws a figure in this many frames
SWING = 0.55  # the little pendulums' widest swing, in radians
PEND_W, PEND_H, PIVOT_Y = 84, 74, 8  # a little pendulum's canvas, and where it hangs
ROD = PEND_H - PIVOT_Y - 10


def harmonograph(a: int, b: int, phase: float, friction: float) -> tuple[np.ndarray, np.ndarray]:
    """The pen's path (N, 2) in -1..1, and the time of each point."""
    n = int(np.clip(44 * LAPS * max(a, b), 2400, 3600))  # ~44 points per swing of the faster one
    t = np.linspace(0, 2 * np.pi * LAPS, n)
    fade = np.exp(-friction * t / t[-1])  # friction: both pendulums slow down
    x = fade * (np.sin(a * t + phase) + ROTOR * np.sin(a * (1 + DETUNE) * t))
    y = fade * (np.sin(b * t) + ROTOR * np.sin(b * (1 - DETUNE) * t + phase))
    return np.stack([x, y], 1) / (1 + ROTOR), t


def swing_left(friction: float, t: float) -> float:
    """How much of its first swing a pendulum still has at time `t`, 0..1."""
    return math.exp(-friction * t / (2 * np.pi * LAPS))


def reach(freq: int, phase: float, friction: float, t: float) -> float:
    """How far a pendulum swings at time `t`, 0..1: its two sines beat, and it slows down."""
    beat = math.sqrt(1 + ROTOR**2 + 2 * ROTOR * math.cos(freq * DETUNE * t - phase))
    return beat / (1 + ROTOR) * swing_left(friction, t)


def grain_points(width: float, height: float) -> list[list[float]]:
    """A few hundred faint specks, so the paper doesn't look flat."""
    rng = np.random.default_rng(7)
    return (rng.random((420, 2)) * (width, height)).round(1).tolist()


def stroke(color: str, width: float) -> ft.Paint:
    """A line paint with round ends and corners."""
    return ft.Paint(
        color=color,
        stroke_width=width,
        style=ft.PaintingStyle.STROKE,
        stroke_cap=ft.StrokeCap.ROUND,
        stroke_join=ft.StrokeJoin.ROUND,
    )


class Pendulum:
    """A little pendulum on its own canvas: a rod, a bob, and a faint fan for how far it swings."""

    def __init__(self):
        cx = PEND_W / 2
        self.fan = cv.Arc(x=cx - ROD, y=PIVOT_Y - ROD, width=2 * ROD, height=2 * ROD)
        self.rod = cv.Line(x1=cx, y1=PIVOT_Y, x2=cx, y2=PIVOT_Y + ROD, paint=stroke(MUTED, 2))
        self.bob = cv.Circle(x=cx, y=PIVOT_Y + ROD, radius=7.5)
        bar = cv.Line(x1=cx - 16, y1=PIVOT_Y, x2=cx + 16, y2=PIVOT_Y, paint=stroke(EDGE, 4))
        pivot = cv.Circle(x=cx, y=PIVOT_Y, radius=3.5, paint=ft.Paint(color=TEXT))
        self.canvas = cv.Canvas(
            width=PEND_W, height=PEND_H, shapes=[bar, self.fan, self.rod, self.bob, pivot]
        )

    def paint(self, color: str):
        """Color the bob and the fan."""
        self.fan.paint = stroke(ft.Colors.with_opacity(0.22, color), 9)
        self.bob.paint = ft.Paint(color=color)

    def place(self, angle: float, reach_angle: float):
        """The rod at `angle` (radians, right is positive), the fan as wide as it swings now."""
        x = PEND_W / 2 + ROD * math.sin(angle)
        y = PIVOT_Y + ROD * math.cos(angle)
        self.rod.x2, self.rod.y2, self.bob.x, self.bob.y = x, y, x, y
        self.fan.start_angle, self.fan.sweep_angle = math.pi / 2 - reach_angle, 2 * reach_angle


def pendulum_column(label: str, pendulum: Pendulum) -> ft.Column:
    """A little pendulum with its name under it."""
    return ft.Column(
        spacing=2,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            pendulum.canvas,
            ft.Text(label, size=13, color=MUTED, weight=ft.FontWeight.W_600),
        ],
    )


def ratio_chip(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A chip for one ratio, with a dot of its ink; `data` holds the ratio."""
    return ft.Container(
        expand=True,
        height=46,
        border_radius=23,
        data=name,
        on_click=on_click,
        animate=ft.Animation(200),
        content=ft.Row(
            spacing=7,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Container(width=10, height=10, border_radius=5, bgcolor=FIGURES[name][3]),
                ft.Text(name, size=16, weight=ft.FontWeight.W_700, color=TEXT),
            ],
        ),
    )


def slider_row(label: str, value: ft.Text, slider: ft.Slider) -> ft.Column:
    """A slider with its name and value above it."""
    return ft.Column(
        spacing=0,
        controls=[
            ft.Row(
                margin=ft.Margin.symmetric(horizontal=12),
                controls=[ft.Text(label, size=15, color=MUTED, expand=True), value],
            ),
            ft.Container(height=40, content=slider),
        ],
    )


def slider(
    low: float, high: float, value: float, on_change: ft.ControlEventHandler[ft.Slider]
) -> ft.Slider:
    """One of the two sliders that reshape the figure."""
    return ft.Slider(
        min=low,
        max=high,
        value=value,
        padding=ft.Padding.symmetric(horizontal=12),
        inactive_color=EDGE,
        thumb_color=TEXT,
        on_change=on_change,
    )


def value_text(value: str) -> ft.Text:
    """A slider's value, next to its name."""
    return ft.Text(value, size=17, weight=ft.FontWeight.W_800, color=TEXT)


def round_button(
    icon: ft.IconData,
    tooltip: str,
    on_click: ft.ControlEventHandler[ft.IconButton],
    selected_icon: ft.IconData | None = None,
) -> ft.IconButton:
    """A round button in the header; `selected_icon` shows while it is selected."""
    return ft.IconButton(
        icon=icon,
        selected_icon=selected_icon,
        tooltip=tooltip,
        disabled_color=ft.Colors.with_opacity(0.3, TEXT),
        bgcolor=PANEL,
        on_click=on_click,
    )


@ft.control(isolated=True)
class Paper(cv.Canvas):
    """The paper's grain: drawn once per size, then page.update() skips it."""


async def main(page: ft.Page):
    page.title = "Harmonograph"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    page.bgcolor = DESK
    page.decoration = ft.BoxDecoration(
        gradient=ft.RadialGradient(
            center=ft.Alignment(0, -0.35), radius=1.0, colors=["#2A221B", DESK]
        )
    )
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed="#7DB4F0")
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 420, 860  # phone-shaped

    # `run` grows whenever the pen must stop (pause, a new figure, a slider), which ends the
    # drawing task; `frame` is how far the pen got (FRAMES when the figure is done).
    state = {"ratio": "2:3", "size": None, "run": 0, "frame": 0, "paused": False}
    drawing = {"points": [], "t": np.zeros(0)}  # the path in canvas pixels, and its times
    pendulums = (Pendulum(), Pendulum())

    def phase() -> float:
        """The Phase slider, in radians."""
        return math.radians(round(phase_slider.value))

    def paper_scale() -> tuple[float, float]:
        """Pixels per unit of swing: the figure fills the paper, a little taller on a tall sheet."""
        width, height = state["size"]
        sx = min(width, height) / 2 - 20
        return sx, min(height / 2 - 20, sx * 1.2)

    def new_figure():
        """Compute the whole path for the ratio and the sliders, in the canvas' pixels."""
        a, b, _, _ = FIGURES[state["ratio"]]
        width, height = state["size"]
        points, drawing["t"] = harmonograph(a, b, phase(), friction_slider.value)
        drawing["points"] = (points * paper_scale() + (width / 2, height / 2)).round(1).tolist()

    def show(frame: int):
        """The figure as far as the pen got after `frame` frames, and the pendulums at that time."""
        state["frame"] = frame
        points, (a, b, ink_color, _) = drawing["points"], FIGURES[state["ratio"]]
        upto = max(2, round(len(points) * frame / FRAMES))
        line = cv.Points(
            points=points[:upto], point_mode=cv.PointMode.POLYGON, paint=stroke(ink_color, 1.05)
        )
        x, y = points[upto - 1]
        nib_halo.x, nib_halo.y, nib.x, nib.y = x, y, x, y
        ink.shapes = [line, nib_halo, nib] if frame < FRAMES else [line]

        t, friction = float(drawing["t"][upto - 1]), friction_slider.value
        (width, height), (sx, sy) = state["size"], paper_scale()
        pendulums[0].place(SWING * (x - width / 2) / sx, SWING * reach(a, phase(), friction, t))
        pendulums[1].place(SWING * (y - height / 2) / sy, SWING * reach(b, phase(), friction, t))
        swing_text.value = f"Swing {100 * swing_left(friction, t):.0f}%"
        points_text.value = f"{upto:,} points"
        pause_button.selected = state["paused"]
        pause_button.disabled = frame >= FRAMES  # nothing to pause once the figure is done
        page.update()

    async def draw(run: int):
        """Move the pen along the path, a little further each frame, from where it stopped."""
        loop = asyncio.get_running_loop()
        next_frame = loop.time()
        for frame in range(state["frame"] + 1, FRAMES + 1):
            if state["run"] != run:  # paused, or another figure started
                return
            show(frame)
            next_frame += 1 / FPS
            await asyncio.sleep(max(0.0, next_frame - loop.time()))

    def keep_drawing():
        """Start a drawing task from where the pen is."""
        state["run"] += 1
        state["paused"] = False
        page.run_task(draw, state["run"])

    async def draw_again():
        """A fresh sheet: the old ink fades, then the pen draws the figure from the start."""
        state["run"] += 1
        run = state["run"]
        ink.opacity = 0
        page.update()
        await asyncio.sleep(0.25)
        if state["run"] != run:  # a slider or another chip took over meanwhile
            return
        ink.opacity = 1
        new_figure()
        show(0)
        keep_drawing()

    def use_ratio(name: str):
        """Pick a ratio: its chip lights up and everything takes its ink."""
        state["ratio"] = name
        a, b, ink_color, bright = FIGURES[name]
        for chip in chips.controls:
            picked = chip.data == name
            chip.bgcolor = ft.Colors.with_opacity(0.16, bright) if picked else PANEL
            chip.border = ft.Border.all(1.5, bright if picked else EDGE)
        phase_slider.active_color = friction_slider.active_color = bright
        ratio_text.value, ratio_text.color = f"{a} : {b}", bright
        nib_halo.paint = ft.Paint(color=ft.Colors.with_opacity(0.28, ink_color))
        for pendulum in pendulums:
            pendulum.paint(bright)

    async def handle_chip_click(e: ft.Event[ft.Container]):
        use_ratio(e.control.data)
        await draw_again()

    def toggle_pause():
        """Stop the pen where it is, or let it go on from there."""
        if state["frame"] >= FRAMES or ink.opacity == 0:  # done, or a fresh sheet is coming
            return
        if state["paused"]:
            keep_drawing()
        else:
            state["run"] += 1  # ends the drawing task
            state["paused"] = True
            show(state["frame"])

    def reshape():
        """While a slider moves, the finished figure follows it."""
        state["run"] += 1  # stops the pen
        state["paused"] = False
        phase_text.value = f"{round(phase_slider.value)}°"
        friction_text.value = f"{friction_slider.value:.1f}"
        ink.opacity = 1
        new_figure()
        show(FRAMES)

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.ctrl or e.alt or e.meta:  # leave shortcuts like Ctrl+R to the browser
            return
        if e.key == " ":
            toggle_pause()
        elif e.key == "R":
            await draw_again()

    def handle_resize(e: cv.CanvasResizeEvent):
        first = state["size"] is None
        state["size"] = (e.width, e.height)
        grain.shapes = [
            cv.Points(
                points=grain_points(e.width, e.height),
                point_mode=cv.PointMode.POINTS,
                paint=stroke(GRAIN, 1.3),
            )
        ]
        grain.update()
        new_figure()  # a running drawing goes on with the new size
        show(state["frame"])
        if first:
            keep_drawing()

    page.on_keyboard_event = handle_keyboard_event
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                width=388,  # phone-shaped, centered in a wide window
                expand=True,
                spacing=12,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        "Harmonograph",
                                        size=28,
                                        weight=ft.FontWeight.W_800,
                                        color=TEXT,
                                    ),
                                    ft.Text("Two pendulums, one pen", size=15, color=MUTED),
                                ],
                            ),
                            pause_button := round_button(
                                ft.Icons.PAUSE_ROUNDED,
                                "Pause or go on",
                                toggle_pause,
                                selected_icon=ft.Icons.PLAY_ARROW_ROUNDED,  # while paused
                            ),
                            round_button(ft.Icons.REPLAY_ROUNDED, "Draw again", draw_again),
                        ]
                    ),
                    ft.Container(
                        expand=True,
                        border_radius=16,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        border=ft.Border.all(1, PAPER_EDGE),
                        gradient=ft.RadialGradient(
                            center=ft.Alignment(0, -0.1), radius=0.95, colors=[PAPER, PAPER_EDGE]
                        ),
                        shadow=ft.BoxShadow(
                            blur_radius=28,
                            offset=ft.Offset(0, 12),
                            color=ft.Colors.with_opacity(0.55, "#000000"),
                        ),
                        content=ft.Stack(
                            expand=True,
                            fit=ft.StackFit.EXPAND,
                            controls=[
                                grain := Paper(expand=True),
                                ink := cv.Canvas(
                                    expand=True,
                                    resize_interval=100,
                                    on_resize=handle_resize,
                                    animate_opacity=ft.Animation(250),
                                    # Off the paper until the canvas reports its size.
                                    shapes=[
                                        nib_halo := cv.Circle(x=-50, y=-50, radius=9),
                                        nib := cv.Circle(
                                            x=-50,
                                            y=-50,
                                            radius=3.4,
                                            paint=ft.Paint(color="#1C1917"),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=20,
                        border=ft.Border.all(1, EDGE),
                        padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                        content=ft.Row(
                            controls=[
                                pendulum_column("X pendulum", pendulums[0]),
                                ft.Column(
                                    expand=True,
                                    spacing=0,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text("Swings", size=13, color=MUTED),
                                        ratio_text := ft.Text(size=30, weight=ft.FontWeight.W_900),
                                        swing_text := ft.Text(size=14, color=MUTED),
                                        points_text := ft.Text(size=14, color=MUTED),
                                    ],
                                ),
                                pendulum_column("Y pendulum", pendulums[1]),
                            ]
                        ),
                    ),
                    chips := ft.Row(
                        spacing=8,
                        controls=[ratio_chip(name, handle_chip_click) for name in FIGURES],
                    ),
                    ft.Column(
                        spacing=0,
                        controls=[
                            slider_row(
                                "Phase",
                                phase_text := value_text("90°"),
                                phase_slider := slider(0, 180, 90, reshape),
                            ),
                            slider_row(
                                "Friction",
                                friction_text := value_text(f"{FRICTION[2]:.1f}"),
                                friction_slider := slider(*FRICTION, reshape),
                            ),
                        ],
                    ),
                ],
            ),
        )
    )
    use_ratio(state["ratio"])
    page.update()  # the canvas' first size starts the pen


if __name__ == "__main__":
    ft.run(main)

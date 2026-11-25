import asyncio
import colorsys
import time

import flet as ft
import flet.canvas as cv
import numpy as np

BIRDS = 150  # how many birds a fresh sky starts with
VIEW, CROWD = 52.0, 18.0  # a bird sees neighbors within VIEW px and keeps CROWD px away from them
ALIGN, COHERE, SEPARATE = 0.07, 0.005, 0.32  # how hard each rule steers at strength 1.0
MIN_SPEED, MAX_SPEED = 2.4, 4.4  # px per frame, at 30 frames a second
EDGE, TURN = 50.0, 0.35  # birds closer than EDGE px to a side turn back this hard
SCARE_RADIUS = 150.0  # px around a tap that the birds flee
TRAIL = 11  # frames of trail behind each bird
RULE_ICONS = {
    "Separation": ft.Icons.OPEN_IN_FULL_ROUNDED,
    "Alignment": ft.Icons.NORTH_EAST_ROUNDED,
    "Cohesion": ft.Icons.CENTER_FOCUS_STRONG_ROUNDED,
}

BG, PANEL, INK, MUTED, SKY = "#04060B", "#0D111C", "#F8FAFC", "#8B95A7", "#38BDF8"


def hue(fraction: float) -> str:
    """A bright color at this point of the color wheel (0 to 1), as "#RRGGBB"."""
    red, green, blue = colorsys.hls_to_rgb(fraction, 0.66, 0.9)
    return f"#{round(red * 255):02X}{round(green * 255):02X}{round(blue * 255):02X}"


HUES = [hue(i / 36) for i in range(36)]  # one color for every 10 degrees of heading
TRAIL_COLORS = 12  # trails use fewer colors: they are faint anyway, and it means fewer shapes


def random_birds(
    rng: np.random.Generator, count: int, width: float, height: float
) -> tuple[np.ndarray, np.ndarray]:
    """Positions and velocities of count birds at random spots, flying random ways."""
    pos = rng.uniform(0.15, 0.85, (count, 2)) * (width, height)  # away from the sides
    angle = rng.uniform(0, 2 * np.pi, count)
    return pos, 3.2 * np.stack([np.cos(angle), np.sin(angle)], 1)


def flock_step(
    pos: np.ndarray,
    vel: np.ndarray,
    strength: dict[str, float],
    size: tuple[float, float],
    scare: tuple[float, float, float] | None,
    rng: np.random.Generator,
):
    """One frame of the three rules for every bird at once (pos and vel change in place)."""
    offset = pos[None] - pos[:, None]  # offset[i, j]: from bird i to bird j
    dist = np.hypot(offset[..., 0], offset[..., 1])
    np.fill_diagonal(dist, np.inf)  # a bird doesn't see itself
    seen = dist < VIEW  # who sees whom: N x N
    count = seen.sum(1, keepdims=True)
    n = np.maximum(count, 1)

    align = (seen[..., None] * vel).sum(1) / n - vel  # fly the way the neighbors fly
    cohere = (seen[..., None] * offset).sum(1) / n  # move toward their middle
    close = dist < CROWD  # step away from the ones too close, more from the closest
    apart = -(close[..., None] * offset / np.maximum(dist, 1)[..., None] ** 2).sum(1) * CROWD / 4
    steer = ALIGN * strength["Alignment"] * align + COHERE * strength["Cohesion"] * cohere
    steer *= count > 0  # a bird that sees nobody keeps its own way
    steer += SEPARATE * strength["Separation"] * apart

    width, height = size  # turn back softly near the sides
    steer[:, 0] += TURN * ((pos[:, 0] < EDGE) * 1.0 - (pos[:, 0] > width - EDGE))
    steer[:, 1] += TURN * ((pos[:, 1] < EDGE) * 1.0 - (pos[:, 1] > height - EDGE))
    top_speed = MAX_SPEED
    if scare is not None:  # fly away from a tap, faster than usual
        x, y, fear = scare
        away = pos - (x, y)
        d = np.hypot(away[:, 0], away[:, 1])
        near = d < SCARE_RADIUS
        push = 2.2 * fear * (1 - d[near] / SCARE_RADIUS) / np.maximum(d[near], 1)
        steer[near] += push[:, None] * away[near]
        top_speed = MAX_SPEED * (1 + 1.2 * fear)
    steer += rng.normal(0, 0.04, vel.shape)  # a little life
    vel += steer
    speed = np.hypot(vel[:, 0], vel[:, 1])[:, None]
    vel *= np.clip(speed, MIN_SPEED, top_speed) / np.maximum(speed, 1e-6)
    pos += vel


def heading_index(vel: np.ndarray, steps: int) -> np.ndarray:
    """Which of `steps` equal slices of the compass each bird flies toward."""
    angle = np.arctan2(vel[:, 1], vel[:, 0])
    return np.round((angle + np.pi) / (2 * np.pi) * steps).astype(int) % steps


def bird_shapes(pos: np.ndarray, vel: np.ndarray) -> list[cv.Points]:
    """One shape per color: the arrowheads of all birds flying that way, as line segments."""
    ahead = vel / np.hypot(vel[:, 0], vel[:, 1])[:, None]
    side = np.stack([-ahead[:, 1], ahead[:, 0]], 1)
    nose, tail = pos + 6 * ahead, pos - 3 * ahead
    left, right = pos - 4 * ahead + 4 * side, pos - 4 * ahead - 4 * side
    ends = np.stack([left, nose, right, nose, tail, nose], 1).round(1)  # 3 strokes per bird
    colors = heading_index(vel, len(HUES))
    return [
        cv.Points(
            points=ends[colors == c].reshape(-1, 2).tolist(),
            point_mode=cv.PointMode.LINES,
            paint=ft.Paint(color=HUES[c], stroke_width=2.4, stroke_cap=ft.StrokeCap.ROUND),
        )
        for c in np.unique(colors)
    ]


def trail_shapes(history: np.ndarray, colors: np.ndarray) -> list[cv.Points]:
    """Each bird's last positions as line segments, one shape per color, older ones fainter."""
    shapes = []
    history = history[::2]  # every other frame: the same curve with half the points
    half = history.shape[0] // 2
    for c in np.unique(colors):
        birds = history[:, colors == c]  # (frames, birds of this color, 2)
        for frames, opacity in ((slice(0, half + 1), 0.14), (slice(half, None), 0.38)):
            part = birds[frames]
            segments = np.stack([part[:-1], part[1:]], 2).reshape(-1, 2)  # pairs of points
            color = ft.Colors.with_opacity(opacity, HUES[c * len(HUES) // TRAIL_COLORS])
            shapes.append(
                cv.Points(
                    points=segments.round(1).tolist(),
                    point_mode=cv.PointMode.LINES,
                    paint=ft.Paint(color=color, stroke_width=1.6, stroke_cap=ft.StrokeCap.ROUND),
                )
            )
    return shapes


def ripple_shape(x: float, y: float, age: float) -> cv.Circle:
    """A white ring that grows and fades around a tap (age goes from 0 to 1)."""
    return cv.Circle(
        x=x,
        y=y,
        radius=20 + 160 * age,
        paint=ft.Paint(
            color=ft.Colors.with_opacity(0.5 * (1 - age), ft.Colors.WHITE),
            style=ft.PaintingStyle.STROKE,
            stroke_width=2.5,
        ),
    )


def slider_row(label: ft.Control, slider: ft.Slider, amount: ft.Text) -> ft.Row:
    """A label on the left, a slider in the middle and its value on the right."""
    return ft.Row(height=46, spacing=2, controls=[label, slider, amount])


def amount_text(value: str) -> ft.Text:
    """The value shown at the right end of a slider row."""
    return ft.Text(
        value, width=40, text_align=ft.TextAlign.RIGHT, color=MUTED, weight=ft.FontWeight.W_600
    )


def button(
    label: str,
    icon: ft.IconData,
    on_click: ft.ControlEventHandler[ft.Button],
    kind: type[ft.Button] = ft.FilledTonalButton,
) -> ft.Button:
    """One of the big buttons under the sliders."""
    return kind(
        label,
        icon=icon,
        on_click=on_click,
        expand=True,
        height=50,
        style=ft.ButtonStyle(text_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_700)),
    )


async def main(page: ft.Page):
    page.title = "Boids"
    page.padding = ft.Padding.symmetric(horizontal=16)
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=SKY)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
        hint = "Tap the sky to scare them"
    else:  # ft.PagePlatform.MACOS, WINDOWS, LINUX, or a browser on a computer
        hint = "Click the sky to scare them"
        if not page.web:
            page.window.width, page.window.height = 420, 880  # phone-shaped

    rng = np.random.default_rng()
    flock = {  # the birds (NumPy arrays once the canvas has a size), tap effects and timings
        "pos": None,
        "vel": None,
        "history": None,
        "size": (0.0, 0.0),
        "scare": None,
        "ripples": [],
        "frame_ms": [],
    }
    strength = {name: 1.0 for name in RULE_ICONS}  # 0 switches a rule off
    state = {"running": True, "online": True, "closed": False}
    show_rule = {}  # rule name: the function that shows its current strength

    def draw():
        """Put this frame's trails, tap ripples and birds on the canvas."""
        pos, vel = flock["pos"], flock["vel"]
        shapes = trail_shapes(flock["history"], heading_index(vel, TRAIL_COLORS))
        shapes += [ripple_shape(*ripple) for ripple in flock["ripples"]]
        canvas.shapes = shapes + bird_shapes(pos, vel)  # one list for the whole frame
        page.update()

    def scatter():
        """Drop the birds at random spots of the sky, flying every which way."""
        width, height = flock["size"]
        flock["pos"], flock["vel"] = random_birds(rng, int(birds.value), width, height)
        flock["history"] = np.repeat(flock["pos"][None], TRAIL, 0)
        flock.update(scare=None, ripples=[])

    def fly():
        """Move every bird one frame and draw it."""
        started = time.perf_counter()
        scare = flock["scare"]
        flock_step(flock["pos"], flock["vel"], strength, flock["size"], scare, rng)
        if scare is not None:
            fear = scare[2] - 1 / 24  # fades in about 0.8 s
            flock["scare"] = (scare[0], scare[1], fear) if fear > 0 else None
        flock["ripples"] = [(x, y, age + 0.05) for x, y, age in flock["ripples"] if age < 0.95]
        flock["history"] = np.concatenate([flock["history"][1:], flock["pos"][None]])
        draw()
        flock["frame_ms"].append((time.perf_counter() - started) * 1000)
        if len(flock["frame_ms"]) == 30:  # once a second: a number you can read
            ms_text.value = f"{sum(flock['frame_ms']) / 30:.1f} ms"
            flock["frame_ms"] = []

    async def flock_loop():
        """About 30 times a second: move the birds while the sky is running."""
        while not state["closed"]:
            next_frame = time.monotonic() + 1 / 30
            # Paused by the button, or while a web tab is closed; waits for the canvas size.
            if state["running"] and state["online"] and flock["pos"] is not None:
                fly()
            await asyncio.sleep(next_frame - time.monotonic())  # the rest of this frame

    def handle_canvas_resize(e: cv.CanvasResizeEvent):
        flock["size"] = (e.width, e.height)  # the birds turn back at the new sides
        if flock["pos"] is None and e.width > 0 and e.height > 0:  # the first real size
            scatter()
            draw()

    def handle_tap_down(e: ft.TapEvent[ft.GestureDetector]):
        if state["running"]:
            x, y = e.local_position.x, e.local_position.y
            flock["scare"] = (x, y, 1.0)
            flock["ripples"].append((x, y, 0.0))

    def handle_birds_change(e: ft.Event[ft.Slider]):
        count, pos, vel = int(e.control.value), flock["pos"], flock["vel"]
        birds_text.value = str(count)
        if count < len(pos):  # the last birds fly off
            flock["pos"], flock["vel"] = pos[:count], vel[:count]
            flock["history"] = flock["history"][:, :count]
        else:  # new birds join at random spots
            new_pos, new_vel = random_birds(rng, count - len(pos), *flock["size"])
            flock["pos"] = np.concatenate([pos, new_pos])
            flock["vel"] = np.concatenate([vel, new_vel])
            new_history = np.repeat(new_pos[None], TRAIL, 0)
            flock["history"] = np.concatenate([flock["history"], new_history], 1)
        draw()

    def set_running(running: bool):
        """Run or pause the flock, and switch the Pause button."""
        state["running"] = running
        pause_button.content = "Pause" if running else "Resume"
        pause_button.icon = ft.Icons.PAUSE_ROUNDED if running else ft.Icons.PLAY_ARROW_ROUNDED
        page.update()

    def handle_reset(e: ft.Event[ft.FilledTonalButton]):
        for name, show in show_rule.items():
            strength[name] = 1.0
            show()
        birds.value, birds_text.value = BIRDS, str(BIRDS)
        scatter()
        set_running(True)
        draw()

    def rule_row(name: str, icon: ft.IconData) -> ft.Row:
        """A rule's on/off chip, its strength slider and the strength in numbers."""
        saved = {"strength": 1.0}  # what switching the rule back on restores

        def show():
            """Show the rule's strength: on the chip, the slider and the number."""
            on = strength[name] > 0
            chip.bgcolor = ft.Colors.with_opacity(0.14 if on else 0.0, ft.Colors.WHITE)
            chip.border = ft.Border.all(1.2, ft.Colors.with_opacity(0.0 if on else 0.35, INK))
            label.color, symbol.color = (INK, SKY) if on else (MUTED, MUTED)
            symbol.icon = icon if on else ft.Icons.BLOCK_ROUNDED
            slider.value = strength[name]
            amount.value = f"{strength[name]:.1f}" if on else "off"
            page.update()

        def handle_chip_click(e: ft.Event[ft.Container]):
            if strength[name] > 0:
                saved["strength"], strength[name] = strength[name], 0.0
            else:
                strength[name] = saved["strength"]
            show()

        def handle_slider_change(e: ft.Event[ft.Slider]):
            strength[name] = e.control.value
            show()

        show_rule[name] = show
        return slider_row(
            chip := ft.Container(
                width=140,
                height=40,
                border_radius=20,
                bgcolor=ft.Colors.with_opacity(0.14, ft.Colors.WHITE),
                border=ft.Border.all(1.2, ft.Colors.TRANSPARENT),
                animate=ft.Animation(200),
                on_click=handle_chip_click,
                content=ft.Row(
                    spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        symbol := ft.Icon(icon, size=18, color=SKY),
                        label := ft.Text(name, size=14, weight=ft.FontWeight.W_700, color=INK),
                    ],
                ),
            ),
            slider := ft.Slider(
                min=0,
                max=2,
                divisions=20,
                round=1,
                value=1,
                label="{value}",
                expand=True,
                padding=ft.Padding.symmetric(horizontal=14),
                on_change=handle_slider_change,
            ),
            amount := amount_text("1.0"),
        )

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                spacing=10,
                controls=[
                    ft.Row(
                        margin=ft.Margin.only(top=8),
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        "Boids", size=28, weight=ft.FontWeight.W_800, color=INK
                                    ),
                                    ft.Text(hint, size=15, color=MUTED),
                                ],
                            ),
                            ft.Column(
                                spacing=0,
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                                controls=[
                                    ft.Text("Python per frame", size=13, color=MUTED),
                                    ms_text := ft.Text(
                                        "–", size=22, weight=ft.FontWeight.W_800, color=SKY
                                    ),
                                ],
                            ),
                        ],
                    ),
                    ft.Container(
                        expand=True,
                        border_radius=24,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        border=ft.Border.all(1, PANEL),
                        gradient=ft.RadialGradient(
                            center=ft.Alignment(0, -0.1), radius=0.9, colors=["#0B1426", BG]
                        ),
                        content=(
                            canvas := cv.Canvas(
                                expand=True,
                                on_resize=handle_canvas_resize,
                                content=ft.GestureDetector(
                                    mouse_cursor=ft.MouseCursor.CLICK, on_tap_down=handle_tap_down
                                ),
                            )
                        ),
                    ),
                    ft.Column(
                        spacing=0,
                        controls=[
                            *[rule_row(name, icon) for name, icon in RULE_ICONS.items()],
                            slider_row(
                                ft.Row(
                                    width=140,
                                    spacing=6,
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    controls=[
                                        ft.Icon(ft.Icons.FLUTTER_DASH, size=18, color=SKY),
                                        ft.Text(
                                            "Birds", size=14, weight=ft.FontWeight.W_700, color=INK
                                        ),
                                    ],
                                ),
                                birds := ft.Slider(
                                    min=20,
                                    max=300,
                                    divisions=28,
                                    value=BIRDS,
                                    label="{value}",
                                    expand=True,
                                    padding=ft.Padding.symmetric(horizontal=14),
                                    on_change=handle_birds_change,
                                ),
                                birds_text := amount_text(str(BIRDS)),
                            ),
                        ],
                    ),
                    ft.Row(
                        margin=ft.Margin.only(bottom=12),
                        spacing=10,
                        controls=[
                            pause_button := button(
                                "Pause",
                                ft.Icons.PAUSE_ROUNDED,
                                lambda: set_running(not state["running"]),
                                ft.FilledButton,
                            ),
                            button("Reset", ft.Icons.REPLAY_ROUNDED, handle_reset),
                        ],
                    ),
                ],
            ),
        )
    )

    # The loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends.
    page.on_disconnect = lambda e: state.update(online=False)
    page.on_connect = lambda e: state.update(online=True)
    page.on_close = lambda e: state.update(closed=True)
    page.run_task(flock_loop)


if __name__ == "__main__":
    ft.run(main)

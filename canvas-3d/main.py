import asyncio
import math
import time

import flet as ft
import flet.canvas as cv

from renderer import (
    LIGHT_COLORS,
    RAMPS,
    SOLIDS,
    light_direction,
    project,
    solid_shapes,
    wire_shapes,
)

BG, PANEL, BOARD, EDGE = "#071017", "#0F1D27", "#0A161F", "#173040"
INK, MUTED, MINT = "#EEF8F6", "#86A3AE", "#5EEAD4"
SPIN = 0.55  # radians a second around the vertical axis when nobody drags
REST = 0.5  # the tilt it settles back to, in radians: seen a little from above
DRAG = 0.011  # radians per pixel of drag
LIGHT_ANGLE = -40  # where the lamp starts: degrees around the solid, to the left of the eye


def soft(color: str, opacity: float, cx: float, cy: float, radius: float) -> ft.Paint:
    """A color that fades out from (cx, cy) to nothing at radius."""
    return ft.Paint(
        gradient=ft.PaintRadialGradient(
            center=(cx, cy),
            radius=radius,
            colors=[ft.Colors.with_opacity(opacity, color), ft.Colors.TRANSPARENT],
        )
    )


def backdrop(width: float, height: float, glow: str) -> list[cv.Shape]:
    """A soft glow behind the solid and a shadow under it."""
    cx, cy, r, floor = width / 2, height * 0.48, min(width, height) * 0.62, height * 0.82
    shadow = soft("#000000", 0.5, cx, floor, 120)
    return [
        cv.Circle(x=cx, y=cy, radius=r, paint=soft(glow, 0.2, cx, cy, r)),
        cv.Oval(x=cx - 120, y=floor - 14, width=240, height=28, paint=shadow),
    ]


def solid_chip(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A big round button that picks a solid."""
    return ft.Container(
        expand=True,
        height=50,
        border_radius=25,
        data=name,
        on_click=on_click,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(name, size=17, weight=ft.FontWeight.W_800),
    )


def swatch(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A round dot that picks a light color."""
    return ft.Container(
        width=28,
        height=28,
        border_radius=14,
        bgcolor=LIGHT_COLORS[name][3],  # the ramp's brightest color
        data=name,
        tooltip=name,
        on_click=on_click,
        animate=ft.Animation(200),
    )


async def main(page: ft.Page):
    page.title = "3D on a 2D Canvas"
    page.padding = ft.Padding.symmetric(horizontal=16)
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=MINT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 440, 900  # phone-shaped

    view = {  # what is shown and how it moves
        "solid": "Torus",
        "pitch": REST,
        "yaw": 0.4,
        "pitch_speed": 0.0,
        "yaw_speed": SPIN,
        "dragging": False,
        "auto_spin": True,
        "wireframe": False,
        "light": "Mint",
        "lamp": light_direction(LIGHT_ANGLE),
        "switched": 0.0,  # when the solid last changed, for the grow-in
        "size": (0.0, 0.0),
    }
    state = {"online": True, "closed": False}

    def draw():
        """Project the solid and put this frame's shapes on the canvas."""
        width, height = view["size"]
        ramp = RAMPS[view["light"]]
        grow = min(1.0, (time.monotonic() - view["switched"]) / 0.45)  # a new solid grows in
        size = min(width, height) * 0.3 * (1 - 0.35 * (1 - grow) ** 3)
        solid, pitch, yaw = SOLIDS[view["solid"]], view["pitch"], view["yaw"]
        found = project(solid, pitch, yaw, view["lamp"], size, width / 2, height * 0.48)
        faces = wire_shapes(*found, ramp) if view["wireframe"] else solid_shapes(*found, ramp)
        canvas.shapes = backdrop(width, height, ramp[200]) + faces
        page.update()

    def move(dt: float):
        """Let the solid coast: with auto-spin back into a gentle spin, else slowly to a stop."""
        if view["dragging"]:
            return
        fade = math.exp(-dt / 1.2)
        if view["auto_spin"]:
            # The spin settles back to the idle spin; the tilt springs back to the nearest
            # resting angle (a whole number of flips away).
            view["yaw_speed"] = SPIN + (view["yaw_speed"] - SPIN) * fade
            rest = REST + 2 * math.pi * round((view["pitch"] - REST) / (2 * math.pi))
            view["pitch_speed"] += (-7 * (view["pitch"] - rest) - 3.6 * view["pitch_speed"]) * dt
        else:
            view["yaw_speed"] *= fade
            view["pitch_speed"] *= fade
        view["pitch"] += view["pitch_speed"] * dt
        view["yaw"] += view["yaw_speed"] * dt

    async def spin_loop():
        """About 30 times a second: move and draw the solid; show the frame rate once a second."""
        last = since = time.monotonic()
        frames = 0
        while not state["closed"]:
            now = time.monotonic()
            next_frame = now + 1 / 30
            dt, last = min(now - last, 0.1), now
            # Paused while a web tab is closed; waits for the canvas size.
            if state["online"] and view["size"][0] > 0:
                move(dt)
                frames += 1
                if now - since >= 1:
                    faces = len(SOLIDS[view["solid"]][1])
                    stats.value = f"{faces} faces · {frames / (now - since):.0f} fps"
                    frames, since = 0, now
                draw()
            else:
                frames, since = 0, now  # count afresh once it goes on
            await asyncio.sleep(next_frame - time.monotonic())  # the rest of this frame

    def handle_canvas_resize(e: cv.CanvasResizeEvent):
        view["size"] = (e.width, e.height)

    def handle_pan_start(e: ft.DragStartEvent[ft.GestureDetector]):
        view["dragging"] = True
        hint.opacity = 0
        hint.update()

    def handle_pan_update(e: ft.DragUpdateEvent[ft.GestureDetector]):
        view["yaw"] += e.local_delta.x * DRAG  # sideways turns it, up and down tilts it
        view["pitch"] += e.local_delta.y * DRAG

    def handle_pan_end(e: ft.DragEndEvent[ft.GestureDetector]):
        view["yaw_speed"] = e.velocity.x * DRAG  # it keeps the finger's speed, then slows down
        view["pitch_speed"] = e.velocity.y * DRAG
        view["dragging"] = False

    def show_choices():
        """Highlight the chosen solid and light color, then update."""
        for chip in chips.controls:
            chosen = chip.data == view["solid"]
            chip.bgcolor = MINT if chosen else PANEL
            chip.content.color = BG if chosen else INK
        for dot in swatches.controls:
            dot.border = ft.Border.all(
                3, INK if dot.data == view["light"] else ft.Colors.TRANSPARENT
            )
        page.update()

    def handle_solid_click(e: ft.Event[ft.Container]):
        view["solid"] = e.control.data
        view["switched"] = time.monotonic()
        show_choices()

    def handle_light_click(e: ft.Event[ft.Container]):
        view["light"] = e.control.data
        show_choices()

    def handle_angle_change(e: ft.Event[ft.Slider]):
        view["lamp"] = light_direction(e.control.value)

    def handle_auto_spin_change(e: ft.Event[ft.Switch]):
        view["auto_spin"] = e.control.value

    def handle_wireframe_change(e: ft.Event[ft.Switch]):
        view["wireframe"] = e.control.value

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                spacing=12,
                controls=[
                    ft.Column(
                        spacing=0,
                        margin=ft.Margin.only(top=8),
                        controls=[
                            ft.Text(
                                "NUMPY 3D MATH", size=13, weight=ft.FontWeight.W_800, color=MINT
                            ),
                            ft.Text(
                                "3D on a 2D Canvas", size=28, weight=ft.FontWeight.W_900, color=INK
                            ),
                        ],
                    ),
                    ft.Container(
                        expand=True,
                        bgcolor=BOARD,
                        border_radius=24,
                        border=ft.Border.all(1, EDGE),
                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                        content=ft.Stack(
                            expand=True,
                            controls=[
                                ft.GestureDetector(
                                    left=0,
                                    top=0,
                                    right=0,
                                    bottom=0,
                                    drag_interval=16,
                                    mouse_cursor=ft.MouseCursor.GRAB,
                                    on_pan_start=handle_pan_start,
                                    on_pan_update=handle_pan_update,
                                    on_pan_end=handle_pan_end,
                                    content=(
                                        canvas := cv.Canvas(
                                            expand=True,
                                            resize_interval=0,
                                            on_resize=handle_canvas_resize,
                                        )
                                    ),
                                ),
                                hint := ft.Row(
                                    left=0,
                                    right=0,
                                    bottom=20,
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    spacing=6,
                                    animate_opacity=ft.Animation(300),
                                    controls=[
                                        ft.Icon(ft.Icons.SWIPE_ROUNDED, size=20, color=MUTED),
                                        ft.Text(
                                            "Drag to spin it",
                                            size=15,
                                            color=MUTED,
                                            weight=ft.FontWeight.W_600,
                                        ),
                                    ],
                                ),
                                ft.Container(
                                    left=14,
                                    top=12,
                                    padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                    border_radius=14,
                                    bgcolor=ft.Colors.with_opacity(0.7, PANEL),
                                    content=(
                                        stats := ft.Text(
                                            f"{len(SOLIDS['Torus'][1])} faces",
                                            size=13,
                                            color=MUTED,
                                            weight=ft.FontWeight.W_600,
                                        )
                                    ),
                                ),
                            ],
                        ),
                    ),
                    chips := ft.Row(
                        spacing=8,
                        controls=[solid_chip(name, handle_solid_click) for name in SOLIDS],
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=20,
                        margin=ft.Margin.only(bottom=12),
                        padding=ft.Padding.only(left=14, right=14, top=10, bottom=8),
                        content=ft.Column(
                            spacing=4,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Switch(
                                            label="Auto-spin",
                                            value=True,
                                            on_change=handle_auto_spin_change,
                                        ),
                                        ft.Switch(
                                            label="Wireframe", on_change=handle_wireframe_change
                                        ),
                                    ],
                                ),
                                ft.Row(
                                    spacing=6,
                                    controls=[
                                        ft.Icon(ft.Icons.LIGHT_MODE_ROUNDED, size=22, color=MUTED),
                                        ft.Slider(
                                            min=-180,
                                            max=180,
                                            value=LIGHT_ANGLE,
                                            divisions=36,  # 10° steps
                                            label="{value}°",
                                            expand=True,
                                            padding=ft.Padding.symmetric(horizontal=10),
                                            on_change=handle_angle_change,
                                        ),
                                        swatches := ft.Row(
                                            spacing=8,
                                            controls=[
                                                swatch(name, handle_light_click)
                                                for name in LIGHT_COLORS
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
    )
    show_choices()

    # The loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends.
    page.on_disconnect = lambda e: state.update(online=False)
    page.on_connect = lambda e: state.update(online=True)
    page.on_close = lambda e: state.update(closed=True)
    page.run_task(spin_loop)


if __name__ == "__main__":
    ft.run(main)

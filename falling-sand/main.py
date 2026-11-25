import asyncio
import colorsys
import io
import math
import time

import flet as ft
import numpy as np
from PIL import Image

COLS = 100  # the grid is COLS cells wide; its rows follow the box's shape
# 60 rainbow colors in 4 shades each: 240 grain colors plus "empty" fit a 256-color PNG.
HUES, SHADES = 60, 4
HUE_SPEED = 4.5  # rainbow colors per second of pouring: a full turn in about 13 s
STEPS_PER_FRAME = 8  # each step moves a grain at most one cell
FPS = 30

BG, INK, MUTED = "#08070F", "#F8FAFC", "#9A94B0"
ACCENT = "#F5B85A"


def rainbow(hue: int, shade: int) -> tuple[int, int, int]:
    """The RGB color of a grain: one of HUES rainbow colors, a little lighter for each shade."""
    r, g, b = colorsys.hls_to_rgb(hue / HUES, 0.55 + 0.045 * shade, 0.8)
    return round(r * 255), round(g * 255), round(b * 255)


# Color 0 is empty (transparent in the PNG); color 1 + hue * SHADES + shade is a grain.
PALETTE = [0, 0, 0] + [
    c for hue in range(HUES) for shade in range(SHADES) for c in rainbow(hue, shade)
]


def hex_color(hue: float) -> str:
    """The middle shade of a rainbow color, as "#RRGGBB"."""
    r, g, b = rainbow(int(hue), 2)
    return f"#{r:02X}{g:02X}{b:02X}"


def shifted(cells: np.ndarray, dx: int) -> tuple[np.ndarray, np.ndarray]:
    """Views of the cells that can move one column toward dx, and of the cells they move to."""
    return (cells[:, 1:], cells[:, :-1]) if dx < 0 else (cells[:, :-1], cells[:, 1:])


def move(src: np.ndarray, dst: np.ndarray, which: np.ndarray) -> bool:
    """Move the grains picked by `which` from src to dst; True if any moved."""
    dst[which] = src[which]
    src[which] = 0
    return bool(which.any())


def settle(grid: np.ndarray, rng: np.random.Generator, roll: float = 0.0) -> bool:
    """One step for every grain at once; `roll` > 0 lets resting grains roll sideways (a shake)."""
    above, below = grid[:-1], grid[1:]  # 0 = empty cell
    falls = (above > 0) & (below == 0)  # air below a grain
    below[falls] = above[falls]  # all grains fall at once
    above[falls] = 0
    moved = bool(falls.any())
    for dx in rng.permutation((-1, 1)):  # blocked? slide down-left or down-right, in random order
        src, side = shifted(above, dx)
        under, dst = shifted(below, dx)
        chance = rng.random(src.shape) < 0.7  # not every grain at once: piles look more natural
        moved |= move(src, dst, (src > 0) & (under > 0) & (side == 0) & (dst == 0) & chance)
        if roll:
            src, dst = shifted(grid, dx)
            resting = np.ones(grid.shape, dtype=bool)  # on the floor or on another grain
            resting[:-1] = grid[1:] > 0
            chance = rng.random(src.shape) < roll
            moved |= move(src, dst, (src > 0) & shifted(resting, dx)[0] & (dst == 0) & chance)
    return moved


def pour(
    grid: np.ndarray, rng: np.random.Generator, row: float, col: float, radius: float, hue: float
):
    """Drop grains of one rainbow color on the empty cells of a disk around (row, col)."""
    count = round(2 * radius**2)  # the same thickness of sand at every brush size
    angle = rng.uniform(0, 2 * math.pi, count)
    dist = radius * np.sqrt(rng.random(count))
    rows = np.clip(np.round(row + dist * np.sin(angle)), 0, grid.shape[0] - 1).astype(int)
    cols = np.clip(np.round(col + dist * np.cos(angle)), 0, grid.shape[1] - 1).astype(int)
    empty = grid[rows, cols] == 0
    grid[rows[empty], cols[empty]] = 1 + int(hue) * SHADES + rng.integers(0, SHADES, empty.sum())


def erase(grid: np.ndarray, row: float, col: float, radius: float):
    """Empty every cell of the disk around (row, col)."""
    rows, cols = np.ogrid[: grid.shape[0], : grid.shape[1]]
    grid[(rows - row) ** 2 + (cols - col) ** 2 <= radius**2] = 0


def to_png(grid: np.ndarray) -> bytes:
    """The grid as a palette PNG, one pixel per cell, empty cells transparent."""
    image = Image.fromarray(grid, "P")
    image.putpalette(PALETTE)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", compress_level=1, transparency=0)
    return buffer.getvalue()


def button(
    label: str, icon: ft.IconData, on_click: ft.ControlEventHandler[ft.FilledTonalButton]
) -> ft.FilledTonalButton:
    """One of the big buttons under the box."""
    return ft.FilledTonalButton(
        label,
        icon=icon,
        on_click=on_click,
        expand=True,
        height=52,
        style=ft.ButtonStyle(
            padding=ft.Padding.symmetric(horizontal=6),
            text_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_700),
        ),
    )


async def main(page: ft.Page):
    page.title = "Falling Sand"
    page.padding = ft.Padding.symmetric(horizontal=12)
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
        hint = "Drag your finger\nto pour sand"
    else:  # ft.PagePlatform.MACOS, WINDOWS, LINUX, or a browser on a computer
        hint = "Drag the mouse\nto pour sand"
        if not page.web:
            page.window.width, page.window.height = 420, 860  # phone-shaped

    rng = np.random.default_rng()
    sand = {
        "grid": np.zeros((1, COLS), dtype=np.uint8),  # takes the box's shape in new_grid()
        "size": (378.0, 600.0),  # the box, in logical pixels, until it reports its own
        "brush": None,  # (row, col) under the finger while it is down
        "hue": 2.0,
        "shaking": False,
        "running": True,
        "online": True,
        "closed": False,
    }

    def draw():
        """Show the grid, the grain count and the color the sand pours in now."""
        grid = sand["grid"]
        picture.src = to_png(grid)
        grains.value = f"{np.count_nonzero(grid):,}"
        empty_hint.visible = not grid.any()
        sand_dot.color = hex_color(sand["hue"])
        page.update()

    def new_grid():
        """Start over with an empty grid of square cells that fills the box."""
        width, height = sand["size"]
        sand["grid"] = np.zeros((round(COLS * height / width), COLS), dtype=np.uint8)
        subtitle.value = f"{COLS} × {sand['grid'].shape[0]} cells, all in NumPy"
        draw()

    def handle_size_change(e: ft.LayoutSizeChangeEvent[ft.Container]):
        sand["size"] = (e.width, e.height)
        if not sand["grid"].any():  # an empty grid takes the box's new shape
            new_grid()

    def frame() -> bool:
        """Pour or erase under the finger, then let every grain fall; True if anything changed."""
        grid, changed = sand["grid"], False
        if (at := sand["brush"]) is not None:
            if material.selected == ["eraser"]:
                erase(grid, *at, brush_size.value)
            else:
                pour(grid, rng, *at, brush_size.value, sand["hue"])
                sand["hue"] = (sand["hue"] + HUE_SPEED / FPS) % HUES
            changed = True
        if sand["running"]:
            for _ in range(STEPS_PER_FRAME):
                changed |= settle(grid, rng, roll=0.3 if sand["shaking"] else 0.0)
        return changed

    async def sand_loop():
        """About 30 times a second: a new frame, redrawn only when something moved."""
        while not sand["closed"]:
            next_frame = time.monotonic() + 1 / FPS
            if sand["online"] and frame():  # paused while a web tab is closed
                draw()
            await asyncio.sleep(next_frame - time.monotonic())  # the rest of this frame

    def brush_at(point: ft.Offset):
        """Pour or erase at this point of the box, in logical pixels, until the finger lifts."""
        width, height = sand["size"]
        rows, cols = sand["grid"].shape
        sand["brush"] = (point.y / height * rows, point.x / width * cols)

    def handle_pan_down(e: ft.DragDownEvent[ft.GestureDetector]):
        brush_at(e.local_position)

    def handle_pan_update(e: ft.DragUpdateEvent[ft.GestureDetector]):
        brush_at(e.local_position)

    def lift_brush():
        """Stop pouring or erasing: the finger lifted, or a tap never became a drag."""
        sand["brush"] = None

    def set_running(running: bool):
        """Let the grains fall or freeze them, and switch the Pause button."""
        sand["running"] = running
        pause_button.content = "Pause" if running else "Play"
        pause_button.icon = ft.Icons.PAUSE_ROUNDED if running else ft.Icons.PLAY_ARROW_ROUNDED
        shake_button.disabled = not running or sand["shaking"]  # frozen grains can't roll
        page.update()

    async def handle_shake(e: ft.Event[ft.FilledTonalButton]):
        shake_button.disabled = True
        sand["shaking"] = True
        for i in range(12):  # the box jolts left and right, less and less
            box.offset = ft.Offset((-1) ** i * 0.028 * (1 - i / 12), 0)
            page.update()
            await asyncio.sleep(0.075)
        box.offset = ft.Offset(0, 0)
        page.update()
        await asyncio.sleep(0.6)  # the grains keep rolling a moment
        sand["shaking"] = False
        shake_button.disabled = not sand["running"]
        page.update()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        margin=ft.Margin.only(top=8),
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        "Falling Sand",
                                        size=30,
                                        weight=ft.FontWeight.W_800,
                                        color=INK,
                                    ),
                                    subtitle := ft.Text("All in NumPy", size=15, color=MUTED),
                                ],
                            ),
                            ft.Column(
                                spacing=0,
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                                controls=[
                                    ft.Text("Grains", size=13, color=MUTED),
                                    grains := ft.Text(
                                        "0", size=24, weight=ft.FontWeight.W_800, color=ACCENT
                                    ),
                                ],
                            ),
                        ],
                    ),
                    box := ft.Container(
                        expand=True,
                        border_radius=20,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.08, ft.Colors.WHITE)),
                        gradient=ft.LinearGradient(
                            begin=ft.Alignment.TOP_CENTER,
                            end=ft.Alignment.BOTTOM_CENTER,
                            colors=["#1D1838", "#110E20", "#0B0915"],
                        ),
                        animate_offset=ft.Animation(75, ft.AnimationCurve.EASE_IN_OUT),
                        size_change_interval=0,
                        on_size_change=handle_size_change,
                        content=ft.GestureDetector(
                            mouse_cursor=ft.MouseCursor.PRECISE,
                            on_pan_down=handle_pan_down,
                            on_pan_update=handle_pan_update,
                            on_pan_end=lift_brush,
                            on_pan_cancel=lift_brush,
                            content=ft.Stack(
                                fit=ft.StackFit.EXPAND,
                                controls=[
                                    # One pixel per cell, scaled up with sharp pixels.
                                    picture := ft.Image(
                                        src=to_png(sand["grid"]),
                                        fit=ft.BoxFit.FILL,
                                        gapless_playback=True,  # no flicker between frames
                                        filter_quality=ft.FilterQuality.NONE,
                                    ),
                                    empty_hint := ft.Container(
                                        alignment=ft.Alignment.CENTER,
                                        content=ft.Text(
                                            hint,
                                            size=18,
                                            color=MUTED,
                                            text_align=ft.TextAlign.CENTER,
                                        ),
                                    ),
                                ],
                            ),
                        ),
                    ),
                    ft.Row(
                        spacing=4,
                        controls=[
                            material := ft.SegmentedButton(
                                selected=["sand"],
                                show_selected_icon=False,
                                segments=[
                                    ft.Segment(
                                        value="sand",
                                        label="Sand",
                                        icon=(
                                            sand_dot := ft.Icon(
                                                ft.Icons.CIRCLE, size=18, color=hex_color(2.0)
                                            )
                                        ),
                                    ),
                                    ft.Segment(
                                        value="eraser",
                                        label="Eraser",
                                        icon=ft.Icons.CLEANING_SERVICES_ROUNDED,
                                    ),
                                ],
                            ),
                            ft.Icon(
                                ft.Icons.BRUSH_ROUNDED, color=MUTED, margin=ft.Margin.only(left=6)
                            ),
                            brush_size := ft.Slider(
                                min=1, max=8, divisions=7, value=4, label="{value}", expand=True
                            ),
                        ],
                    ),
                    ft.Row(
                        margin=ft.Margin.only(bottom=12),
                        spacing=8,
                        controls=[
                            pause_button := button(
                                "Pause",
                                ft.Icons.PAUSE_ROUNDED,
                                lambda: set_running(not sand["running"]),
                            ),
                            shake_button := button(
                                "Shake", ft.Icons.VIBRATION_ROUNDED, handle_shake
                            ),
                            button("Clear", ft.Icons.DELETE_SWEEP_ROUNDED, new_grid),
                        ],
                    ),
                ],
            ),
        )
    )
    new_grid()  # the box's size_change event reshapes it to fit

    # The loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends.
    page.on_disconnect = lambda e: sand.update(online=False)
    page.on_connect = lambda e: sand.update(online=True)
    page.on_close = lambda e: sand.update(closed=True)
    page.run_task(sand_loop)


if __name__ == "__main__":
    ft.run(main)

import asyncio
import io
import math
import time

import flet as ft
import numpy as np
from PIL import Image

HOME = complex(-0.75, 0.0)  # the whole set
HOME_WIDTH = 2.9  # real-axis span of the first view
ZOOM_STEP = 3
MAX_ZOOM = ZOOM_STEP**14  # deeper views need over a thousand iterations and get slow
DETAIL = 1.25  # grid cells per logical pixel (the quick preview uses half)

BG, PANEL = "#04060C", "#0B1020"
GOLD, INK, MUTED = "#FFB000", "#F8FAFC", "#94A3B8"

# Famous places to jump to: (center, zoom).
PLACES = {
    "Seahorses": (complex(-0.7453, 0.1127), ZOOM_STEP**5),
    "Elephants": (complex(0.2812, 0.0108), ZOOM_STEP**5),
    "Mini set": (complex(-1.7548776662, 0.0), ZOOM_STEP**4),
    "Spiral": (complex(-0.761574, -0.0847596), ZOOM_STEP**7),
}

# Color stops of each palette, looped: the last color is the first one again.
PALETTE_STOPS = {
    "Classic": [
        (0.0, "#000764"),
        (0.16, "#206BCB"),
        (0.42, "#EDFFFF"),
        (0.6425, "#FFAA00"),
        (0.8575, "#000200"),
        (1.0, "#000764"),
    ],
    "Fire": [
        (0.0, "#100000"),
        (0.3, "#8B0000"),
        (0.55, "#FF4500"),
        (0.75, "#FFD700"),
        (1.0, "#100000"),
    ],
    "Ice": [
        (0.0, "#020B1A"),
        (0.3, "#0E4D92"),
        (0.55, "#3FD0E0"),
        (0.75, "#F0FFFF"),
        (1.0, "#020B1A"),
    ],
    "Neon": [
        (0.0, "#12002B"),
        (0.3, "#7B2FF7"),
        (0.55, "#FF3CAC"),
        (0.75, "#FFE66D"),
        (1.0, "#12002B"),
    ],
}


def make_palette(stops: list[tuple[float, str]]) -> np.ndarray:
    """1024 colors blended between the stops, as a (1024, 3) array of RGB bytes."""
    positions = [p for p, _ in stops]
    channels = [
        np.interp(np.linspace(0, 1, 1024), positions, [int(c[i : i + 2], 16) for _, c in stops])
        for i in (1, 3, 5)  # red, green and blue in "#RRGGBB"
    ]
    return np.stack(channels, axis=1).astype(np.uint8)


PALETTES = {name: make_palette(stops) for name, stops in PALETTE_STOPS.items()}


def escape_counts(center: complex, width: float, nx: int, ny: int, max_iter: int) -> np.ndarray:
    """Smooth iteration count of every grid point, inf for points that never escape (the set)."""
    height = width * ny / nx
    re = np.linspace(center.real - width / 2, center.real + width / 2, nx)
    im = np.linspace(center.imag + height / 2, center.imag - height / 2, ny)
    c = (re[None, :] + 1j * im[:, None]).ravel()  # one complex number per pixel
    counts = np.full(c.size, np.inf)
    q = (c.real - 0.25) ** 2 + c.imag**2
    known_inside = (q * (q + c.real - 0.25) <= c.imag**2 / 4) | (abs(c + 1) <= 0.25)  # big bulbs
    alive = np.flatnonzero(~known_inside)  # indexes of the points still iterating
    c = c[alive]
    z = np.zeros_like(c)
    for n in range(max_iter):
        z = z * z + c  # all pixels at once
        if (out := abs(z) > 16).any():  # escaped this round
            counts[alive[out]] = n - np.log2(np.log2(abs(z[out])))
            z, c, alive = z[~out], c[~out], alive[~out]
            if not alive.size:
                break
    return counts.reshape(ny, nx)


def to_png(rgb: np.ndarray) -> bytes:
    """PNG bytes of an RGB array, for an Image's src."""
    buffer = io.BytesIO()
    Image.fromarray(rgb).save(buffer, format="PNG", compress_level=1)
    return buffer.getvalue()


def paint(counts: np.ndarray, palette: np.ndarray) -> bytes:
    """Color the escape counts with a palette (the set itself is black), as PNG bytes."""
    # The square root keeps the color bands about as wide at every zoom.
    shade = (np.sqrt(np.clip(counts, 0, 1e6)) * 123).astype(int) % len(palette)
    rgb = palette[shade]
    rgb[np.isinf(counts)] = 0
    return to_png(rgb)


def iterations_for(zoom: float) -> int:
    """Deeper views need more iterations to show their edges."""
    return int(200 + 70 * math.log(zoom, ZOOM_STEP))


def stat(label: str, value: ft.Text) -> ft.Column:
    """A small label over a big number."""
    return ft.Column(spacing=0, controls=[ft.Text(label, size=13, color=MUTED), value])


def big_text(value: str, color: str = INK) -> ft.Text:
    """The big number of a stat."""
    return ft.Text(value, size=24, weight=ft.FontWeight.W_800, color=color)


def place_chip(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A button that jumps to one of the famous places."""
    return ft.Container(
        data=name,
        expand=True,
        height=38,
        border_radius=19,
        bgcolor=ft.Colors.with_opacity(0.08, INK),
        alignment=ft.Alignment.CENTER,
        ink=True,
        on_click=on_click,
        content=ft.Text(name, size=14, weight=ft.FontWeight.W_600, color=INK),
    )


def palette_swatch(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A round button showing a palette's colors."""
    stops = PALETTE_STOPS[name]
    return ft.Container(
        data=name,
        width=34,
        height=34,
        border_radius=17,
        tooltip=name,
        gradient=ft.LinearGradient(
            colors=[color for _, color in stops],
            stops=[position for position, _ in stops],
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
        ),
        on_click=on_click,
    )


BLANK = to_png(np.zeros((1, 1, 3), np.uint8))  # until the first view is ready


async def main(page: ft.Page):
    page.title = "Mandelbrot dive"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=GOLD)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    view = {
        "center": HOME,
        "zoom": 1.0,
        "size": (0.0, 0.0),  # of the picture, in logical pixels
        "busy": False,  # drawing a view
        "counts": None,  # escape counts of the view on screen, to repaint in another palette
        "palette": "Classic",
        "history": [],  # earlier (center, zoom) views, for Back
    }

    def width_now() -> float:
        """The real-axis span of the current view."""
        return HOME_WIDTH / view["zoom"]

    def grid(detail: float) -> tuple[int, int]:
        """Grid cells across and down the picture."""
        w, h = view["size"]
        return max(8, round(w * detail)), max(8, round(h * detail))

    def point_at(position: ft.Offset) -> complex:
        """The complex number under a point of the picture."""
        w, h = view["size"]
        width = width_now()
        return view["center"] + complex(
            (position.x / w - 0.5) * width, (0.5 - position.y / h) * width * h / w
        )

    def select_palette():
        """Ring the chosen palette's swatch."""
        for swatch in swatches.controls:
            chosen = swatch.data == view["palette"]
            swatch.border = ft.Border.all(3, INK if chosen else ft.Colors.TRANSPARENT)
        page.update()

    async def render(zooming: bool = False):
        """Draw the current view: a quick half-resolution preview, then the full one."""
        if view["busy"]:
            return
        view["busy"] = True
        size, center, width = view["size"], view["center"], width_now()
        max_iter = iterations_for(view["zoom"])
        zoom_text.value = f"{view['zoom']:,.0f}×"
        iter_text.value = f"{max_iter:,}"
        where_text.value = f"{center.real:+.10f} {center.imag:+.10f}i"
        back_button.disabled = not view["history"]
        progress.opacity = 1
        page.update()

        started = time.perf_counter()
        counts = await asyncio.to_thread(escape_counts, center, width, *grid(DETAIL / 2), max_iter)
        preview = await asyncio.to_thread(paint, counts, PALETTES[view["palette"]])
        if zooming:
            await asyncio.sleep(max(0.0, 0.42 - (time.perf_counter() - started)))  # zoom plays out
        shown.src = preview
        page.update()
        await asyncio.sleep(0.06)  # the preview decodes under the zoomed copy
        zoomer.opacity = 0  # fades away over the preview
        page.update()

        started = time.perf_counter()
        counts = await asyncio.to_thread(escape_counts, center, width, *grid(DETAIL), max_iter)
        view["counts"] = counts
        ms_text.value = f"{(time.perf_counter() - started) * 1000:,.0f} ms"
        png = await asyncio.to_thread(paint, counts, PALETTES[view["palette"]])
        await asyncio.sleep(max(0.0, 0.25 - (time.perf_counter() - started)))  # the fade is over
        shown.src = zoomer.src = png
        zoomer.scale = 1  # shrinks back while invisible
        progress.opacity = 0
        page.update()
        await asyncio.sleep(0.42)
        zoomer.opacity = 1  # the same picture as `shown` again, ready for the next zoom
        view["busy"] = False
        page.update()
        if view["size"] != size:  # the window was resized meanwhile
            await render()

    async def go(center: complex, zoom: float, zoom_from: ft.Scale | None = None):
        """Move to a new view, remembering the current one for Back."""
        if view["busy"] or (center, zoom) == (view["center"], view["zoom"]):
            return
        view["history"].append((view["center"], view["zoom"]))
        view["center"], view["zoom"] = center, zoom
        if zoom_from:
            zoomer.scale = zoom_from  # the old picture zooms in at once, before NumPy is done
        await render(zooming=zoom_from is not None)

    async def handle_tap_up(e: ft.TapEvent[ft.GestureDetector]):
        if view["zoom"] >= MAX_ZOOM:
            page.show_dialog(ft.SnackBar("That's as deep as this app goes: zoom out or go back"))
            return
        w, h = view["size"]
        x, y = e.local_position.x, e.local_position.y
        tapped = point_at(e.local_position)  # stays under the finger
        await go(
            tapped + (view["center"] - tapped) / ZOOM_STEP,
            view["zoom"] * ZOOM_STEP,
            zoom_from=ft.Scale(
                scale=ZOOM_STEP, alignment=ft.Alignment(2 * x / w - 1, 2 * y / h - 1)
            ),
        )

    # A long press, or a right-click with a mouse.
    async def handle_hold(
        e: ft.LongPressStartEvent[ft.GestureDetector] | ft.TapEvent[ft.GestureDetector],
    ):
        held = point_at(e.local_position)
        zoom = view["zoom"] / ZOOM_STEP
        if zoom <= 1:
            await reset()
        else:
            await go(held + (view["center"] - held) * ZOOM_STEP, zoom)

    async def reset():
        """Back to the whole set."""
        await go(HOME, 1.0)

    async def go_back():
        """Return to the view before the last move."""
        if view["busy"] or not view["history"]:
            return
        view["center"], view["zoom"] = view["history"].pop()
        await render()

    async def handle_place_click(e: ft.Event[ft.Container]):
        await go(*PLACES[e.control.data])

    async def handle_palette_click(e: ft.Event[ft.Container]):
        view["palette"] = e.control.data
        select_palette()
        if view["counts"] is not None and not view["busy"]:  # a busy render paints with it anyway
            shown.src = zoomer.src = await asyncio.to_thread(
                paint, view["counts"], PALETTES[view["palette"]]
            )
            page.update()

    def handle_resize(e: ft.LayoutSizeChangeEvent[ft.Stack]):
        if (e.width, e.height) != view["size"]:
            view["size"] = (e.width, e.height)
            page.run_task(render)  # the first layout draws the first view

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=460,  # phone-shaped, centered in a wide window
                content=ft.Column(
                    spacing=0,
                    controls=[
                        ft.Stack(
                            expand=True,
                            fit=ft.StackFit.EXPAND,
                            controls=[
                                ft.GestureDetector(
                                    on_tap_up=handle_tap_up,
                                    on_long_press_start=handle_hold,
                                    on_secondary_tap_down=handle_hold,
                                    # Two layers: `zoomer` is a copy of `shown` on top. On a tap
                                    # the copy zooms in at once, then fades away over the new
                                    # preview, so a tap answers before NumPy is done.
                                    content=ft.Stack(
                                        fit=ft.StackFit.EXPAND,
                                        on_size_change=handle_resize,
                                        controls=[
                                            shown := ft.Image(
                                                src=BLANK,
                                                fit=ft.BoxFit.FILL,
                                                gapless_playback=True,
                                                filter_quality=ft.FilterQuality.HIGH,
                                            ),
                                            zoomer := ft.Image(
                                                src=BLANK,
                                                fit=ft.BoxFit.FILL,
                                                filter_quality=ft.FilterQuality.HIGH,
                                                animate_opacity=ft.Animation(
                                                    220, ft.AnimationCurve.EASE_OUT
                                                ),
                                                animate_scale=ft.Animation(
                                                    420, ft.AnimationCurve.EASE_IN_OUT
                                                ),
                                            ),
                                        ],
                                    ),
                                ),
                                ft.Container(
                                    left=14,
                                    top=12,
                                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                                    border_radius=14,
                                    bgcolor=ft.Colors.with_opacity(0.55, BG),
                                    ignore_interactions=True,  # taps go through to the picture
                                    content=ft.Column(
                                        spacing=0,
                                        controls=[
                                            ft.Text(
                                                "Mandelbrot",
                                                size=24,
                                                weight=ft.FontWeight.W_800,
                                                color=INK,
                                            ),
                                            ft.Text(
                                                f"Tap to zoom {ZOOM_STEP}×, hold to zoom out",
                                                size=14,
                                                color=MUTED,
                                            ),
                                        ],
                                    ),
                                ),
                                ft.Container(
                                    left=14,
                                    bottom=12,
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                    border_radius=10,
                                    bgcolor=ft.Colors.with_opacity(0.55, BG),
                                    ignore_interactions=True,
                                    content=(where_text := ft.Text("", size=12, color=MUTED)),
                                ),
                            ],
                        ),
                        progress := ft.ProgressBar(
                            bar_height=3,
                            color=GOLD,
                            bgcolor=ft.Colors.TRANSPARENT,
                            opacity=0,
                            animate_opacity=ft.Animation(200),
                        ),
                        ft.Container(
                            bgcolor=PANEL,
                            padding=ft.Padding.symmetric(horizontal=18, vertical=14),
                            content=ft.Column(
                                spacing=12,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            stat("Zoom", zoom_text := big_text("1×", GOLD)),
                                            stat("Render", ms_text := big_text("–")),
                                            stat("Iterations", iter_text := big_text("")),
                                        ],
                                    ),
                                    ft.Row(
                                        spacing=8,
                                        controls=[
                                            place_chip(name, handle_place_click) for name in PLACES
                                        ],
                                    ),
                                    ft.Row(
                                        controls=[
                                            swatches := ft.Row(
                                                spacing=10,
                                                expand=True,
                                                controls=[
                                                    palette_swatch(name, handle_palette_click)
                                                    for name in PALETTES
                                                ],
                                            ),
                                            back_button := ft.FilledTonalIconButton(
                                                ft.Icons.UNDO_ROUNDED,
                                                tooltip="Back",
                                                disabled=True,
                                                on_click=go_back,
                                            ),
                                            ft.FilledTonalButton(
                                                "Reset",
                                                icon=ft.Icons.ZOOM_OUT_MAP_ROUNDED,
                                                on_click=reset,
                                            ),
                                        ]
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            ),
        )
    )
    select_palette()


if __name__ == "__main__":
    ft.run(main)

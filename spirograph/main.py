import asyncio
import math
import random

import flet as ft
import flet.canvas as cv
import numpy as np

RING_TEETH, WHEEL_TEETH, PEN_OFFSET = (72, 120), (20, 64), (0.2, 1.0)  # the sliders' ranges
FPS = 30  # frames a second while the pen draws
MAX_STACKED = 5  # curves kept under the new one in Stack mode; the oldest goes first
BG, PANEL, BORDER, TRACK = "#05070D", "#0E1320", "#1A2236", "#243049"
INK, MUTED, GEAR = "#F8FAFC", "#8B95A7", "#5B6478"
PALETTES = {  # the colors along the curve, back to the first one where it closes
    "Neon": ["#22D3EE", "#A78BFA", "#F472B6", "#22D3EE"],
    "Sunset": ["#FDE047", "#FB923C", "#F43F5E", "#FDE047"],
    "Aurora": ["#4ADE80", "#2DD4BF", "#818CF8", "#4ADE80"],
    "Ice": ["#E0F2FE", "#38BDF8", "#6366F1", "#E0F2FE"],
}
# The neon line: four strokes of each piece, widest first, as (width, opacity of the color).
LAYERS = [(13.0, 0.16), (6.5, 0.42), (2.6, 1.0), (0.9, -0.6)]  # below 0: whiter, for the core
BRIGHT = (2, 3)  # the strokes drawn while the pen moves; the glow follows when a piece is done


def spirograph(ring: int, wheel: int, pen: float, radius: float) -> tuple[np.ndarray, np.ndarray]:
    """The pen's path (N, 2) around (0, 0), and the angle of the wheel's center at each point."""
    laps = wheel // math.gcd(ring, wheel)  # until it closes
    petals = ring // math.gcd(ring, wheel)
    t = np.linspace(0, 2 * np.pi * laps, min(3000, max(600, petals * 40)))
    R, r = radius, radius * wheel / ring  # ring, wheel
    k = (R - r) / r  # the wheel's turns per lap
    x = (R - r) * np.cos(t) + pen * r * np.cos(k * t)
    y = (R - r) * np.sin(t) - pen * r * np.sin(k * t)
    return np.stack([x, y], axis=1), t


def random_design() -> tuple[int, int, float]:
    """Ring teeth, wheel teeth and pen offset of a curve that takes 3 to 16 laps."""
    while True:
        ring, wheel = random.randint(*RING_TEETH), random.randint(*WHEEL_TEETH)
        if 3 <= wheel // math.gcd(ring, wheel) <= 16:  # not too plain, not too dense
            return ring, wheel, round(random.uniform(*PEN_OFFSET), 2)


def pieces(count: int) -> list[tuple[int, int]]:
    """The curve's points split into about a dozen pieces (a, b), each sharing its last point."""
    size = max(160, count // 12)
    return [(a, min(a + size, count - 1) + 1) for a in range(0, count - 1, size)]


def rgb(color: str) -> np.ndarray:
    """A "#RRGGBB" color as three numbers from 0 to 255."""
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], float)


def color_at(palette: str, frac: float, amount: float) -> str:
    """The palette's color at `frac` (0 to 1) of the curve, see-through or (amount < 0) whiter."""
    stops = PALETTES[palette]
    x = frac * (len(stops) - 1)
    i = min(int(x), len(stops) - 2)
    color = rgb(stops[i]) + (rgb(stops[i + 1]) - rgb(stops[i])) * (x - i)
    if amount < 0:
        color += (255 - color) * -amount
    hex_color = "#{:02X}{:02X}{:02X}".format(*color.round().astype(int).tolist())
    return hex_color if amount < 0 else ft.Colors.with_opacity(amount, hex_color)


def stroke(color: str, width: float, opacity: float = 1.0) -> ft.Paint:
    """A line paint with round ends and corners."""
    return ft.Paint(
        color=ft.Colors.with_opacity(opacity, color),
        stroke_width=width,
        style=ft.PaintingStyle.STROKE,
        stroke_cap=ft.StrokeCap.ROUND,
        stroke_join=ft.StrokeJoin.ROUND,
    )


def fill(color: str, opacity: float = 1.0) -> ft.Paint:
    """A paint that fills a shape."""
    return ft.Paint(color=ft.Colors.with_opacity(opacity, color))


def xy(points: np.ndarray) -> list[tuple[float, float]]:
    """Points as (x, y) pairs for the canvas; tuples are quicker for Flet to compare than lists."""
    return list(map(tuple, points.tolist()))


def line_piece(points: np.ndarray, palette: str, layer: int, a: int, b: int) -> cv.Points:
    """The points a..b as one stroke of the line, its color running along the curve."""
    width, amount = LAYERS[layer]
    start = color_at(palette, a / len(points), amount)
    end = color_at(palette, (b - 1) / len(points), amount)
    paint = stroke(start, width)
    begin, stop = tuple(points[a]), tuple(points[b - 1])
    if begin != stop:
        # A linear gradient per piece: a sweep gradient stops the whole Canvas painting on phones.
        paint.gradient = ft.PaintLinearGradient(begin=begin, end=stop, colors=[start, end])
    # `data` remembers which stroke of which points, to recolor it.
    return cv.Points(
        point_mode=cv.PointMode.POLYGON, points=xy(points[a:b]), paint=paint, data=(layer, a, b)
    )


def whole_line(points: np.ndarray, palette: str) -> list[cv.Points]:
    """Every piece of a finished curve: the widest strokes first, so the white cores stay on top."""
    return [
        line_piece(points, palette, layer, a, b)
        for layer in range(len(LAYERS))
        for a, b in pieces(len(points))
    ]


def teeth(
    cx: float, cy: float, inner: float, outer: float, count: int, turn: float = 0.0
) -> cv.Points:
    """A gear's teeth: `count` short spokes between two radii, as one canvas shape."""
    a = turn + np.linspace(0, 2 * np.pi, count, endpoint=False)
    cos, sin = np.cos(a), np.sin(a)
    ends = np.stack([cx + inner * cos, cy + inner * sin, cx + outer * cos, cy + outer * sin], 1)
    return cv.Points(
        point_mode=cv.PointMode.LINES,
        points=xy(ends.reshape(-1, 2).round(1)),
        paint=stroke(GEAR, 1.6, 0.9),
    )


def number(size: float) -> ft.Text:
    """A bold number, filled in when the first curve is ready."""
    return ft.Text(size=size, weight=ft.FontWeight.W_800, color=INK)


def stat(label: str, value: ft.Text) -> ft.Column:
    """A small gray label over a big number."""
    return ft.Column(
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.END,
        controls=[ft.Text(label, size=13, color=MUTED), value],
    )


def slider(low: float, high: float, value: float) -> ft.Slider:
    """One of the three design sliders."""
    return ft.Slider(
        min=low,
        max=high,
        value=value,
        padding=ft.Padding.symmetric(horizontal=12),
        inactive_color=TRACK,
        thumb_color=INK,
    )


def slider_row(label: str, value: ft.Text, control: ft.Slider) -> ft.Column:
    """A slider with its name and value above it."""
    return ft.Column(
        spacing=0,
        controls=[
            ft.Row(
                margin=ft.Margin.symmetric(horizontal=12),
                controls=[ft.Text(label, size=15, color=MUTED, expand=True), value],
            ),
            ft.Container(height=40, content=control),
        ],
    )


def chip(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A round color swatch for a palette; `data` holds its name."""
    return ft.Container(
        width=46,
        height=46,
        border_radius=23,
        gradient=ft.SweepGradient(colors=PALETTES[name]),
        tooltip=name,
        data=name,
        on_click=on_click,
    )


def tool(
    label: str, icon: ft.IconData, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A button under the panel: an icon over a short label."""
    return ft.Container(
        expand=True,
        height=58,
        border_radius=16,
        bgcolor=PANEL,
        border=ft.Border.all(2, BORDER),
        ink=True,
        on_click=on_click,
        content=ft.Column(
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=20, color=INK),
                ft.Text(label, size=13, weight=ft.FontWeight.W_700, color=INK),
            ],
        ),
    )


@ft.control(isolated=True)
class Ink(cv.Canvas):
    """A Canvas that page.update() skips: it's sent only when it changes, with its own update()."""


async def main(page: ft.Page):
    page.title = "Spirograph"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    page.bgcolor = BG
    page.decoration = ft.BoxDecoration(
        gradient=ft.RadialGradient(
            center=ft.Alignment(0, -0.25), radius=0.9, colors=["#0E1528", BG]
        )
    )
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed="#A78BFA")
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 420, 860  # phone-shaped

    state = {"size": None, "palette": "Neon", "stack": False, "run": 0}
    # The curve the sliders describe. It's drawn in pieces: finished pieces (all four strokes) go
    # to the ink canvas and stay there; the piece being drawn (its two bright strokes) is rebuilt
    # on the top canvas each frame, with the wheel and the pen. Shapes with many points (teeth,
    # preview) are replaced, not edited: a new list of points goes over as it is.
    curve = {
        "design": None,  # (ring teeth, wheel teeth, pen offset)
        "points": None,
        "angles": None,
        "pieces": [],  # where each piece starts and ends
        "next": 0,  # the first piece not drawn yet
        "done": [],
        "live": [],
        "ghost": None,  # the faint preview while a slider moves
        "ring_teeth": None,
        "wheel_teeth": None,
        "on_board": False,  # False before the pen draws, after Clear and while a slider moves
    }

    def design() -> tuple[int, int, float]:
        """Ring teeth, wheel teeth and pen offset, as the sliders set them."""
        return round(ring_slider.value), round(wheel_slider.value), round(pen_slider.value, 2)

    def center_and_radius() -> tuple[float, float, float]:
        """The middle of the board and the ring's radius, in canvas pixels."""
        width, height = state["size"]
        return width / 2, height / 2, min(width, height) / 2 - 16

    def curve_points(ring: int, wheel: int, pen: float) -> tuple[np.ndarray, np.ndarray]:
        """A design's path, centered on the board, and the wheel's angle at each point."""
        cx, cy, radius = center_and_radius()
        points, angles = spirograph(ring, wheel, pen, radius)
        return (points + (cx, cy)).round(1), angles

    def show_ink():
        """The finished pieces of the curve, widest strokes first so the white cores stay on top."""
        ink.shapes = sorted(curve["done"], key=lambda piece: piece.data[0])
        ink.update()

    def show_top(show_gears: bool):
        """The ring, the preview, the piece being drawn and, if asked, the wheel and the pen."""
        gears = [wheel_disc, curve["wheel_teeth"], wheel_rim, arm, pen_glow, pen_dot]
        top = [ring_band, curve["ring_teeth"], curve["ghost"], *curve["live"]]
        canvas.shapes = [shape for shape in top if shape] + (gears if show_gears else [])

    def place_gears(i: int):
        """The wheel, its teeth and the pen where they are at point `i` of the curve."""
        cx, cy, R = center_and_radius()
        ring, wheel, _ = curve["design"]
        r = R * wheel / ring
        t = float(curve["angles"][i])
        wx, wy = cx + (R - r) * math.cos(t), cy + (R - r) * math.sin(t)
        px, py = curve["points"][i].tolist()
        wheel_disc.x = wheel_rim.x = arm.x1 = wx
        wheel_disc.y = wheel_rim.y = arm.y1 = wy
        wheel_disc.radius = wheel_rim.radius = r - 4
        pen_glow.x = pen_dot.x = arm.x2 = px
        pen_glow.y = pen_dot.y = arm.y2 = py
        curve["wheel_teeth"] = teeth(wx, wy, r - 4, r, wheel, -t * (R - r) / r)

    def new_curve(preview: bool = False):
        """Stop any drawing; show the sliders' design, the wheel at its start, maybe a preview."""
        state["run"] += 1  # stops a drawing that is still going
        ring, wheel, pen = curve["design"] = design()
        points, curve["angles"] = curve_points(ring, wheel, pen)
        curve["points"] = points
        curve.update(pieces=pieces(len(points)), next=0, done=[], live=[], on_board=False)
        cx, cy, radius = center_and_radius()
        ring_band.x, ring_band.y, ring_band.radius = cx, cy, radius + 9
        curve["ring_teeth"] = teeth(cx, cy, radius, radius + 5, ring)
        curve["ghost"] = None
        if preview:  # about 1,000 points are enough for a thin line
            ghost = np.vstack([points[:: max(1, len(points) // 1000)], points[-1:]])
            curve["ghost"] = cv.Points(
                point_mode=cv.PointMode.POLYGON,
                points=xy(ghost),
                paint=stroke(PALETTES[state["palette"]][1], 1.3, 0.55),
            )
        common = math.gcd(ring, wheel)
        petals_text.value, laps_text.value = str(ring // common), str(wheel // common)
        ring_text.value, wheel_text.value, pen_text.value = str(ring), str(wheel), f"{pen:.2f}"
        show_ink()
        place_gears(0)
        show_top(show_gears=True)
        page.update()

    def reveal(upto: int) -> bool:
        """Grow the line to its first `upto` points; True when a piece was finished."""
        points, palette, finished = curve["points"], state["palette"], False
        while curve["next"] < len(curve["pieces"]) and curve["pieces"][curve["next"]][1] <= upto:
            a, b = curve["pieces"][curve["next"]]
            curve["done"] += [line_piece(points, palette, i, a, b) for i in range(len(LAYERS))]
            curve["next"] += 1
            finished = True
        a = curve["pieces"][curve["next"]][0] if curve["next"] < len(curve["pieces"]) else upto
        curve["live"] = [line_piece(points, palette, i, a, upto) for i in BRIGHT if upto - a > 1]
        return finished

    async def draw_curve(run: int):
        """Roll the wheel and let the pen draw the curve, unless another drawing starts."""
        ring, wheel, _ = curve["design"]
        laps = wheel // math.gcd(ring, wheel)
        seconds = min(4.0, max(2.2, 0.36 * laps))  # a longer curve takes a little longer
        frames, total = round(seconds * FPS), len(curve["points"])
        loop = asyncio.get_running_loop()
        next_frame = loop.time()
        for frame in range(1, frames + 1):
            if state["run"] != run:
                return
            upto = max(2, round(total * frame / frames))
            if reveal(upto):
                show_ink()
            place_gears(upto - 1)
            show_top(show_gears=frame < frames)  # done: the curve alone
            page.update()
            next_frame += 1 / FPS
            await asyncio.sleep(max(0.0, next_frame - loop.time()))

    def start_drawing():
        """Draw the sliders' design from the start, with the pen moving."""
        new_curve()
        curve["on_board"] = True
        page.run_task(draw_curve, state["run"])

    def stack_or_drop():
        """Before a new design: keep the current curve under it (Stack on), or empty the board."""
        if not state["stack"]:
            board.controls[:-2] = []  # all but the current curve's canvas and the top one
        elif curve["on_board"]:
            # A canvas of its own, never compared again: more curves don't slow the drawing down.
            line = whole_line(curve["points"], state["palette"])
            board.controls.insert(
                -2, Ink(expand=True, shapes=line, data=(curve["design"], state["palette"]))
            )
            del board.controls[: -2 - MAX_STACKED]  # the oldest curves go first

    def preview():
        """While a slider moves: resize the gears and show the new curve faintly."""
        if design() != curve["design"]:
            stack_or_drop()
            new_curve(preview=True)

    def use_palette(name: str):
        """Color the current curve, the pen, the sliders and the chips with a palette."""
        state["palette"] = name
        colors = PALETTES[name]
        curve["done"] = [line_piece(curve["points"], name, *piece.data) for piece in curve["done"]]
        pen_glow.paint = fill(colors[0], 0.35)
        for swatch in chips.controls:
            swatch.border = ft.Border.all(3, INK if swatch.data == name else ft.Colors.TRANSPARENT)
        for control in (ring_slider, wheel_slider, pen_slider):
            control.active_color = colors[1]
        petals_text.color = colors[0]
        show_ink()
        page.update()

    def handle_palette_click(e: ft.Event[ft.Container]):
        use_palette(e.control.data)

    def draw_random():
        """Set the sliders to a random design and draw it."""
        stack_or_drop()
        ring_slider.value, wheel_slider.value, pen_slider.value = random_design()
        start_drawing()

    def clear_board():
        """Take every curve off the board."""
        board.controls[:-2] = []
        new_curve()

    def handle_stack_click(e: ft.Event[ft.Container]):
        state["stack"] = not state["stack"]
        e.control.border = ft.Border.all(2, INK if state["stack"] else BORDER)
        page.update()

    def handle_resize(e: cv.CanvasResizeEvent):
        first = state["size"] is None
        state["size"] = (e.width, e.height)
        for old in board.controls[:-2]:  # the kept curves, redrawn at the new size
            old_design, palette = old.data
            old.shapes = whole_line(curve_points(*old_design)[0], palette)
            old.update()
        if first or curve["on_board"]:
            start_drawing()
        else:
            new_curve()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                width=388,  # phone-shaped, centered in a wide window
                expand=True,
                spacing=10,
                controls=[
                    ft.Row(
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        "Spirograph", size=28, weight=ft.FontWeight.W_800, color=INK
                                    ),
                                    ft.Text("A ring, a wheel and a pen", size=15, color=MUTED),
                                ],
                            ),
                            ft.Row(
                                spacing=18,
                                controls=[
                                    stat("Petals", petals_text := number(24)),
                                    stat("Laps", laps_text := number(24)),
                                ],
                            ),
                        ],
                    ),
                    board := ft.Stack(
                        expand=True,
                        fit=ft.StackFit.EXPAND,
                        controls=[
                            ink := Ink(expand=True),
                            canvas := cv.Canvas(
                                expand=True,
                                resize_interval=100,
                                on_resize=handle_resize,
                                # Off the board until the canvas reports its size.
                                shapes=[
                                    ring_band := cv.Circle(
                                        x=-50, y=-50, paint=stroke("#161C2B", 10)
                                    ),
                                    wheel_disc := cv.Circle(
                                        x=-50, y=-50, paint=fill(ft.Colors.WHITE, 0.07)
                                    ),
                                    wheel_rim := cv.Circle(x=-50, y=-50, paint=stroke(GEAR, 1.4)),
                                    arm := cv.Line(
                                        x1=-50, y1=-50, x2=-50, y2=-50, paint=stroke(INK, 1.2, 0.45)
                                    ),
                                    pen_glow := cv.Circle(x=-50, y=-50, radius=11),
                                    pen_dot := cv.Circle(x=-50, y=-50, radius=4.5, paint=fill(INK)),
                                ],
                            ),
                        ],
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=22,
                        padding=ft.Padding.only(left=10, right=10, top=12, bottom=14),
                        border=ft.Border.all(1, BORDER),
                        content=ft.Column(
                            spacing=4,
                            controls=[
                                slider_row(
                                    "Ring teeth",
                                    ring_text := number(17),
                                    ring_slider := slider(*RING_TEETH, 96),
                                ),
                                slider_row(
                                    "Wheel teeth",
                                    wheel_text := number(17),
                                    wheel_slider := slider(*WHEEL_TEETH, 60),
                                ),
                                slider_row(
                                    "Pen offset",
                                    pen_text := number(17),
                                    pen_slider := slider(*PEN_OFFSET, 0.62),
                                ),
                                ft.Row(
                                    margin=ft.Margin.only(left=12, right=8, top=4),
                                    controls=[
                                        ft.Text("Colors", size=15, color=MUTED, expand=True),
                                        chips := ft.Row(
                                            spacing=14,
                                            controls=[
                                                chip(name, handle_palette_click)
                                                for name in PALETTES
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            tool("Random", ft.Icons.SHUFFLE_ROUNDED, draw_random),
                            tool("Draw", ft.Icons.GESTURE_ROUNDED, start_drawing),
                            tool("Stack", ft.Icons.LAYERS_ROUNDED, handle_stack_click),
                            tool("Clear", ft.Icons.CLEAR_ROUNDED, clear_board),
                        ],
                    ),
                ],
            ),
        )
    )
    for control in (ring_slider, wheel_slider, pen_slider):  # a preview while it moves, then draw
        control.on_change, control.on_change_end = preview, start_drawing
    # Colors the sliders, the chips and the pen; the canvas's first size starts the curve.
    use_palette("Neon")


if __name__ == "__main__":
    ft.run(main)

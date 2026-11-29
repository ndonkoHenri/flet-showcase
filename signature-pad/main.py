import asyncio
import datetime
import io
import math
import time
from dataclasses import dataclass, field

import flet as ft
import flet.canvas as cv
from PIL import Image

BG, CARD, INK, MUTED = "#EDEFF5", "#FFFFFF", "#1B2A6B", "#6B7185"
ACCENT, GUIDE, SOFT, GREEN = "#3D4FD6", "#C9CEDD", "#F3F4F9", "#22A06B"
PENS = {"Blue": INK, "Black": "#17181C", "Red": "#C0283A"}  # the ink colors to pick from
MIN_WIDTH, MAX_WIDTH = 1.0, 7.5  # px: the pen's width when fast, and when slow
START_WIDTH = MAX_WIDTH * 0.6  # the width a stroke starts with
THINNING = 3.0  # how quickly the pen thins as it speeds up
LIVE_PIECES = 12  # pieces of the stroke being drawn that are resent with each touch
EXPORT_SCALE = 3  # PNG pixels per logical pixel
GUIDE_AT = 0.64  # the guide line, as a fraction of the pad's height
FILE_NAME = "signature.png"

Point = tuple[float, float]


def pen_width(speed: float) -> float:
    """The stroke width for a pen moving at `speed` px per ms: bold when slow, thin when fast."""
    return max(MIN_WIDTH, MAX_WIDTH / (1 + THINNING * speed))


def bar_width(width: float) -> float:
    """How long the pen meter's bar is for a stroke `width` px wide."""
    return 8 + 64 * (width - MIN_WIDTH) / (MAX_WIDTH - MIN_WIDTH)


def stamp(e: ft.DragStartEvent | ft.DragUpdateEvent) -> float:
    """The event's time in ms: the touch's own timestamp when the platform sends one."""
    return e.timestamp.in_microseconds / 1000 if e.timestamp else time.perf_counter() * 1000


def curve(start: Point, through: Point, end: Point, color: str, width: float) -> cv.Path:
    """A smooth piece of ink from `start` to `end`, bent toward `through`."""
    return cv.Path(
        elements=[cv.Path.MoveTo(*start), cv.Path.QuadraticTo(*through, *end)],
        paint=ft.Paint(
            color=color,
            stroke_width=width,
            style=ft.PaintingStyle.STROKE,
            stroke_cap=ft.StrokeCap.ROUND,
        ),
    )


def ink_dot(point: Point, color: str) -> cv.Circle:
    """A round drop of ink: what a tap leaves."""
    return cv.Circle(*point, radius=MAX_WIDTH / 2, paint=ft.Paint(color=color))


def trim_png(png: bytes, margin: int) -> tuple[bytes, int, int]:
    """The PNG cropped to its ink (the non-transparent pixels) plus a margin, with its size."""
    image = Image.open(io.BytesIO(png))
    left, top, right, bottom = image.getbbox() or (0, 0, image.width, image.height)
    box = (
        max(0, left - margin),
        max(0, top - margin),
        min(image.width, right + margin),
        min(image.height, bottom + margin),
    )
    out = io.BytesIO()
    image.crop(box).save(out, format="PNG", optimize=True)
    return out.getvalue(), box[2] - box[0], box[3] - box[1]


def guide_shapes(width: float, height: float) -> list[cv.Shape]:
    """The guide line with its ×, its label and today's date, for a pad of this size."""
    y = height * GUIDE_AT
    label = ft.TextStyle(size=12, color=MUTED, weight=ft.FontWeight.W_600, letter_spacing=1.2)
    today = datetime.date.today().strftime("%b %d, %Y").upper()
    return [
        cv.Line(24, y, width - 24, y, paint=ft.Paint(color=GUIDE, stroke_width=1.5)),
        cv.Text(
            24,
            y - 6,
            "×",
            style=ft.TextStyle(size=22, color=GUIDE, weight=ft.FontWeight.W_300),
            alignment=ft.Alignment.BOTTOM_LEFT,
        ),
        cv.Text(24, y + 12, "SIGNATURE", style=label),
        cv.Text(width - 24, y + 12, today, style=label, alignment=ft.Alignment.TOP_RIGHT),
    ]


def tile(
    label: str,
    icon: ft.IconData,
    on_click: ft.ControlEventHandler[ft.Container],
    filled: bool = False,
) -> ft.Container:
    """A big rounded button with an icon over its label; `filled` for the main one."""
    color = ft.Colors.WHITE if filled else INK
    return ft.Container(
        expand=True,
        height=60,
        border_radius=16,
        bgcolor=ACCENT if filled else CARD,
        border=ft.Border.all(1.5, ACCENT if filled else ft.Colors.with_opacity(0.08, INK)),
        shadow=ft.BoxShadow(
            blur_radius=12, color=ft.Colors.with_opacity(0.25 if filled else 0.06, ACCENT)
        ),
        animate_opacity=ft.Animation(200),
        on_click=on_click,
        content=ft.Column(
            spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=22, color=color),
                ft.Text(label, size=14, weight=ft.FontWeight.W_700, color=color),
            ],
        ),
    )


def swatch(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A round button in one ink color, with a check mark while it's picked."""
    return ft.Container(
        width=28,
        height=28,
        border_radius=14,
        bgcolor=PENS[name],
        tooltip=f"{name} ink",
        data=name,
        on_click=on_click,
        content=ft.Icon(
            ft.Icons.CHECK_ROUNDED, size=16, color=ft.Colors.WHITE, visible=name == "Blue"
        ),
    )


def header(subtitle: str, meter: ft.Control) -> ft.Container:
    """The title and `subtitle`, with the pen meter on the right."""
    return ft.Container(
        height=64,
        content=ft.Row(
            spacing=16,
            controls=[
                ft.Column(
                    expand=True,
                    spacing=0,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Signature", size=28, weight=ft.FontWeight.W_800, color=INK),
                        ft.Text(subtitle, size=15, color=MUTED),
                    ],
                ),
                meter,
            ],
        ),
    )


def sign_here() -> ft.Container:
    """The faint "Sign here" over the guide line, shown while the pad is empty."""
    return ft.Container(
        alignment=ft.Alignment.CENTER,
        animate_opacity=ft.Animation(300),
        content=ft.Text(
            "Sign here",
            size=30,
            weight=ft.FontWeight.W_300,
            italic=True,
            color=ft.Colors.with_opacity(0.3, MUTED),
        ),
    )


def saved_mark() -> ft.Container:
    """A green check in the card's corner; it pops in (`scale` 1) once the PNG is saved."""
    return ft.Container(
        right=6,
        top=6,
        width=22,
        height=22,
        border_radius=11,
        bgcolor=GREEN,
        scale=0,
        animate_scale=ft.Animation(350, ft.AnimationCurve.EASE_OUT_BACK),
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.CHECK_ROUNDED, size=15, color=ft.Colors.WHITE),
    )


@dataclass
class Pen:
    """The ink color, and where the pen is in the stroke being drawn."""

    color: str = INK
    point: Point = (0.0, 0.0)
    mid: Point = (0.0, 0.0)  # where the last piece of ink ended
    ms: float = 0.0  # time of the last point
    speed: float = 0.0  # px per ms, smoothed
    width: float = START_WIDTH
    pieces: list[cv.Shape] = field(default_factory=list)


@ft.control(isolated=True)
class InkCanvas(cv.Canvas):
    """A Canvas that page.update() skips: only its own update() sends it, when its ink changes."""


async def main(page: ft.Page):
    page.title = "Signature pad"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    on_phone = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    strokes: list[list[cv.Shape]] = []
    pen = Pen()
    file_picker = ft.FilePicker()  # kept here: Flet drops a service nothing refers to

    def show_pen(width: float):
        """Show the pen's width in the meter at the top."""
        pen_text.value = f"{width:.1f} px"
        pen_bar.width = bar_width(width)
        meter.update()

    def show_ink():
        """Draw the finished strokes, and dim the buttons while the pad is empty."""
        ink_canvas.shapes = [piece for stroke in strokes for piece in stroke]
        ink_canvas.update()
        hint.opacity = 0 if strokes else 1
        undo_tile.opacity = clear_tile.opacity = save_tile.opacity = 1 if strokes else 0.45
        page.update()

    def handle_pan_start(e: ft.DragStartEvent[ft.GestureDetector]):
        point = (e.local_position.x, e.local_position.y)
        pen.point = pen.mid = point
        pen.ms, pen.speed, pen.width, pen.pieces = stamp(e), 0.0, START_WIDTH, []
        hint.opacity = 0
        hint.update()

    def handle_pan_update(e: ft.DragUpdateEvent[ft.GestureDetector]):
        point, ms = (e.local_position.x, e.local_position.y), stamp(e)
        step = math.dist(point, pen.point)
        if step < 0.5:
            return
        pen.speed = 0.7 * step / max(ms - pen.ms, 1.0) + 0.3 * pen.speed
        pen.width = 0.65 * pen.width + 0.35 * pen_width(pen.speed)
        mid = ((pen.point[0] + point[0]) / 2, (pen.point[1] + point[1]) / 2)  # halfway
        piece = curve(pen.mid, pen.point, mid, pen.color, pen.width)
        pen.pieces.append(piece)
        pen.point, pen.mid, pen.ms = point, mid, ms
        # Hand the older ink over to the stroke's other Canvas, so each update stays small.
        if len(live_canvas.shapes) >= LIVE_PIECES:
            stroke_canvas.shapes.extend(live_canvas.shapes)
            stroke_canvas.update()
            live_canvas.shapes = []
        live_canvas.shapes.append(piece)
        live_canvas.update()
        show_pen(pen.width)

    def handle_pan_end(e: ft.DragEndEvent[ft.GestureDetector]):
        pen.pieces.append(curve(pen.mid, pen.point, pen.point, pen.color, pen.width))
        strokes.append(pen.pieces)
        show_ink()
        stroke_canvas.shapes, live_canvas.shapes = [], []
        stroke_canvas.update()
        live_canvas.update()

    def handle_tap_up(e: ft.TapEvent[ft.GestureDetector]):
        strokes.append([ink_dot((e.local_position.x, e.local_position.y), pen.color)])
        show_ink()

    def undo():
        """Take back the last stroke."""
        if strokes:
            strokes.pop()
            show_ink()

    def clear():
        """Take back every stroke; the saved PNG stays in the card."""
        strokes.clear()
        show_ink()

    def handle_swatch_click(e: ft.Event[ft.Container]):
        pen.color = PENS[e.control.data]
        for button in swatches.controls:
            button.content.visible = button is e.control
        for stroke in strokes:  # the whole signature takes the new color
            for piece in stroke:
                piece.paint.color = pen.color
        show_ink()

    def handle_keyboard(e: ft.KeyboardEvent):
        if e.key == "Z" and (e.ctrl or e.meta):  # Ctrl+Z, or Cmd+Z on a Mac
            undo()

    def show_file(note: str, saved: bool = False):
        """Say in the card what happened to the PNG."""
        file_note.value = note
        saved_badge.scale = 1 if saved else 0
        page.update()

    async def save():
        """Capture the ink as a PNG, show it in the card, then save it where the user picks."""
        if not strokes or save_tile.disabled:
            return
        save_tile.disabled = True  # one capture at a time
        # A larger capture is cut to the window on the web (Flet 1.1.2), so 1x there.
        scale = 1 if page.web else EXPORT_SCALE
        await ink_canvas.capture(pixel_ratio=scale)  # a picture of the ink, transparent around it
        png = await ink_canvas.get_capture()  # as PNG bytes
        await ink_canvas.clear_capture()  # or it stays drawn under the ink
        png, width, height = await asyncio.to_thread(trim_png, png, 16 * scale)
        thumb_box.content = ft.Image(src=png, fit=ft.BoxFit.CONTAIN)
        thumb_box.opacity, thumb_box.scale, placeholder.opacity = 1, 1, 0
        file_title.value, file_size.value = FILE_NAME, f"{width} × {height} px"
        file_bytes.value = f"{len(png) / 1024:.1f} KB"
        show_file("Transparent PNG")
        # Desktop and phones ask where to save it; a browser downloads it.
        path = await file_picker.save_file(file_name=FILE_NAME, src_bytes=png)
        save_tile.disabled = False
        if page.web:
            show_file("Downloaded", saved=True)
        else:
            show_file("Saved" if path else "Save canceled", saved=bool(path))

    def handle_resize(e: cv.CanvasResizeEvent):
        paper.shapes = guide_shapes(e.width, e.height)
        hint.padding = ft.Padding.only(bottom=e.height * (1 - GUIDE_AT) + 40)
        page.update()

    page.on_keyboard_event = handle_keyboard
    page.add(
        ft.SafeArea(
            expand=True,
            minimum_padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
            content=ft.Column(
                width=440,
                expand=True,
                spacing=12,
                controls=[
                    header(
                        "Sign with your finger" if on_phone else "Sign with the mouse",
                        meter := ft.Column(
                            width=76,
                            spacing=1,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                            controls=[
                                ft.Text("Pen", size=13, color=MUTED),
                                pen_text := ft.Text(
                                    f"{START_WIDTH:.1f} px",
                                    size=20,
                                    weight=ft.FontWeight.W_800,
                                    color=INK,
                                ),
                                ft.Container(
                                    width=72,
                                    height=6,
                                    border_radius=3,
                                    bgcolor=ft.Colors.with_opacity(0.1, ACCENT),
                                    alignment=ft.Alignment.CENTER_LEFT,
                                    content=(
                                        pen_bar := ft.Container(
                                            width=bar_width(START_WIDTH),
                                            height=6,
                                            border_radius=3,
                                            bgcolor=ACCENT,
                                            animate=ft.Animation(90),
                                        )
                                    ),
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        bgcolor=CARD,
                        border_radius=24,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        shadow=ft.BoxShadow(
                            blur_radius=24,
                            offset=ft.Offset(0, 6),
                            color=ft.Colors.with_opacity(0.1, INK),
                        ),
                        content=ft.Stack(
                            fit=ft.StackFit.EXPAND,
                            controls=[
                                # The guide sits on its own Canvas, under the ink, so it stays
                                # out of the PNG.
                                paper := cv.Canvas(
                                    expand=True, on_resize=handle_resize, resize_interval=0
                                ),
                                hint := sign_here(),
                                ink_canvas := InkCanvas(expand=True),  # the finished strokes
                                stroke_canvas := InkCanvas(expand=True),  # the one being drawn
                                ft.GestureDetector(
                                    mouse_cursor=ft.MouseCursor.PRECISE,
                                    on_pan_start=handle_pan_start,
                                    on_pan_update=handle_pan_update,
                                    on_pan_end=handle_pan_end,
                                    on_tap_up=handle_tap_up,
                                    # Its newest pieces, the only ones sent with each touch.
                                    content=(live_canvas := InkCanvas(expand=True)),
                                ),
                                swatches := ft.Row(
                                    [swatch(name, handle_swatch_click) for name in PENS],
                                    top=14,
                                    right=14,
                                    tight=True,
                                    spacing=8,
                                ),
                            ],
                        ),
                    ),
                    ft.Row(
                        [
                            undo_tile := tile("Undo", ft.Icons.UNDO_ROUNDED, undo),
                            clear_tile := tile("Clear", ft.Icons.DELETE_OUTLINE_ROUNDED, clear),
                            save_tile := tile(
                                "Save PNG", ft.Icons.SAVE_ALT_ROUNDED, save, filled=True
                            ),
                        ],
                        spacing=10,
                    ),
                    ft.Container(
                        padding=12,
                        border_radius=20,
                        bgcolor=CARD,
                        shadow=ft.BoxShadow(
                            blur_radius=18, color=ft.Colors.with_opacity(0.07, INK)
                        ),
                        content=ft.Column(
                            spacing=0,
                            controls=[
                                ft.Container(
                                    height=108,
                                    margin=ft.Margin.only(bottom=8),
                                    border_radius=14,
                                    bgcolor=SOFT,
                                    border=ft.Border.all(1, ft.Colors.with_opacity(0.06, INK)),
                                    content=ft.Stack(
                                        fit=ft.StackFit.EXPAND,
                                        controls=[
                                            placeholder := ft.Icon(
                                                ft.Icons.GESTURE_ROUNDED,
                                                size=34,
                                                color=GUIDE,
                                                animate_opacity=ft.Animation(200),
                                            ),
                                            thumb_box := ft.Container(
                                                padding=10,
                                                opacity=0,
                                                scale=0.6,
                                                animate_opacity=ft.Animation(250),
                                                animate_scale=ft.Animation(
                                                    400, ft.AnimationCurve.EASE_OUT_BACK
                                                ),
                                            ),
                                            saved_badge := saved_mark(),
                                        ],
                                    ),
                                ),
                                ft.Row(
                                    [
                                        file_title := ft.Text(
                                            "Not saved yet",
                                            size=17,
                                            weight=ft.FontWeight.W_800,
                                            color=INK,
                                            expand=True,
                                        ),
                                        file_size := ft.Text(
                                            size=15, weight=ft.FontWeight.W_700, color=INK
                                        ),
                                    ]
                                ),
                                ft.Row(
                                    [
                                        file_note := ft.Text(
                                            "Save PNG captures the ink",
                                            size=13,
                                            color=MUTED,
                                            expand=True,
                                        ),
                                        file_bytes := ft.Text(size=13, color=MUTED),
                                    ]
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
    )
    show_ink()


if __name__ == "__main__":
    ft.run(main)

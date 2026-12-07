import asyncio
import io
import time
from collections.abc import Callable
from pathlib import Path

import flet as ft
from PIL import Image, ImageDraw, ImageFont, ImageOps

ASSETS = Path(__file__).parent / "assets"
ONE_LINE, TWO_LINES, SMALLEST = 0.15, 0.11, 0.04  # font sizes, as parts of the photo's height
MAX_WIDTH, MARGIN = 0.92, 0.04  # a line's widest, the gap to the edge: parts of the photo's size
MAX_SIDE = 1200  # your own photos are shrunk to this, so a redraw stays quick
PREVIEW_FPS = 8  # the preview redraws at most this often while you type
INKS = {"white": "black", "black": "white"}  # the text's color: the outline's color

BG, PANEL, EDGE = "#0D0E12", "#17191F", "#272A33"
TEXT, MUTED, ACCENT, ORANGE, GOOD = "#F6F7FB", "#8C93A3", "#FFD43B", "#FF8A5B", "#34D399"
FIELDS = {"top": ft.Icons.VERTICAL_ALIGN_TOP, "bottom": ft.Icons.VERTICAL_ALIGN_BOTTOM}
FIELD_BORDER = {  # rounded, yellow while the field has the focus
    ft.ControlState.DEFAULT: ft.OutlineInputBorder(border_radius=16, side=ft.BorderSide(1.5, EDGE)),
    ft.ControlState.FOCUSED: ft.OutlineInputBorder(border_radius=16, side=ft.BorderSide(2, ACCENT)),
}


# ---- Pillow: the meme itself ----
def load_photo(data: bytes) -> Image.Image:
    """A photo's bytes as RGB pixels, turned upright and at most MAX_SIDE wide or high."""
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    return image


def encode(image: Image.Image, fmt: str = "JPEG", quality: int = 86) -> bytes:
    """An image as JPEG or PNG bytes, which an ft.Image shows as they are."""
    out = io.BytesIO()
    image.save(out, format=fmt, quality=quality)
    return out.getvalue()


def thumbnail(photo: Image.Image) -> bytes:
    """A small JPEG of the photo, for its tile."""
    small = photo.copy()
    small.thumbnail((300, 240))
    return encode(small, quality=85)


# The sample photos (1080 x 864) and Anton, a bold condensed font (SIL Open Font License, see
# assets/OFL.txt). Photos from Unsplash via Lorem Picsum, credited in the README.
FONT_DATA = (ASSETS / "Anton-Regular.ttf").read_bytes()
SAMPLES = {
    name: load_photo((ASSETS / f"{name}.jpg").read_bytes()) for name in ("vulture", "pug", "bear")
}
THUMBS = {name: thumbnail(photo) for name, photo in SAMPLES.items()}


class MemeFont:
    """Anton at any size, each size made once."""

    def __init__(self, data: bytes):
        self.base = ImageFont.truetype(io.BytesIO(data), 100)
        self.sizes: dict[int, ImageFont.FreeTypeFont] = {}

    def at(self, size: int) -> ImageFont.FreeTypeFont:
        """The font at `size` pixels."""
        if size not in self.sizes:
            self.sizes[size] = self.base.font_variant(size=size)
        return self.sizes[size]

    @staticmethod
    def outline(size: int) -> int:
        """How thick the outline is for letters of `size` pixels."""
        return max(2, size // 14)

    def too_wide(self, lines: list[str], size: int, width: int) -> bool:
        """Whether the widest line, with its outline, is wider than the photo allows."""
        widest = max(self.at(size).getlength(line) for line in lines) + 2 * self.outline(size)
        return widest > width * MAX_WIDTH


def split_in_two(words: list[str], font: ImageFont.FreeTypeFont) -> list[str]:
    """The words as two lines of about the same width."""
    splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return list(min(splits, key=lambda pair: max(font.getlength(line) for line in pair)))


def fit(text: str, font: MemeFont, width: int, height: int) -> tuple[list[str], int]:
    """The text's lines and font size: one line that shrinks; below TWO_LINES, two lines."""
    if not (words := text.upper().split()):
        return [], 0
    lines, size = [" ".join(words)], round(height * ONE_LINE)
    while font.too_wide(lines, size, width):
        if len(lines) == 1 and len(words) > 1 and size <= height * TWO_LINES:
            lines = split_in_two(words, font.base)
        elif size > height * SMALLEST:
            size -= 2  # shrink until every line fits
        else:
            break  # the smallest size: a very long word may stick out
    return lines, size


def draw_block(
    image: Image.Image, font: MemeFont, lines: list[str], size: int, top: bool, ink: str
):
    """Outlined upper-case lines, centered, at the top or the bottom of the photo."""
    draw, (width, height) = ImageDraw.Draw(image), image.size
    face, outline = font.at(size), font.outline(size)
    cap = -face.getbbox("H", anchor="ls")[1]  # the height of a capital letter
    step = cap + 2 * outline + size * 0.08  # from one baseline to the next
    if top:
        first = height * MARGIN + outline + cap
    else:
        first = height * (1 - MARGIN) - outline - step * (len(lines) - 1)
    for i, line in enumerate(lines):
        draw.text(
            (width / 2, first + i * step),
            line,
            font=face,
            fill=ink,
            anchor="ms",  # x is the line's middle, y its baseline
            stroke_width=outline,
            stroke_fill=INKS[ink],
        )


def render_meme(
    font: MemeFont, photo: Image.Image, top: str, bottom: str, ink: str, png: bool
) -> tuple[bytes, dict]:
    """The photo with both texts on it, as JPEG (preview) or PNG (save) bytes, and what was drawn."""
    started = time.perf_counter()
    image = photo.copy()
    info = {}
    for key, text in (("top", top), ("bottom", bottom)):
        lines, size = fit(text, font, *image.size)
        if lines:
            draw_block(image, font, lines, size, key == "top", ink)
        info[key] = (len(lines), size)
    data = encode(image, "PNG" if png else "JPEG")
    info["ms"] = (time.perf_counter() - started) * 1000
    return data, info


# ---- Page-free control builders ----
def number() -> ft.Text:
    """The big number in a stat chip."""
    return ft.Text("–", size=19, weight=ft.FontWeight.W_800, color=TEXT, no_wrap=True)


def note(value: str = "no text") -> ft.Text:
    """The small caption under a stat chip's number."""
    return ft.Text(value, size=12, color=MUTED, no_wrap=True)


def stat(label: str, color: str, value: ft.Text, caption: ft.Text) -> ft.Container:
    """A chip with a label, a number and a caption."""
    return ft.Container(
        expand=True,
        bgcolor=PANEL,
        border_radius=14,
        border=ft.Border.all(1, EDGE),
        padding=ft.Padding.only(left=12, right=8, top=8, bottom=8),
        content=ft.Column(
            spacing=0,
            tight=True,
            controls=[
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Container(width=7, height=7, border_radius=4, bgcolor=color),
                        ft.Text(label, size=11, weight=ft.FontWeight.W_800, color=MUTED),
                    ],
                ),
                value,
                caption,
            ],
        ),
    )


def mark(row: ft.Row, selected: str):
    """Outline the chosen tile or swatch of a row in yellow."""
    for item in row.controls:
        item.border = ft.Border.all(3, ACCENT if item.data == selected else EDGE)


def photo_tile(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A sample photo to put the text on."""
    return ft.Container(
        data=name,
        expand=True,
        height=62,
        border_radius=16,
        border=ft.Border.all(3, EDGE),
        animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        image=ft.DecorationImage(src=THUMBS[name], fit=ft.BoxFit.COVER),
        on_click=on_click,
    )


def ink_swatch(ink: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A round button that sets the text's color."""
    return ft.Container(
        data=ink,
        width=46,
        height=46,
        border_radius=23,
        bgcolor=ink,
        border=ft.Border.all(3, EDGE),
        tooltip=f"{ink.title()} text",
        alignment=ft.Alignment.CENTER,
        content=ft.Text("A", size=20, weight=ft.FontWeight.W_900, color=INKS[ink]),
        on_click=on_click,
    )


def text_field(
    key: str, on_change: ft.ControlEventHandler[ft.TextField], on_typing: Callable[[bool], None]
) -> ft.TextField:
    """A rounded field for the top or the bottom text; `on_typing` hears when it gains or loses focus."""
    return ft.TextField(
        data=key,
        hint_text=f"{key.title()} text",
        prefix_icon=FIELDS[key],
        on_change=on_change,
        on_focus=lambda: on_typing(True),
        on_blur=lambda: on_typing(False),
        capitalization=ft.TextCapitalization.CHARACTERS,
        filled=True,
        fill_color=PANEL,
        border=FIELD_BORDER,
        cursor_color=ACCENT,
        content_padding=ft.Padding.symmetric(vertical=14),
        text_style=ft.TextStyle(size=16, weight=ft.FontWeight.W_700, color=TEXT),
        hint_style=ft.TextStyle(size=16, color=MUTED),
    )


async def main(page: ft.Page):
    page.title = "Meme maker"
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed=ACCENT,
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        ),
    )
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)

    font = MemeFont(FONT_DATA)  # one per visitor: Pillow fonts aren't shared between threads
    photos = dict(SAMPLES)  # plus "yours" once you pick a photo
    state = {
        "photo": "vulture",  # the photo on screen
        "top": "",
        "bottom": "",
        "ink": "white",
        "shown": None,  # what the preview shows: (photo, top, bottom, ink, the photo's pixels)
        "busy": False,  # the preview is being redrawn
    }
    render_lock = asyncio.Lock()  # one Pillow render at a time: the preview or a save

    def wanted() -> tuple[str, str, str, str, int]:
        """What the preview should show now; the last item changes when "yours" is replaced."""
        name = state["photo"]
        return name, state["top"], state["bottom"], state["ink"], id(photos[name])

    def show_stats(info: dict):
        """Fill the chips under the preview."""
        for key, number_text, caption in (
            ("top", top_px, top_lines),
            ("bottom", bottom_px, bottom_lines),
        ):
            lines, size = info[key]
            number_text.value = f"{size} px" if lines else "–"
            caption.value = f"{lines} line{'s' if lines > 1 else ''}" if lines else "no text"
        render_ms.value = f"{info['ms']:.0f} ms"

    async def refresh():
        """Redraw the preview until it shows the latest text, at most PREVIEW_FPS times a second."""
        if state["busy"]:  # the running redraw picks up the change
            return
        state["busy"] = True
        try:
            while (meme := wanted()) != state["shown"]:
                started = time.perf_counter()
                name, top, bottom, ink, _ = meme
                async with render_lock:
                    jpeg, info = await asyncio.to_thread(
                        render_meme, font, photos[name], top, bottom, ink, False
                    )
                state["shown"] = meme
                preview.src = jpeg
                show_stats(info)
                page.update()
                await asyncio.sleep(max(0.0, 1 / PREVIEW_FPS - (time.perf_counter() - started)))
        finally:
            state["busy"] = False

    def changed():
        """Something in the meme changed: redraw it and reset the Save button."""
        show_save(None)
        page.run_task(refresh)

    def show_photo(name: str):
        """Put the text on another photo and mark its tile."""
        state["photo"] = name
        photo = photos[name]
        preview_card.aspect_ratio = photo.width / photo.height
        mark(tiles, name)
        changed()

    def handle_photo_click(e: ft.Event[ft.Container]):
        show_photo(e.control.data)

    async def handle_result(e: ft.FilePickerResultEvent):
        if not e.files:  # canceled
            return
        file = e.files[0]
        try:
            photo = await asyncio.to_thread(load_photo, file.bytes)
        except OSError:  # Pillow can't read it (HEIC, for example)
            page.show_dialog(ft.SnackBar(f"Can't read {file.name}: try a JPEG or PNG photo"))
            return
        photos["yours"] = photo
        state["shown"] = None  # a new photo under the same name: redraw
        # Your photo, faded so the + over it stays visible: tap again to pick another.
        your_tile.image = ft.DecorationImage(src=thumbnail(photo), fit=ft.BoxFit.COVER, opacity=0.5)
        show_photo("yours")

    # Opened by the client itself during the tap: a browser opens a file dialog only then.
    file_picker = ft.FilePicker(on_result=handle_result)

    def handle_text_change(e: ft.Event[ft.TextField]):
        state[e.control.data] = e.control.value
        changed()

    def handle_ink_click(e: ft.Event[ft.Container]):
        state["ink"] = e.control.data
        mark(swatches, state["ink"])
        changed()

    def show_save(done: str | None):
        """The Save button: yellow and ready, or green with what was saved."""
        colors = [GOOD, "#10B981"] if done else ["#FFE066", "#FFC21A"]
        save_button.gradient = ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=colors
        )
        save_icon.icon = ft.Icons.CHECK_CIRCLE_ROUNDED if done else ft.Icons.DOWNLOAD_ROUNDED
        save_label.value = done or "Save PNG"
        page.update()

    async def handle_save_click(e: ft.Event[ft.Container]):
        name, top, bottom, ink, _ = wanted()
        save_button.disabled = True  # one save at a time
        save_label.value = "Drawing…"
        page.update()
        try:
            async with render_lock:  # the full-size PNG can take a moment on a big photo
                png, _ = await asyncio.to_thread(
                    render_meme, font, photos[name], top, bottom, ink, True
                )
            # A save dialog on desktop, Android and iOS; a browser downloads the file instead.
            path = await file_picker.save_file(file_name="meme.png", src_bytes=png)
        finally:
            save_button.disabled = False
        size = f"{len(png) / 1_000_000:.1f} MB"
        if page.web:
            show_save(f"Downloaded · {size}")
        elif path:  # None when canceled
            show_save(f"Saved · {size}")
        else:
            show_save(None)

    def handle_typing(typing: bool):
        """On phones, the chips and photos step aside while you type: the keyboard needs the room."""
        if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):  # phone browsers too
            stats.visible = tiles.visible = not typing
            page.update()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                width=460,  # phone-shaped, centered in a wide window
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text(
                                spans=[
                                    ft.TextSpan(text="Meme", style=ft.TextStyle(color=ACCENT)),
                                    ft.TextSpan(text=" maker"),
                                ],
                                size=29,
                                weight=ft.FontWeight.W_900,
                                color=TEXT,
                            ),
                            ft.Text("Pillow draws every frame", size=15, color=MUTED),
                        ],
                    ),
                    ft.Container(
                        expand=True,
                        alignment=ft.Alignment.CENTER,
                        content=(
                            preview_card := ft.Container(
                                aspect_ratio=1080 / 864,
                                border_radius=22,
                                bgcolor=PANEL,
                                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                shadow=ft.BoxShadow(
                                    blur_radius=30,
                                    offset=ft.Offset(0, 10),
                                    color=ft.Colors.with_opacity(0.22, ACCENT),
                                ),
                                content=(
                                    preview := ft.Image(
                                        src=THUMBS["vulture"],
                                        fit=ft.BoxFit.COVER,
                                        gapless_playback=True,  # no flicker between frames
                                    )
                                ),
                            )
                        ),
                    ),
                    stats := ft.Row(
                        spacing=8,
                        controls=[
                            stat("TOP", ACCENT, top_px := number(), top_lines := note()),
                            stat("BOTTOM", ORANGE, bottom_px := number(), bottom_lines := note()),
                            stat("RENDER", GOOD, render_ms := number(), note("Pillow")),
                        ],
                    ),
                    tiles := ft.Row(
                        spacing=8,
                        controls=[
                            *[photo_tile(name, handle_photo_click) for name in SAMPLES],
                            your_tile := ft.Container(
                                data="yours",
                                expand=True,
                                height=62,
                                border_radius=16,
                                bgcolor=PANEL,
                                border=ft.Border.all(3, EDGE),
                                alignment=ft.Alignment.CENTER,
                                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                                tooltip="Pick your own photo",
                                action=ft.PickFiles(
                                    file_picker,
                                    file_type=ft.FilePickerFileType.IMAGE,
                                    with_data=True,  # the bytes, on every platform
                                ),
                                content=ft.Icon(
                                    ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, color=TEXT, size=26
                                ),
                            ),
                        ],
                    ),
                    *[text_field(key, handle_text_change, handle_typing) for key in FIELDS],
                    ft.Row(
                        spacing=10,
                        controls=[
                            swatches := ft.Row(
                                spacing=8,
                                controls=[ink_swatch(ink, handle_ink_click) for ink in INKS],
                            ),
                            save_button := ft.Container(
                                expand=True,
                                height=56,
                                border_radius=18,
                                on_click=handle_save_click,
                                animate=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
                                content=ft.Row(
                                    spacing=8,
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    controls=[
                                        save_icon := ft.Icon(
                                            ft.Icons.DOWNLOAD_ROUNDED, size=22, color=BG
                                        ),
                                        save_label := ft.Text(
                                            "Save PNG",
                                            size=17,
                                            weight=ft.FontWeight.W_800,
                                            color=BG,
                                            no_wrap=True,
                                        ),
                                    ],
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )
    )

    mark(swatches, state["ink"])
    show_photo(state["photo"])


if __name__ == "__main__":
    ft.run(main)

import asyncio
import io
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import flet as ft
import numpy as np
from PIL import Image, ImageOps

COLORS = 6  # how many colors a photo starts with; the slider picks 3 to 10
MAX_COLORS = 10
INK, MUTED, TRACK, ACCENT = "#111827", "#6B7280", "#ECEDF2", "#4F46E5"


@dataclass
class Photo:
    """A photo ready to show (`jpeg`) and to cluster (`pixels`, one RGB row per pixel)."""

    jpeg: bytes
    pixels: np.ndarray


@dataclass
class Swatch:
    """One of a photo's main colors."""

    hex: str
    share: float  # of the photo's pixels, 0 to 1
    dark: bool  # a dark color, so white text on it


def load_photo(data: bytes) -> Photo:
    """A photo's bytes as a JPEG of at most 1200 px for the screen and a 96x72 copy for k-means."""
    image = Image.open(io.BytesIO(data))
    image.draft("RGB", (1200, 1200))  # a big camera JPEG decodes at a smaller size: much quicker
    image = ImageOps.exif_transpose(image).convert("RGB")  # turned the way the camera was held
    small = image.resize((96, 72))  # 6,912 pixels: plenty to find the main colors
    image.thumbnail((1200, 1200))
    jpeg = io.BytesIO()
    image.save(jpeg, "JPEG", quality=88)
    return Photo(jpeg.getvalue(), np.asarray(small, dtype=np.float32).reshape(-1, 3))


# The sample photos sit in photos/, not assets/: Python reads them itself, and a static web build
# (`flet build web`) gives Python no access to assets/. From Unsplash (credits in the README).
PHOTOS = Path(__file__).parent / "photos"
SAMPLES = {
    name: load_photo((PHOTOS / f"{name}.jpg").read_bytes())
    for name in ("jellyfish", "petunias", "lilies")
}


def palette(pix: np.ndarray, k: int, steps: int = 12) -> tuple[np.ndarray, np.ndarray]:
    """k-means: start from k random pixel colors, then move each center to the mean of its pixels."""
    rng = np.random.default_rng(0)  # the same photo always gets the same colors
    centers = pix[rng.choice(len(pix), k, replace=False)]
    for _ in range(steps):
        near = ((pix[:, None] - centers) ** 2).sum(-1).argmin(1)  # each pixel's closest center
        centers = np.array(
            [pix[near == i].mean(0) if (near == i).any() else centers[i] for i in range(k)]
        )
    return centers, np.bincount(near, minlength=k) / len(pix)


def find_swatches(photo: Photo, k: int) -> tuple[list[Swatch], float]:
    """The photo's k main colors, biggest share first, and how long k-means took (ms)."""
    start = time.perf_counter()
    centers, shares = palette(photo.pixels, k)
    ms = (time.perf_counter() - start) * 1000
    swatches = []
    for i in shares.argsort()[::-1]:
        if shares[i] == 0:  # no pixel chose it (a photo with fewer colors than k)
            continue
        r, g, b = centers[i].round().astype(int).tolist()
        dark = 0.299 * r + 0.587 * g + 0.114 * b < 150  # perceived brightness
        swatches.append(Swatch(f"#{r:02X}{g:02X}{b:02X}", float(shares[i]), dark))
    return swatches, ms


def share_strip(swatches: list[Swatch]) -> ft.LinearGradient:
    """A bar split into the colors' shares: a gradient whose stops meet, so nothing blends."""
    colors, stops, start = [], [], 0.0
    for swatch in swatches:
        colors += [swatch.hex, swatch.hex]
        stops += [start, start + swatch.share]
        start += swatch.share
    return ft.LinearGradient(colors=colors, stops=stops)


def clipboard_allowed(page_url: str) -> bool:
    """Browsers give a page the clipboard only over https, or when it comes from this computer."""
    url = urlparse(page_url)
    return url.scheme in ("https", "wss") or url.hostname in ("localhost", "127.0.0.1", "::1")


def swatch_tile(index: int, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A tall swatch: the color's share on top, its hex code turned on its side."""
    return ft.Container(
        expand=True,
        visible=index < COLORS,
        border_radius=18,
        bgcolor=TRACK,
        ink=True,
        padding=ft.Padding.symmetric(vertical=14),
        animate=ft.Animation(500 + 60 * index, ft.AnimationCurve.EASE_IN_OUT),  # one after another
        on_click=on_click,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(size=17, weight=ft.FontWeight.W_800),
                ft.RotatedBox(
                    quarter_turns=3,
                    content=ft.Text(
                        size=16, weight=ft.FontWeight.W_700, style=ft.TextStyle(letter_spacing=1.5)
                    ),
                ),
            ],
        ),
    )


def thumb_tile(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A sample photo to pick."""
    return ft.Container(
        data=name,
        expand=True,
        height=72,
        border_radius=18,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        border=ft.Border.all(3, ft.Colors.TRANSPARENT),
        animate=ft.Animation(200),
        on_click=on_click,
        content=ft.Image(src=SAMPLES[name].jpeg, fit=ft.BoxFit.COVER),
    )


def copied_bar(swatches: list[Swatch]) -> ft.SnackBar:
    """A dark bar with a dot of each copied color."""
    text = f"Copied {swatches[0].hex}" if len(swatches) == 1 else f"Copied {len(swatches)} colors"
    dots = [
        ft.Container(
            width=22,
            height=22,
            border_radius=11,
            bgcolor=swatch.hex,
            border=ft.Border.all(2, ft.Colors.WHITE),
        )
        for swatch in swatches
    ]
    return ft.SnackBar(
        behavior=ft.SnackBarBehavior.FLOATING,
        bgcolor=INK,
        duration=ft.Duration(milliseconds=1600),  # short: it covers the photo tiles
        shape=ft.RoundedRectangleBorder(radius=16),
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Row(spacing=4, tight=True, controls=dots),
                ft.Text(text, size=16, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "Palette from a photo"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    can_copy = not page.web or clipboard_allowed(page.url)
    photos = dict(SAMPLES)  # plus "Your photo" once one is picked
    shown = {"name": "jellyfish", "swatches": []}

    async def show_palette():
        """Find the shown photo's main colors and let every swatch slide to its new color."""
        photo, k = photos[shown["name"]], int(count.value)
        swatches, ms = await asyncio.to_thread(find_swatches, photo, k)
        if photo is not photos[shown["name"]] or k != count.value:
            return  # another photo or count came in meanwhile, and shows its own colors
        shown["swatches"] = swatches
        small = len(swatches) > 6  # narrower swatches get smaller text
        for i, tile in enumerate(swatch_row.controls):
            tile.visible = i < len(swatches)
            if not tile.visible:
                continue
            swatch = swatches[i]
            share_text, turned = tile.content.controls
            tile.bgcolor, tile.data = swatch.hex, swatch
            # Copied by the app itself during the tap: browsers (Safari above all) only let a
            # page write to the clipboard while they handle the user's click.
            tile.action = ft.CopyToClipboard(swatch.hex)
            share_text.value = f"{swatch.share * 100:.0f}%"
            share_text.size = 13 if small else 17
            turned.content.value = swatch.hex
            turned.content.size = 14 if small else 16
            share_text.color = turned.content.color = ft.Colors.WHITE if swatch.dark else INK
        strip.gradient = share_strip(swatches)
        copy_all.action = ft.CopyToClipboard(", ".join(swatch.hex for swatch in swatches))
        copy_all.disabled = False
        badge.value = f"{len(swatches)} colors in {ms:.0f} ms"
        page.update()

    async def show_photo(name: str):
        """Show a photo, mark its tile and find its colors."""
        shown["name"] = name
        photo_view.content = ft.Container(
            key=f"{name}-{id(photos[name])}",  # a new key makes the AnimatedSwitcher fade
            image=ft.DecorationImage(src=photos[name].jpeg, fit=ft.BoxFit.COVER),
        )
        for tile in thumbs.controls:
            tile.border = ft.Border.all(3, ACCENT if tile.data == name else ft.Colors.TRANSPARENT)
        badge.value = "Finding colors..."
        page.update()
        await show_palette()

    def show_copied(swatches: list[Swatch]):
        """Confirm a copy, or say why a browser can't make one here."""
        if can_copy:
            page.show_dialog(copied_bar(swatches))
        else:
            page.show_dialog(ft.SnackBar("Copying needs this page over https (or on localhost)"))

    def handle_swatch_click(e: ft.Event[ft.Container]):
        if e.control.data:  # the colors are found
            show_copied([e.control.data])

    async def handle_thumb_click(e: ft.Event[ft.Container]):
        await show_photo(e.control.data)

    async def handle_result(e: ft.FilePickerResultEvent):
        if not e.files:  # canceled
            return
        file = e.files[0]
        try:
            photo = await asyncio.to_thread(load_photo, file.bytes)
        except OSError:  # Pillow can't read it (HEIC, for example)
            page.show_dialog(ft.SnackBar(f"Can't read {file.name}: try a JPEG or PNG photo"))
            return
        photos["Your photo"] = photo
        # Your photo, faded so the + over it stays visible: tap again to pick another.
        your_tile.image = ft.DecorationImage(src=photo.jpeg, fit=ft.BoxFit.COVER, opacity=0.55)
        await show_photo("Your photo")

    # Opened by the app itself during the tap, like the clipboard: a browser opens a file
    # dialog only while it handles the user's click.
    file_picker = ft.FilePicker(on_result=handle_result)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=440,  # phone-shaped, centered in a wide window
                padding=ft.Padding.only(left=16, right=16, top=6, bottom=14),
                content=ft.Column(
                    spacing=14,
                    controls=[
                        ft.Column(
                            spacing=0,
                            controls=[
                                ft.Text(
                                    "Palette from a photo",
                                    size=28,
                                    weight=ft.FontWeight.W_800,
                                    color=INK,
                                ),
                                ft.Text(
                                    "Its main colors, found by k-means in NumPy",
                                    size=15,
                                    color=MUTED,
                                ),
                            ],
                        ),
                        ft.Container(
                            height=240,
                            border_radius=26,
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                            bgcolor=TRACK,
                            shadow=ft.BoxShadow(
                                blur_radius=24,
                                offset=ft.Offset(0, 10),
                                color=ft.Colors.with_opacity(0.18, INK),
                            ),
                            content=ft.Stack(
                                fit=ft.StackFit.EXPAND,
                                controls=[
                                    photo_view := ft.AnimatedSwitcher(
                                        content=ft.Container(),
                                        duration=ft.Duration(milliseconds=450),
                                        switch_in_curve=ft.AnimationCurve.EASE_OUT,
                                        switch_out_curve=ft.AnimationCurve.EASE_IN,
                                    ),
                                    ft.Container(
                                        left=12,
                                        bottom=12,
                                        border_radius=18,
                                        bgcolor=ft.Colors.with_opacity(0.55, INK),
                                        padding=ft.Padding.symmetric(horizontal=12, vertical=7),
                                        content=ft.Row(
                                            spacing=6,
                                            tight=True,
                                            controls=[
                                                ft.Icon(
                                                    ft.Icons.PALETTE_OUTLINED,
                                                    color=ft.Colors.WHITE,
                                                    size=17,
                                                ),
                                                badge := ft.Text(
                                                    "Finding colors...",
                                                    size=14,
                                                    weight=ft.FontWeight.W_700,
                                                    color=ft.Colors.WHITE,
                                                ),
                                            ],
                                        ),
                                    ),
                                ],
                            ),
                        ),
                        strip := ft.Container(
                            height=12,
                            border_radius=6,
                            bgcolor=TRACK,
                            animate=ft.Animation(600, ft.AnimationCurve.EASE_IN_OUT),
                        ),
                        swatch_row := ft.Row(
                            expand=True,
                            spacing=8,
                            controls=[
                                swatch_tile(i, handle_swatch_click) for i in range(MAX_COLORS)
                            ],
                        ),
                        ft.Row(
                            spacing=4,
                            controls=[
                                ft.Text("Colors", size=15, color=MUTED),
                                count := ft.Slider(
                                    expand=True,
                                    min=3,
                                    max=MAX_COLORS,
                                    divisions=MAX_COLORS - 3,
                                    value=COLORS,
                                    label="{value}",
                                    on_change_end=show_palette,
                                ),
                                copy_all := ft.FilledTonalButton(
                                    "Copy all",
                                    icon=ft.Icons.COPY_ALL_ROUNDED,
                                    disabled=True,
                                    on_click=lambda: show_copied(shown["swatches"]),
                                ),
                            ],
                        ),
                        thumbs := ft.Row(
                            spacing=10,
                            controls=[
                                *[thumb_tile(name, handle_thumb_click) for name in SAMPLES],
                                your_tile := ft.Container(
                                    data="Your photo",
                                    expand=True,
                                    height=72,
                                    border_radius=18,
                                    bgcolor=TRACK,
                                    alignment=ft.Alignment.CENTER,
                                    border=ft.Border.all(3, ft.Colors.TRANSPARENT),
                                    animate=ft.Animation(200),
                                    action=ft.PickFiles(
                                        file_picker,
                                        file_type=ft.FilePickerFileType.IMAGE,
                                        with_data=True,  # the bytes, on every platform
                                    ),
                                    content=ft.Icon(
                                        ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, color=INK, size=28
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
            ),
        )
    )

    await show_photo(shown["name"])


if __name__ == "__main__":
    ft.run(main)

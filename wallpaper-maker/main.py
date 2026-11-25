import asyncio
import io
import json
import os
import random
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime

import flet as ft
import numpy as np
from numpy.random import Generator
from PIL import Image

WIDTH, HEIGHT = 1080, 2400  # the wallpaper, a phone screen
FIELD = 4  # NumPy paints a field 4x smaller; smooth color scales up perfectly
HISTORY = 6  # designs kept in the thumbnail row
FIRST_DESIGN = ("Aurora", "Sunset", 3)  # style, palette, seed of the very first design
STORAGE_KEY = "wallpaper_maker.designs"  # the thumbnail row and the shown design, as JSON
JUST_SET_KEY = "wallpaper_maker.just_set"  # which wallpaper was set, and when

BG, INK, MUTED = "#08080D", "#F8FAFC", "#9CA3AF"
BUTTON_TEXT = ft.TextStyle(size=16, weight=ft.FontWeight.W_700)

PALETTES = {  # darkest first
    "Neon": ["#0A0118", "#2A0A5E", "#8F3BFF", "#FF4FD8", "#3DF5FF"],
    "Sunset": ["#1B0B3A", "#4A1A6B", "#FF5E78", "#FF9E5E", "#FFD29D"],
    "Lagoon": ["#020B2E", "#04396C", "#00A6FB", "#4CF2E0", "#C3F8FF"],
    "Borealis": ["#020617", "#0B2545", "#14F195", "#2EC4B6", "#B517F7"],
    "Ember": ["#120404", "#4A0B0B", "#E8322B", "#FF8A1F", "#FFD15C"],
    "Peach": ["#2A1735", "#6D3A63", "#F08A9B", "#FFB38A", "#FFE3C9"],
    "Mint": ["#04201A", "#0B4A3B", "#1FD39A", "#B6F27A", "#F4F1A8"],
    "Glacier": ["#0A1424", "#23395B", "#6C8EBF", "#B5D3F0", "#F2F7FF"],
}
STYLE_ICONS = {
    "Aurora": ft.Icons.NIGHTS_STAY_ROUNDED,
    "Silk": ft.Icons.WAVES_ROUNDED,
    "Dunes": ft.Icons.LANDSCAPE_ROUNDED,
}
TARGETS = {  # where the wallpaper goes: icon, home screen, lock screen
    "Home screen": (ft.Icons.HOME_ROUNDED, True, False),
    "Lock screen": (ft.Icons.LOCK_ROUNDED, False, True),
    "Home and lock screens": (ft.Icons.SMARTPHONE_ROUNDED, True, True),
}

# sRGB <-> OKLab: colors mixed in OKLab blend without going muddy or gray.
LMS = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
LAB = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ]
)


def to_oklab(colors: list[str]) -> np.ndarray:
    """Colors like #FF9E5E in OKLab."""
    rgb = np.array([[int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)] for c in colors])
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return np.cbrt(linear @ LMS.T) @ LAB.T


def from_oklab(lab: np.ndarray) -> np.ndarray:
    """OKLab colors back in sRGB (0..1)."""
    linear = np.clip((lab @ np.linalg.inv(LAB).T) ** 3 @ np.linalg.inv(LMS).T, 0, 1)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)


def wave(rng: Generator, t: np.ndarray, low: float, high: float) -> np.ndarray:
    """A sine wave along `t`, at a random frequency between low and high and a random phase."""
    return np.sin(2 * np.pi * (rng.uniform(low, high) * t + rng.random()))


def flow(x: np.ndarray, y: np.ndarray, rng: Generator, amount: float) -> list[np.ndarray]:
    """Bend the coordinates along slow waves, so shapes flow instead of sitting in circles."""
    fx = x + amount * wave(rng, y, 0.5, 1.2) + amount / 3 * wave(rng, x + y, 2, 3)
    fy = y + amount * wave(rng, x, 0.8, 1.8) + amount / 3 * wave(rng, x - y, 2, 3)
    return [fx, fy]


def paint_silk(labs: np.ndarray, x: np.ndarray, y: np.ndarray, rng: Generator) -> np.ndarray:
    """Soft color fields: each pixel is a weighted mix of six colored spots."""
    fx, fy = flow(x, y, rng, 0.1)
    total, weight = 0.0, 1e-9
    for i in np.concatenate([rng.permutation(len(labs)), rng.integers(2, len(labs), 1)]):
        cx, cy, r = rng.uniform(0, 0.45), rng.uniform(0, 1), rng.uniform(0.22, 0.34)
        spot = np.exp(-((fx - cx) ** 2 + (fy - cy) ** 2) / (2 * r * r)) ** 3
        total = total + spot[..., None] * labs[i]
        weight = weight + spot
    lab = total / weight[..., None]
    lab[..., 1:] *= 1.15  # a little more color
    return lab


def paint_aurora(labs: np.ndarray, x: np.ndarray, y: np.ndarray, rng: Generator) -> np.ndarray:
    """Two curtains of light over a night sky, then two mountain ridges in front."""
    lab = labs[0] + (labs[1] - labs[0]) * np.clip(y / 0.85, 0, 1)[..., None] ** 1.2
    for layer in range(2):
        fx, fy = flow(x, y, rng, 0.05)
        edge = rng.uniform(0.5, 0.66) + rng.uniform(0.05, 0.1) * wave(rng, fx, 0.8, 1.6)
        edge += 0.025 * wave(rng, fx, 3, 5)
        above = edge - fy  # > 0 above the curtain's lower edge
        height = rng.uniform(0.22, 0.38)
        curtain = np.where(above > 0, np.exp(-above / height), np.exp(above / 0.035))
        p1, p2 = rng.random(2) * 6.3
        bend = 0.25 * np.sin(13 * fx + p1) + 0.15 * np.sin(31 * fx + p2)
        rays = 0.55 + 0.45 * np.sin(2 * np.pi * (rng.uniform(8, 12) * fx + bend))
        patches = 0.55 + 0.45 * wave(rng, fx, 1, 2)
        glow = np.clip(curtain * rays * patches, 0, 1)[..., None]
        low, high = labs[2 + layer], labs[rng.choice([2, 3, 4])]
        color = low + (high - low) * np.clip(above / height, 0, 1)[..., None] ** 0.7  # upward
        lab = lab + 0.9 * glow * (color - lab)
    for base, rough, light in ((0.80, 1.0, 0.55), (0.88, 1.4, 0.25)):  # far ridge, then near
        ridge = np.full(x.shape[1], base)
        for freq, amp in ((1.2, 0.05), (2.7, 0.025), (6.1, 0.012), (13.0, 0.005)):
            ridge += rough * amp * np.sin(2 * np.pi * (freq * x[0] + rng.random()))
        land = np.clip((y - ridge) * 400, 0, 1)[..., None]
        lab = lab * (1 - land) + labs[0] * np.array([light, 0.6, 0.6]) * land
    return lab


def paint_dunes(labs: np.ndarray, x: np.ndarray, y: np.ndarray, rng: Generator) -> np.ndarray:
    """A sky that brightens toward a low sun, then five rolling dunes that darken toward you."""
    lab = labs[1] + (labs[4] - labs[1]) * np.clip(y / 0.5, 0, 1)[..., None] ** 1.4
    sun_x, sun_y = rng.uniform(0.08, 0.37), rng.uniform(0.36, 0.45)
    to_sun = np.hypot(x - sun_x, y - sun_y)
    lab = lab + 0.5 * np.exp(-to_sun / 0.12)[..., None] * (labs[4] - lab)  # the sun's glow
    disk = np.clip((0.055 - to_sun) * 300, 0, 1)[..., None]
    lab = lab + disk * (labs[4] * np.array([1.08, 0.7, 0.7]) - lab)
    for i in range(5):
        crest = np.full(x.shape[1], 0.44 + 0.12 * i)
        for freq, amp in ((rng.uniform(0.6, 1.0), 0.05), (rng.uniform(1.5, 2.5), 0.02)):
            crest += amp * (1 - 0.1 * i) * np.sin(2 * np.pi * (freq * x[0] + rng.random()))
        below = y - crest
        color = labs[3] + (labs[0] - labs[3]) * (0.15 + 0.85 * i / 4)  # far dunes are lighter
        color = color + 0.35 * np.clip(below / 0.12, 0, 1)[..., None] * (labs[0] - color)
        land = np.clip(below * 400, 0, 1)[..., None]
        lab = lab * (1 - land) + color * land
    return lab


PAINTERS = {"Aurora": paint_aurora, "Silk": paint_silk, "Dunes": paint_dunes}


def paint(style: str, palette: str, seed: int) -> np.ndarray:
    """A design as a (600, 270, 3) sRGB field: the seed draws shapes, the palette colors them."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0 : HEIGHT // FIELD, 0 : WIDTH // FIELD] / (HEIGHT // FIELD)  # 1 x 0.45
    lab = PAINTERS[style](to_oklab(PALETTES[palette]), x, y, rng)
    lab[..., 0] *= 1 - 0.15 * (((x - 0.225) / 0.5) ** 2 + (y - 0.45) ** 2)  # soft vignette
    return np.clip(from_oklab(lab), 0, 1)


def render(field: np.ndarray, style: str, seed: int, width: int, grain: float) -> Image.Image:
    """Scale the field up to `width` (smoothly, in float), add stars to an Aurora, and grain."""
    height = width * HEIGHT // WIDTH
    channels = [Image.fromarray((field[..., i] * 255).astype(np.float32)) for i in range(3)]
    pixels = np.stack([np.asarray(c.resize((width, height), Image.BICUBIC)) for c in channels], -1)
    rng = np.random.default_rng(seed + 1000)
    if style == "Aurora":
        size = max(1, round(width / 540))  # stars of 1 px in the preview, 2 px in the wallpaper
        xs = (rng.random(260) * (width - size)).astype(int)
        ys = (rng.random(260) ** 1.6 * 0.7 * height).astype(int)  # more stars high up
        shine = rng.uniform(0.25, 0.9, 260)[:, None]
        for dy in range(size):
            for dx in range(size):
                pixels[ys + dy, xs + dx] = pixels[ys + dy, xs + dx] * (1 - shine) + 255 * shine
    pixels += rng.normal(0, grain, (height, width))[..., None]  # against color banding
    return Image.fromarray(np.clip(pixels + 0.5, 0, 255).astype(np.uint8))


def jpeg(image: Image.Image) -> bytes:
    """The image as JPEG bytes, for an ft.Image."""
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


@dataclass
class Design:
    """One painted design, with its images for the preview and the thumbnail row."""

    style: str
    palette: str
    seed: int
    preview: bytes  # JPEG for the phone-shaped preview
    thumb: bytes  # JPEG for the thumbnail row
    ms: float  # painting time


def make_design(style: str, palette: str, seed: int) -> Design:
    """Paint a design and its preview and thumbnail images."""
    started = time.perf_counter()
    field = paint(style, palette, seed)
    ms = (time.perf_counter() - started) * 1000
    preview = render(field, style, seed, 432, grain=0)
    thumb = preview.resize((80, 178), Image.LANCZOS)
    return Design(style, palette, seed, jpeg(preview), jpeg(thumb), ms)


def save_wallpaper(design: Design) -> str:
    """Paint the design again at full size, as a PNG in the app's own storage; returns its path."""
    folder = os.environ.get("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
    path = os.path.join(folder, "wallpaper.png")
    field = paint(design.style, design.palette, design.seed)
    render(field, design.style, design.seed, WIDTH, grain=1.6).save(path, compress_level=1)
    return path


def set_wallpaper(path: str, home: bool, lock: bool):
    """Android's WallpaperManager sets the PNG as the wallpaper (pyjnius, Android only)."""
    from jnius import JavaException, autoclass

    activity = autoclass(os.environ["MAIN_ACTIVITY_HOST_CLASS_NAME"]).mActivity
    WallpaperManager = autoclass("android.app.WallpaperManager")
    FileInputStream = autoclass("java.io.FileInputStream")

    manager = WallpaperManager.getInstance(activity)
    home_flag = WallpaperManager.FLAG_SYSTEM if home else 0
    lock_flag = WallpaperManager.FLAG_LOCK if lock else 0
    stream = FileInputStream(path)
    try:
        manager.setStream(stream, None, True, home_flag | lock_flag)
    except JavaException as error:  # such as a SecurityException without SET_WALLPAPER
        raise OSError(error) from error
    finally:
        stream.close()


BLANK = jpeg(Image.new("RGB", (9, 20)))  # black, until the first design shows


def home_screen() -> ft.Column:
    """A clock, the date and a row of app icons, drawn over the preview like a home screen."""
    now = datetime.now()
    icons = [
        ft.Container(width=28, height=28, border_radius=14, bgcolor="#47FFFFFF") for _ in range(4)
    ]
    return ft.Column(
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Text(
                f"{now:%H:%M}", size=46, weight=ft.FontWeight.W_300, margin=ft.Margin.only(top=34)
            ),
            ft.Text(f"{now:%a, %b} {now.day}", size=12, weight=ft.FontWeight.W_500),
            ft.Container(expand=True),
            ft.Row(
                icons, alignment=ft.MainAxisAlignment.SPACE_EVENLY, margin=ft.Margin.only(bottom=18)
            ),
        ],
    )


def palette_dot(color: str) -> ft.Container:
    """One of the palette's five colors, as a small dot."""
    border = ft.Border.all(1, "#40FFFFFF")
    return ft.Container(width=14, height=14, border_radius=7, bgcolor=color, border=border)


def phone_frame(preview: ft.AnimatedSwitcher) -> ft.Container:
    """A phone-shaped frame around the preview, with a home screen drawn over it."""
    return ft.Container(
        aspect_ratio=WIDTH / HEIGHT,
        border_radius=30,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        border=ft.Border.all(5, "#1C1C24"),
        bgcolor="#000000",
        animate=ft.Animation(550, ft.AnimationCurve.EASE_IN_OUT),  # its glow's color
        content=ft.Stack([preview, home_screen()], fit=ft.StackFit.EXPAND),
    )


def thumbnail(
    design: Design, index: int, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A small design in the history row; a tap shows it again."""
    return ft.Container(
        data=index,
        width=40,
        height=84,
        border_radius=11,
        padding=2.5,
        border=ft.Border.all(2.5, ft.Colors.TRANSPARENT),
        on_click=on_click,
        animate=ft.Animation(250),
        animate_scale=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
        content=ft.Image(src=design.thumb, fit=ft.BoxFit.COVER, border_radius=8),
    )


def banner_card(
    icon: ft.Icon, title: ft.Text, text: ft.Text, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A message card hidden above the app until it slides down; a tap hides it."""
    return ft.Container(
        left=0,
        right=0,
        top=2,
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        border_radius=18,
        bgcolor="#1A1A24",
        border=ft.Border.all(1, "#2A2A38"),
        shadow=ft.BoxShadow(blur_radius=30, color="#80000000"),
        offset=ft.Offset(0, -2),
        opacity=0,
        animate_offset=ft.Animation(450, ft.AnimationCurve.EASE_OUT_BACK),
        animate_opacity=ft.Animation(250),
        on_click=on_click,
        content=ft.Row(
            [icon, ft.Column([title, text], spacing=0, tight=True, expand=True)], spacing=12
        ),
    )


def soft_button(
    label: str, icon: ft.IconData, on_click: ft.ControlEventHandler[ft.FilledButton]
) -> ft.FilledButton:
    """One of the two see-through buttons over the main one."""
    return ft.FilledButton(
        label,
        icon=icon,
        expand=True,
        height=48,
        on_click=on_click,
        style=ft.ButtonStyle(
            bgcolor="#1FFFFFFF",
            color=INK,
            text_style=BUTTON_TEXT,
            padding=ft.Padding.symmetric(horizontal=8),
        ),
    )


async def main(page: ft.Page):
    page.title = "Wallpaper maker"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed="#8F3BFF", color_scheme=ft.ColorScheme(on_surface=INK)
    )
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 430, 880  # phone-shaped
    on_android = not page.web and page.platform == ft.PagePlatform.ANDROID

    prefs = ft.SharedPreferences()  # keeps the designs when Android restarts the app
    designs: list[Design] = []  # oldest first, at most HISTORY
    state = {"shown": 0, "busy": False}

    def shown() -> Design:
        """The design in the preview."""
        return designs[state["shown"]]

    def show_thumbnails():
        """One thumbnail per design, in the row under the preview."""
        thumbs.controls = [thumbnail(d, i, handle_thumbnail_click) for i, d in enumerate(designs)]

    async def show(index: int):
        """Fade the preview to design `index`, light up its thumbnail and remember it."""
        state["shown"] = index
        design = shown()
        # A new Image, so the AnimatedSwitcher fades it in over the old one.
        preview.content = ft.Image(src=design.preview, fit=ft.BoxFit.COVER)
        style_text.value = f"{design.style} · {design.palette}"
        info_text.value = f"{WIDTH} × {HEIGHT} · painted in {design.ms:.0f} ms"
        dots.controls = [palette_dot(color) for color in PALETTES[design.palette]]
        styles.selected = [design.style]
        for thumb in thumbs.controls:
            selected = thumb.data == index
            thumb.border = ft.Border.all(
                2.5, ft.Colors.WHITE if selected else ft.Colors.TRANSPARENT
            )
            thumb.scale = 1.08 if selected else 1
        accent = PALETTES[design.palette][3]  # the palette's bright color
        phone.shadow = ft.BoxShadow(
            blur_radius=70, spread_radius=2, color=ft.Colors.with_opacity(0.45, accent)
        )
        glow.gradient = ft.RadialGradient(
            center=ft.Alignment(0, -0.2),
            radius=0.9,
            colors=[ft.Colors.with_opacity(0.24, accent), BG],
        )
        hide_banner()  # and update the page
        saved = [[d.style, d.palette, d.seed] for d in designs]
        await prefs.set(STORAGE_KEY, json.dumps({"designs": saved, "shown": index}))

    async def add_design(style: str, palette: str, seed: int):
        """Paint a design, add it to the thumbnail row and show it."""
        if state["busy"]:
            return
        state["busy"] = True
        designs.append(await asyncio.to_thread(make_design, style, palette, seed))
        del designs[:-HISTORY]
        show_thumbnails()
        await show(len(designs) - 1)
        state["busy"] = False

    async def new_design():
        """New shapes in the same style and colors."""
        await add_design(shown().style, shown().palette, random.randrange(1_000_000))

    async def new_colors():
        """The same shapes in another palette."""
        palette = random.choice([name for name in PALETTES if name != shown().palette])
        await add_design(shown().style, palette, shown().seed)  # same seed: same shapes

    async def handle_style_change(e: ft.Event[ft.SegmentedButton]):
        await add_design(e.control.selected[0], shown().palette, shown().seed)
        styles.selected = [shown().style]  # back to the shown style if a paint was running
        page.update()

    async def handle_thumbnail_click(e: ft.Event[ft.Container]):
        if not state["busy"] and e.control.data != state["shown"]:
            await show(e.control.data)

    def hide_banner():
        """Slide the banner away (on a tap, or when another design shows)."""
        banner.offset, banner.opacity = ft.Offset(0, -2), 0
        page.update()

    def show_banner(icon: ft.IconData, color: str, title: str, text: str):
        """Slide a message in at the top of the app."""
        banner_icon.icon, banner_icon.color = icon, color
        banner_title.value, banner_text.value = title, text
        banner.offset, banner.opacity = ft.Offset(0, 0), 1
        page.update()

    def show_set_banner(target: str):
        """Say where the wallpaper went and how to see it."""
        hint = "Press Home to see it." if TARGETS[target][1] else "Lock the phone to see it."
        show_banner(ft.Icons.CHECK_CIRCLE_ROUNDED, "#4ADE80", "Wallpaper set", f"{target}. {hint}")

    async def handle_target_click(e: ft.Event[ft.ListTile]):
        page.pop_dialog()
        if state["busy"]:
            return
        state["busy"] = True
        target = e.control.data
        set_button.content, set_button.icon = "Setting…", ft.Icons.HOURGLASS_TOP_ROUNDED
        page.update()
        try:
            path = await asyncio.to_thread(save_wallpaper, shown())
            set_wallpaper(path, *TARGETS[target][1:])  # on the app's thread, where pyjnius works
            # A new wallpaper restarts the Android app a moment later: the next start says it's set.
            await prefs.set(JUST_SET_KEY, json.dumps({"target": target, "at": time.time()}))
            show_set_banner(target)
        except OSError as error:  # no room to save, no permission...: say so instead of crashing
            show_banner(
                ft.Icons.ERROR_ROUNDED, "#F87171", "Couldn't set the wallpaper", str(error)[:160]
            )
        set_button.content, set_button.icon = "Set as wallpaper", ft.Icons.WALLPAPER_ROUNDED
        state["busy"] = False
        page.update()

    def handle_set_click(e: ft.Event[ft.FilledButton]):
        if on_android:
            page.show_dialog(target_sheet)
        else:
            text = "This app sets the wallpaper on Android. The art is yours to admire here."
            show_banner(ft.Icons.INFO_ROUNDED, "#60A5FA", "Android only", text)

    target_sheet = ft.BottomSheet(
        bgcolor="#15151D",
        content=ft.Column(
            tight=True,
            spacing=0,
            margin=ft.Margin.only(top=18, bottom=12),
            controls=[
                ft.Text(
                    "Set as wallpaper on",
                    size=18,
                    weight=ft.FontWeight.W_700,
                    margin=ft.Margin.only(left=24, bottom=6),
                ),
                *[
                    ft.ListTile(
                        data=target,
                        leading=ft.Icon(icon),
                        title=ft.Text(target, size=16),
                        content_padding=ft.Padding.symmetric(horizontal=24),
                        on_click=handle_target_click,
                    )
                    for target, (icon, _, _) in TARGETS.items()
                ],
            ],
        ),
    )

    page.add(
        glow := ft.Container(
            expand=True,
            alignment=ft.Alignment.TOP_CENTER,
            animate=ft.Animation(700, ft.AnimationCurve.EASE_IN_OUT),
            content=ft.SafeArea(
                content=ft.Stack(
                    max_width=440,  # fills a phone, stays phone-shaped on wide windows
                    margin=ft.Margin.only(left=18, right=18, top=8, bottom=14),
                    fit=ft.StackFit.EXPAND,
                    controls=[
                        app := ft.Column(
                            spacing=12,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            disabled=True,  # until the first designs are painted
                            controls=[
                                ft.Column(
                                    [
                                        ft.Text("Wallpaper", size=26, weight=ft.FontWeight.W_800),
                                        ft.Text(
                                            "Painted in Python with NumPy", size=15, color=MUTED
                                        ),
                                    ],
                                    spacing=0,
                                ),
                                ft.Container(
                                    expand=True,
                                    alignment=ft.Alignment.CENTER,
                                    content=(
                                        phone := phone_frame(
                                            preview := ft.AnimatedSwitcher(
                                                ft.Image(src=BLANK, fit=ft.BoxFit.COVER),
                                                duration=550,
                                                reverse_duration=550,
                                            )
                                        )
                                    ),
                                ),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Column(
                                            spacing=1,
                                            controls=[
                                                style_text := ft.Text(
                                                    size=18, weight=ft.FontWeight.W_800
                                                ),
                                                info_text := ft.Text(size=13, color=MUTED),
                                            ],
                                        ),
                                        dots := ft.Row(spacing=5),
                                    ],
                                ),
                                thumbs := ft.Row(
                                    spacing=10, alignment=ft.MainAxisAlignment.CENTER, height=92
                                ),
                                styles := ft.SegmentedButton(
                                    selected=[FIRST_DESIGN[0]],
                                    show_selected_icon=False,
                                    on_change=handle_style_change,
                                    segments=[
                                        ft.Segment(value=name, label=name, icon=icon)
                                        for name, icon in STYLE_ICONS.items()
                                    ],
                                ),
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        soft_button(
                                            "New design", ft.Icons.AUTO_AWESOME_ROUNDED, new_design
                                        ),
                                        soft_button(
                                            "New colors", ft.Icons.PALETTE_ROUNDED, new_colors
                                        ),
                                    ],
                                ),
                                set_button := ft.FilledButton(
                                    "Set as wallpaper",
                                    icon=ft.Icons.WALLPAPER_ROUNDED,
                                    height=52,
                                    on_click=handle_set_click,
                                    style=ft.ButtonStyle(
                                        bgcolor=ft.Colors.WHITE,
                                        color="#0B0B12",
                                        text_style=BUTTON_TEXT,
                                    ),
                                ),
                            ],
                        ),
                        banner := banner_card(
                            banner_icon := ft.Icon(ft.Icons.INFO_ROUNDED, size=30),
                            banner_title := ft.Text(size=17, weight=ft.FontWeight.W_800),
                            banner_text := ft.Text(size=14, color=MUTED),
                            on_click=hide_banner,
                        ),
                    ],
                )
            ),
        )
    )

    # Back to the saved designs (Android restarts the app after a new wallpaper), or a first one.
    if stored := await prefs.get(STORAGE_KEY):
        saved = json.loads(stored)
        designs.extend(await asyncio.to_thread(lambda: [make_design(*d) for d in saved["designs"]]))
        show_thumbnails()
        await show(saved["shown"])
    else:
        await add_design(*FIRST_DESIGN)
    app.disabled = False
    page.update()
    if note := await prefs.get(JUST_SET_KEY):
        await prefs.remove(JUST_SET_KEY)
        just_set = json.loads(note)
        if time.time() - just_set["at"] < 60:
            show_set_banner(just_set["target"])


if __name__ == "__main__":
    ft.run(main)

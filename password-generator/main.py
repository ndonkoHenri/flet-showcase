import asyncio
import math
import secrets
import string
from dataclasses import dataclass
from pathlib import Path

import flet as ft

BG, CARD, EDGE, INSET = "#070B16", "#0F1526", "#1C2540", "#0A0F1D"
INK, MUTED, DIM = "#EEF2FF", "#8390B0", "#46547A"
CYAN, INDIGO, GREEN = "#22D3EE", "#818CF8", "#34D399"
DIGIT_INK, SYMBOL_INK = "#7DD3FC", "#FBBF24"
MONO = "JetBrains Mono"  # assets/fonts, SIL Open Font License
MONO_FALLBACK = ["monospace", "Menlo", "Courier New"]

# 1,024 short, common English words, written for this app: one per line, lowercase, no repeats.
WORDS = (Path(__file__).parent / "assets" / "words.txt").read_text(encoding="utf-8").split()
SYMBOLS = "!#$%&*+-=?@^_~"
LOOK_ALIKES = "0O1lI"  # easy to mix up when you read a password or type it by hand
SEPARATORS = ["-", ".", "_", " "]
MODES = {"chars": "Characters", "words": "Words"}
GUESSES_PER_SECOND = 10_000_000_000
UNIVERSE_YEARS = 13.8e9
METER_FULL = 128  # bits that fill the meter
BANDS = [
    (45, "Weak", "#F87171"),
    (60, "Fair", "#FBBF24"),
    (80, "Good", "#A3E635"),
    (100, "Strong", GREEN),
    (math.inf, "Excellent", CYAN),
]
ROLL_START = 0.16  # seconds before the first character settles
ROLL_SPREAD = 0.44  # seconds between the first and the last character settling
SCALES = [(1e12, "trillion"), (1e9, "billion"), (1e6, "million"), (1e3, "thousand")]
SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


@dataclass
class Settings:
    """What the switches, the slider and the separator are set to."""

    mode: str = "chars"  # "chars" or "words"
    length: int = 12
    words: int = 5
    upper: bool = True
    digits: bool = True
    symbols: bool = False
    avoid_look_alikes: bool = False
    separator: str = "-"


# ---- Python: the passwords and the math ----


def character_kinds(settings: Settings) -> list[str]:
    """The kinds of characters allowed: lowercase always, then each kind that is switched on."""
    kinds = [string.ascii_lowercase]
    if settings.upper:
        kinds.append(string.ascii_uppercase)
    if settings.digits:
        kinds.append(string.digits)
    if settings.symbols:
        kinds.append(SYMBOLS)
    if settings.avoid_look_alikes:
        kinds = ["".join(ch for ch in kind if ch not in LOOK_ALIKES) for kind in kinds]
    return kinds


def make_password(length: int, kinds: list[str]) -> str:
    """`length` characters picked by `secrets`, with at least one of each kind."""
    pool = "".join(kinds)
    while True:
        password = "".join(secrets.choice(pool) for _ in range(length))
        if all(any(ch in kind for ch in password) for kind in kinds):
            return password


def make_passphrase(count: int, separator: str) -> str:
    """`count` words from the bundled list, picked by `secrets`."""
    return separator.join(secrets.choice(WORDS) for _ in range(count))


def entropy_bits(settings: Settings) -> float:
    """Length × log2(pool size), or words × log2(1,024) for a passphrase."""
    if settings.mode == "words":
        return settings.words * math.log2(len(WORDS))
    return settings.length * math.log2(len("".join(character_kinds(settings))))


def big_number(n: float) -> str:
    """12, 340, 4 thousand, 7 billion, 3 trillion, then 10¹⁵, 10¹⁶, ..."""
    if n >= 1e15:
        return "10" + str(int(math.log10(n))).translate(SUPERSCRIPT)
    for size, name in SCALES:
        if n >= size:
            return f"{round(n / size):,} {name}"
    return f"{round(n):,}"


def plural(n: float, unit: str, units: str) -> str:
    """'about 1 hour', 'about 3 hours'."""
    n = max(1, round(n))
    return f"about {n:,} {unit if n == 1 else units}"


def crack_time(bits: float) -> str:
    """How long an attacker needs on average (half of all guesses), in plain words."""
    seconds = 2 ** (bits - 1) / GUESSES_PER_SECOND
    years = seconds / 31_557_600
    if seconds < 1:
        return "less than a second"
    for limit, size, unit in [
        (60, 1, "second"),
        (3600, 60, "minute"),
        (86_400, 3600, "hour"),
        (86_400 * 60, 86_400, "day"),
        (86_400 * 730, 86_400 * 30.44, "month"),
    ]:
        if seconds < limit:
            return plural(seconds / size, unit, unit + "s")
    if years < 200:
        return plural(years, "year", "years")
    if years < 1_000:
        return plural(years / 100, "century", "centuries")
    if years < UNIVERSE_YEARS:
        return f"about {big_number(years)} years"
    return f"{big_number(years / UNIVERSE_YEARS)} times the age of the universe"


def band(bits: float) -> tuple[str, str]:
    """The strength's name and color."""
    return next((name, color) for limit, name, color in BANDS if bits < limit)


def char_color(ch: str) -> str:
    """Digits and symbols get their own color, so they stand out."""
    if ch in string.digits:
        return DIGIT_INK
    if ch in SYMBOLS:
        return SYMBOL_INK
    return INK


# ---- Page-free builders ----


def glyph(ch: str, size: int) -> ft.Text:
    """One character of the password: it starts dim and a bit low, and pops up when it settles."""
    return ft.Text(
        ch,
        size=size,
        color=DIM,
        font_family=MONO,
        font_family_fallback=MONO_FALLBACK,
        offset=ft.Offset(0, 0.12),
        animate_offset=ft.Animation(140, ft.AnimationCurve.EASE_OUT_BACK),
        style=ft.TextStyle(height=1.3),
    )


def mono(value: str, size: float, color: str = INK) -> ft.Text:
    """A bold monospaced text."""
    return ft.Text(
        value,
        size=size,
        color=color,
        weight=ft.FontWeight.BOLD,
        font_family=MONO,
        font_family_fallback=MONO_FALLBACK,
    )


def choice(
    key: str, content: ft.Text, height: int, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """One option of a row of choices (the mode, the separator); its data is the option's key."""
    return ft.Container(
        expand=True,
        height=height,
        border_radius=12,
        data=key,
        on_click=on_click,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        content=content,
    )


def switch(key: str, value: bool, on_change: ft.ControlEventHandler[ft.Switch]) -> ft.Switch:
    """A cyan switch for one setting; its data names the Settings field it flips."""
    return ft.Switch(
        value=value,
        data=key,
        on_change=on_change,
        active_color=BG,
        active_track_color=CYAN,
        inactive_thumb_color=MUTED,
        inactive_track_color=INSET,
        material_tap_target_size=ft.MaterialTapTargetSize.SHRINK_WRAP,
    )


def tile(sample: str, label: str, toggle: ft.Switch) -> ft.Container:
    """A kind of character: a sample, its name and its switch."""
    return ft.Container(
        expand=True,
        border_radius=14,
        bgcolor=INSET,
        border=ft.Border.all(1, EDGE),
        padding=ft.Padding.only(top=8, bottom=6),
        content=ft.Column(
            spacing=2,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                mono(sample, 16, char_color(sample[-1])),
                ft.Text(label, size=11.5, color=MUTED, max_lines=1),
                toggle,
            ],
        ),
    )


def action_button(
    icon: ft.Icon,
    label: ft.Text,
    on_click: ft.ControlEventHandler[ft.Container],
    bgcolor: str,
    border: ft.Border | None = None,
) -> ft.Container:
    """A wide rounded button with an icon and a label."""
    return ft.Container(
        expand=True,
        height=48,
        border_radius=16,
        on_click=on_click,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
        bgcolor=bgcolor,
        border=border,
        content=ft.Row(spacing=8, tight=True, controls=[icon, label]),
    )


def option_row(label: str, *controls: ft.Control) -> ft.Row:
    """A setting's name with its control on the right, the same height for every option."""
    return ft.Row(height=40, controls=[ft.Text(label, size=15, color=INK, expand=True), *controls])


def panel(*controls: ft.Control, expand: bool = False) -> ft.Container:
    """A dark rounded card."""
    return ft.Container(
        expand=expand,
        border_radius=24,
        padding=14,
        border=ft.Border.all(1, EDGE),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=["#121A33", CARD]
        ),
        content=ft.Column(spacing=10, controls=list(controls)),
    )


def header() -> ft.Row:
    """The title and the shield."""
    return ft.Row(
        controls=[
            ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    ft.Text("Password", size=28, weight=ft.FontWeight.W_900, color=INK),
                    ft.Text("Made by Python's secrets module", size=14, color=MUTED),
                ],
            ),
            ft.Container(
                width=46,
                height=46,
                border_radius=23,
                alignment=ft.Alignment.CENTER,
                gradient=ft.LinearGradient(
                    colors=[CYAN, INDIGO],
                    begin=ft.Alignment.TOP_LEFT,
                    end=ft.Alignment.BOTTOM_RIGHT,
                ),
                content=ft.Icon(ft.Icons.SHIELD_ROUNDED, size=24, color=BG),
            ),
        ]
    )


def screen(*sections: ft.Control) -> ft.SafeArea:
    """The sections stacked in a phone-wide column, also on wide windows."""
    return ft.SafeArea(
        expand=True,
        content=ft.Container(
            expand=True,
            max_width=440,
            padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
            content=ft.Column(expand=True, spacing=12, controls=list(sections)),
        ),
    )


async def main(page: ft.Page):
    page.title = "Password generator"
    page.padding = 0
    page.bgcolor = BG
    page.fonts = {MONO: "fonts/JetBrainsMono-Bold.ttf"}
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed=CYAN,
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        ),
    )
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 420, 860  # phone-shaped

    loop = asyncio.get_running_loop()
    settings = Settings()
    # The password lives only here and on the screen: never saved or printed.
    state = {"password": "", "roll": 0, "bits": 0.0, "meter_width": 300.0}

    # ---- The password, one Text per character ----
    def lay_out(password: str) -> list[ft.Text]:
        """One Text per character; a passphrase keeps each word and its separator on one line."""
        if settings.mode == "chars":
            password_row.controls = cells = [glyph(ch, 24) for ch in password]
            return cells
        cells, groups = [], []
        words = password.split(settings.separator)
        for i, word in enumerate(words):
            group = [
                glyph(ch, 22) for ch in word + (settings.separator if i < len(words) - 1 else "")
            ]
            cells += group
            groups.append(ft.Row(spacing=0, tight=True, controls=group))
        password_row.controls = groups
        return cells

    async def roll(password: str, my_roll: int):
        """Slot machine: every character cycles through random glyphs, then settles left to right."""
        cells = lay_out(password)
        words_mode = settings.mode == "words"
        noise = string.ascii_lowercase if words_mode else "".join(character_kinds(settings))
        settle_at = [
            ROLL_START + ROLL_SPREAD * i / max(1, len(cells) - 1) for i in range(len(cells))
        ]
        start, settled = loop.time(), [False] * len(cells)
        bits_from, bits_to = state["bits"], entropy_bits(settings)
        while state["roll"] == my_roll:
            t = loop.time() - start
            for i, cell in enumerate(cells):
                if settled[i]:
                    continue
                ch = password[i]
                is_separator = words_mode and ch == settings.separator
                if t >= settle_at[i] or is_separator:  # separators stay put
                    settled[i] = True
                    cell.value, cell.offset = ch, ft.Offset(0, 0)
                    cell.color = MUTED if is_separator else char_color(ch)
                else:
                    cell.value = secrets.choice(noise)
            ease = 1 - (1 - min(1.0, t / 0.6)) ** 3
            # The meter's number counts along; a new roll counts on from where this one is.
            state["bits"] = bits_from + (bits_to - bits_from) * ease
            bits_text.value = f"{state['bits']:.0f}"
            page.update(password_row, bits_text)
            if all(settled) and t >= 0.6:
                break
            await asyncio.sleep(1 / 30)

    # ---- The entropy meter ----
    def show_meter():
        """Fills the meter, names the strength and says how long cracking takes."""
        bits = entropy_bits(settings)
        name, color = band(bits)
        fill.width = state["meter_width"] * min(1.0, bits / METER_FULL)
        fill.gradient = ft.LinearGradient(colors=[ft.Colors.with_opacity(0.55, color), color])
        band_label.value, band_pill.bgcolor = name, color
        crack_text.value = crack_time(bits)

    def handle_meter_size(e: ft.LayoutSizeChangeEvent):
        state["meter_width"] = e.width
        show_meter()
        page.update(fill)

    # ---- Generating and copying ----
    def show_copied(copied: bool):
        """The Copy button turns green with a check for a moment after a copy."""
        copy_button.bgcolor = GREEN if copied else INK
        copy_icon.icon = ft.Icons.CHECK_ROUNDED if copied else ft.Icons.CONTENT_COPY_ROUNDED
        copy_label.value = "Copied" if copied else "Copy"

    def new_password():
        """Makes a new password with the current settings and rolls it in."""
        if settings.mode == "words":
            password = make_passphrase(settings.words, settings.separator)
        else:
            password = make_password(settings.length, character_kinds(settings))
        state["password"] = password
        # The client copies it inside the tap itself, which browsers (Safari above all) require.
        copy_button.action = ft.CopyToClipboard(password)
        show_meter()
        show_copied(False)
        page.update()
        state["roll"] += 1  # a newer roll stops the older one at once
        page.run_task(roll, password, state["roll"])

    async def handle_copy(e: ft.Event[ft.Container]):
        copied = state["password"]
        show_copied(True)
        page.update(copy_button)
        await asyncio.sleep(1.5)
        if state["password"] == copied:  # a new password already reset the button
            show_copied(False)
            page.update(copy_button)

    # ---- Settings ----
    def show_settings():
        """Paints the mode switch and fits the slider and the options to the mode."""
        words_mode = settings.mode == "words"
        for seg in segments.controls:
            on = seg.data == settings.mode
            seg.bgcolor = CYAN if on else ft.Colors.with_opacity(0, CYAN)
            seg.content.color = BG if on else MUTED
        length_label.value = "Words" if words_mode else "Length"
        slider.min, slider.max, slider.divisions = (4, 6, 2) if words_mode else (8, 40, 32)
        slider.value = settings.words if words_mode else settings.length
        length_value.value = str(int(slider.value))
        tiles.opacity = 0.35 if words_mode else 1  # a passphrase is lowercase words only
        tiles.disabled = words_mode  # turns off the switches inside too
        look_alikes_row.visible = not words_mode
        separator_row.visible = words_mode
        for chip in separators.controls:
            on = chip.data == settings.separator
            chip.bgcolor = CYAN if on else INSET
            chip.content.color = BG if on else INK

    def handle_mode(e: ft.Event[ft.Container]):
        if e.control.data != settings.mode:
            settings.mode = e.control.data
            show_settings()
            new_password()

    def handle_length(e: ft.Event[ft.Slider]):
        value = int(e.control.value)
        key = "words" if settings.mode == "words" else "length"  # the Settings field it sets
        if value != getattr(settings, key):  # a drag reports the same step many times
            setattr(settings, key, value)
            length_value.value = str(value)
            new_password()

    def handle_switch(e: ft.Event[ft.Switch]):
        setattr(settings, e.control.data, e.control.value)
        new_password()

    def handle_separator(e: ft.Event[ft.Container]):
        settings.separator = e.control.data
        show_settings()
        new_password()

    # ---- Layout ----
    page.add(
        screen(
            header(),
            panel(
                ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER,
                    content=(
                        password_row := ft.Row(
                            wrap=True,
                            spacing=0,
                            run_spacing=2,
                            alignment=ft.MainAxisAlignment.CENTER,
                        )
                    ),
                ),
                ft.Divider(height=1, color=EDGE),
                ft.Row(
                    vertical_alignment=ft.CrossAxisAlignment.END,
                    controls=[
                        bits_text := mono("0", 30),
                        ft.Container(
                            expand=True,
                            padding=ft.Padding.only(bottom=5),
                            content=ft.Text("bits of entropy", size=14, color=MUTED),
                        ),
                        band_pill := ft.Container(
                            padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                            border_radius=20,
                            animate=ft.Animation(400, ft.AnimationCurve.EASE_OUT),
                            content=(
                                band_label := ft.Text(size=13, weight=ft.FontWeight.W_800, color=BG)
                            ),
                        ),
                    ],
                ),
                ft.Stack(
                    height=12,
                    on_size_change=handle_meter_size,
                    size_change_interval=0,
                    controls=[
                        ft.Container(
                            left=0, right=0, top=0, bottom=0, border_radius=6, bgcolor=EDGE
                        ),
                        fill := ft.Container(
                            left=0,
                            top=0,
                            bottom=0,
                            width=0,
                            border_radius=6,
                            animate=ft.Animation(650, ft.AnimationCurve.EASE_OUT_CUBIC),
                        ),
                    ],
                ),
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Text(
                            "At 10 billion guesses a second, cracking it takes",
                            size=13,
                            color=MUTED,
                        ),
                        crack_text := ft.Text(
                            size=19, weight=ft.FontWeight.W_700, color=INK, max_lines=2
                        ),
                    ],
                ),
                expand=True,
            ),
            ft.Row(
                spacing=12,
                controls=[
                    action_button(
                        ft.Icon(ft.Icons.REFRESH_ROUNDED, size=20, color=INK),
                        ft.Text("New", size=16, weight=ft.FontWeight.W_700, color=INK),
                        new_password,
                        CARD,
                        ft.Border.all(1.5, EDGE),
                    ),
                    copy_button := action_button(
                        copy_icon := ft.Icon(ft.Icons.CONTENT_COPY_ROUNDED, size=20, color=BG),
                        copy_label := ft.Text(
                            "Copy", size=16, weight=ft.FontWeight.W_800, color=BG
                        ),
                        handle_copy,
                        INK,
                    ),
                ],
            ),
            panel(
                ft.Container(
                    padding=4,
                    border_radius=16,
                    bgcolor=INSET,
                    content=(
                        segments := ft.Row(
                            spacing=4,
                            controls=[
                                choice(
                                    key,
                                    ft.Text(name, size=15, weight=ft.FontWeight.W_700),
                                    42,
                                    handle_mode,
                                )
                                for key, name in MODES.items()
                            ],
                        )
                    ),
                ),
                ft.Column(
                    spacing=0,
                    controls=[
                        ft.Row(
                            [
                                length_label := ft.Text(size=15, color=INK, expand=True),
                                length_value := mono("", 17, CYAN),
                            ]
                        ),
                        slider := ft.Slider(
                            on_change=handle_length,
                            active_color=CYAN,
                            inactive_color=EDGE,
                            thumb_color=INK,
                            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        ),
                    ],
                ),
                tiles := ft.Row(
                    spacing=10,
                    animate_opacity=ft.Animation(250),
                    controls=[
                        tile("A-Z", "Upper case", switch("upper", settings.upper, handle_switch)),
                        tile("0-9", "Digits", switch("digits", settings.digits, handle_switch)),
                        tile("#$%", "Symbols", switch("symbols", settings.symbols, handle_switch)),
                    ],
                ),
                # One of these two rows shows at a time, at the same height, so nothing jumps.
                look_alikes_row := option_row(
                    "Avoid look-alikes",
                    mono("0 O 1 l I", 14, MUTED),
                    switch("avoid_look_alikes", settings.avoid_look_alikes, handle_switch),
                ),
                separator_row := option_row(
                    "Separator",
                    separators := ft.Row(
                        spacing=6,
                        width=210,
                        controls=[
                            choice(sep, mono(f"a{sep}b", 15), 34, handle_separator)  # "a-b"
                            for sep in SEPARATORS
                        ],
                    ),
                ),
            ),
        )
    )
    show_settings()
    new_password()  # the first password rolls in


if __name__ == "__main__":
    ft.run(main)

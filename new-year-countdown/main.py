import asyncio
import math
import random
import time
from datetime import datetime, timedelta

import flet as ft

NEW_YEAR = datetime(2027, 1, 1)  # midnight, local time
TIMERS = {"10 s": 10, "1 min": 60, "5 min": 300}
BG_TOP, BG_BOTTOM, PANEL = "#0B1026", "#241447", "#151A36"
CARD_TOP, CARD_BOTTOM, HINGE_COLOR = "#2A3152", "#222846", "#0A0E20"
INK, MUTED, GOLD = "#FFF6E0", "#9AA3C7", "#F5C451"
CONFETTI_COLORS = ["#F5C451", "#FF5D8F", "#4CC9F0", "#B388FF", "#7CF29A", "#FFFFFF", "#FF9F43"]
HINGE = 3  # the dark gap between a card's two halves
FRAMES = 6  # frames per half of a flip, at 30 frames a second
FLIP_SECONDS = 2 * FRAMES / 30
# The timer panel sits at the bottom of the screen: its padding, the gap between rows, the status line.
PAD, ROW_GAP, STATUS = 18, 14, 40
TIMER_DIGITS_BOTTOM = PAD + STATUS + ROW_GAP + 78 / 2  # the timer digits' center, above the bottom


def fold(angle: float, hinge: ft.Alignment) -> ft.Transform:
    """Tilt a flap around its hinge, in perspective; at pi/2 it is edge-on, so invisible."""
    return ft.Transform(
        ft.Matrix4.identity().set_entry(3, 2, 0.004).rotate_x(angle), alignment=hinge
    )


def seconds_until(target: datetime) -> int:
    """Whole seconds left until the target, never below zero."""
    return max(0, math.ceil((target - datetime.now()).total_seconds()))


def countdown_digits(seconds: int) -> str:
    """Days, hours, minutes and seconds, two digits each: 37 days 4:05:09 gives "37040509"."""
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    return f"{min(days, 99):02d}{hours:02d}{rest // 60:02d}{rest % 60:02d}"


def timer_digits(seconds: int) -> str:
    """Minutes and seconds, two digits each."""
    return f"{seconds // 60:02d}{seconds % 60:02d}"


def show_line(text: ft.Text, message: str | None, big: bool = False):
    """Show a line of text (large and gold to celebrate), or hide it when message is None."""
    if message is not None:
        text.value = message
        text.color, text.size = (GOLD, 30) if big else (MUTED, 16)
        text.weight = ft.FontWeight.W_800 if big else ft.FontWeight.W_500
    text.scale, text.opacity = (0.4, 0) if message is None else (1, 1)


class FlipDigit:
    """A split-flap card: two halves that stay, and two flaps that fold over them on a change."""

    def __init__(self, digit: str, width: int, height: int, font_size: int):
        self.digit, self.width, self.height, self.font_size = digit, width, height, font_size
        self.flipping = False
        self.half_height = (height - HINGE) / 2
        self.top, self.bottom = self.half(upper=True), self.half(upper=False)  # new / old digit
        self.top_flap, self.bottom_flap = self.half(upper=True), self.half(upper=False)  # moving
        self.bottom_flap.transform = fold(math.pi / 2, ft.Alignment.TOP_CENTER)
        self.view = ft.Container(
            width=width,
            height=height,
            border_radius=12,
            bgcolor=HINGE_COLOR,
            shadow=ft.BoxShadow(
                blur_radius=18, offset=ft.Offset(0, 8), color=ft.Colors.with_opacity(0.5, "#000000")
            ),
            content=ft.Stack([self.top, self.bottom, self.top_flap, self.bottom_flap]),
        )

    def half(self, upper: bool) -> ft.Container:
        """One half of the card: the whole digit, clipped to the top or bottom half, plus a shade."""
        if upper:
            radius = ft.BorderRadius.only(top_left=12, top_right=12)
        else:
            radius = ft.BorderRadius.only(bottom_left=12, bottom_right=12)
        return ft.Container(
            left=0,
            top=0 if upper else self.half_height + HINGE,
            width=self.width,
            height=self.half_height,
            bgcolor=CARD_TOP if upper else CARD_BOTTOM,
            border_radius=radius,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            content=ft.Stack(
                [
                    ft.Container(
                        left=0,
                        top=0 if upper else -(self.half_height + HINGE),
                        width=self.width,
                        height=self.height,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text(
                            self.digit, size=self.font_size, weight=ft.FontWeight.W_700, color=INK
                        ),
                    ),
                    ft.Container(left=0, top=0, right=0, bottom=0, bgcolor="#000000", opacity=0),
                ]
            ),
        )

    @staticmethod
    def show(half: ft.Container, digit: str, shade: float = 0):
        """Put a digit on one half, darkened by the shade (0 to 1)."""
        number, shadow = half.content.controls
        number.content.value, shadow.opacity = digit, shade

    async def flip_to(self, digit: str):
        """Fold the top flap down over the old digit, then land the bottom flap with the new one."""
        self.flipping = True
        old, self.digit = self.digit, digit
        try:
            self.show(self.top, digit)
            self.show(self.top_flap, old)
            self.show(self.bottom_flap, digit, shade=0.5)
            for step in range(1, FRAMES + 1):  # the top flap falls toward you, darkening...
                t = step / FRAMES
                self.top_flap.transform = fold(-math.pi / 2 * t * t, ft.Alignment.BOTTOM_CENTER)
                self.show(self.top_flap, old, shade=0.5 * t)
                self.view.update()
                await asyncio.sleep(1 / 30)
            for step in range(1, FRAMES + 1):  # ...and the bottom flap lands over the old digit
                t = 1 - step / FRAMES
                self.bottom_flap.transform = fold(math.pi / 2 * t * t, ft.Alignment.TOP_CENTER)
                self.show(self.bottom_flap, digit, shade=0.5 * t)
                self.view.update()
                await asyncio.sleep(1 / 30)
            self.show(self.bottom, digit)
            self.show(self.top_flap, digit)
            self.top_flap.transform = None
            self.view.update()
        finally:
            self.flipping = False


def group(label: str, cards: list[FlipDigit]) -> ft.Column:
    """Two cards side by side, with a gold label under them."""
    return ft.Column(
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Row(spacing=8, tight=True, controls=[card.view for card in cards]),
            ft.Text(
                label,
                size=13,
                weight=ft.FontWeight.W_700,
                color=GOLD,
                style=ft.TextStyle(letter_spacing=3),
            ),
        ],
    )


def chip(label: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A rounded quick-timer button, gold while its timer is the current one."""
    return ft.Container(
        expand=True,
        height=44,
        border_radius=22,
        data=label,
        on_click=on_click,
        bgcolor=ft.Colors.with_opacity(0.06, INK),
        alignment=ft.Alignment.CENTER,
        border=ft.Border.all(1, ft.Colors.with_opacity(0.18, GOLD)),
        animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(label, size=16, weight=ft.FontWeight.W_700, color=INK),
    )


def status_text(message: str) -> ft.Text:
    """A gray line of text that springs in when it grows back (see show_line)."""
    return ft.Text(
        message,
        size=16,
        weight=ft.FontWeight.W_500,
        color=MUTED,
        animate_scale=ft.Animation(700, ft.AnimationCurve.ELASTIC_OUT),
        animate_opacity=ft.Animation(200),
    )


def timer_button(
    icon: ft.IconData, on_click: ft.ControlEventHandler[ft.IconButton], tooltip: str | None = None
) -> ft.IconButton:
    """A gold icon button for the timer, off until there is a timer."""
    return ft.IconButton(
        icon,
        style=ft.ButtonStyle(  # gold, or dim while there is nothing to pause or reset
            icon_color={ft.ControlState.DISABLED: "#4A5070", ft.ControlState.DEFAULT: GOLD}
        ),
        tooltip=tooltip,
        disabled=True,
        on_click=on_click,
    )


def timer_face(cards: list[FlipDigit]) -> ft.Row:
    """The timer's four cards as mm:ss."""
    colon = ft.Text(":", size=44, weight=ft.FontWeight.W_700, color=GOLD)
    views = [card.view for card in cards]
    return ft.Row(
        spacing=8, alignment=ft.MainAxisAlignment.CENTER, controls=[*views[:2], colon, *views[2:]]
    )


def panel(controls: list[ft.Control]) -> ft.Container:
    """The rounded panel at the bottom that holds the quick timer."""
    return ft.Container(
        max_width=420,
        bgcolor=ft.Colors.with_opacity(0.85, PANEL),
        border_radius=28,
        padding=PAD,
        border=ft.Border.all(1, ft.Colors.with_opacity(0.08, INK)),
        content=ft.Column(
            spacing=ROW_GAP, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=controls
        ),
    )


def panel_title(buttons: list[ft.IconButton]) -> ft.Row:
    """The panel's icon and title, with the timer's buttons on the right."""
    return ft.Row(
        spacing=8,
        height=40,
        controls=[
            ft.Icon(ft.Icons.TIMER_OUTLINED, color=GOLD, size=20),
            ft.Text("Quick timer", size=17, weight=ft.FontWeight.W_700, color=INK, expand=True),
            *buttons,
        ],
    )


def star() -> ft.Container:
    """A small star somewhere on the sky (its alignment is a spot in the whole screen)."""
    size = random.choice([2, 2, 3, 4])
    return ft.Container(
        alignment=ft.Alignment(random.uniform(-1, 1), random.uniform(-1, 1)),
        content=ft.Container(
            width=size,
            height=size,
            border_radius=size,
            bgcolor=random.choice([GOLD, INK, "#B9C3FF"]),
            opacity=random.uniform(0.15, 0.7),
            animate_opacity=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT),
        ),
    )


def confetti_piece(i: int) -> ft.Container:
    """A strip or a dot of confetti, hidden until a burst."""
    strip = i % 3 != 0
    return ft.Container(
        left=0,
        bottom=0,
        opacity=0,
        bgcolor=CONFETTI_COLORS[i % len(CONFETTI_COLORS)],
        width=7 if strip else 8,
        height=13 if strip else 8,
        border_radius=2 if strip else 4,
    )


async def main(page: ft.Page):
    page.title = f"Countdown to {NEW_YEAR.year}"
    page.padding = ft.Padding.only(left=12, right=12, top=8, bottom=16)
    page.bgcolor = ft.Colors.TRANSPARENT  # lets the gradient below show through
    page.decoration = ft.BoxDecoration(
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,
            colors=[BG_TOP, BG_BOTTOM],
        )
    )
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed=GOLD,
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        ),
    )
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if not page.web and page.platform in desktop:
        page.window.width, page.window.height = 440, 860  # phone-shaped

    state = {"celebrated": False, "second": 0, "online": True, "closed": False}
    # The quick timer: its chip, its time.monotonic() end while it runs, its seconds left if paused.
    timer = {"label": None, "end": None, "left": 0.0}

    countdown = [FlipDigit(d, 74, 114, 84) for d in countdown_digits(seconds_until(NEW_YEAR))]
    timer_cards = [FlipDigit("0", 56, 78, 58) for _ in range(4)]
    stars = [star() for _ in range(40)]
    confetti = [confetti_piece(i) for i in range(90)]

    def flip(cards: list[FlipDigit], digits: str):
        """Start a flip on every card whose digit changed (a card in mid-flip catches up later)."""
        for card, digit in zip(cards, digits):
            if card.digit != digit and not card.flipping:
                page.run_task(card.flip_to, digit)

    def timer_seconds() -> int:
        """The seconds the quick timer shows, running or paused."""
        if timer["end"] is None:
            return math.ceil(timer["left"])
        return max(0, math.ceil(timer["end"] - time.monotonic()))

    def show_timer():
        """Light the current chip and enable the buttons that make sense now."""
        for button in chips.controls:
            selected = button.data == timer["label"]
            button.bgcolor = GOLD if selected else ft.Colors.with_opacity(0.06, INK)
            button.content.color = BG_TOP if selected else INK
        running = timer["end"] is not None
        pause_button.icon = ft.Icons.PAUSE_ROUNDED if running else ft.Icons.PLAY_ARROW_ROUNDED
        pause_button.tooltip = "Pause" if running else "Resume"
        pause_button.disabled = not running and timer["left"] <= 0
        reset_button.disabled = timer["label"] is None
        page.update()

    def handle_chip_click(e: ft.Event[ft.Container]):
        label = e.control.data
        timer.update(label=label, end=time.monotonic() + TIMERS[label], left=0.0)
        show_line(timer_status, None)  # hidden while the timer runs
        show_timer()

    def toggle_pause():
        """Pause a running timer, or resume a paused one where it stopped."""
        if timer["end"] is not None:
            timer.update(left=timer["end"] - time.monotonic(), end=None)
            show_line(timer_status, "Paused")
        else:
            timer.update(end=time.monotonic() + timer["left"], left=0.0)
            show_line(timer_status, None)
        show_timer()

    def reset_timer():
        """Stop the timer and flip its cards back to 00:00."""
        timer.update(label=None, end=None, left=0.0)
        show_line(timer_status, "Pick a time to start")
        show_timer()

    async def burst(pieces: list[ft.Container], x: float, y: float):
        """Throw confetti up and out from a point, then let it fall and fade."""
        for piece in pieces:  # back to the start point, without animation
            piece.animate_position = piece.animate_opacity = piece.animate_rotation = None
            piece.left, piece.bottom, piece.opacity, piece.rotate = x, y, 0, 0
        page.update()
        await asyncio.sleep(0.05)
        for piece in pieces:  # out in every direction, mostly up
            angle, speed = random.uniform(0.08, 0.92) * math.pi, random.uniform(120, 400)
            piece.animate_position = ft.Animation(700, ft.AnimationCurve.EASE_OUT_CUBIC)
            piece.animate_opacity = ft.Animation(120)
            piece.animate_rotation = ft.Animation(3000, ft.AnimationCurve.EASE_OUT)
            piece.left = x + math.cos(angle) * speed * 1.1
            piece.bottom = y + math.sin(angle) * speed
            piece.opacity, piece.rotate = 1, random.uniform(-14, 14)
        page.update()
        await asyncio.sleep(0.7)
        for piece in pieces:  # then down, drifting and fading
            fall = random.randint(1600, 2600)
            piece.animate_position = ft.Animation(fall, ft.AnimationCurve.EASE_IN_QUAD)
            piece.animate_opacity = ft.Animation(fall, ft.AnimationCurve.EASE_IN_CUBIC)
            piece.bottom -= random.uniform(300, 560)
            piece.left += random.uniform(-60, 60)
            piece.opacity = 0
        page.update()

    async def celebrate(text: ft.Text, message: str, y: float):
        """Spring in a gold message and burst confetti twice from a height above the bottom."""
        show_line(text, message, big=True)
        page.update()
        x = (page.width or 400) / 2
        page.run_task(burst, confetti[:50], x, y)
        await asyncio.sleep(0.25)
        page.run_task(burst, confetti[50:], x, y + 30)

    def tick():
        """Flip the cards that changed, celebrate the ends, twinkle the stars once a second."""
        flip(countdown, countdown_digits(seconds_until(NEW_YEAR)))
        flip(timer_cards, timer_digits(timer_seconds()))
        # Celebrate once the last card has landed on zero.
        if timer["end"] is not None and time.monotonic() >= timer["end"] + FLIP_SECONDS:
            timer["end"] = None
            show_timer()
            page.run_task(celebrate, timer_status, "Time's up!", TIMER_DIGITS_BOTTOM)
        if not state["celebrated"] and datetime.now() >= NEW_YEAR + timedelta(seconds=FLIP_SECONDS):
            state["celebrated"] = True
            page.run_task(celebrate, subtitle, "Happy New Year!", (page.height or 800) * 0.55)
        if int(time.monotonic()) != state["second"]:  # a new second
            state["second"] = int(time.monotonic())
            for dot in random.sample(stars, 6):
                dot.content.opacity = random.uniform(0.1, 0.8)
            page.update()

    async def clock_loop():
        """20 times a second: tick while the page is connected."""
        while not state["closed"]:
            if state["online"]:  # paused while a web tab is closed
                tick()
            await asyncio.sleep(0.05)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Stack(
                fit=ft.StackFit.EXPAND,
                controls=[
                    *stars,
                    ft.Column(
                        spacing=0,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Column(
                                spacing=0,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Text(
                                        size=30,
                                        weight=ft.FontWeight.W_800,
                                        color=INK,
                                        spans=[
                                            ft.TextSpan("Countdown to "),
                                            ft.TextSpan(
                                                str(NEW_YEAR.year), style=ft.TextStyle(color=GOLD)
                                            ),
                                        ],
                                    ),
                                    ft.Container(  # tall enough for the big "Happy New Year!"
                                        height=STATUS,
                                        alignment=ft.Alignment.CENTER,
                                        content=(
                                            subtitle := status_text(
                                                "Until midnight on New Year's Eve"
                                            )
                                        ),
                                    ),
                                ],
                            ),
                            # Two groups a row on a phone, all four in one row when wide.
                            ft.Row(
                                wrap=True,
                                spacing=20,
                                run_spacing=26,
                                alignment=ft.MainAxisAlignment.CENTER,
                                controls=[
                                    group(label, countdown[2 * i : 2 * i + 2])
                                    for i, label in enumerate(
                                        ["DAYS", "HOURS", "MINUTES", "SECONDS"]
                                    )
                                ],
                            ),
                            panel(
                                [
                                    panel_title(
                                        [
                                            pause_button := timer_button(
                                                ft.Icons.PAUSE_ROUNDED, toggle_pause
                                            ),
                                            reset_button := timer_button(
                                                ft.Icons.REPLAY_ROUNDED, reset_timer, "Reset"
                                            ),
                                        ]
                                    ),
                                    chips := ft.Row(
                                        spacing=10,
                                        controls=[
                                            chip(label, handle_chip_click) for label in TIMERS
                                        ],
                                    ),
                                    timer_face(timer_cards),
                                    ft.Container(
                                        height=STATUS,
                                        alignment=ft.Alignment.CENTER,
                                        content=(
                                            timer_status := status_text("Pick a time to start")
                                        ),
                                    ),
                                ]
                            ),
                        ],
                    ),
                    ft.TransparentPointer(content=ft.Stack(confetti)),
                ],
            ),
        )
    )

    # The loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends.
    page.on_disconnect = lambda e: state.update(online=False)
    page.on_connect = lambda e: state.update(online=True)
    page.on_close = lambda e: state.update(closed=True)
    page.run_task(clock_loop)


if __name__ == "__main__":
    ft.run(main)

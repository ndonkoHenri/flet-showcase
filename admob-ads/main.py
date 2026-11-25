import random
import re

import flet as ft
import flet_ads as fta

# Google's public TEST ad unit ids. Before you publish, replace them with your own from AdMob
# (and the test app id in pyproject.toml), and never click your own live ads.
BANNER_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/6300978111",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/2934735716",
}
FULL_SCREEN_IDS = {
    ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/1033173712",
    ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/4411468910",
}

LEVEL_COINS = 10  # coins to catch to clear a level
LEVEL_BONUS = 5  # extra coins for each cleared level
BOARD = 320  # size of the square the coin jumps around in

GOLD, INK, MUTED, CARD = "#F5B700", "#1F2937", "#6B7280", "#FFFFFF"
# The status dot's colors
LOADING = ft.Colors.AMBER_700
READY = ft.Colors.GREEN_600
FAILED = ft.Colors.RED_600
IDLE = ft.Colors.GREY_500


def coin_size(level: int) -> int:
    """The coin gets smaller with each level."""
    return max(36, 84 - 8 * (level - 1))


def error_message(data: str | None) -> str:
    """The readable part of an AdMob error, such as "No fill."."""
    found = re.search(r"message: ([^,]+)", data or "")
    return found.group(1) if found else data or "Unknown error"


def status_row(name: str, dot: ft.Icon, label: ft.Text) -> ft.Row:
    """One line of the ads card: the ad's name, a colored dot and what it is doing."""
    return ft.Row(
        spacing=8,
        controls=[ft.Text(name, width=110, weight=ft.FontWeight.W_600, color=INK), dot, label],
    )


def status_dot() -> ft.Icon:
    """A small gray dot, colored later by the ad's state."""
    return ft.Icon(ft.Icons.CIRCLE, size=12, color=IDLE)


def status_label(text: str) -> ft.Text:
    """The state of an ad, cut to one line."""
    return ft.Text(text, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, color=MUTED)


async def main(page: ft.Page):
    page.title = "Coin catch"
    page.padding = 0
    page.bgcolor = "#FFF8E7"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # AdMob runs only in the Android and iOS apps (not in a browser, even on a phone).
    ads_on = not page.web and page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    level, caught, coins = 1, 0, 0
    full_screen_ad = None  # the next full-screen ad; this reference keeps Flet from dropping it
    ad_state = "none"  # "loading", "ready", "showing" or "none"

    def set_status(dot: ft.Icon, label: ft.Text, text: str, color: str):
        """Show what an ad is doing in the ads card."""
        dot.color = color
        label.value = text
        page.update()

    def show_score():
        """Refresh the coins, the level and its progress bar."""
        coins_text.value = str(coins)
        level_text.value = f"Level {level}"
        progress_text.value = f"{caught} / {LEVEL_COINS} coins"
        progress.value = caught / LEVEL_COINS
        page.update()

    def move_coin():
        """Jump the coin to a random spot on the board."""
        coin.left = random.randint(0, BOARD - coin.width)
        coin.top = random.randint(0, BOARD - coin.height)

    def start_level(number: int):
        """Hide the "cleared" card and start a level with a smaller coin."""
        nonlocal level, caught
        level, caught = number, 0
        coin.width = coin.height = coin_size(level)
        coin_icon.size = coin.width * 0.6
        move_coin()
        cleared.visible = False
        show_score()

    def load_full_screen_ad():
        """Request a full-screen ad in the background (each one can be shown only once)."""
        nonlocal full_screen_ad, ad_state
        full_screen_ad = fta.InterstitialAd(
            unit_id=FULL_SCREEN_IDS[page.platform],
            on_load=handle_load,
            on_error=handle_full_screen_error,
            on_close=handle_close,
        )
        ad_state = "loading"
        set_status(full_screen_dot, full_screen_label, "Loading…", LOADING)

    def handle_load():
        nonlocal ad_state
        ad_state = "ready"
        set_status(full_screen_dot, full_screen_label, "Ready", READY)

    def handle_full_screen_error(e: ft.Event[fta.InterstitialAd]):
        nonlocal full_screen_ad, ad_state
        was_showing = ad_state == "showing"
        full_screen_ad, ad_state = None, "none"
        set_status(full_screen_dot, full_screen_label, error_message(e.data), FAILED)
        if was_showing:  # it loaded but couldn't cover the screen: go on without it
            start_level(level + 1)

    def handle_close():
        nonlocal full_screen_ad, ad_state
        full_screen_ad, ad_state = None, "none"
        set_status(full_screen_dot, full_screen_label, "Closed", IDLE)
        start_level(level + 1)

    def catch_coin():
        """Count a caught coin, then move the coin or clear the level."""
        nonlocal caught, coins
        # A level's first catch requests the full-screen ad for its end, so it loads while you play.
        if ads_on and full_screen_ad is None and caught == 0:
            load_full_screen_ad()
        caught += 1
        coins += 1
        if caught < LEVEL_COINS:
            move_coin()
        else:
            coins += LEVEL_BONUS
            cleared_title.value = f"Level {level} cleared!"
            if ad_state == "ready":
                cleared_info.value = f"+{LEVEL_BONUS} bonus coins. A short ad plays first."
            elif ads_on:
                cleared_info.value = f"+{LEVEL_BONUS} bonus coins. No ad this time."
            else:
                cleared_info.value = (
                    f"+{LEVEL_BONUS} bonus coins. Phones show a full-screen ad here."
                )
            cleared.visible = True
        show_score()

    async def next_level():
        """Show the loaded full-screen ad between levels, or start the next level at once."""
        nonlocal ad_state
        if ad_state == "showing":  # a quick second tap, before the ad covers the screen
            return
        if ad_state == "ready":
            ad_state = "showing"
            set_status(full_screen_dot, full_screen_label, "Showing", READY)
            await full_screen_ad.show()  # the level starts in handle_close
        else:
            start_level(level + 1)

    def start_over():
        """Back to level 1 with no coins."""
        nonlocal coins
        coins = 0
        start_level(1)

    def handle_banner_error(e: ft.Event[fta.BannerAd]):
        set_status(banner_dot, banner_label, error_message(e.data), FAILED)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=BOARD + 32,
                        expand=True,
                        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
                        content=ft.Column(
                            spacing=14,
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Text(
                                            "Coin catch",
                                            size=28,
                                            weight=ft.FontWeight.W_900,
                                            color=INK,
                                            expand=True,
                                        ),
                                        ft.Icon(ft.Icons.MONETIZATION_ON, color=GOLD, size=28),
                                        coins_text := ft.Text(
                                            "0", size=24, weight=ft.FontWeight.W_800, color=INK
                                        ),
                                        ft.IconButton(
                                            ft.Icons.RESTART_ALT,
                                            tooltip="Start over",
                                            icon_color=MUTED,
                                            on_click=start_over,
                                        ),
                                    ]
                                ),
                                ft.Container(
                                    bgcolor=CARD,
                                    border_radius=16,
                                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                                    content=ft.Column(
                                        spacing=6,
                                        controls=[
                                            status_row(
                                                "Banner ad",
                                                banner_dot := status_dot(),
                                                banner_label := status_label(
                                                    "Loading…" if ads_on else "Android and iOS only"
                                                ),
                                            ),
                                            status_row(
                                                "Full-screen ad",
                                                full_screen_dot := status_dot(),
                                                full_screen_label := status_label(
                                                    "Waiting" if ads_on else "Android and iOS only"
                                                ),
                                            ),
                                        ],
                                    ),
                                ),
                                ft.Row(
                                    controls=[
                                        level_text := ft.Text(
                                            "Level 1",
                                            size=18,
                                            weight=ft.FontWeight.W_800,
                                            color=INK,
                                            expand=True,
                                        ),
                                        progress_text := ft.Text(
                                            f"0 / {LEVEL_COINS} coins", color=MUTED
                                        ),
                                    ]
                                ),
                                progress := ft.ProgressBar(
                                    value=0, color=GOLD, bgcolor="#F3E3B5", bar_height=8
                                ),
                                ft.Container(
                                    width=BOARD,
                                    height=BOARD,
                                    bgcolor=CARD,
                                    border_radius=24,
                                    content=ft.Stack(
                                        controls=[
                                            coin := ft.Container(
                                                width=coin_size(1),
                                                height=coin_size(1),
                                                left=(BOARD - coin_size(1)) / 2,
                                                top=(BOARD - coin_size(1)) / 2,
                                                shape=ft.BoxShape.CIRCLE,
                                                bgcolor=GOLD,
                                                border=ft.Border.all(4, "#E09F00"),
                                                animate=ft.Animation(
                                                    200, ft.AnimationCurve.EASE_OUT
                                                ),
                                                animate_position=ft.Animation(
                                                    200, ft.AnimationCurve.EASE_OUT
                                                ),
                                                on_tap_down=catch_coin,
                                                content=(
                                                    coin_icon := ft.Icon(
                                                        ft.Icons.ATTACH_MONEY,
                                                        color=ft.Colors.WHITE,
                                                        size=coin_size(1) * 0.6,
                                                    )
                                                ),
                                            ),
                                            cleared := ft.Container(
                                                visible=False,
                                                left=0,
                                                top=0,
                                                right=0,
                                                bottom=0,
                                                border_radius=24,
                                                bgcolor=INK,
                                                padding=24,
                                                content=ft.Column(
                                                    alignment=ft.MainAxisAlignment.CENTER,
                                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                                    spacing=10,
                                                    controls=[
                                                        ft.Icon(
                                                            ft.Icons.EMOJI_EVENTS,
                                                            color=GOLD,
                                                            size=56,
                                                        ),
                                                        cleared_title := ft.Text(
                                                            size=24,
                                                            weight=ft.FontWeight.W_900,
                                                            color=ft.Colors.WHITE,
                                                        ),
                                                        cleared_info := ft.Text(
                                                            color="#E5E7EB",
                                                            text_align=ft.TextAlign.CENTER,
                                                        ),
                                                        ft.FilledButton(
                                                            "Next level",
                                                            icon=ft.Icons.ARROW_FORWARD,
                                                            bgcolor=GOLD,
                                                            color=INK,
                                                            on_click=next_level,
                                                        ),
                                                    ],
                                                ),
                                            ),
                                        ]
                                    ),
                                ),
                                ft.Text(
                                    f"Catch {LEVEL_COINS} coins per level. It shrinks as you go.",
                                    color=MUTED,
                                    size=14,
                                ),
                            ],
                        ),
                    ),
                    # The banner sits in its own slot that never changes, so it isn't rebuilt
                    # (and reloaded) when the game updates.
                    ft.Container(
                        height=62,
                        alignment=ft.Alignment.CENTER,
                        bgcolor=CARD,
                        border=ft.Border.only(top=ft.BorderSide(1, "#EADFC4")),
                        content=fta.BannerAd(
                            unit_id=BANNER_IDS[page.platform],
                            width=320,
                            height=50,
                            on_load=lambda: set_status(banner_dot, banner_label, "Showing", READY),
                            on_error=handle_banner_error,
                        )
                        if ads_on
                        else ft.Text("Banner ads show here on Android and iOS", color=MUTED),
                    ),
                ],
            ),
        )
    )

    if ads_on:
        load_full_screen_ad()


if __name__ == "__main__":
    ft.run(main)

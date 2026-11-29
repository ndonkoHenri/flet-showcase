import asyncio
from dataclasses import dataclass

import flet as ft

BG, PANEL, EDGE = "#0B0D12", "#151922", "#232A36"
TEXT, MUTED, GOOD = "#F5F7FB", "#8A93A6", "#34D399"
MONO = ["Menlo", "Roboto Mono", "Courier New"]  # "monospace" on Android, Menlo on iOS and macOS
CARD_H, PEEK = 206, 18  # a card's height; how much of each card shows above the front one
TILTS = [-0.035, 0.03, -0.025, 0.02, 0.0]  # a little tilt for each card when they fan out


@dataclass
class Card:
    bank: str
    kind: str
    last4: str
    colors: tuple[str, str]
    balance_label: str
    balance: str
    activity: list[tuple[ft.IconData, str, str, str]]  # icon, merchant, when, amount


CARDS = [
    Card(
        "Northwind",
        "DEBIT",
        "4821",
        ("#1E1B4B", "#4F46E5"),
        "Balance",
        "$2,431.80",
        [
            (ft.Icons.SHOPPING_BASKET_ROUNDED, "Green Market", "Today, 9:41", "-$42.18"),
            (ft.Icons.ACCOUNT_BALANCE_ROUNDED, "Salary", "Yesterday", "+$2,850.00"),
            (ft.Icons.TRAIN_ROUNDED, "City Metro", "Yesterday", "-$2.90"),
            (ft.Icons.LOCAL_PHARMACY_ROUNDED, "Pharmacy", "Mon", "-$12.40"),
            (ft.Icons.HOME_ROUNDED, "Rent", "1 Nov", "-$980.00"),
        ],
    ),
    Card(
        "Coral Credit",
        "CREDIT",
        "7310",
        ("#BE123C", "#FB923C"),
        "This month",
        "$1,204.35",
        [
            (ft.Icons.SHOPPING_BAG_ROUNDED, "Sneaker Lab", "Today, 12:05", "-$129.00"),
            (ft.Icons.MOVIE_ROUNDED, "Cinema", "Sat", "-$24.00"),
            (ft.Icons.LOCAL_PIZZA_ROUNDED, "Pizza Roma", "Sat", "-$31.50"),
            (ft.Icons.MUSIC_NOTE_ROUNDED, "Music plan", "Thu", "-$10.99"),
            (ft.Icons.UNDO_ROUNDED, "Refund", "Wed", "+$45.00"),
        ],
    ),
    Card(
        "Atlas Travel",
        "TRAVEL",
        "0596",
        ("#0369A1", "#10B981"),
        "Trip budget",
        "$860.50",
        [
            (ft.Icons.FLIGHT_ROUNDED, "Flight to Lisbon", "Today, 7:15", "-$189.00"),
            (ft.Icons.HOTEL_ROUNDED, "Hotel Alfama", "Today", "-$312.40"),
            (ft.Icons.LOCAL_TAXI_ROUNDED, "Taxi", "Today", "-$18.20"),
            (ft.Icons.MUSEUM_ROUNDED, "Tile museum", "Tue", "-$15.00"),
            (ft.Icons.TRAIN_ROUNDED, "Train to Porto", "Tue", "-$24.90"),
        ],
    ),
    Card(
        "Bean & Co.",
        "LOYALTY",
        "2218",
        ("#78350F", "#D97706"),
        "Stamps",
        "7 of 10",
        [
            (ft.Icons.COFFEE_ROUNDED, "Flat white", "Today, 8:02", "-$3.80"),
            (ft.Icons.BAKERY_DINING_ROUNDED, "Croissant", "Today, 8:02", "-$2.60"),
            (ft.Icons.LOCAL_CAFE_ROUNDED, "Cold brew", "Fri", "-$4.20"),
            (ft.Icons.COFFEE_ROUNDED, "Cappuccino", "Wed", "-$3.60"),
            (ft.Icons.CARD_GIFTCARD_ROUNDED, "Free coffee", "Mon", "$0.00"),
        ],
    ),
    Card(
        "Studio Pro",
        "BUSINESS",
        "9054",
        ("#581C87", "#DB2777"),
        "Balance",
        "$9,318.02",
        [
            (ft.Icons.WORK_ROUNDED, "Client payment", "Today, 10:30", "+$1,800.00"),
            (ft.Icons.CLOUD_ROUNDED, "Cloud hosting", "Yesterday", "-$64.00"),
            (ft.Icons.BRUSH_ROUNDED, "Design tools", "Sun", "-$54.99"),
            (ft.Icons.CHAIR_ROUNDED, "Coworking", "Fri", "-$220.00"),
            (ft.Icons.LANGUAGE_ROUNDED, "Domain", "Thu", "-$12.00"),
        ],
    ),
]


def white(opacity: float) -> str:
    """White, see-through by `opacity`."""
    return ft.Colors.with_opacity(opacity, ft.Colors.WHITE)


def diagonal(colors: list[str], stops: list[float] | None = None) -> ft.LinearGradient:
    """A gradient from the top left corner to the bottom right one."""
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=colors, stops=stops
    )


def printed(caption: str, value: str, end: bool = False) -> ft.Column:
    """A small spaced-out caption over a value, as printed at the bottom of a card."""
    return ft.Column(
        spacing=1,
        expand=not end,
        horizontal_alignment=ft.CrossAxisAlignment.END if end else ft.CrossAxisAlignment.START,
        controls=[
            ft.Text(
                caption,
                size=10,
                weight=ft.FontWeight.W_600,
                color=white(0.6),
                style=ft.TextStyle(letter_spacing=1.2),
            ),
            ft.Text(value, size=14, weight=ft.FontWeight.W_600),
        ],
    )


def gold_chip() -> ft.Container:
    """A bank card's gold chip, with its contact lines."""
    line = ft.Colors.with_opacity(0.6, "#8C6A24")
    return ft.Container(
        width=46,
        height=34,
        border_radius=7,
        border=ft.Border.all(1, line),
        gradient=diagonal(["#F7DE9C", "#C99A3C"]),
        content=ft.Stack(
            controls=[
                ft.Container(left=0, right=0, top=11, height=1, bgcolor=line),
                ft.Container(left=0, right=0, top=22, height=1, bgcolor=line),
                ft.Container(
                    left=16,
                    width=14,
                    top=8,
                    height=18,
                    border_radius=4,
                    border=ft.Border.all(1, line),
                ),
            ]
        ),
    )


def stamps(filled: int) -> ft.Row:
    """A loyalty card's ten coffee stamps instead of a chip."""
    return ft.Row(
        spacing=5,
        controls=[
            ft.Container(
                width=19,
                height=19,
                border_radius=10,
                alignment=ft.Alignment.CENTER,
                bgcolor=white(0.9) if i < filled else None,
                border=ft.Border.all(1.5, white(0.7)),
                content=ft.Icon(ft.Icons.COFFEE_ROUNDED, size=11, color="#92400E")
                if i < filled
                else None,
            )
            for i in range(10)
        ],
    )


def card_face(card: Card) -> ft.Stack:
    """Everything printed on a card: two soft circles, a sheen, and the text."""
    if card.kind == "LOYALTY":
        middle = stamps(int(card.balance.split()[0]))
    else:
        contactless = ft.Icon(ft.Icons.CONTACTLESS_OUTLINED, size=26, color=white(0.85))
        middle = ft.Row(spacing=14, controls=[gold_chip(), contactless])
    return ft.Stack(
        fit=ft.StackFit.EXPAND,  # the sheen and the text cover the whole card
        controls=[
            ft.Container(
                right=-70, top=-100, width=240, height=240, border_radius=120, bgcolor=white(0.08)
            ),
            ft.Container(
                left=-60, bottom=-90, width=180, height=180, border_radius=90, bgcolor=white(0.05)
            ),
            ft.Container(gradient=diagonal([white(0.16), white(0.0)], stops=[0.0, 0.55])),
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=20, vertical=16),
                content=ft.Column(
                    spacing=0,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(
                                    card.bank,
                                    size=18,
                                    weight=ft.FontWeight.W_800,
                                    color=TEXT,
                                    expand=True,
                                ),
                                ft.Text(
                                    card.kind,
                                    size=11,
                                    weight=ft.FontWeight.W_700,
                                    color=white(0.75),
                                    style=ft.TextStyle(letter_spacing=2),
                                ),
                            ]
                        ),
                        middle,
                        ft.Text(
                            f"•••• •••• •••• {card.last4}",
                            size=19,
                            color=TEXT,
                            font_family="monospace",
                            font_family_fallback=MONO,
                            weight=ft.FontWeight.W_600,
                            style=ft.TextStyle(letter_spacing=1.2),
                        ),
                        ft.Row(
                            [
                                printed("CARD HOLDER", "ALEX MORGAN"),
                                printed("EXPIRES", "08/29", end=True),
                            ]
                        ),
                    ],
                ),
            ),
        ],
    )


def card_view(
    index: int,
    on_click: ft.ControlEventHandler[ft.Container],
    on_hover: ft.ControlEventHandler[ft.Container],
) -> ft.Container:
    """One card of the wallet; `data` holds its index in CARDS."""
    card = CARDS[index]
    return ft.Container(
        left=0,
        right=0,
        top=0,
        height=CARD_H,
        data=index,
        on_click=on_click,
        on_hover=on_hover,
        border_radius=22,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        gradient=diagonal(list(card.colors)),
        shadow=ft.BoxShadow(
            blur_radius=24, offset=ft.Offset(0, 10), color=ft.Colors.with_opacity(0.5, "#000000")
        ),
        animate=ft.Animation(450),  # fades the dark veil on the cards further back
        content=card_face(card),
    )


def activity_row(
    icon: ft.IconData, merchant: str, when: str, amount: str, accent: str
) -> ft.Container:
    """One line of recent activity: an icon, where, when and how much."""
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=7),
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Container(
                    width=42,
                    height=42,
                    border_radius=21,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=ft.Colors.with_opacity(0.18, accent),
                    content=ft.Icon(icon, size=21, color=accent),
                ),
                ft.Column(
                    spacing=1,
                    expand=True,
                    controls=[
                        ft.Text(
                            merchant,
                            size=16,
                            weight=ft.FontWeight.W_600,
                            color=TEXT,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(when, size=13, color=MUTED),
                    ],
                ),
                ft.Text(
                    amount,
                    size=16,
                    weight=ft.FontWeight.W_700,
                    color=GOOD if amount.startswith("+") else TEXT,
                ),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "Wallet"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    page.bgcolor = BG
    page.decoration = ft.BoxDecoration(
        gradient=ft.RadialGradient(center=ft.Alignment(0, -0.6), radius=1.1, colors=["#1A1F2E", BG])
    )
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed="#4F46E5")
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 420, 860  # phone-shaped

    # The cards back to front: the last one is the front card. `height` is the deck's room.
    state = {"order": [4, 3, 2, 1, 0], "fanned": False, "height": 640.0}

    def layout():
        """Give every card its spot; its animate_* properties move it there."""
        count = len(cards)
        step = min(124.0, (state["height"] - CARD_H - 8) / (count - 1))
        for place, i in enumerate(state["order"]):
            card, depth = cards[i], count - 1 - place  # depth 0 is the front card
            if state["fanned"]:  # down the screen, each a little tilted; the front ones go last
                move = ft.Animation(420 + 60 * place, ft.AnimationCurve.EASE_OUT_BACK)
                card.top, card.scale, angle, veil = place * step, 1, TILTS[place], 0
            else:  # stacked: the cards behind are smaller, darker and peek out above
                move = ft.Animation(480, ft.AnimationCurve.EASE_OUT_BACK)
                card.top, card.scale, angle, veil = place * PEEK, 1 - 0.05 * depth, 0, 0.12 * depth
            card.rotate = ft.Rotate(angle, alignment=ft.Alignment.CENTER)
            card.animate_position = card.animate_scale = card.animate_rotation = move
            card.foreground_decoration = ft.BoxDecoration(
                bgcolor=ft.Colors.with_opacity(veil, "#000000"), border_radius=22
            )
        # The Stack draws its controls in order: the front card goes last.
        deck.controls = [activity, *(cards[i] for i in state["order"])]
        subtitle.value = "Tap a card to use it" if state["fanned"] else f"{count} cards"
        close_button.visible = state["fanned"]
        if state["fanned"]:  # the activity panel steps out of the way
            activity.opacity, activity.offset = 0, ft.Offset(0, 0.06)
        page.update()

    def show_activity(i: int):
        """Fill the panel under the stack with card `i`'s balance and recent activity."""
        card = CARDS[i]
        accent = card.colors[1]
        activity_title.value = card.bank
        balance_label.value, balance_value.value = card.balance_label, card.balance
        balance_value.color = accent
        activity_rows.controls = [activity_row(*row, accent) for row in card.activity]

    def fan_out():
        """Spread the cards down the screen."""
        state["fanned"] = True
        layout()

    async def choose(i: int):
        """Card `i` slides to the front, the others tuck in behind it, its activity shows."""
        state["order"] = [j for j in state["order"] if j != i] + [i]
        state["fanned"] = False
        show_activity(i)
        activity.opacity, activity.offset = 0, ft.Offset(0, 0.06)  # it comes up once settled
        layout()
        await asyncio.sleep(0.25)
        if not state["fanned"]:  # unless the cards fanned out again meanwhile
            activity.opacity, activity.offset = 1, ft.Offset(0, 0)
            page.update()

    async def collapse():
        """Stack the fanned cards again, with the same card in front."""
        if state["fanned"]:
            await choose(state["order"][-1])

    async def handle_card_click(e: ft.Event[ft.Container]):
        if state["fanned"]:
            await choose(e.control.data)
        else:
            fan_out()

    def handle_card_hover(e: ft.Event[ft.Container]):
        """With a mouse, the fanned card under the pointer lifts a little."""
        if state["fanned"]:
            e.control.scale = 1.04 if e.data else 1
            page.update()

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        front = state["order"][-1]
        if e.key in ("Enter", " ") and not state["fanned"]:
            fan_out()
        elif e.key in ("Enter", " ", "Escape"):
            await collapse()
        elif e.key in ("Arrow Up", "Arrow Down"):  # the previous or the next card to the front
            step = 1 if e.key == "Arrow Down" else -1
            await choose((front + step) % len(CARDS))

    def handle_size_change(e: ft.LayoutSizeChangeEvent[ft.Stack]):
        state["height"] = e.height
        layout()

    cards = [card_view(i, handle_card_click, handle_card_hover) for i in range(len(CARDS))]
    page.on_keyboard_event = handle_keyboard_event
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                width=388,  # phone-shaped, centered in a wide window
                expand=True,
                spacing=16,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                spacing=0,
                                expand=True,
                                controls=[
                                    ft.Text("Wallet", size=30, weight=ft.FontWeight.W_900),
                                    subtitle := ft.Text(size=15, color=MUTED),
                                ],
                            ),
                            close_button := ft.IconButton(
                                icon=ft.Icons.CLOSE_ROUNDED,
                                tooltip="Stack the cards",
                                visible=False,
                                on_click=collapse,
                            ),
                            ft.Container(
                                width=46,
                                height=46,
                                border_radius=23,
                                alignment=ft.Alignment.CENTER,
                                gradient=diagonal(["#4F46E5", "#DB2777"]),
                                content=ft.Text("AM", size=16, weight=ft.FontWeight.W_800),
                            ),
                        ]
                    ),
                    deck := ft.Stack(
                        expand=True,
                        clip_behavior=ft.ClipBehavior.NONE,
                        on_size_change=handle_size_change,
                        size_change_interval=0,
                        controls=[
                            activity := ft.Container(
                                left=0,
                                right=0,
                                top=(len(CARDS) - 1) * PEEK + CARD_H + 22,
                                bottom=0,
                                bgcolor=PANEL,
                                border_radius=24,
                                border=ft.Border.all(1, EDGE),
                                padding=ft.Padding.only(left=16, right=16, top=14, bottom=6),
                                animate_opacity=ft.Animation(300),
                                animate_offset=ft.Animation(350, ft.AnimationCurve.EASE_OUT_CUBIC),
                                content=ft.Column(
                                    spacing=6,
                                    controls=[
                                        ft.Row(
                                            vertical_alignment=ft.CrossAxisAlignment.START,
                                            controls=[
                                                ft.Column(
                                                    spacing=0,
                                                    expand=True,
                                                    controls=[
                                                        ft.Text(
                                                            "Recent activity", size=13, color=MUTED
                                                        ),
                                                        activity_title := ft.Text(
                                                            size=19, weight=ft.FontWeight.W_800
                                                        ),
                                                    ],
                                                ),
                                                ft.Column(
                                                    spacing=0,
                                                    horizontal_alignment=ft.CrossAxisAlignment.END,
                                                    controls=[
                                                        balance_label := ft.Text(
                                                            size=13, color=MUTED
                                                        ),
                                                        balance_value := ft.Text(
                                                            size=19, weight=ft.FontWeight.W_800
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        activity_rows := ft.Column(
                                            spacing=0, expand=True, scroll=ft.ScrollMode.HIDDEN
                                        ),
                                    ],
                                ),
                            )
                        ],
                    ),
                ],
            ),
        )
    )
    show_activity(state["order"][-1])
    layout()


if __name__ == "__main__":
    ft.run(main)

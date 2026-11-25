from collections.abc import Callable
from dataclasses import dataclass

import flet as ft


@dataclass
class Place:
    file: str  # in assets/
    title: str
    photographer: str


@dataclass
class City:
    name: str
    temperature: int  # °C
    condition: str
    icon: ft.IconData
    colors: list[ft.ColorValue]  # background gradient, top to bottom
    high: int
    low: int
    wind: int  # km/h


@dataclass
class Person:
    name: str
    role: str
    color: ft.ColorValue
    posts: int
    followers: str
    following: int


PLACES = [  # CC0 photos from Wikimedia Commons
    Place("fjord.jpg", "Road along the fjord", "Danny Froese"),
    Place("coast.jpg", "Nā Pali Coast", "Josh Austin"),
    Place("waterfall.jpg", "Mossy waterfall", "Jacek Smoter"),
]
CITIES = [
    City(
        name="Lisbon",
        temperature=24,
        condition="Sunny",
        icon=ft.Icons.WB_SUNNY_ROUNDED,
        colors=[ft.Colors.AMBER_400, ft.Colors.ORANGE_700],
        high=26,
        low=17,
        wind=12,
    ),
    City(
        name="Oslo",
        temperature=-3,
        condition="Snow",
        icon=ft.Icons.AC_UNIT_ROUNDED,
        colors=[ft.Colors.LIGHT_BLUE_300, ft.Colors.INDIGO_500],
        high=0,
        low=-6,
        wind=9,
    ),
    City(
        name="Tokyo",
        temperature=16,
        condition="Rain",
        icon=ft.Icons.UMBRELLA_ROUNDED,
        colors=[ft.Colors.BLUE_GREY_400, ft.Colors.BLUE_GREY_800],
        high=18,
        low=12,
        wind=21,
    ),
]
PEOPLE = [
    Person("Maya Chen", "Product designer", ft.Colors.PINK_400, 128, "12.4k", 310),
    Person("Leo Okafor", "Mobile developer", ft.Colors.TEAL_500, 86, "3.9k", 142),
    Person("Sara Lind", "Data scientist", ft.Colors.DEEP_PURPLE_400, 241, "27.1k", 98),
]
TRANSITIONS = [  # in the order of the chips
    ft.AnimatedSwitcherTransition.FADE,
    ft.AnimatedSwitcherTransition.SCALE,
    ft.AnimatedSwitcherTransition.ROTATION,
]
CURVES = [
    ft.AnimationCurve.LINEAR,
    ft.AnimationCurve.EASE_IN,
    ft.AnimationCurve.EASE_OUT,
    ft.AnimationCurve.EASE_IN_OUT,
    ft.AnimationCurve.EASE_OUT_CUBIC,
    ft.AnimationCurve.EASE_OUT_BACK,
    ft.AnimationCurve.ELASTIC_OUT,
    ft.AnimationCurve.BOUNCE_OUT,
]
DURATION = 650  # milliseconds, for the new card coming in
REVERSE_DURATION = 450  # for the old card going out


def code_text(value: str) -> ft.Text:
    """A property name in gray monospace, as written in the code."""
    return ft.Text(value, size=14, font_family="monospace", color=ft.Colors.GREY_700)


def white_text(value: str, size: int) -> ft.Text:
    """Bold white text for the photo and weather cards."""
    return ft.Text(value, size=size, color=ft.Colors.WHITE, weight=ft.FontWeight.W_700)


def card(
    content: ft.Control,
    bgcolor: ft.ColorValue | None = None,
    gradient: ft.Gradient | None = None,
    image: ft.DecorationImage | None = None,
    padding: ft.PaddingValue = 0,
) -> ft.Container:
    """A rounded card that fills the switcher, on a color, a gradient or a photo."""
    # A Container with `alignment` takes all the room the switcher gives it.
    return ft.Container(
        alignment=ft.Alignment.CENTER,
        border_radius=28,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        bgcolor=bgcolor,
        gradient=gradient,
        image=image,
        padding=padding,
        content=content,
    )


def place_card(i: int) -> ft.Container:
    """A photo with its title and photographer over a dark fade."""
    place = PLACES[i % len(PLACES)]
    return card(
        image=ft.DecorationImage(src=place.file, fit=ft.BoxFit.COVER),
        content=ft.Container(
            alignment=ft.Alignment.BOTTOM_LEFT,
            padding=20,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER,
                end=ft.Alignment.BOTTOM_CENTER,
                colors=[ft.Colors.TRANSPARENT, ft.Colors.with_opacity(0.65, ft.Colors.BLACK)],
                stops=[0.45, 1.0],
            ),
            content=ft.Column(
                tight=True,
                spacing=2,
                controls=[
                    white_text(place.title, 26),
                    ft.Text(f"Photo: {place.photographer}", size=15, color=ft.Colors.WHITE_70),
                ],
            ),
        ),
    )


def weather_card(i: int) -> ft.Container:
    """Today's weather in one city, on a gradient that fits the sky."""
    city = CITIES[i % len(CITIES)]

    def detail(icon: ft.IconData, text: str) -> ft.Row:
        """A small white icon with its value."""
        return ft.Row(
            tight=True,
            spacing=4,
            controls=[ft.Icon(icon, size=18, color=ft.Colors.WHITE), white_text(text, 15)],
        )

    return card(
        padding=24,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=city.colors
        ),
        content=ft.Column(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Column(
                    spacing=0,
                    controls=[
                        white_text(city.name, 28),
                        ft.Text(city.condition, size=17, color=ft.Colors.WHITE_70),
                    ],
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        white_text(f"{city.temperature}°", 72),
                        ft.Icon(city.icon, size=80, color=ft.Colors.WHITE),
                    ],
                ),
                ft.Row(
                    spacing=18,
                    controls=[
                        detail(ft.Icons.NORTH_ROUNDED, f"{city.high}°"),
                        detail(ft.Icons.SOUTH_ROUNDED, f"{city.low}°"),
                        detail(ft.Icons.AIR_ROUNDED, f"{city.wind} km/h"),
                    ],
                ),
            ],
        ),
    )


def profile_card(i: int) -> ft.Container:
    """A person's avatar, name, role and three counts."""
    person = PEOPLE[i % len(PEOPLE)]
    initials = "".join(word[0] for word in person.name.split())

    def stat(value: int | str, label: str) -> ft.Column:
        """A count over its label."""
        return ft.Column(
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(str(value), size=20, weight=ft.FontWeight.W_800),
                ft.Text(label, size=14, color=ft.Colors.GREY_600),
            ],
        )

    return card(
        bgcolor=ft.Colors.with_opacity(0.1, person.color),
        content=ft.Column(
            tight=True,
            spacing=6,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.CircleAvatar(radius=44, bgcolor=person.color, content=white_text(initials, 30)),
                ft.Text(person.name, size=24, weight=ft.FontWeight.W_800),
                ft.Text(person.role, size=16, color=person.color),
                ft.Row(
                    tight=True,
                    spacing=28,
                    controls=[
                        stat(person.posts, "posts"),
                        stat(person.followers, "followers"),
                        stat(person.following, "following"),
                    ],
                ),
            ],
        ),
    )


def number_card(n: int) -> ft.Container:
    """One big number: Next counts up, Previous counts down."""
    return card(
        bgcolor=ft.Colors.INDIGO_50,
        content=ft.Text(str(n), size=120, weight=ft.FontWeight.W_800, color=ft.Colors.INDIGO_500),
    )


# The kinds of cards, each with a builder for card number i.
DECKS: dict[str, Callable[[int], ft.Control]] = {
    "Places": place_card,
    "Weather": weather_card,
    "Profile": profile_card,
    "Number": number_card,
}


def count_text(n: int) -> ft.Text:
    """The swap count in the header."""
    return ft.Text(str(n), size=26, weight=ft.FontWeight.W_800)


def curve_name(curve: ft.AnimationCurve) -> str:
    """EASE_OUT_CUBIC -> "ease out cubic"."""
    return curve.name.lower().replace("_", " ")


def curve_menu(label: str, value: ft.AnimationCurve) -> ft.Dropdown:
    """A menu of the curves in CURVES."""
    return ft.Dropdown(
        expand=True,
        label=label,
        value=value.name,
        text_size=14,
        menu_height=320,
        options=[ft.DropdownOption(key=curve.name, text=curve_name(curve)) for curve in CURVES],
    )


def duration_slider(value: int, on_change: ft.ControlEventHandler[ft.Slider]) -> ft.Slider:
    """A slider from 100 to 2000 milliseconds, in steps of 100."""
    return ft.Slider(min=100, max=2000, divisions=19, value=value, on_change=on_change)


def setting(label: ft.Text, control: ft.Control) -> ft.Column:
    """A settings control under its property name."""
    return ft.Column(expand=True, spacing=0, controls=[label, control])


def paint_chip(chip: ft.Container, selected: bool):
    """Color a transition chip as picked or not."""
    chip.bgcolor = ft.Colors.INDIGO_500 if selected else ft.Colors.GREY_100
    chip.content.color = ft.Colors.WHITE if selected else ft.Colors.GREY_700


def transition_chip(
    transition: ft.AnimatedSwitcherTransition,
    selected: bool,
    on_click: ft.ControlEventHandler[ft.Container],
) -> ft.Container:
    """A tappable chip named after one transition."""
    chip = ft.Container(
        data=transition,
        on_click=on_click,
        expand=True,
        height=46,
        border_radius=23,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(
            transition.name.lower(), size=16, weight=ft.FontWeight.W_700, font_family="monospace"
        ),
    )
    paint_chip(chip, selected)
    return chip


def main(page: ft.Page):
    page.title = "AnimatedSwitcher"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.bgcolor = ft.Colors.WHITE
    page.scroll = ft.ScrollMode.AUTO
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    positions = dict.fromkeys(DECKS, 0)  # the card each deck shows
    transition = ft.AnimatedSwitcherTransition.FADE
    swaps = 0

    def swap():
        """Put a freshly built card in the switcher, with the settings picked below."""
        nonlocal swaps
        swaps += 1
        # The settings go in together with the new card, which the switcher then animates in.
        switcher.transition = transition
        switcher.duration = int(duration.value)
        switcher.reverse_duration = int(reverse_duration.value)
        switcher.switch_in_curve = ft.AnimationCurve[in_curve.value]
        switcher.switch_out_curve = ft.AnimationCurve[out_curve.value]
        deck = decks.selected[0]
        switcher.content = DECKS[deck](positions[deck])
        swap_count.content = count_text(swaps)
        page.update()

    def step(delta: int):
        """Show the next (1) or previous (-1) card of the picked deck."""
        positions[decks.selected[0]] += delta
        swap()

    def handle_transition_click(e: ft.Event[ft.Container]):
        nonlocal transition
        transition = e.control.data
        for chip in transition_chips.controls:
            paint_chip(chip, chip.data == transition)
        step(1)

    def show_durations():
        """Write the slider values next to their property names."""
        duration_label.value = f"duration={int(duration.value)}"
        reverse_label.value = f"reverse_duration={int(reverse_duration.value)}"
        page.update()

    page.add(
        ft.SafeArea(
            content=ft.Column(
                max_width=430,
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("AnimatedSwitcher", size=26, weight=ft.FontWeight.W_800),
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Icon(
                                        ft.Icons.SWAP_HORIZ_ROUNDED,
                                        color=ft.Colors.INDIGO_500,
                                        size=28,
                                    ),
                                    # A small switcher of its own: each new count pops in.
                                    swap_count := ft.AnimatedSwitcher(
                                        content=count_text(0),
                                        transition=ft.AnimatedSwitcherTransition.SCALE,
                                        duration=350,
                                        reverse_duration=200,
                                        switch_in_curve=ft.AnimationCurve.EASE_OUT_BACK,
                                    ),
                                ],
                            ),
                        ],
                    ),
                    decks := ft.SegmentedButton(
                        selected=["Places"],
                        show_selected_icon=False,
                        on_change=swap,
                        segments=[ft.Segment(value=name, label=name) for name in DECKS],
                    ),
                    # swap() sets its transition, durations and curves with each new card.
                    switcher := ft.AnimatedSwitcher(height=320, content=place_card(0)),
                    ft.Row(
                        controls=[
                            ft.OutlinedButton(
                                "Previous",
                                icon=ft.Icons.ARROW_BACK_ROUNDED,
                                expand=True,
                                on_click=lambda: step(-1),
                            ),
                            ft.FilledButton(
                                "Next",
                                icon=ft.Icons.ARROW_FORWARD_ROUNDED,
                                expand=True,
                                on_click=lambda: step(1),
                            ),
                        ]
                    ),
                    code_text("transition="),
                    transition_chips := ft.Row(
                        spacing=8,
                        controls=[
                            transition_chip(option, option == transition, handle_transition_click)
                            for option in TRANSITIONS
                        ],
                    ),
                    ft.Row(
                        controls=[
                            setting(
                                duration_label := code_text(f"duration={DURATION}"),
                                duration := duration_slider(DURATION, show_durations),
                            ),
                            setting(
                                reverse_label := code_text(f"reverse_duration={REVERSE_DURATION}"),
                                reverse_duration := duration_slider(
                                    REVERSE_DURATION, show_durations
                                ),
                            ),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            in_curve := curve_menu(
                                "switch_in_curve", ft.AnimationCurve.EASE_OUT_CUBIC
                            ),
                            out_curve := curve_menu("switch_out_curve", ft.AnimationCurve.EASE_IN),
                        ]
                    ),
                ],
            )
        )
    )


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")

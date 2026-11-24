import itertools
import random
import time

import flet as ft
from rapidfuzz import fuzz, process, utils

INK = "#111827"
MUTED = "#6B7280"
ACCENT = "#7C3AED"
ACCENT_SOFT = "#EDE9FE"
FIELD = "#F3F4F6"
ROW = "#F8FAFC"
LINE = "#E5E7EB"
RED = "#DC2626"
AVATARS = ["#F59E0B", "#10B981", "#3B82F6", "#EC4899", "#8B5CF6", "#14B8A6", "#F97316", "#6366F1"]
TYPOS = ["jhon smiht", "mari gacria", "elizbeth tayler", "smiht jhon"]  # the "Try" chips

# 100 common first names and 100 common last names: each pairing is one made-up contact.
FIRST_NAMES = """James Mary John Patricia Robert Jennifer Michael Linda David Elizabeth William Barbara
Richard Susan Joseph Jessica Thomas Sarah Charles Karen Christopher Lisa Daniel Nancy Matthew Betty
Anthony Sandra Mark Ashley Donald Kimberly Steven Emily Andrew Donna Paul Michelle Joshua Carol
Kenneth Amanda Kevin Melissa Brian Deborah George Stephanie Timothy Rebecca Ronald Sharon Jason Laura
Edward Cynthia Jeffrey Dorothy Ryan Amy Jacob Kathleen Gary Angela Nicholas Shirley Eric Emma Jonathan
Brenda Stephen Pamela Larry Nicole Justin Anna Scott Samantha Brandon Katherine Benjamin Christine
Samuel Debra Gregory Rachel Alexander Carolyn Patrick Janet Frank Maria Raymond Olivia Jack Heather
Dennis Helen Noah Sophia"""
LAST_NAMES = """Smith Johnson Williams Brown Jones Garcia Miller Davis Rodriguez Martinez Hernandez Lopez
Gonzalez Wilson Anderson Thomas Taylor Moore Jackson Martin Lee Perez Thompson White Harris Sanchez
Clark Ramirez Lewis Robinson Walker Young Allen King Wright Scott Torres Nguyen Hill Flores Green Adams
Nelson Baker Hall Rivera Campbell Mitchell Carter Roberts Gomez Phillips Evans Turner Diaz Parker Cruz
Edwards Collins Reyes Stewart Morris Morales Murphy Cook Rogers Gutierrez Ortiz Morgan Cooper Peterson
Bailey Reed Kelly Howard Ramos Kim Cox Ward Richardson Watson Brooks Chavez Wood James Bennett Gray
Mendoza Ruiz Hughes Price Alvarez Castillo Sanders Patel Myers Long Ross Foster Jimenez"""

# 10,000 contacts, shuffled with a fixed seed: not grouped by first name, the same order every run.
names = [
    f"{first} {last}" for first, last in itertools.product(FIRST_NAMES.split(), LAST_NAMES.split())
]
random.Random(2026).shuffle(names)


def fuzzy_search(query: str) -> tuple[list[tuple[str, float, int]], float]:
    """The best 5 names as (name, score 0-100, index), and how long the search took in ms."""
    start = time.perf_counter()
    best = process.extract(query, names, scorer=fuzz.WRatio, processor=utils.default_process)
    return best, (time.perf_counter() - start) * 1000


def exact_search(query: str) -> int:
    """How many names contain the typed text as it is (ignoring case): a plain text search."""
    query = query.lower()
    return sum(1 for name in names if query in name.lower())


def result_row(
    name: str, score: float, index: int, top: bool, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """One match: avatar, name, a bar for its score and the score itself; the best one stands out."""
    initials = "".join(part[0] for part in name.split())
    return ft.Container(
        data=name,
        on_click=on_click,
        ink=True,
        height=84,
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=14),
        bgcolor=ACCENT_SOFT if top else ROW,
        border=ft.Border.all(2 if top else 1, ACCENT if top else LINE),
        content=ft.Row(
            spacing=14,
            controls=[
                ft.CircleAvatar(
                    radius=22,
                    bgcolor=AVATARS[index % len(AVATARS)],
                    color=ft.Colors.WHITE,
                    content=ft.Text(initials, size=16, weight=ft.FontWeight.W_700),
                ),
                ft.Column(
                    expand=True,
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            name,
                            size=18,
                            weight=ft.FontWeight.W_700,
                            color=INK,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.ProgressBar(
                            value=score / 100,
                            bar_height=8,
                            border_radius=4,
                            track_gap=0,
                            stop_indicator_radius=0,
                            color=ACCENT if top else "#A78BFA",
                            bgcolor=LINE,
                        ),
                    ],
                ),
                ft.Container(
                    width=46,
                    alignment=ft.Alignment.CENTER_RIGHT,
                    content=ft.Text(
                        f"{score:.0f}",
                        size=21,
                        weight=ft.FontWeight.W_800,
                        color=ACCENT if top else INK,
                    ),
                ),
            ],
        ),
    )


def typo_chip(text: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A misspelled name to try with one tap."""
    return ft.Container(
        data=text,
        on_click=on_click,
        ink=True,
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, "#C4B5FD"),
        content=ft.Text(text, size=15, weight=ft.FontWeight.W_600, color=ACCENT),
    )


def empty_state(on_try: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """What shows while the field is empty: a hint and a few typos to try."""
    return ft.Container(
        border_radius=16,
        bgcolor=ROW,
        padding=ft.Padding.symmetric(horizontal=16, vertical=24),
        content=ft.Column(
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.PERSON_SEARCH_ROUNDED, size=48, color="#C4B5FD"),
                ft.Text(
                    "Type a name. Typos welcome.", size=17, weight=ft.FontWeight.W_600, color=MUTED
                ),
                ft.Row(
                    wrap=True,
                    spacing=8,
                    run_spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[typo_chip(text, on_try) for text in TYPOS],
                ),
                ft.Text(
                    "Tap a result to use its exact spelling.",
                    size=14,
                    color=MUTED,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
        ),
    )


def footer() -> ft.Container:
    """What ranks the list, under the results."""
    return ft.Container(
        height=72,
        border_radius=16,
        bgcolor=ROW,
        padding=ft.Padding.symmetric(horizontal=16),
        content=ft.Row(
            spacing=14,
            controls=[
                ft.Container(
                    width=44,
                    height=44,
                    border_radius=12,
                    bgcolor=ACCENT_SOFT,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(ft.Icons.SPELLCHECK_ROUNDED, color=ACCENT, size=24),
                ),
                ft.Column(
                    expand=True,
                    spacing=2,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Text(
                            "rapidfuzz, in the app", size=16, weight=ft.FontWeight.W_700, color=INK
                        ),
                        ft.Text("Scores every name from 0 to 100", size=14, color=MUTED),
                    ],
                ),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "Contacts"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 420, 860  # phone-shaped

    def handle_change(e: ft.Event[ft.TextField] | None = None):
        """Rank all names against what's typed and show the best five, or the tips when empty."""
        query = search.value.strip()
        clear_button.visible = bool(search.value)
        tips.visible = not query
        matches.visible = bool(query)
        stats.opacity = 1 if query else 0
        if not query:
            return
        best, ms = fuzzy_search(query)
        exact = exact_search(query)
        fuzzy_line.value = f"Fuzzy search: {len(names):,} names in {ms:.1f} ms"
        exact_line.value = f"Exact text search: {exact:,} {'result' if exact == 1 else 'results'}"
        exact_line.color = exact_icon.color = RED if exact == 0 else MUTED
        matches.controls = [
            result_row(name, score, index, i == 0, handle_fill)
            for i, (name, score, index) in enumerate(best)
        ]

    def handle_fill(e: ft.Event[ft.Container]):
        """Put a tapped chip's typo, or a tapped result's name, in the field."""
        search.value = e.control.data
        handle_change()

    async def handle_clear(e: ft.Event[ft.IconButton] | None = None):
        search.value = ""
        handle_change()
        await search.focus()

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.key == "Escape":
            await handle_clear()

    page.on_keyboard_event = handle_keyboard_event

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                padding=ft.Padding.only(left=18, right=18, top=8),
                content=ft.Column(
                    expand=True,
                    spacing=10,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Container(
                            height=64,
                            content=ft.Row(
                                spacing=12,
                                controls=[
                                    ft.Column(
                                        expand=True,
                                        spacing=2,
                                        alignment=ft.MainAxisAlignment.CENTER,
                                        controls=[
                                            ft.Text(
                                                "Contacts",
                                                size=28,
                                                weight=ft.FontWeight.W_800,
                                                color=INK,
                                            ),
                                            ft.Text(
                                                f"{len(names):,} sample contacts, made-up names",
                                                size=14,
                                                color=MUTED,
                                            ),
                                        ],
                                    ),
                                    ft.Container(
                                        width=46,
                                        height=46,
                                        border_radius=14,
                                        bgcolor=ACCENT_SOFT,
                                        alignment=ft.Alignment.CENTER,
                                        content=ft.Icon(
                                            ft.Icons.CONTACTS_ROUNDED, color=ACCENT, size=26
                                        ),
                                    ),
                                ],
                            ),
                        ),
                        search := ft.TextField(
                            autofocus=True,
                            autocorrect=False,  # the typos are the point
                            enable_suggestions=False,
                            text_input_action=ft.TextInputAction.SEARCH,
                            on_change=handle_change,
                            hint_text="Search by name",
                            prefix_icon=ft.Icons.SEARCH_ROUNDED,
                            suffix_icon=(
                                clear_button := ft.IconButton(
                                    ft.Icons.CLOSE_ROUNDED,
                                    tooltip="Clear",
                                    icon_color=MUTED,
                                    visible=False,
                                    on_click=handle_clear,
                                )
                            ),
                            text_size=20,
                            height=58,
                            filled=True,
                            fill_color=FIELD,
                            border_radius=16,
                            border_color=ft.Colors.TRANSPARENT,
                            focused_border_color=ACCENT,
                            focused_border_width=2,
                            content_padding=ft.Padding.symmetric(horizontal=16, vertical=16),
                            cursor_color=ACCENT,
                            text_style=ft.TextStyle(color=INK, weight=ft.FontWeight.W_600),
                            hint_style=ft.TextStyle(color="#9CA3AF"),
                        ),
                        stats := ft.Container(
                            height=56,
                            opacity=0,
                            animate_opacity=ft.Animation(200),
                            content=ft.Column(
                                spacing=6,
                                alignment=ft.MainAxisAlignment.CENTER,
                                controls=[
                                    ft.Row(
                                        spacing=8,
                                        controls=[
                                            ft.Icon(ft.Icons.BOLT_ROUNDED, size=18, color=ACCENT),
                                            fuzzy_line := ft.Text(
                                                size=15, weight=ft.FontWeight.W_600, color=ACCENT
                                            ),
                                        ],
                                    ),
                                    ft.Row(
                                        spacing=8,
                                        controls=[
                                            exact_icon := ft.Icon(
                                                ft.Icons.CANCEL_ROUNDED, size=18, color=RED
                                            ),
                                            exact_line := ft.Text(
                                                size=15, weight=ft.FontWeight.W_600, color=RED
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ),
                        ft.ListView(
                            expand=True,
                            spacing=10,
                            padding=ft.Padding.only(bottom=16),
                            controls=[
                                tips := empty_state(handle_fill),
                                matches := ft.Column(spacing=10, visible=False),
                                footer(),
                            ],
                        ),
                    ],
                ),
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)

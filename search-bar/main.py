from dataclasses import dataclass

import flet as ft

ACCENT = ft.Colors.INDIGO_600
MUTED = ft.Colors.GREY_600
MAX_RECENT = 5  # how many picks the "Recent" lists keep


@dataclass(frozen=True)
class Package:
    name: str
    about: str
    blurb: str
    icon: ft.IconData
    color: ft.ColorValue

    @property
    def install(self) -> str:
        return f"pip install {self.name.lower()}"

    @property
    def url(self) -> str:
        return f"https://pypi.org/project/{self.name.lower()}/"


PACKAGES = [
    Package(
        "Flet",
        "Python apps with Flutter UI",
        "Build iOS, Android, desktop and web apps in Python.",
        ft.Icons.ROCKET_LAUNCH_ROUNDED,
        ft.Colors.PINK_500,
    ),
    Package(
        "Flask",
        "Micro web framework",
        "A small core for web apps, with extensions for the rest.",
        ft.Icons.SCIENCE_ROUNDED,
        ft.Colors.GREY_700,
    ),
    Package(
        "FastAPI",
        "Async web APIs",
        "Typed web APIs with interactive docs made for you.",
        ft.Icons.BOLT_ROUNDED,
        ft.Colors.TEAL_600,
    ),
    Package(
        "pytest",
        "Testing made simple",
        "Plain assert statements and fixtures for tests of any size.",
        ft.Icons.CHECK_CIRCLE_ROUNDED,
        ft.Colors.GREEN_600,
    ),
    Package(
        "Pydantic",
        "Data validation",
        "Turns type hints into validation, parsing and settings.",
        ft.Icons.VERIFIED_ROUNDED,
        ft.Colors.RED_400,
    ),
    Package(
        "pandas",
        "Data frames",
        "Load, clean, join and summarize tables of data.",
        ft.Icons.TABLE_CHART_ROUNDED,
        ft.Colors.PURPLE_500,
    ),
    Package(
        "NumPy",
        "Arrays and math",
        "Fast n-dimensional arrays, the base of scientific Python.",
        ft.Icons.FUNCTIONS_ROUNDED,
        ft.Colors.CYAN_700,
    ),
    Package(
        "Django",
        "Batteries included",
        "A full web framework: ORM, admin, auth and templates.",
        ft.Icons.WEB_ROUNDED,
        ft.Colors.GREEN_800,
    ),
    Package(
        "Jupyter",
        "Notebooks",
        "Mix code, results, charts and notes in one document.",
        ft.Icons.BOOK_ROUNDED,
        ft.Colors.ORANGE_700,
    ),
    Package(
        "Requests",
        "HTTP for humans",
        "Send HTTP requests in one readable line.",
        ft.Icons.PUBLIC_ROUNDED,
        ft.Colors.BLUE_600,
    ),
    Package(
        "Polars",
        "Fast data frames",
        "Lazy, multi-threaded data frames written in Rust.",
        ft.Icons.SPEED_ROUNDED,
        ft.Colors.AMBER_800,
    ),
    Package(
        "Matplotlib",
        "Plots and charts",
        "Line, bar, scatter and many more plots, saved as images.",
        ft.Icons.SHOW_CHART_ROUNDED,
        ft.Colors.DEEP_ORANGE_500,
    ),
    Package(
        "Scrapy",
        "Web crawling",
        "Crawl websites and pull structured data out of pages.",
        ft.Icons.TRAVEL_EXPLORE_ROUNDED,
        ft.Colors.LIGHT_GREEN_800,
    ),
    Package(
        "PyYAML",
        "YAML parser",
        "Read and write YAML files as Python dicts and lists.",
        ft.Icons.DESCRIPTION_ROUNDED,
        ft.Colors.BLUE_GREY_600,
    ),
]


def find(query: str) -> list[Package]:
    """The packages whose name contains the query, ignoring case."""
    query = query.strip().lower()
    return [package for package in PACKAGES if query in package.name.lower()]


def highlighted(name: str, query: str) -> ft.Text:
    """The name with the part that matches the query in bold."""
    start = name.lower().find(query.lower()) if query else -1
    if start < 0:
        return ft.Text(name, size=17, weight=ft.FontWeight.W_500)
    end = start + len(query)
    bold = ft.TextStyle(weight=ft.FontWeight.W_800, color=ACCENT)
    return ft.Text(
        size=17,
        weight=ft.FontWeight.W_500,
        spans=[
            ft.TextSpan(name[:start]),
            ft.TextSpan(name[start:end], bold),
            ft.TextSpan(name[end:]),
        ],
    )


def package_icon(package: Package) -> ft.Container:
    """The package's icon on a soft square of its color."""
    return ft.Container(
        width=40,
        height=40,
        border_radius=12,
        bgcolor=ft.Colors.with_opacity(0.12, package.color),
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(package.icon, color=package.color),
    )


def suggestion(
    package: Package, query: str, on_pick: ft.ControlEventHandler[ft.ListTile]
) -> ft.ListTile:
    """One suggestion in the search view, with the typed part highlighted."""
    return ft.ListTile(
        data=package,
        on_click=on_pick,
        leading=package_icon(package),
        title=highlighted(package.name, query),
        subtitle=ft.Text(package.about, size=15, color=MUTED),
    )


def recent_tile(
    package: Package,
    on_pick: ft.ControlEventHandler[ft.ListTile],
    on_remove: ft.ControlEventHandler[ft.IconButton],
) -> ft.ListTile:
    """A recent pick in the search view, with a button that forgets it."""
    return ft.ListTile(
        data=package,
        on_click=on_pick,
        leading=ft.Icon(ft.Icons.HISTORY_ROUNDED, color=MUTED),
        title=ft.Text(package.name, size=17, weight=ft.FontWeight.W_500),
        trailing=ft.IconButton(
            ft.Icons.CLOSE_ROUNDED,
            icon_color=MUTED,
            tooltip="Remove",
            data=package,
            on_click=on_remove,
        ),
    )


def section_title(text: str, action: ft.Control | None = None) -> ft.Container:
    """A small gray heading inside the search view, with an optional button on the right."""
    return ft.Container(
        height=40,
        padding=ft.Padding.only(left=16, right=8),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[ft.Text(text, size=14, weight=ft.FontWeight.W_600, color=MUTED)]
            + ([action] if action else []),
        ),
    )


def no_match(query: str) -> ft.Container:
    """What the search view shows when nothing matches."""
    return ft.Container(
        padding=24,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=40, color=ft.Colors.GREY_400),
                ft.Text(f'No package matches "{query}"', size=16, color=MUTED),
            ],
        ),
    )


def detail_card(
    package: Package,
    on_close: ft.ControlEventHandler[ft.IconButton],
    on_copy: ft.ControlEventHandler[ft.IconButton],
) -> ft.Container:
    """The card of a picked package: what it is, how to install it, a link to PyPI."""
    white = ft.Colors.WHITE
    return ft.Container(
        alignment=ft.Alignment.TOP_LEFT,  # fills the width
        border_radius=24,
        padding=20,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[package.color, ft.Colors.DEEP_PURPLE_500],
        ),
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Icon(package.icon, color=white, size=36),
                        ft.IconButton(
                            ft.Icons.CLOSE_ROUNDED,
                            icon_color=white,
                            tooltip="Close",
                            on_click=on_close,
                        ),
                    ],
                ),
                ft.Text(package.name, size=30, weight=ft.FontWeight.W_800, color=white),
                ft.Text(package.blurb, size=17, color=white),
                ft.Container(
                    margin=ft.Margin.only(top=6),
                    padding=ft.Padding.only(left=14, right=4),
                    border_radius=12,
                    bgcolor=ft.Colors.with_opacity(0.18, white),
                    content=ft.Row(
                        controls=[
                            ft.Text(
                                package.install,
                                size=16,
                                font_family="monospace",
                                color=white,
                                expand=True,
                            ),
                            ft.IconButton(
                                ft.Icons.CONTENT_COPY_ROUNDED,
                                icon_color=white,
                                tooltip="Copy",
                                data=package.install,
                                on_click=on_copy,
                                # The client copies inside the tap: browsers allow it only then.
                                action=ft.CopyToClipboard(package.install),
                            ),
                        ]
                    ),
                ),
                ft.TextButton(
                    "Open on PyPI",
                    icon=ft.Icons.OPEN_IN_NEW_ROUNDED,
                    style=ft.ButtonStyle(color=white, icon_color=white),
                    action=ft.OpenUrl(package.url, target=ft.UrlTarget.BLANK),
                ),
            ],
        ),
    )


def hint_card(has_keyboard: bool) -> ft.Container:
    """What shows where the card goes before anything is picked."""
    return ft.Container(
        alignment=ft.Alignment.TOP_CENTER,  # fills the width
        border_radius=24,
        padding=24,
        bgcolor=ft.Colors.GREY_50,
        content=ft.Column(
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.MANAGE_SEARCH_ROUNDED, size=48, color=ft.Colors.INDIGO_200),
                ft.Text(
                    "Search, then pick a package to see it here.",
                    size=16,
                    color=MUTED,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text("Press / to start searching.", size=14, color=MUTED, visible=has_keyboard),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "Discover"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.INDIGO)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 430, 860  # phone-shaped
    # A keyboard gets a "/" shortcut: on desktop, and in a browser on a computer.
    has_keyboard = page.platform not in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    recent: list[Package] = []  # newest first

    def show_suggestions(query: str):
        """Fill the search view: recent picks and every package when empty, else the matches."""
        query = query.strip()
        if query:
            matches = find(query)
            controls = [
                section_title(f'{len(matches)} of {len(PACKAGES)} match "{query}"')
                if matches
                else no_match(query)
            ]
            controls += [suggestion(package, query, handle_pick) for package in matches]
        else:
            controls = []
            if recent:
                clear = ft.TextButton("Clear", on_click=handle_clear_recent)
                controls.append(section_title("Recent", clear))
                controls += [recent_tile(package, handle_pick, handle_forget) for package in recent]
            controls.append(section_title(f"All {len(PACKAGES)} packages"))
            controls += [suggestion(package, "", handle_pick) for package in PACKAGES]
        search.controls = controls

    def show_recent():
        """Refresh both places that list recent picks: the search view and the chips."""
        show_suggestions(search.value)
        show_chips()

    def show_chips():
        """Show recent picks under the card, or a few popular packages before the first pick."""
        chips_title.value = "Recent" if recent else "Popular"
        chips.controls = [
            ft.Chip(
                label=package.name,
                leading=ft.Icon(package.icon, color=package.color),
                data=package,
                on_click=handle_pick,
                on_delete=handle_forget if recent else None,
            )
            for package in recent or PACKAGES[:6]
        ]

    async def pick(package: Package):
        """Close the view with the package in the bar, remember it and show its card."""
        if package in recent:
            recent.remove(package)
        recent.insert(0, package)
        del recent[MAX_RECENT:]
        search.value = package.name
        await search.close_view(package.name)
        show_recent()
        card.content = detail_card(package, handle_close_card, handle_copy)

    async def handle_pick(e: ft.Event[ft.ListTile] | ft.Event[ft.Chip]):
        await pick(e.control.data)

    def handle_change(e: ft.Event[ft.SearchBar]):
        show_suggestions(e.data)  # runs on every keystroke

    async def handle_submit(e: ft.Event[ft.SearchBar]):
        """Enter picks the first match."""
        if matches := find(e.data):
            await pick(matches[0])

    def clear_query():
        """Empty the search text and show recent picks and every package again."""
        search.value = ""
        show_suggestions("")

    async def handle_clear():
        """Empty the field; closing and reopening the view keeps the keyboard on it."""
        clear_query()
        search.update()
        await search.close_view("")
        await search.open_view()

    def handle_close_card():
        clear_query()
        card.content = hint_card(has_keyboard)

    def handle_copy(e: ft.Event[ft.IconButton]):
        page.show_dialog(ft.SnackBar(f"Copied: {e.control.data}", duration=2000))

    def handle_forget(e: ft.Event[ft.IconButton] | ft.Event[ft.Chip]):
        """Remove one recent pick, from the view or from the chips."""
        recent.remove(e.control.data)
        show_recent()

    def handle_clear_recent():
        recent.clear()
        show_recent()

    async def open_search():
        await search.open_view()  # does nothing when the view is already open

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.key == "/":
            await open_search()

    page.on_keyboard_event = handle_keyboard_event

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                padding=ft.Padding.only(left=18, right=18, top=12),
                content=ft.Column(
                    expand=True,
                    spacing=16,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.Column(
                            spacing=0,
                            controls=[
                                ft.Text("Discover", size=30, weight=ft.FontWeight.W_800),
                                ft.Text(f"{len(PACKAGES)} Python packages", size=15, color=MUTED),
                            ],
                        ),
                        search := ft.SearchBar(
                            bar_hint_text="Search packages",
                            view_hint_text="Type to filter",
                            bar_leading=ft.Icon(ft.Icons.SEARCH),
                            bar_bgcolor={ft.ControlState.DEFAULT: ft.Colors.GREY_100},
                            bar_elevation={ft.ControlState.DEFAULT: 0},
                            view_bgcolor=ft.Colors.WHITE,
                            view_header_text_style=ft.TextStyle(size=18),
                            # A button in the view's header that empties the field.
                            view_trailing=[
                                ft.IconButton(
                                    ft.Icons.CLOSE_ROUNDED, tooltip="Clear", on_click=handle_clear
                                )
                            ],
                            on_tap=open_search,  # a tap on the bar opens the view
                            on_change=handle_change,
                            on_submit=handle_submit,
                        ),
                        card := ft.AnimatedSwitcher(
                            content=hint_card(has_keyboard),
                            duration=400,
                            reverse_duration=200,
                            transition=ft.AnimatedSwitcherTransition.SCALE,
                            switch_in_curve=ft.AnimationCurve.EASE_OUT_BACK,
                        ),
                        chips_title := ft.Text(size=20, weight=ft.FontWeight.W_800),
                        chips := ft.Row(wrap=True, spacing=8, run_spacing=8),
                    ],
                ),
            ),
        )
    )
    show_suggestions("")
    show_chips()
    page.update()


if __name__ == "__main__":
    ft.run(main)

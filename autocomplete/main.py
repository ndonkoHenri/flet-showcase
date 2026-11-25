import math
from dataclasses import dataclass

import flet as ft

ACCENT = ft.Colors.INDIGO_700
MUTED = ft.Colors.GREY_600
CRUISE_KMH = 850  # a typical airliner's cruising speed, for the flight time


@dataclass(frozen=True)
class Airport:
    code: str
    city: str
    name: str
    country: str
    lat: float
    lon: float

    @property
    def label(self) -> str:
        """What the field shows: the city and its code."""
        return f"{self.city} ({self.code})"


AIRPORTS = [
    Airport("JFK", "New York", "John F. Kennedy International", "United States", 40.64, -73.78),
    Airport("LAX", "Los Angeles", "Los Angeles International", "United States", 33.94, -118.41),
    Airport("SFO", "San Francisco", "San Francisco International", "United States", 37.62, -122.38),
    Airport("ORD", "Chicago", "O'Hare International", "United States", 41.98, -87.90),
    Airport("YYZ", "Toronto", "Toronto Pearson International", "Canada", 43.68, -79.63),
    Airport("MEX", "Mexico City", "Mexico City International", "Mexico", 19.44, -99.07),
    Airport("EZE", "Buenos Aires", "Ministro Pistarini International", "Argentina", -34.82, -58.54),
    Airport("LHR", "London", "Heathrow Airport", "United Kingdom", 51.47, -0.45),
    Airport("CDG", "Paris", "Charles de Gaulle Airport", "France", 49.01, 2.55),
    Airport("AMS", "Amsterdam", "Schiphol Airport", "Netherlands", 52.31, 4.76),
    Airport("FRA", "Frankfurt", "Frankfurt Airport", "Germany", 50.04, 8.56),
    Airport("MAD", "Madrid", "Madrid-Barajas Airport", "Spain", 40.49, -3.57),
    Airport("FCO", "Rome", "Fiumicino Airport", "Italy", 41.80, 12.25),
    Airport("IST", "Istanbul", "Istanbul Airport", "Turkey", 41.26, 28.74),
    Airport("CAI", "Cairo", "Cairo International", "Egypt", 30.12, 31.41),
    Airport("LOS", "Lagos", "Murtala Muhammed International", "Nigeria", 6.58, 3.32),
    Airport("DLA", "Douala", "Douala International", "Cameroon", 4.01, 9.72),
    Airport("NBO", "Nairobi", "Jomo Kenyatta International", "Kenya", -1.32, 36.93),
    Airport("JNB", "Johannesburg", "O. R. Tambo International", "South Africa", -26.14, 28.24),
    Airport("CPT", "Cape Town", "Cape Town International", "South Africa", -33.97, 18.60),
    Airport("DXB", "Dubai", "Dubai International", "United Arab Emirates", 25.25, 55.36),
    Airport("DEL", "Delhi", "Indira Gandhi International", "India", 28.56, 77.10),
    Airport("BOM", "Mumbai", "Chhatrapati Shivaji Maharaj International", "India", 19.09, 72.87),
    Airport("SIN", "Singapore", "Changi Airport", "Singapore", 1.36, 103.99),
    Airport("HKG", "Hong Kong", "Hong Kong International", "Hong Kong", 22.31, 113.91),
    Airport("ICN", "Seoul", "Incheon International", "South Korea", 37.46, 126.44),
    Airport("HND", "Tokyo", "Haneda Airport", "Japan", 35.55, 139.78),
    Airport("NRT", "Tokyo", "Narita International", "Japan", 35.77, 140.39),
    Airport("SYD", "Sydney", "Kingsford Smith Airport", "Australia", -33.95, 151.18),
    Airport("AKL", "Auckland", "Auckland Airport", "New Zealand", -37.01, 174.79),
]

# The key is what the typed text is matched against, the value is what the list shows:
# "tokyo", "hnd", "haneda" and "japan" all find Tokyo (HND).
AIRPORT_SUGGESTIONS = [
    ft.AutoCompleteSuggestion(key=f"{a.code} {a.city} {a.name} {a.country}", value=a.label)
    for a in AIRPORTS
]

LANGUAGES = {
    "Python": "Data, AI and scripts",
    "JavaScript": "Web pages",
    "TypeScript": "JavaScript with types",
    "Java": "Servers and Android",
    "C": "Systems and embedded",
    "C++": "Games and engines",
    "C#": ".NET and Unity games",
    "Go": "Cloud services",
    "Rust": "Fast and memory-safe code",
    "Swift": "Apple apps",
    "Kotlin": "Android apps",
    "Scala": "Big data with Spark",
    "Ruby": "Web apps with Rails",
    "PHP": "Websites",
    "Dart": "Flutter apps",
    "Lua": "Game scripting",
    "Perl": "Text processing",
    "R": "Statistics",
    "Julia": "Scientific computing",
    "Haskell": "Pure functional code",
    "Elixir": "Fault-tolerant services",
    "Clojure": "A Lisp on the JVM",
    "Erlang": "Telecom systems",
    "Zig": "Low-level systems",
    "Nim": "Fast code that reads like Python",
    "OCaml": "Compilers and tools",
    "F#": "Functional .NET",
    "Objective-C": "Older Apple apps",
    "Scheme": "Teaching and research",
    "SQL": "Database queries",
}
LANGUAGE_SUGGESTIONS = [ft.AutoCompleteSuggestion(key=name, value=name) for name in LANGUAGES]


def count_matches(suggestions: list[ft.AutoCompleteSuggestion], text: str) -> int:
    """How many suggestions the list shows for this text: keys that contain it, ignoring case."""
    return sum(text.lower() in s.key.lower() for s in suggestions)


def distance_km(a: Airport, b: Airport) -> float:
    """The great-circle distance between two airports (haversine formula)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a.lat, a.lon, b.lat, b.lon))
    h = math.sin((lat2 - lat1) / 2) ** 2
    h += math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def flight_time(km: float) -> str:
    """A rough nonstop flight time, to the quarter hour: cruising plus half an hour."""
    quarters = round((km / CRUISE_KMH + 0.5) * 4)
    hours, minutes = divmod(quarters * 15, 60)
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"


def labeled(
    text: str, icon: ft.IconData, field: ft.AutoComplete, extra: ft.Control | None = None
) -> ft.Column:
    """A field under a small label (AutoComplete has none), with an optional extra beside it."""
    label = ft.Row(
        spacing=6,
        controls=[
            ft.Icon(icon, size=18, color=ACCENT),
            ft.Text(text, size=14, weight=ft.FontWeight.W_600, color=ACCENT),
        ],
    )
    if extra:
        label.controls.append(extra)
    return ft.Column(spacing=0, controls=[label, field])


def airport_side(airport: Airport | None, placeholder: str) -> ft.Column:
    """One end of the route card: the code in big letters, the city and the airport."""
    white = ft.Colors.WHITE
    return ft.Column(
        spacing=2,
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Text(
                airport.code if airport else "---", size=34, weight=ft.FontWeight.W_800, color=white
            ),
            ft.Text(
                airport.city if airport else placeholder,
                size=16,
                weight=ft.FontWeight.W_600,
                color=white,
            ),
            ft.Text(
                airport.name if airport else "",
                size=12,
                color=ft.Colors.with_opacity(0.8, white),
                text_align=ft.TextAlign.CENTER,
                max_lines=2,
            ),
        ],
    )


def route_card(origin: Airport | None, destination: Airport | None) -> ft.Column:
    """The route card's content: both airports, then the distance and flight time once both are picked."""
    if origin and destination and origin != destination:
        km = distance_km(origin, destination)
        middle, status = f"{km:,.0f} km", f"Nonstop, about {flight_time(km)}"
    else:
        middle = ""
        if not origin:
            status = "Pick where you fly from."
        elif not destination:
            status = "Now pick where you fly to."
        else:
            status = "Pick two different airports."
    white = ft.Colors.WHITE
    return ft.Column(
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    airport_side(origin, "From"),
                    ft.Column(
                        spacing=4,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(ft.Icons.FLIGHT, color=white, size=30, rotate=math.pi / 2),
                            ft.Text(middle, size=13, weight=ft.FontWeight.W_600, color=white),
                        ],
                    ),
                    airport_side(destination, "To"),
                ],
            ),
            ft.Text(status, size=15, color=white),
        ],
    )


def main(page: ft.Page):
    page.title = "Trip planner"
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

    # Each field keeps its picked suggestion in its `data`: None until one is picked from the list.

    def show_route():
        """Redraw the route card from the airports picked in both fields."""
        route.content = route_card(from_field.data, to_field.data)
        page.update()

    def handle_airport_select(e: ft.AutoCompleteSelectEvent):
        e.control.data = AIRPORTS[e.index]  # the index in `suggestions`, which follow AIRPORTS
        show_route()

    def handle_airport_change(e: ft.Event[ft.AutoComplete]):
        """Typing after a pick forgets it: only a suggestion picked from the list counts."""
        if e.control.data and e.control.value != e.control.data.label:
            e.control.data = None
            show_route()

    def swap():
        """Swap the two airports, in the fields and on the card."""
        from_field.value, to_field.value = to_field.value, from_field.value
        from_field.data, to_field.data = to_field.data, from_field.data
        show_route()

    def show_language():
        """Show the match count and the picked language (the field's data), or the hints."""
        name, text = language_field.data, language_field.value
        if name:
            count.value = "Picked"
        elif text:
            found = count_matches(LANGUAGE_SUGGESTIONS, text)
            count.value = f"{found} match{'' if found == 1 else 'es'}"
        else:
            count.value = f"{len(LANGUAGES)} languages"
        picked_icon.icon = ft.Icons.CHECK_CIRCLE if name else ft.Icons.TOUCH_APP_OUTLINED
        picked_icon.color = ft.Colors.GREEN if name else ft.Colors.GREY_500
        picked.value = f"You picked {name}" if name else "Nothing picked yet"
        picked_use.value = LANGUAGES[name] if name else "Type a letter or two in the field above."
        page.update()

    def handle_language_select(e: ft.AutoCompleteSelectEvent):
        e.control.data = e.selection.value  # "Rust": the suggestion's value
        show_language()

    def handle_language_change(e: ft.Event[ft.AutoComplete]):
        """Count the matches as you type; typing after a pick forgets it."""
        if e.control.data and e.control.value != e.control.data:
            e.control.data = None
        show_language()

    def start_over():
        """Empty every field and both cards."""
        for field in (from_field, to_field, language_field):
            field.value = ""
            field.data = None
        show_language()
        show_route()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                padding=ft.Padding.only(left=20, right=20, top=12),
                content=ft.Column(
                    expand=True,
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text("Plan a trip", size=30, weight=ft.FontWeight.W_800),
                                ft.Text(
                                    "Type a few letters, then pick a suggestion.",
                                    size=15,
                                    color=MUTED,
                                ),
                            ],
                        ),
                        ft.Row(
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=10,
                                    controls=[
                                        labeled(
                                            "From",
                                            ft.Icons.FLIGHT_TAKEOFF,
                                            from_field := ft.AutoComplete(
                                                suggestions=AIRPORT_SUGGESTIONS,
                                                on_select=handle_airport_select,
                                                on_change=handle_airport_change,
                                            ),
                                        ),
                                        labeled(
                                            "To",
                                            ft.Icons.FLIGHT_LAND,
                                            to_field := ft.AutoComplete(
                                                suggestions=AIRPORT_SUGGESTIONS,
                                                on_select=handle_airport_select,
                                                on_change=handle_airport_change,
                                            ),
                                        ),
                                    ],
                                ),
                                ft.IconButton(
                                    ft.Icons.SWAP_VERT,
                                    icon_color=ACCENT,
                                    tooltip="Swap",
                                    on_click=swap,
                                ),
                            ]
                        ),
                        labeled(
                            "Favorite language",
                            ft.Icons.CODE,
                            language_field := ft.AutoComplete(
                                suggestions=LANGUAGE_SUGGESTIONS,
                                on_select=handle_language_select,
                                on_change=handle_language_change,
                            ),
                            ft.Container(
                                margin=ft.Margin.only(left=4),
                                padding=ft.Padding.symmetric(horizontal=10, vertical=2),
                                border_radius=12,
                                bgcolor=ft.Colors.INDIGO_50,
                                content=(
                                    count := ft.Text(
                                        size=13, weight=ft.FontWeight.W_700, color=ACCENT
                                    )
                                ),
                            ),
                        ),
                        route := ft.Container(
                            padding=18,
                            border_radius=20,
                            gradient=ft.LinearGradient(
                                begin=ft.Alignment.TOP_LEFT,
                                end=ft.Alignment.BOTTOM_RIGHT,
                                colors=[ft.Colors.INDIGO_600, ft.Colors.DEEP_PURPLE_400],
                            ),
                        ),
                        ft.Container(
                            padding=18,
                            border_radius=20,
                            bgcolor=ft.Colors.GREY_100,
                            content=ft.Row(
                                spacing=14,
                                controls=[
                                    picked_icon := ft.Icon(ft.Icons.TOUCH_APP_OUTLINED, size=30),
                                    ft.Column(
                                        spacing=2,
                                        expand=True,
                                        controls=[
                                            picked := ft.Text(size=20, weight=ft.FontWeight.W_700),
                                            picked_use := ft.Text(size=15, color=MUTED),
                                        ],
                                    ),
                                ],
                            ),
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                ft.TextButton(
                                    "Start over", icon=ft.Icons.RESTART_ALT, on_click=start_over
                                )
                            ],
                        ),
                    ],
                ),
            ),
        )
    )
    show_language()
    show_route()


if __name__ == "__main__":
    ft.run(main)

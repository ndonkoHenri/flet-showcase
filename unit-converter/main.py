import math

import flet as ft

# How many meters, kilograms, meters per second or seconds one unit is.
# To convert, multiply by the "from" factor and divide by the "to" factor.
# The first two units of a category are the pair it starts with.
UNITS = {
    "Length": {
        "Kilometers": 1000,
        "Miles": 1609.344,
        "Meters": 1,
        "Centimeters": 0.01,
        "Millimeters": 0.001,
        "Yards": 0.9144,
        "Feet": 0.3048,
        "Inches": 0.0254,
    },
    "Weight": {
        "Kilograms": 1,
        "Pounds": 0.45359237,
        "Grams": 0.001,
        "Ounces": 0.028349523125,
        "Stones": 6.35029318,
        "Metric tons": 1000,
    },
    "Speed": {"km/h": 1 / 3.6, "mph": 0.44704, "m/s": 1, "Knots": 1852 / 3600},
    "Time": {"Hours": 3600, "Minutes": 60, "Seconds": 1, "Days": 86400, "Weeks": 604800},
}
# Temperatures don't share the same zero, so a factor isn't enough:
# each unit has a function to Celsius and one back from Celsius.
TEMPERATURES = {
    "Celsius": (lambda c: c, lambda c: c),
    "Fahrenheit": (lambda f: (f - 32) * 5 / 9, lambda c: c * 9 / 5 + 32),
    "Kelvin": (lambda k: k - 273.15, lambda c: c + 273.15),
}
CATEGORIES = {  # the category chips, in this order, with their icons
    "Length": ft.Icons.STRAIGHTEN_ROUNDED,
    "Weight": ft.Icons.SCALE_ROUNDED,
    "Temperature": ft.Icons.THERMOSTAT_ROUNDED,
    "Speed": ft.Icons.SPEED_ROUNDED,
    "Time": ft.Icons.SCHEDULE_ROUNDED,
}
COMMON_AMOUNTS = [1, 5, 10, 25, 100]  # the rows of the table of common conversions
COMMON_TEMPERATURES = [-40, 0, 20, 37, 100]
START_AMOUNT = "5"


def unit_names(category: str) -> list[str]:
    """The units of a category, in menu order."""
    return list(TEMPERATURES if category == "Temperature" else UNITS[category])


def convert(amount: float, category: str, source: str, target: str) -> float:
    """Convert an amount from one unit to another unit of the same category."""
    if category == "Temperature":
        to_celsius = TEMPERATURES[source][0]
        from_celsius = TEMPERATURES[target][1]
        return from_celsius(to_celsius(amount))
    factors = UNITS[category]
    return amount * factors[source] / factors[target]


def to_number(text: str) -> float | None:
    """The amount field's text as a number (a decimal comma works too), or None while it isn't one."""
    try:
        return float(text.replace(",", "."))
    except ValueError:  # empty, or only "-" or "." so far
        return None


def format_number(value: float) -> str:
    """Up to 4 decimals with thousands separators; tiny numbers in scientific notation."""
    if value != 0 and abs(value) < 0.001:
        return f"{value:.3e}"
    text = f"{value:,.4f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def category_chip(name: str, on_select: ft.ControlEventHandler[ft.Chip]) -> ft.Chip:
    """A chip that switches to one category of units."""
    return ft.Chip(
        label=name,
        leading=ft.Icon(CATEGORIES[name], size=18),
        data=name,
        show_checkmark=False,
        on_select=on_select,
    )


def unit_menu(label: str, on_select: ft.ControlEventHandler[ft.Dropdown]) -> ft.Dropdown:
    """A menu of units; the app fills its options for the chosen category."""
    return ft.Dropdown(
        label=label,
        expand=True,  # as wide as its row
        menu_height=320,
        enable_search=False,
        border_radius=14,
        on_select=on_select,
    )


def table_row(
    amount: float, result: float, current: bool, on_select: ft.ControlEventHandler[ft.DataRow]
) -> ft.DataRow:
    """One line of the common conversions; the one matching the typed amount is highlighted."""
    return ft.DataRow(
        data=amount,
        selected=current,
        on_select_change=on_select,
        cells=[
            ft.DataCell(ft.Text(format_number(amount))),
            ft.DataCell(ft.Text(format_number(result), weight=ft.FontWeight.W_600)),
        ],
    )


async def main(page: ft.Page):
    page.title = "Unit converter"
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
        page.window.width, page.window.height = 420, 860  # phone-shaped

    def current_category() -> str:
        """The category whose chip is selected."""
        return next(chip.data for chip in chips.controls if chip.selected)

    def show_result():
        """Convert the typed amount, and refresh the result and the table."""
        category = current_category()
        source, target = from_menu.value, to_menu.value
        amount = to_number(amount_field.value)

        if amount is None:
            source_line.value = f"Type an amount of {source}"
            result.value = "–"
        else:
            source_line.value = f"{format_number(amount)} {source} ="
            result.value = format_number(convert(amount, category, source, target))
        target_line.value = target

        common = COMMON_TEMPERATURES if category == "Temperature" else COMMON_AMOUNTS
        table.columns = [ft.DataColumn(ft.Text(source)), ft.DataColumn(ft.Text(target))]
        table.rows = [
            table_row(
                value, convert(value, category, source, target), value == amount, handle_row_select
            )
            for value in common
        ]
        page.update()

    def show_category(name: str):
        """Select a category's chip, fill both menus with its units and convert."""
        for chip in chips.controls:
            chip.selected = chip.data == name
        units = unit_names(name)
        for menu in (from_menu, to_menu):
            menu.options = [ft.DropdownOption(key=unit) for unit in units]
        from_menu.value, to_menu.value = units[0], units[1]
        show_result()

    def handle_category_select(e: ft.Event[ft.Chip]):
        show_category(e.control.data)

    def handle_swap(e: ft.Event[ft.IconButton]):
        from_menu.value, to_menu.value = to_menu.value, from_menu.value
        e.control.rotate += math.pi  # a half turn, animated by animate_rotation
        show_result()

    def handle_row_select(e: ft.Event[ft.DataRow]):
        amount_field.value = str(e.control.data)
        show_result()

    def handle_clear(e: ft.Event[ft.IconButton]):
        amount_field.value = ""
        show_result()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                padding=ft.Padding.only(left=20, right=20, top=10, bottom=16),
                content=ft.Column(
                    expand=True,
                    spacing=14,
                    scroll=ft.ScrollMode.AUTO,  # room for the phone keyboard, and short windows
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Text("Unit converter", size=30, weight=ft.FontWeight.W_800),
                        chips := ft.Row(
                            wrap=True,
                            spacing=8,
                            run_spacing=8,
                            controls=[
                                category_chip(name, handle_category_select) for name in CATEGORIES
                            ],
                        ),
                        amount_field := ft.TextField(
                            label="Amount",
                            value=START_AMOUNT,
                            text_size=22,
                            border_radius=14,
                            # An optional minus, up to 9 digits, then a decimal point or comma
                            # and up to 6 more. The field keeps its old text when an edit doesn't.
                            input_filter=ft.InputFilter(regex_string=r"^-?\d{0,9}([.,]\d{0,6})?$"),
                            # NUMBER is digits only on an iPhone (no minus or decimal key), so it
                            # gets the full keyboard there; other phones show their number pad.
                            keyboard_type=ft.KeyboardType.TEXT
                            if page.platform == ft.PagePlatform.IOS
                            else ft.KeyboardType.NUMBER,
                            suffix=ft.IconButton(
                                ft.Icons.CLEAR_ROUNDED, tooltip="Clear", on_click=handle_clear
                            ),
                            on_change=show_result,
                        ),
                        ft.Row(
                            spacing=4,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=12,
                                    controls=[
                                        ft.Row([from_menu := unit_menu("From", show_result)]),
                                        ft.Row([to_menu := unit_menu("To", show_result)]),
                                    ],
                                ),
                                ft.IconButton(
                                    ft.Icons.SWAP_VERT_ROUNDED,
                                    tooltip="Swap units",
                                    icon_size=28,
                                    rotate=0,
                                    animate_rotation=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
                                    on_click=handle_swap,
                                ),
                            ],
                        ),
                        ft.Container(
                            border_radius=24,
                            padding=20,
                            gradient=ft.LinearGradient(
                                begin=ft.Alignment.TOP_LEFT,
                                end=ft.Alignment.BOTTOM_RIGHT,
                                colors=[ft.Colors.INDIGO_400, ft.Colors.INDIGO_700],
                            ),
                            content=ft.Column(
                                spacing=2,
                                controls=[
                                    source_line := ft.Text(size=16, color=ft.Colors.INDIGO_100),
                                    result := ft.Text(
                                        size=40, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE
                                    ),
                                    target_line := ft.Text(size=18, color=ft.Colors.WHITE),
                                ],
                            ),
                        ),
                        ft.Text("Common conversions", size=18, weight=ft.FontWeight.W_700),
                        table := ft.DataTable(
                            columns=[ft.DataColumn(ft.Text("From")), ft.DataColumn(ft.Text("To"))],
                            heading_row_height=44,
                            data_row_min_height=40,
                            data_row_max_height=40,
                            border_radius=14,
                            border=ft.Border.all(1, ft.Colors.INDIGO_100),
                            heading_row_color=ft.Colors.INDIGO_50,
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,  # round the heading too
                        ),
                    ],
                ),
            ),
        )
    )
    show_category("Length")


if __name__ == "__main__":
    ft.run(main)

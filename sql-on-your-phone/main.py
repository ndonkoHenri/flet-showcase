import asyncio
import functools
import io
import re
import time
from pathlib import Path

import flet as ft
import numpy as np
import polars as pl

ROWS = 1_000_000  # made-up sales in the sample table
SHOW_ROWS = 100  # the results table shows at most this many rows
CITIES = {"Tokyo": 0.26, "Lagos": 0.21, "Paris": 0.17, "Lima": 0.14, "Pune": 0.12, "Oslo": 0.10}
PRODUCTS = {"Coffee": 0.30, "Tea": 0.22, "Juice": 0.18, "Cocoa": 0.15, "Water": 0.15}

EXAMPLES = {  # chip label: SQL, all over the sample table "sales"
    "By city": "SELECT city, SUM(amount) AS total FROM sales\nGROUP BY city ORDER BY total DESC",
    "Top products": (
        "SELECT product, COUNT(*) AS sold, SUM(amount) AS total\n"
        "FROM sales GROUP BY product\nORDER BY total DESC LIMIT 3"
    ),
    # polars SQL can't GROUP BY an expression's alias, so the month is picked out in a CTE first.
    "By month": (
        "WITH s AS (SELECT EXTRACT(MONTH FROM day) AS month, amount FROM sales)\n"
        "SELECT month, SUM(amount) AS total FROM s\nGROUP BY month ORDER BY month"
    ),
    "Biggest sales": "SELECT * FROM sales\nWHERE amount > 26.5\nORDER BY amount DESC LIMIT 20",
    "Coffee in Tokyo": (
        "SELECT COUNT(*) AS sold, AVG(amount) AS average\n"
        "FROM sales WHERE city = 'Tokyo' AND product = 'Coffee'"
    ),
}

INK, MUTED, LINE, CARD = "#0F172A", "#64748B", "#E2E8F0", "#F8FAFC"
ACCENT, ACCENT_DARK, ACCENT_SOFT = "#0EA5E9", "#0369A1", "#E0F2FE"
ERROR, ERROR_SOFT = "#B91C1C", "#FEF2F2"
MONO = ft.TextStyle(font_family="monospace", font_family_fallback=["Menlo", "Courier"])


def pick(rng: np.random.Generator, shares: dict[str, float]) -> pl.Series:
    """ROWS names drawn with the given shares (a weighted pick per row)."""
    bounds = np.cumsum(list(shares.values()))
    index = np.searchsorted(bounds, rng.random(ROWS) * bounds[-1])
    return pl.Series(list(shares)).gather(index)


@functools.cache  # built once, then shared by every session (nobody changes it)
def sample_sales() -> pl.DataFrame:
    """ROWS made-up sales in 2025, the same on every run (fixed seed)."""
    rng = np.random.default_rng(2025)
    days = rng.integers(0, 365, ROWS)
    season = 1 + 0.35 * np.cos(2 * np.pi * (days - 15) / 365)  # more sales in winter
    return pl.DataFrame(
        {
            "day": np.datetime64("2025-01-01") + days.astype("timedelta64[D]"),
            "city": pick(rng, CITIES),
            "product": pick(rng, PRODUCTS),
            "amount": np.round((2 + 18 * rng.random(ROWS)) * season, 2),
        }
    )


def run_sql(db: pl.SQLContext, sql: str) -> tuple[pl.DataFrame, float]:
    """Run one SQL query with polars: (the answer as a DataFrame, milliseconds)."""
    start = time.perf_counter()
    result = db.execute(sql, eager=True)
    return result, (time.perf_counter() - start) * 1000


def read_csv(data: bytes) -> pl.DataFrame:
    """A CSV file's bytes as a DataFrame, with date columns recognized."""
    return pl.read_csv(io.BytesIO(data), try_parse_dates=True, infer_schema_length=10_000)


def table_name(file_name: str) -> str:
    """A SQL-friendly table name from a file name: "My Data (2).csv" gives "my_data_2"."""
    name = re.sub(r"[^a-z0-9_]+", "_", Path(file_name).stem.lower()).strip("_")
    return name if name and not name[0].isdigit() and name != "sales" else f"my_{name or 'csv'}"


def show_value(value: object) -> str:
    """A cell's text: floats with two decimals, None as "null"."""
    if value is None:
        return "null"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def results_table(result: pl.DataFrame) -> ft.DataTable:
    """The first SHOW_ROWS rows of a query's answer, numbers aligned right."""
    return ft.DataTable(
        heading_row_height=34,
        data_row_min_height=30,
        data_row_max_height=30,
        column_spacing=28,
        horizontal_margin=8,
        divider_thickness=0.6,
        heading_text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_700, color=MUTED),
        data_text_style=MONO.copy(size=13, color=INK),
        columns=[
            ft.DataColumn(ft.Text(name), numeric=dtype.is_numeric())
            for name, dtype in result.schema.items()
        ],
        rows=[
            ft.DataRow(cells=[ft.DataCell(ft.Text(show_value(value))) for value in row])
            for row in result.head(SHOW_ROWS).iter_rows()
        ],
    )


def error_box(err: Exception) -> ft.Container:
    """polars' own words for what went wrong, with the error's kind on top."""
    return ft.Container(
        border_radius=12,
        bgcolor=ERROR_SOFT,
        padding=12,
        content=ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Icon(ft.Icons.ERROR_OUTLINE_ROUNDED, color=ERROR),
                ft.Column(
                    expand=True,
                    spacing=4,
                    controls=[
                        ft.Text(type(err).__name__, weight=ft.FontWeight.W_700, color=ERROR),
                        # Plan errors add the query plan after a blank line: keep the first part.
                        ft.Text(str(err).split("\n\n")[0], style=MONO, size=13, color=INK),
                    ],
                ),
            ],
        ),
    )


def table_tile(
    name: str,
    table: pl.DataFrame,
    on_click: ft.ControlEventHandler[ft.Container],
    on_remove: ft.ControlEventHandler[ft.IconButton] | None,
) -> ft.Container:
    """One table: its name, row count and columns; a remove button for loaded files."""
    return ft.Container(
        data=name,
        on_click=on_click,
        border_radius=10,
        padding=ft.Padding.symmetric(vertical=4),
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.TABLE_CHART_OUTLINED, color=ACCENT_DARK, size=22),
                ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        ft.Text(
                            spans=[
                                ft.TextSpan(name, MONO.copy(weight=ft.FontWeight.W_700)),
                                ft.TextSpan(f"  {table.height:,} rows", ft.TextStyle(color=MUTED)),
                            ],
                            size=15,
                            color=INK,
                        ),
                        ft.Text(
                            ", ".join(table.columns),
                            style=MONO,
                            size=12,
                            color=ACCENT_DARK,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                ft.IconButton(
                    ft.Icons.CLOSE_ROUNDED,
                    data=name,
                    on_click=on_remove,
                    tooltip=f"Remove {name}",
                    icon_color=MUTED,
                    visible=on_remove is not None,
                ),
            ]
        ),
    )


async def main(page: ft.Page):
    page.title = "SQL on your phone"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    desktop = not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    )
    phone = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    if desktop:
        page.window.width, page.window.height = 480, 900  # phone-shaped

    db = pl.SQLContext()  # the tables SQL can see, by name
    tables: dict[str, pl.DataFrame] = {}  # the same tables, for their row counts and columns

    def show_tables():
        """List every table SQL can query; loaded files get a remove button."""
        table_list.controls = [
            table_tile(name, table, handle_open, None if name == "sales" else handle_remove)
            for name, table in tables.items()
        ]
        page.update()

    async def run():
        """Run the SQL in the query box and show the answer, or what went wrong."""
        if run_button.disabled:  # the sample table isn't ready yet, or a query is running
            return
        sql = query.value.strip()
        if not sql:
            status.value = "Type a query, or tap an example."
            results.controls = []
            page.update()
            return
        run_button.disabled = True
        page.update()
        try:
            result, ms = await asyncio.to_thread(run_sql, db, sql)
        except pl.exceptions.PolarsError as err:
            status.value = "The query didn't run"
            results.controls = [error_box(err)]
        else:
            rows = "row" if result.height == 1 else "rows"
            status.value = f"{result.height:,} {rows} in {ms:,.1f} ms"
            if result.height > SHOW_ROWS:
                status.value += f", first {SHOW_ROWS} shown"
            results.controls = [ft.Row(scroll=ft.ScrollMode.AUTO, controls=[results_table(result)])]
        finally:
            run_button.disabled = False
        page.update()
        if phone:
            await run_button.focus()  # hides the keyboard, so the answer shows

    async def clear():
        """Empty the query box and the answer, ready for your own SQL."""
        query.value = status.value = ""
        results.controls = []
        page.update()
        await query.focus()

    async def run_this(sql: str):
        """Put `sql` in the query box and run it."""
        if not run_button.disabled:
            query.value = sql
            await run()

    async def handle_example(e: ft.Event[ft.Chip]):
        await run_this(EXAMPLES[e.control.data])

    async def handle_open(e: ft.Event[ft.Container]):
        await run_this(f"SELECT * FROM {e.control.data} LIMIT 20")

    def handle_remove(e: ft.Event[ft.IconButton]):
        db.unregister(e.control.data)
        del tables[e.control.data]
        show_tables()

    async def handle_result(e: ft.FilePickerResultEvent):
        if not e.files:  # canceled
            return
        file = e.files[0]
        try:
            table = await asyncio.to_thread(read_csv, file.bytes)
        except (pl.exceptions.PolarsError, ValueError) as err:
            status.value = f"Couldn't read {file.name}"
            results.controls = [error_box(err)]
            page.update()
            return
        name = table_name(file.name)
        tables[name] = table
        db.register(name, table)  # a second file with the same name replaces the first
        show_tables()
        await run_this(f"SELECT * FROM {name} LIMIT 20")

    # Opened by the app itself during the tap: a browser opens a file dialog only while it
    # handles the user's click.
    file_picker = ft.FilePicker(on_result=handle_result)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                max_width=480,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                padding=ft.Padding.only(left=16, right=16, top=6, bottom=10),
                content=ft.Column(
                    spacing=10,
                    scroll=ft.ScrollMode.AUTO,  # room for the phone keyboard and long answers
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            spacing=12,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=0,
                                    controls=[
                                        ft.Text(
                                            "SQL on your phone",
                                            size=26,
                                            weight=ft.FontWeight.W_800,
                                            color=INK,
                                        ),
                                        ft.Text("polars SQL · made-up sales", size=14, color=MUTED),
                                    ],
                                ),
                                ft.Container(
                                    width=44,
                                    height=44,
                                    border_radius=12,
                                    bgcolor=ACCENT_SOFT,
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Icon(ft.Icons.STORAGE_ROUNDED, color=ACCENT_DARK),
                                ),
                            ],
                        ),
                        ft.Container(
                            border_radius=16,
                            bgcolor=CARD,
                            border=ft.Border.all(1, LINE),
                            padding=ft.Padding.only(left=12, right=4, top=2, bottom=8),
                            content=ft.Column(
                                spacing=0,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            ft.Text(
                                                "Tables",
                                                size=16,
                                                weight=ft.FontWeight.W_800,
                                                color=INK,
                                            ),
                                            ft.TextButton(
                                                "Add a CSV",
                                                icon=ft.Icons.UPLOAD_FILE_ROUNDED,
                                                action=ft.PickFiles(
                                                    file_picker,
                                                    dialog_title="Pick a CSV file",
                                                    file_type=ft.FilePickerFileType.CUSTOM,
                                                    allowed_extensions=["csv"],
                                                    with_data=True,  # the bytes, on every platform
                                                ),
                                            ),
                                        ],
                                    ),
                                    table_list := ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text(f"Making {ROWS:,} made-up sales…", color=MUTED)
                                        ],
                                    ),
                                ],
                            ),
                        ),
                        query := ft.TextField(
                            value=EXAMPLES["By city"],
                            multiline=True,
                            min_lines=4,  # room for most examples, so the page jumps less
                            max_lines=8,
                            text_style=MONO,
                            text_size=14,
                            border=ft.OutlineInputBorder(border_radius=12),
                            hint_text="SELECT … FROM sales",
                            # Plain quotes and words: phones would turn ' into ’ and "fix" SQL words.
                            autocorrect=False,
                            enable_suggestions=False,
                            smart_quotes_type=False,
                            smart_dashes_type=False,
                            shift_enter=desktop or page.web,  # Enter runs, Shift+Enter adds a line
                            on_submit=run,
                        ),
                        ft.Row(
                            wrap=True,
                            spacing=6,
                            run_spacing=0,
                            controls=[
                                ft.Chip(label=label, data=label, on_click=handle_example)
                                for label in EXAMPLES
                            ],
                        ),
                        ft.Row(
                            controls=[
                                run_button := ft.FilledButton(
                                    "Run SQL",
                                    icon=ft.Icons.PLAY_ARROW_ROUNDED,
                                    expand=True,
                                    height=48,
                                    disabled=True,  # until the sample table is ready
                                    on_click=run,
                                    style=ft.ButtonStyle(
                                        bgcolor=ACCENT_DARK,
                                        shape=ft.RoundedRectangleBorder(radius=14),
                                    ),
                                ),
                                ft.OutlinedButton(
                                    "Clear",
                                    icon=ft.Icons.BACKSPACE_OUTLINED,
                                    height=48,
                                    on_click=clear,
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=14)
                                    ),
                                ),
                            ]
                        ),
                        status := ft.Text(size=14, weight=ft.FontWeight.W_600, color=MUTED),
                        results := ft.Column(),
                    ],
                ),
            ),
        )
    )

    sales = await asyncio.to_thread(sample_sales)
    tables["sales"] = sales
    db.register("sales", sales)
    run_button.disabled = False
    show_tables()
    await run()


if __name__ == "__main__":
    ft.run(main)

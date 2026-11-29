import asyncio
import csv
import io
import time
from pathlib import Path

import flet as ft
import flet_charts as fch
import pandas as pd

# The sample sits in data/, not assets/: Python reads it itself, and a static web build
# (`flet build web`) gives Python no access to assets/. 1,000 made-up coffee-shop orders.
SAMPLE = Path(__file__).parent / "data" / "sales.csv"
MAX_BARS = 8  # the biggest groups (or the last months) get a bar
PREVIEW_ROWS = 3
PREVIEW_COLUMNS = 5

BG, CARD, INK, MUTED, LINE = "#FAF6F1", "#FFFFFF", "#2A1E17", "#8C7B6E", "#EFE6DC"
TRACK, SKELETON, CODE_BG, CODE_INK = "#F7F1EA", "#F1E9E0", "#2A1E17", "#F3E5D6"
RED, GREEN = "#C2410C", "#2E9E6B"
ACCENTS = [  # (light, deep) per group-by column, in turn
    ("#F2B27A", "#A8541F"),
    ("#F5A3B5", "#B4235A"),
    ("#7FD6C9", "#1F7A70"),
    ("#B9AEFF", "#5A49D6"),
]


def load(raw: bytes) -> pd.DataFrame:
    """Read a CSV (comma, semicolon, tab or bar); ISO dates become dates, with a month column."""
    try:
        sep = csv.Sniffer().sniff(raw[:4096].decode("utf-8", "replace"), ",;\t|").delimiter
    except csv.Error:
        sep = ","
    df = pd.read_csv(io.BytesIO(raw), sep=sep, encoding_errors="replace")
    df = df.dropna(axis="columns", how="all")  # e.g. the empty column after a trailing comma
    df.columns = [str(name) for name in df.columns]
    for name in df.select_dtypes(exclude="number").columns:
        dates = pd.to_datetime(df[name], format="ISO8601", errors="coerce")
        if dates.notna().all() and "month" not in df:
            df[name], df["month"] = dates, dates.dt.to_period("M")
    return df


def column_choices(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Columns worth grouping by (repeating text, months, numbers with few values), and to sum."""
    numbers = list(df.select_dtypes("number").columns)
    groups = [
        name
        for name in df.select_dtypes(exclude="datetime").columns
        if df[name].nunique() <= (12 if name in numbers else max(12, len(df) / 2))
    ]
    return groups, numbers


def summarize(df: pd.DataFrame, by: str, value: str | None) -> pd.Series:
    """The sum of `value` per group, or the row count when it's None: the biggest MAX_BARS."""
    groups = df.groupby(by)
    totals = groups.size() if value is None else groups[value].sum()
    if isinstance(totals.index, pd.PeriodIndex):
        return totals.tail(MAX_BARS)  # the last months, in date order
    return totals.sort_values(ascending=False).head(MAX_BARS)


def bar_labels(totals: pd.Series) -> list[str]:
    """What goes under each bar; months read "Jan", or "Jan 26" when they span years."""
    months = totals.index
    if isinstance(months, pd.PeriodIndex):
        return list(months.strftime("%b" if months.year.nunique() == 1 else "%b %y"))
    return [str(name) for name in totals.index]


def compact(value: float) -> str:
    """A short number for a bar label: 950, 4,812, 12.3k, 4.5M."""
    if abs(value) >= 1e6:
        return f"{value / 1e6:.1f}M"
    if abs(value) >= 1e4:
        return f"{value / 1e3:.1f}k"
    return f"{value:,.0f}" if abs(value) >= 100 or value == int(value) else f"{value:,.2f}"


def cell_text(value: object) -> str:
    """A value as the preview table shows it."""
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    return f"{value:,.2f}" if isinstance(value, float) else str(value)


def table_row(cells: list[str] | None, widths: list[int], header: bool = False) -> ft.Row:
    """One row of the preview: texts in columns as wide as `widths` says, or gray placeholders."""
    if cells is None:
        return ft.Row(
            height=22,
            spacing=8,
            controls=[
                ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER_LEFT,
                    content=ft.Container(height=9, width=width, border_radius=5, bgcolor=SKELETON),
                )
                for width in (52, 40, 14, 40, 28)
            ],
        )
    return ft.Row(
        height=22,
        spacing=8,
        controls=[
            ft.Text(
                text,
                expand=width,
                size=12 if header else 13,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
                weight=ft.FontWeight.W_700 if header else ft.FontWeight.W_500,
                color=MUTED if header else INK,
            )
            for text, width in zip(cells, widths)
        ],
    )


def chip(
    label: str, key: str | None, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A choice in a scrolling row of chips; `key` is what the app gets back in `data`."""
    return ft.Container(
        height=36,
        padding=ft.Padding.symmetric(horizontal=14),
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        data=key,
        on_click=on_click,
        animate=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(label, size=15, weight=ft.FontWeight.W_700),
    )


def chip_row(label: str) -> ft.Row:
    """A caption and the chips after it, scrolling sideways; hidden until a file is read."""
    return ft.Row(
        visible=False,
        scroll=ft.ScrollMode.AUTO,
        spacing=6,
        controls=[ft.Text(label, size=13, color=MUTED, width=64)],
    )


def paint_chips(row: ft.Row, chosen: str | None, color: str):
    """Fill the chosen chip of a row with the chart's color."""
    for tile in row.controls[1:]:  # after the caption
        tile.bgcolor = color if tile.data == chosen else None
        tile.content.color = ft.Colors.WHITE if tile.data == chosen else MUTED


def file_button(
    label: str,
    icon: ft.IconData,
    filled: bool = False,
    on_click: ft.ControlEventHandler[ft.Container] | None = None,
    action: ft.ClientAction | None = None,
) -> ft.Container:
    """A button of the file card; the dark one is filled."""
    ink = ft.Colors.WHITE if filled else INK
    return ft.Container(
        expand=True,
        height=42,
        border_radius=12,
        bgcolor=INK if filled else CARD,
        border=None if filled else ft.Border.all(1.5, LINE),
        ink=True,
        on_click=on_click,
        action=action,
        content=ft.Row(
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=20, color=ink),
                ft.Text(label, size=15, weight=ft.FontWeight.W_700, color=ink),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "CSV to chart"
    page.padding = 0
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENTS[0][1])

    state: dict = {"df": None, "groups": [], "by": None, "value": None}
    rods = [
        fch.BarChartRod(
            from_y=0,
            to_y=0,
            width=24,
            show_tooltip=False,
            bg_from_y=0,
            bg_to_y=1,  # empty tracks until a file is read
            selected=True,  # with interactive=False, the tooltip stays up: the bar's label
            border_radius=ft.BorderRadius.only(
                top_left=9, top_right=9, bottom_left=3, bottom_right=3
            ),
            bgcolor=TRACK,
        )
        for _ in range(MAX_BARS)
    ]
    bars = [fch.BarChartGroup(x=i, rods=[rod]) for i, rod in enumerate(rods)]

    def show_code(by: str, value: str | None, color: str):
        """The pandas call behind the chart, with the grouping column in the chart's color."""
        tail = ".size()" if value is None else f'["{value}"].sum()'
        code.spans = [
            ft.TextSpan("df.groupby(", ft.TextStyle(color=CODE_INK)),
            ft.TextSpan(f'"{by}"', ft.TextStyle(color=color, weight=ft.FontWeight.W_700)),
            ft.TextSpan(")" + tail, ft.TextStyle(color=CODE_INK)),
        ]

    def show_chart():
        """Group the rows by the chosen column; the same rods animate to the new totals."""
        df, by, value = state["df"], state["by"], state["value"]
        totals = summarize(df, by, value)
        labels = bar_labels(totals)
        light, deep = ACCENTS[state["groups"].index(by) % len(ACCENTS)]
        top = float(totals.max())
        chart.min_y = min(0.0, float(totals.min()) * 1.22)
        chart.max_y = max(top, 0.0) * 1.22 or 1.0  # room for the labels on top
        chart.horizontal_grid_lines.interval = (chart.max_y - chart.min_y) / 4
        chart.groups = bars[: len(totals)]
        for rod, total in zip(rods, totals):
            best = total == top
            rod.to_y = float(total)
            rod.bg_from_y, rod.bg_to_y, rod.show_tooltip = chart.min_y, chart.max_y, True
            rod.gradient = ft.LinearGradient(
                begin=ft.Alignment.BOTTOM_CENTER,
                end=ft.Alignment.TOP_CENTER,
                colors=[ft.Colors.with_opacity(1 if best else 0.55, c) for c in (deep, light)],
            )
            rod.tooltip = fch.BarChartRodTooltip(
                text=compact(total),
                text_style=ft.TextStyle(
                    size=12, weight=ft.FontWeight.W_800, color=deep if best else MUTED
                ),
            )
        chart.bottom_axis.labels = [
            fch.ChartAxisLabel(
                value=i,
                label=ft.Text(
                    name,
                    width=min(90, 360 / len(labels)),  # long names end in "…" under their bar
                    size=11.5,
                    weight=ft.FontWeight.W_600,
                    color=INK,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    text_align=ft.TextAlign.CENTER,
                ),
            )
            for i, name in enumerate(labels)
        ]
        chart_title.value = f"{'Count' if value is None else f'Sum of {value}'} by {by}"
        total = len(df) if value is None else df[value].sum()
        count = df[by].nunique()
        more = f" · {len(totals)} of {count}" if count > len(totals) else ""
        chart_note.value = f"Total {compact(total)} · top: {labels[int(totals.argmax())]}{more}"
        show_code(by, value, deep)
        paint_chips(group_row, by, deep)
        paint_chips(value_row, value, deep)
        page.update()

    def handle_group_click(e: ft.Event[ft.Container]):
        state["by"] = e.control.data
        show_chart()

    def handle_value_click(e: ft.Event[ft.Container]):
        state["value"] = e.control.data
        show_chart()

    async def open_csv(name: str, raw: bytes):
        """Read the file, show its first rows and chart it, or say why it can't."""
        started = time.perf_counter()
        try:
            df = await asyncio.to_thread(load, raw)  # a thread: the UI stays live
        except ValueError:  # pandas' parser and empty-data errors, bad text
            show_problem(f"Can't read {name} as a CSV")
            return
        ms = (time.perf_counter() - started) * 1000
        groups, numbers = column_choices(df)
        if df.empty or not groups:
            show_problem(f"Nothing to group in {name}")
            return
        state.update(df=df, groups=groups, by=groups[0], value=numbers[0] if numbers else None)
        file_name.value = name
        file_meta.value = f"{len(df):,} rows · {len(df.columns)} columns · read in {ms:.0f} ms"
        file_meta.color = GREEN
        group_row.controls[1:] = [chip(group, group, handle_group_click) for group in groups]
        value_row.controls[1:] = [chip("Count", None, handle_value_click)] + [
            chip(f"Sum of {number}", number, handle_value_click) for number in numbers
        ]
        group_row.visible = value_row.visible = True
        shown = list(df.columns[:PREVIEW_COLUMNS])
        rows = [shown] + [
            [cell_text(v) for v in row] for row in df[shown].head(PREVIEW_ROWS).values
        ]
        widths = [min(12, max(3, *(len(row[i]) for row in rows))) for i in range(len(shown))]
        rows += [None] * (len(previews) - len(rows))  # a short file keeps some placeholders
        show_chart()
        for switcher, row in zip(previews, rows):  # the header and first rows fade in
            await asyncio.sleep(0.09)
            switcher.content = table_row(row, widths, header=row is shown)
            switcher.update()

    def show_problem(text: str):
        """Say what's wrong with the file in red, keeping the last chart."""
        file_meta.value, file_meta.color = text, RED
        page.update()

    async def handle_pick_result(e: ft.FilePickerResultEvent):
        if e.files:  # empty when canceled
            await open_csv(e.files[0].name, e.files[0].bytes)

    async def read_sample():
        await open_csv(SAMPLE.name, await asyncio.to_thread(SAMPLE.read_bytes))

    # Flet drops a service once nothing refers to it: the "Open a CSV" button's action keeps it.
    file_picker = ft.FilePicker(on_result=handle_pick_result)
    page.add(
        ft.SafeArea(
            expand=True,
            minimum_padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
            content=ft.Column(
                width=460,
                expand=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text("CSV to chart", size=28, weight=ft.FontWeight.W_800, color=INK),
                            ft.Text("pandas reads it, flet-charts draws it", size=15, color=MUTED),
                        ],
                    ),
                    ft.Container(
                        padding=ft.Padding.only(left=14, right=14, top=12, bottom=12),
                        border_radius=20,
                        bgcolor=CARD,
                        border=ft.Border.all(1, LINE),
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Container(
                                            width=38,
                                            height=38,
                                            border_radius=12,
                                            bgcolor="#F6E8DA",
                                            alignment=ft.Alignment.CENTER,
                                            content=ft.Icon(
                                                ft.Icons.TABLE_CHART_ROUNDED,
                                                size=22,
                                                color=ACCENTS[0][1],
                                            ),
                                        ),
                                        ft.Column(
                                            expand=True,
                                            spacing=0,
                                            controls=[
                                                file_name := ft.Text(
                                                    "No file yet",
                                                    size=16,
                                                    weight=ft.FontWeight.W_800,
                                                    color=INK,
                                                    max_lines=1,
                                                    overflow=ft.TextOverflow.ELLIPSIS,
                                                ),
                                                file_meta := ft.Text(
                                                    "Read the sample, or open your own CSV",
                                                    size=13,
                                                    color=MUTED,
                                                    max_lines=1,
                                                    overflow=ft.TextOverflow.ELLIPSIS,
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                                ft.Divider(height=8, thickness=1, color=LINE),
                                *(
                                    previews := [
                                        ft.AnimatedSwitcher(
                                            content=table_row(None, []),
                                            duration=350,
                                            reverse_duration=200,
                                            switch_in_curve=ft.AnimationCurve.EASE_OUT,
                                        )
                                        for _ in range(PREVIEW_ROWS + 1)
                                    ]
                                ),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        file_button(
                                            "Read sales.csv",
                                            ft.Icons.PLAY_ARROW_ROUNDED,
                                            filled=True,
                                            on_click=read_sample,
                                        ),
                                        file_button(
                                            "Open a CSV",
                                            ft.Icons.FOLDER_OPEN_ROUNDED,
                                            # The client opens the picker right in the tap: a
                                            # browser (iOS Safari above all) opens one only then.
                                            action=ft.PickFiles(
                                                file_picker,
                                                file_type=ft.FilePickerFileType.CUSTOM,
                                                allowed_extensions=["csv", "tsv", "txt"],
                                                with_data=True,  # the bytes: the web has no paths
                                            ),
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                    group_row := chip_row("Group by"),
                    value_row := chip_row("Show"),
                    ft.Container(
                        expand=True,
                        padding=ft.Padding.only(left=10, right=10, top=12, bottom=6),
                        border_radius=20,
                        bgcolor=CARD,
                        border=ft.Border.all(1, LINE),
                        content=ft.Column(
                            expand=True,
                            spacing=6,
                            controls=[
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=4),
                                    content=ft.Column(
                                        spacing=0,
                                        controls=[
                                            chart_title := ft.Text(
                                                "Your chart",
                                                size=19,
                                                weight=ft.FontWeight.W_800,
                                                color=INK,
                                                max_lines=1,
                                            ),
                                            chart_note := ft.Text(
                                                "Read a CSV to begin",
                                                size=14,
                                                color=MUTED,
                                                max_lines=1,
                                                overflow=ft.TextOverflow.ELLIPSIS,
                                            ),
                                        ],
                                    ),
                                ),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                                    border_radius=10,
                                    bgcolor=CODE_BG,
                                    content=(
                                        code := ft.Text(
                                            spans=[ft.TextSpan("df.groupby(...)")],
                                            size=13,
                                            color=CODE_INK,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            style=ft.TextStyle(
                                                font_family="monospace",
                                                font_family_fallback=["Menlo", "Courier New"],
                                            ),
                                        )
                                    ),
                                ),
                                ft.Container(
                                    expand=True,
                                    padding=ft.Padding.only(top=8),
                                    content=(
                                        chart := fch.BarChart(
                                            expand=True,
                                            interactive=False,
                                            min_y=0,
                                            max_y=1,
                                            group_alignment=ft.MainAxisAlignment.SPACE_AROUND,
                                            animation=ft.Animation(
                                                700, ft.AnimationCurve.EASE_IN_OUT_CUBIC
                                            ),
                                            groups=bars[:6],
                                            tooltip=fch.BarChartTooltip(
                                                bgcolor=ft.Colors.TRANSPARENT,
                                                margin=4,
                                                padding=ft.Padding.symmetric(
                                                    horizontal=2, vertical=0
                                                ),
                                                fit_inside_horizontally=True,
                                                fit_inside_vertically=True,
                                            ),
                                            horizontal_grid_lines=fch.ChartGridLines(
                                                interval=0.25,
                                                color=LINE,
                                                width=1,
                                                dash_pattern=[4, 4],
                                            ),
                                            bottom_axis=fch.ChartAxis(
                                                label_size=30,
                                                labels=[  # blank until a file is read
                                                    fch.ChartAxisLabel(value=i, label=ft.Text(""))
                                                    for i in range(6)
                                                ],
                                            ),
                                        )
                                    ),
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)

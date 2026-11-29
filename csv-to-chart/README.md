# CSV to chart

A CSV file is just rows of text, but the questions you ask it are always the same: which drink sells best, which city
earns the most, are sales growing? [pandas](https://pandas.pydata.org) answers each in one line: group the rows by a
column, then add up a value or count them. This app puts a bar chart behind it, so every answer becomes a picture, and
the same chart animates from one answer to the next.

- **Read sales.csv** loads the sample that comes with the app (`data/sales.csv`): 1,000 made-up coffee-shop orders
  from January to June 2026, with a date, drink, size, city and price. It's sample data generated with NumPy, not
  real sales. It sits in `data/` rather than `assets/`: Python reads it itself, and a static web build gives Python
  no access to `assets/`. `pd.read_csv()` runs in a thread (`asyncio.to_thread`), the card says how long it took,
  and the first rows fade in through [`AnimatedSwitcher`](https://flet.dev/docs/controls/animatedswitcher).
- **Open a CSV** picks one of your own. The button's
  [`action`](https://flet.dev/docs/controls/actioncontrol#flet.ActionControl.action) is a
  [`PickFiles`](https://flet.dev/docs/types/pickfiles), so the picker opens right in the tap, which browsers (iOS
  Safari above all) require. The file comes to [`FilePicker`](https://flet.dev/docs/services/filepicker)'s
  [`on_result`](https://flet.dev/docs/services/filepicker#flet.FilePicker.on_result) with its
  [`bytes`](https://flet.dev/docs/types/filepickerfile#flet.FilePickerFile.bytes)
  ([`with_data`](https://flet.dev/docs/types/pickfiles#flet.PickFiles.with_data)), on every platform. Commas,
  semicolons, tabs and bars all work as separators, and a column of ISO dates (`2026-01-31`) gets a month column next
  to it. Files pandas can't read, or with nothing to group, get a message instead.
- **Group by** lists the columns worth grouping: text that repeats, the months, and numbers with a few values.
  **Show** counts the rows (`df.groupby(by).size()`) or sums a numeric column (`df.groupby(by)[value].sum()`); the
  dark line under the chart title shows the pandas call. The chart shows the 8 biggest groups, or the last 8 months
  in date order.
- The chart is a [`BarChart`](https://flet.dev/docs/controls/charts/barchart) from flet-charts with rods that stay the
  same: a tap changes each rod's [`to_y`](https://flet.dev/docs/controls/charts/types/barchartrod#flet_charts.bar_chart_rod.BarChartRod.to_y),
  color and label, and the chart's
  [`animation`](https://flet.dev/docs/controls/charts/barchart#flet_charts.bar_chart.BarChart.animation) moves the bars
  to the new values. The labels on top are the rods' own
  [`tooltip`](https://flet.dev/docs/controls/charts/types/barchartrod#flet_charts.bar_chart_rod.BarChartRod.tooltip)s,
  kept up with [`selected`](https://flet.dev/docs/controls/charts/types/barchartrod#flet_charts.bar_chart_rod.BarChartRod.selected)
  on a chart that isn't [`interactive`](https://flet.dev/docs/controls/charts/barchart#flet_charts.bar_chart.BarChart.interactive).

| Android | iOS | Web |
|:---:|:---:|:---:|
| <img src="../.media/csv-to-chart/android.gif" width="240" alt="Reading the sample CSV, regrouping it, then opening another CSV on Android"> | <img src="../.media/csv-to-chart/ios.gif" width="240" alt="Reading the sample CSV and regrouping it by city, month and drink on an iPhone"> | <img src="../.media/csv-to-chart/web.gif" width="240" alt="Reading the sample CSV, regrouping it, then opening another CSV in a browser"> |

The same code runs on macOS, Windows and Linux too.

## Run it

With [uv](https://docs.astral.sh/uv/):

```bash
uv run flet run           # desktop
uv run flet run --web     # browser
```

To try it on a phone, [debug](https://flet.dev/docs/cli/flet-debug) it on a connected device or emulator:

```bash
uv run flet debug android   # Android device or emulator
uv run flet debug ios       # iPhone or iOS simulator
```

To share it, [build](https://flet.dev/docs/publish) a package for any platform (desktop apps build on their own OS):

```bash
uv run flet build apk             # Android
uv run flet build ipa             # iOS
uv run flet build ios-simulator   # iOS simulator
uv run flet build macos           # macOS app
uv run flet build windows         # Windows app
uv run flet build linux           # Linux app
uv run flet build web             # static website (with pandas 3.0.2, see below)
```

On Android and iOS, `flet build` takes NumPy and pandas from [pypi.flet.dev](https://pypi.flet.dev), which has them
built for phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)): listing them in
`pyproject.toml` is all it takes.

For the static website, set `pandas==3.0.2` in `pyproject.toml` first: it runs Python in the browser with
[Pyodide](https://pyodide.org), which ships pandas 3.0.2 (and NumPy 2.4.6), while the phone builds need 3.0.3. Or
serve the app as it is with `uv run flet run --web`.

## Learn more

- [BarChart docs](https://flet.dev/docs/controls/charts/barchart)
- [BarChartRod](https://flet.dev/docs/controls/charts/types/barchartrod)
- [BarChartRodTooltip](https://flet.dev/docs/controls/charts/types/barchartrodtooltip)
- [ChartAxis](https://flet.dev/docs/controls/charts/types/chartaxis)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [PickFiles](https://flet.dev/docs/types/pickfiles)
- [AnimatedSwitcher](https://flet.dev/docs/controls/animatedswitcher)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)
- [pandas' group by guide](https://pandas.pydata.org/docs/user_guide/groupby.html)

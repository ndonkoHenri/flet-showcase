# SQL on your phone

Type SQL and run it on the phone, with no database server: [polars](https://pola.rs) answers it over a table of
1,000,000 made-up sales, or over a CSV file of your own, and the app shows the answer as a table with its row
count and how long the query took.

- The sample table `sales` (`day`, `city`, `product`, `amount`) is made in the app at launch with NumPy and a fixed
  seed, so it's the same on every run and every device. The sales are made up.
- A [`SQLContext`](https://docs.pola.rs/api/python/stable/reference/sql/python_api.html) knows the tables by name,
  and `db.execute(sql, eager=True)` turns the query into a DataFrame. The query runs in a thread
  (`asyncio.to_thread`), so the app stays responsive.
- **Type a query** in the [`TextField`](https://flet.dev/docs/controls/textfield) and tap **Run SQL**. On desktop
  and web, Enter runs it too and Shift+Enter starts a new line
  ([`shift_enter`](https://flet.dev/docs/controls/textfield#flet.TextField.shift_enter)). The field turns off
  [`smart_quotes_type`](https://flet.dev/docs/controls/textfield#flet.TextField.smart_quotes_type) and
  [`autocorrect`](https://flet.dev/docs/controls/textfield#flet.TextField.autocorrect), so a phone keyboard
  doesn't turn `'Tokyo'` into `’Tokyo’`. On a phone, running a query hides the keyboard so the answer
  shows. **Clear** empties the box for a new query.
- **Tap an example** [`Chip`](https://flet.dev/docs/controls/chip) to run it: sales by city, the top 3 products,
  sales by month (`EXTRACT(MONTH FROM day)`), the biggest sales, and coffee sold in Tokyo.
- The answer fills a [`DataTable`](https://flet.dev/docs/controls/datatable), up to its first 100 rows; number
  columns line up on the right ([`numeric`](https://flet.dev/docs/controls/datacolumn#flet.DataColumn.numeric)).
  When the SQL is wrong, polars says why in plain words (`unable to find column "prodct"; valid columns: ...`),
  under the kind of error it is.
- **Add a CSV** picks a file with a [`PickFiles`](https://flet.dev/docs/types/pickfiles) action, which opens the
  dialog during the tap itself, the only time a browser (Safari above all) allows it. The file arrives in
  [`FilePicker.on_result`](https://flet.dev/docs/services/filepicker#flet.FilePicker.on_result) with its
  [`bytes`](https://flet.dev/docs/types/filepickerfile#flet.FilePickerFile.bytes), on every platform. It becomes a
  table named after the file (`team.csv` gives `team`), with its columns listed under its name. Tap a
  table to see its first 20 rows; the ✕ removes a file's table.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/sql-on-your-phone/android.gif" width="240" alt="Running examples, fixing a typo and adding a CSV on Android"> | <img src="../.media/sql-on-your-phone/ios.gif" width="240" alt="Running examples, fixing a typo and counting coffee sales in Tokyo on an iPhone"> | <img src="../.media/sql-on-your-phone/web.gif" width="240" alt="Running example queries, fixing a typo and adding a CSV in a browser"> |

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
uv run flet build web             # static website
```

On Android and iOS, `flet build` takes polars and NumPy from [pypi.flet.dev](https://pypi.flet.dev), which has them
built for phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)).

For a static website (`uv run flet build web`), set `polars==1.33.1` in `pyproject.toml` first: the website runs
Python in the browser with [Pyodide](https://pyodide.org), which ships polars 1.33.1, while the phone builds need
1.33.0. It has no threads, so there `asyncio.to_thread` runs the queries on the main loop. Or serve it as it is with
`uv run flet run --web`.

## Learn more

- [polars SQL guide](https://docs.pola.rs/user-guide/sql/intro/)
- [SQLContext](https://docs.pola.rs/api/python/stable/reference/sql/python_api.html)
- [DataTable docs](https://flet.dev/docs/controls/datatable)
- [DataColumn](https://flet.dev/docs/controls/datacolumn)
- [TextField](https://flet.dev/docs/controls/textfield)
- [Chip](https://flet.dev/docs/controls/chip)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [PickFiles](https://flet.dev/docs/types/pickfiles)
- [FilePickerFile](https://flet.dev/docs/types/filepickerfile)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)

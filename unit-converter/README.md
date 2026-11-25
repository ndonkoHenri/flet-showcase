# Unit converter

Pick a category, type an amount and choose two units: the result updates on every key, and a small table shows the
common conversions for the same pair of units. One function, `show_result()`, does all the work, and every input
calls it. The units are a plain dictionary of factors at the top of `main.py` (how many meters, kilograms, meters per
second or seconds one unit is), so adding a unit is one line.

- **Pick a category**: Length, Weight, Temperature, Speed or Time. Each is a
  [`Chip`](https://flet.dev/docs/controls/chip) whose
  [`on_select`](https://flet.dev/docs/controls/chip#flet.Chip.on_select) fills both menus with that category's units
  and starts with a sensible pair (kilometers to miles, kilograms to pounds, Celsius to Fahrenheit...). Only the chosen
  chip stays [`selected`](https://flet.dev/docs/controls/chip#flet.Chip.selected).
- **Type an amount.** The [`TextField`](https://flet.dev/docs/controls/textfield)'s
  [`on_change`](https://flet.dev/docs/controls/textfield#flet.TextField.on_change) converts on every key. An
  [`input_filter`](https://flet.dev/docs/types/inputfilter#flet.InputFilter.regex_string) lets in an optional minus,
  digits and one decimal point or comma: anything else (a letter, a second separator) leaves the field as it was. The
  **×** button clears it.
- **Choose the units** in the **From** and **To** [`Dropdown`](https://flet.dev/docs/controls/dropdown) menus: their
  [`on_select`](https://flet.dev/docs/controls/dropdown#flet.Dropdown.on_select) converts again.
- **Swap** exchanges the two units. The button turns half a turn as it does: the app adds π to its
  [`rotate`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.rotate), and
  [`animate_rotation`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_rotation) animates it.
- **Temperatures** don't share the same zero, so a factor isn't enough: each temperature unit has two small functions,
  one to Celsius and one back. The table shows −40, 0, 20, 37 and 100 degrees there (−40 is the same in Celsius and
  Fahrenheit), and 1, 5, 10, 25 and 100 elsewhere.
- **The table of common conversions** is a [`DataTable`](https://flet.dev/docs/controls/datatable) whose
  [`columns`](https://flet.dev/docs/controls/datatable#flet.DataTable.columns) and
  [`rows`](https://flet.dev/docs/controls/datatable#flet.DataTable.rows) follow the chosen units. **Tap a row** to use
  its amount: the row's [`on_select_change`](https://flet.dev/docs/controls/datarow#flet.DataRow.on_select_change)
  puts it in the field, and the row matching the typed amount is
  [`selected`](https://flet.dev/docs/controls/datarow#flet.DataRow.selected), so it's highlighted.

|                                                                    Android                                                                    |                                                                      iOS                                                                      |                                                                   Web                                                                    |
|:---------------------------------------------------------------------------------------------------------------------------------------------:|:---------------------------------------------------------------------------------------------------------------------------------------------:|:----------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/unit-converter/android.gif" width="240" alt="Typing an amount, swapping units and converting temperatures on Android"> | <img src="../.media/unit-converter/ios.gif" width="240" alt="Typing an amount, swapping units and converting temperatures on an iPhone"> | <img src="../.media/unit-converter/web.gif" width="240" alt="Typing an amount, swapping units and converting temperatures in a browser"> |

The same code runs on macOS, Windows and Linux too. Android phones show their number pad for the amount. On an iPhone
the app asks for the full keyboard instead, since
[`KeyboardType.NUMBER`](https://flet.dev/docs/types/keyboardtype#flet.KeyboardType.NUMBER) is digits only there (no
minus or decimal key): tap **123** to type the amount.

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

## Learn more

- [TextField docs](https://flet.dev/docs/controls/textfield)
- [Dropdown](https://flet.dev/docs/controls/dropdown)
- [Chip](https://flet.dev/docs/controls/chip)
- [DataTable](https://flet.dev/docs/controls/datatable)
- [DataRow](https://flet.dev/docs/controls/datarow)
- [InputFilter](https://flet.dev/docs/types/inputfilter)
- [KeyboardType](https://flet.dev/docs/types/keyboardtype)

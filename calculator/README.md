# Calculator

A pocket calculator: add, subtract, multiply and divide, with percent, sign change, a decimal point, backspace and
a short history of your last sums. The whole keypad comes from five strings, and every key goes through the same
function.

- **The keypad is a list:** `ROWS = ["AC ± % ÷", "7 8 9 ×", "4 5 6 −", "1 2 3 +", "0 . ="]`. A short loop splits
  each string and turns every label into a key: a [`Container`](https://flet.dev/docs/controls/container) with the
  label inside, placed in a [`Row`](https://flet.dev/docs/controls/row) of a [`Column`](https://flet.dev/docs/controls/column).
  Each key has [`expand=1`](https://flet.dev/docs/controls/control#flet.Control.expand), so the keys share their row,
  and the `0` key gets `expand=2` to be twice as wide. A big
  [`border_radius`](https://flet.dev/docs/controls/container#flet.Container.border_radius) makes them round.
- **Every key is handled by the same function.** Each key keeps its label in
  [`data`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.data), so one
  [`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click) handler knows which key it was.
  The key flashes darker and shrinks a little
  ([`scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.scale) with
  [`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale)), and the
  operation you picked stays highlighted until you type the next number.
- **The arithmetic is plain Python, no `eval()`.** A small `Calculator` class keeps the typed number, the pending
  operation and the history, and works sums out with [`Decimal`](https://docs.python.org/3/library/decimal.html), so
  `0.1 + 0.2` is `0.3`, not `0.30000000000000004`. Pressing another operation works out the pending one first
  (`2 + 3 ×` shows `5`), dividing by zero shows `Error`, and results keep up to 8 decimals.
- **The display** is two [`Text`](https://flet.dev/docs/controls/text)s: the pending part (`36 +`) and the big
  number, whose font gets smaller as the number grows. Above them, the last three sums stay as a small history.
- **⌫** deletes the last digit you typed (it's
  [`disabled`](https://flet.dev/docs/controls/control#flet.Control.disabled) while a result is shown), **AC** starts
  over, and a second **AC** clears the history too.
- **On desktop and web, type with the keyboard:**
  [`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event) maps digits, `+ - * / %`,
  `.`, Enter or `=`, Backspace and Escape (and the number pad) to the same keys, which flash as if clicked.

|                                                         Android                                                          |                                                           iOS                                                            |                                                           Web                                                            |
|:------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/calculator/android.gif" width="240" alt="Working out 12 × 3, + 4.5, ÷ 9 and 0.1 + 0.2 on Android"> | <img src="../.media/calculator/ios.gif" width="240" alt="Working out 12 × 3, + 4.5, ÷ 9 and 0.1 + 0.2 on an iPhone"> | <img src="../.media/calculator/web.gif" width="240" alt="Working out 12 × 3, + 4.5, ÷ 9 and 0.1 + 0.2 in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window that you can also type into.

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

- [Calculator tutorial](https://flet.dev/docs/tutorials/calculator)
- [Container](https://flet.dev/docs/controls/container)
- [Row](https://flet.dev/docs/controls/row)
- [Column](https://flet.dev/docs/controls/column)
- [Text](https://flet.dev/docs/controls/text)
- [IconButton](https://flet.dev/docs/controls/iconbutton)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [Animation](https://flet.dev/docs/types/animation)

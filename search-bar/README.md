# Search bar

Find a Python package by typing a few letters: a [`SearchBar`](https://flet.dev/docs/controls/searchbar) opens a
search view whose suggestions narrow with every letter, the matching part in bold. Pick one and its card slides in,
with the install command to copy.

- **Tap the bar** (or press **/** with a keyboard) to open the search view: its
  [`on_tap`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.on_tap) handler, and the
  [`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event) shortcut, call
  [`open_view()`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.open_view).
- **Type**: [`on_change`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.on_change) runs on every
  keystroke with the text in `e.data`. The app keeps the packages whose name contains it (ignoring case) and sets
  the bar's [`controls`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.controls), the suggestions shown in
  the view: one [`ListTile`](https://flet.dev/docs/controls/listtile) each, its title a `Text` whose
  [`spans`](https://flet.dev/docs/controls/text#flet.Text.spans) put the typed part in bold. A line on top counts
  the matches, and a message shows when nothing matches.
- **With the field empty**, the view lists your recent picks (newest first, up to five) above all the packages.
  **✕** next to one forgets it, and **Clear** forgets them all. The **✕** in the view's header
  ([`view_trailing`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.view_trailing)) empties the field, then
  closes and reopens the view, so the field keeps the keyboard.
- **Pick a suggestion**, or press **Enter** to take the first match
  ([`on_submit`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.on_submit)):
  [`close_view("Flet")`](https://flet.dev/docs/controls/searchbar#flet.SearchBar.close_view) closes the view with
  that name in the bar, and an [`AnimatedSwitcher`](https://flet.dev/docs/controls/animatedswitcher) scales the
  package's card in. On the card, the copy button copies `pip install ...`
  ([`CopyToClipboard`](https://flet.dev/docs/types/copytoclipboard)), **Open on PyPI** opens its page
  ([`OpenUrl`](https://flet.dev/docs/types/openurl)), both set as the button's
  [`action`](https://flet.dev/docs/controls/actioncontrol#flet.ActionControl.action), and **✕** puts the hint back.
- Under the card, [`Chip`](https://flet.dev/docs/controls/chip)s show a few popular packages, then your recent
  picks: tap one to see its card, or its **✕**
  ([`on_delete`](https://flet.dev/docs/controls/chip#flet.Chip.on_delete)) to forget it.

|                                                                          Android                                                                          |                                                                      iOS                                                                      |                                                                            Web                                                                            |
|:---------------------------------------------------------------------------------------------------------------------------------------------------------:|:---------------------------------------------------------------------------------------------------------------------------------------------:|:---------------------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/search-bar/android.gif" width="240" alt="Typing py and fle, picking Flet, then Flask from the list under the recent ones on Android"> | <img src="../.media/search-bar/ios.gif" width="240" alt="Typing py and fle, picking Flet, then Flask under the recent searches on an iPhone"> | <img src="../.media/search-bar/web.gif" width="240" alt="Typing py and fle, picking Flet, then FastAPI from the list under the recent ones in a browser"> |

The same code runs on macOS, Windows and Linux too, with **/** to open the search.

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

- [SearchBar docs](https://flet.dev/docs/controls/searchbar)
- [ListTile](https://flet.dev/docs/controls/listtile)
- [TextSpan](https://flet.dev/docs/types/textspan)
- [AnimatedSwitcher](https://flet.dev/docs/controls/animatedswitcher)
- [Chip](https://flet.dev/docs/controls/chip)
- [CopyToClipboard](https://flet.dev/docs/types/copytoclipboard)
- [OpenUrl](https://flet.dev/docs/types/openurl)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)

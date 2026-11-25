# AutoComplete

Plan a trip in three fields: where you fly from, where you fly to, and the language you'll code in on the way. Each
one is an [`AutoComplete`](https://flet.dev/docs/controls/autocomplete), a text field with a drop-down of suggestions
that narrows with every letter you type. Pick two airports and a card shows the route, its distance and a rough
flight time.

- **Type in From or To**: the field keeps the
  [`suggestions`](https://flet.dev/docs/controls/autocomplete#flet.AutoComplete.suggestions) whose
  [`key`](https://flet.dev/docs/types/autocompletesuggestion#flet.AutoCompleteSuggestion.key) contains the text,
  ignoring case, and lists their
  [`value`](https://flet.dev/docs/types/autocompletesuggestion#flet.AutoCompleteSuggestion.value). Each of the 30
  airports has its code, city, airport name and country in the key, but only `Tokyo (HND)` as the value: "tokyo",
  "hnd", "haneda" and "japan" all find it, and "united" finds the US, the UK and the United Arab Emirates.
- **Pick a suggestion**:
  [`on_select`](https://flet.dev/docs/controls/autocomplete#flet.AutoComplete.on_select) gets its
  [`index`](https://flet.dev/docs/types/autocompleteselectevent#flet.AutoCompleteSelectEvent.index) in the list,
  which gives the airport. The app keeps it in the field's
  [`data`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.data) and redraws the route card: both codes,
  the great-circle distance and a rough nonstop flight time. Typing in the field again
  ([`on_change`](https://flet.dev/docs/controls/autocomplete#flet.AutoComplete.on_change)) forgets the pick, so only
  an airport picked from the list counts.
- **⇅** swaps From and To by setting each field's
  [`value`](https://flet.dev/docs/controls/autocomplete#flet.AutoComplete.value) from Python.
- **Favorite language** holds 30 programming languages. A chip beside its label counts the matches on every
  keystroke, and a pick fills the card below with
  [`selection`](https://flet.dev/docs/types/autocompleteselectevent#flet.AutoCompleteSelectEvent.selection)`.value`
  ("You picked Rust") and what the language is often used for.
- **Start over** empties the three fields and both cards.
- With a keyboard, the **up and down arrows** move through the suggestions and **Enter** picks the highlighted one.
  On a phone the on-screen keyboard stays open after a pick: scroll down to see the cards under it.

|                                                                Android                                                                |                                                               iOS                                                               |                                                               Web                                                                |
|:-------------------------------------------------------------------------------------------------------------------------------------:|:-------------------------------------------------------------------------------------------------------------------------------:|:--------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/autocomplete/android.gif" width="240" alt="Picking Paris and Tokyo, swapping them and picking Rust on Android"> | <img src="../.media/autocomplete/ios.gif" width="240" alt="Picking Paris and Tokyo, swapping them and picking Rust on an iPhone"> | <img src="../.media/autocomplete/web.gif" width="240" alt="Picking Paris and Tokyo, swapping them and picking Rust in a browser"> |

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

## Learn more

- [AutoComplete docs](https://flet.dev/docs/controls/autocomplete)
- [AutoCompleteSuggestion](https://flet.dev/docs/types/autocompletesuggestion)
- [AutoCompleteSelectEvent](https://flet.dev/docs/types/autocompleteselectevent)

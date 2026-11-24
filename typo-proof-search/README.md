# Typo-proof search

Search 10,000 contacts and find the right person even when you misspell the name: "jhon smiht" puts John Smith on
top, and so does "smiht jhon". [rapidfuzz](https://github.com/rapidfuzz/RapidFuzz) scores every name by how close it
is to what you typed, right in the app, with no server.

- Every key press runs the [`TextField`](https://flet.dev/docs/controls/textfield)'s
  [`on_change`](https://flet.dev/docs/controls/textfield#flet.TextField.on_change) handler, which calls
  `process.extract(query, names, scorer=fuzz.WRatio, processor=utils.default_process)`. It scores all 10,000 names
  from 0 to 100 and returns the best five as `(name, score, index)`. `WRatio` mixes several measures (whole string,
  best partial match, words in any order), and `default_process` ignores case and punctuation.
- Each result is a row with a [`ProgressBar`](https://flet.dev/docs/controls/progressbar) whose
  [`value`](https://flet.dev/docs/controls/progressbar#flet.ProgressBar.value) is the score, and the best match
  stands out. Above the list, the app shows how many milliseconds the search took, and how many names a plain
  exact-text search finds for the same words: usually 0.
- **Tap a typo** under the empty field to try it, and **tap a result** to use its exact spelling (each one is a
  [`Container`](https://flet.dev/docs/controls/container) with an
  [`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click)): the exact-text search then finds
  it too, with a score of 100.
- **✕** in the field ([`suffix_icon`](https://flet.dev/docs/controls/formfieldcontrol#flet.FormFieldControl.suffix_icon))
  clears it and puts the cursor back with
  [`focus()`](https://flet.dev/docs/controls/formfieldcontrol#flet.FormFieldControl.focus). With a keyboard, Esc does
  the same ([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)).
- On a phone, [`autocorrect`](https://flet.dev/docs/controls/textfield#flet.TextField.autocorrect) and
  [`enable_suggestions`](https://flet.dev/docs/controls/textfield#flet.TextField.enable_suggestions) are off, so the
  keyboard leaves your typos alone, and
  [`text_input_action=SEARCH`](https://flet.dev/docs/types/textinputaction#flet.TextInputAction.SEARCH) gives it a
  Search key, which closes the keyboard to show the whole list.

|                                                                         Android                                                                          |                                                                            iOS                                                                             |                                                                         Web                                                                          |
|:--------------------------------------------------------------------------------------------------------------------------------------------------------:|:----------------------------------------------------------------------------------------------------------------------------------------------------------:|:----------------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/typo-proof-search/android.gif" width="240" alt="Typing jhon smiht and mari gacria and getting John Smith and Maria Garcia on Android"> | <img src="../.media/typo-proof-search/ios.gif" width="240" alt="Typing jhon smiht and mari gacria and getting John Smith and Maria Garcia on an iPhone"> | <img src="../.media/typo-proof-search/web.gif" width="240" alt="Typing jhon smiht, then trying mari gacria and picking Maria Garcia in a browser"> |

The same code runs on macOS, Windows and Linux too. The contacts are sample data: every pairing of 100 common first
names with 100 common last names, so all 10,000 names are made up.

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
```

On Android and iOS, `flet build` takes rapidfuzz from [pypi.flet.dev](https://pypi.flet.dev), which has it built for
phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)). There's no static web
build (`flet build web`): it runs Python inside the browser, where rapidfuzz isn't available. In a browser, serve it
with `uv run flet run --web` (or deploy it as a server app).

## Learn more

- [TextField docs](https://flet.dev/docs/controls/textfield)
- [ProgressBar](https://flet.dev/docs/controls/progressbar)
- [Container](https://flet.dev/docs/controls/container)
- [TextInputAction](https://flet.dev/docs/types/textinputaction)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)
- [rapidfuzz docs](https://rapidfuzz.github.io/RapidFuzz/)

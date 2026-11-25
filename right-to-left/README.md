# Right to left

A settings screen in English, Arabic and Hebrew. Arabic and Hebrew are read from right to left, so when you pick one
of them, the whole screen mirrors: one property on the page does it, with no second version of the layout to build.

- **English / العربية / עברית** (a [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton)) picks the
  language. Its [`on_change`](https://flet.dev/docs/controls/segmentedbutton#flet.SegmentedButton.on_change) sets
  [`page.rtl`](https://flet.dev/docs/controls/control#flet.Control.rtl) to `True` for Arabic and Hebrew and `False`
  for English, then swaps the words: each translated [`Text`](https://flet.dev/docs/controls/text) keeps its key in
  [`data`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.data), and the app looks it up in the picked
  language.
- **What mirrors:** the [`AppBar`](https://flet.dev/docs/controls/appbar), the rows of each
  [`ListTile`](https://flet.dev/docs/controls/listtile) (icon, title and control trade sides), the profile card, the
  [`Switch`](https://flet.dev/docs/controls/switch)es (on is to the left), the
  [`Slider`](https://flet.dev/docs/controls/slider) (it grows from the right), the
  [`TextField`](https://flet.dev/docs/controls/textfield) and its
  [`label`](https://flet.dev/docs/controls/formfieldcontrol#flet.FormFieldControl.label), the text alignment and the
  "Saved" [`SnackBar`](https://flet.dev/docs/controls/snackbar). Icons with a direction turn around by themselves: the
  back arrow, the chevrons, the speaker and the question mark.
- **What doesn't:** numbers (the volume reads `70`, not `07`), the name you type in Latin letters, and icons with no
  direction, like the search glass and the bell.
- **Dark mode** sets [`page.theme_mode`](https://flet.dev/docs/controls/basepage#flet.BasePage.theme_mode); the
  colors come from the theme, so both languages and both modes look right.
- **Volume** shows the [`Slider`](https://flet.dev/docs/controls/slider)'s value as you drag
  ([`on_change`](https://flet.dev/docs/controls/slider#flet.Slider.on_change)), **Name** updates the profile card as
  you type, and **Save** shows a translated [`SnackBar`](https://flet.dev/docs/controls/snackbar) with
  [`page.show_dialog()`](https://flet.dev/docs/controls/basepage#flet.BasePage.show_dialog).

|                                                                  Android                                                                   |                                                                    iOS                                                                     |                                                                    Web                                                                     |
|:------------------------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/right-to-left/android.gif" width="240" alt="Switching a settings screen from English to Arabic and Hebrew on Android"> | <img src="../.media/right-to-left/ios.gif" width="240" alt="Switching a settings screen from English to Arabic and Hebrew on an iPhone"> | <img src="../.media/right-to-left/web.gif" width="240" alt="Switching a settings screen from English to Arabic and Hebrew in a browser"> |

The same code runs on macOS, Windows and Linux too; on wide windows the screen stays phone-shaped in the middle.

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

- [Page docs](https://flet.dev/docs/controls/page)
- [Control](https://flet.dev/docs/controls/control)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [ListTile](https://flet.dev/docs/controls/listtile)
- [Slider](https://flet.dev/docs/controls/slider)
- [Switch](https://flet.dev/docs/controls/switch)
- [TextField](https://flet.dev/docs/controls/textfield)
- [SnackBar](https://flet.dev/docs/controls/snackbar)

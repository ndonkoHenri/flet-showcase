# Password generator

Make strong passwords and passphrases with Python's [`secrets`](https://docs.python.org/3/library/secrets.html)
module, made for passwords and tokens (unlike `random`, which is made for games and simulations). Every new password
rolls in like a slot machine, and an entropy meter says how strong it is and, in plain words, how long an attacker
would need to crack it. The app never saves or logs a password: each one lives in the app's memory and on the screen
until you make the next one.

- **Upper case, Digits, Symbols** are [`Switch`](https://flet.dev/docs/controls/switch)es that add those characters
  to the pool; lowercase letters are always in. `secrets.choice()` picks every character, and the app keeps picking
  until each kind that is on shows up at least once.
- **Length** is a [`Slider`](https://flet.dev/docs/controls/slider) from 8 to 40. Each step of its
  [`on_change`](https://flet.dev/docs/controls/slider#flet.Slider.on_change) makes a new password.
- **Avoid look-alikes** takes `0`, `O`, `1`, `l` and `I` out of the pool, for a password you'll read off a screen or
  type by hand. The pool gets smaller, and the meter counts that.
- **Words** makes a passphrase of 4 to 6 words from a bundled list of 1,024 (`assets/words.txt`), and **Separator**
  joins them with a dash, a dot, an underscore or a space. Each word adds log2(1,024) = 10 bits; the separator isn't
  secret, so it adds nothing.
- **The roll:** each character is its own [`Text`](https://flet.dev/docs/controls/text) in a monospaced
  [`font_family`](https://flet.dev/docs/controls/text#flet.Text.font_family). A loop started with
  [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task) shows random characters at 30 frames a second
  until each one settles, left to right, and
  [`animate_offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset) pops it into
  place. A passphrase keeps each word on one line of the wrapping
  [`Row`](https://flet.dev/docs/controls/row#flet.Row.wrap).
- **The meter:** the entropy is length × log2(pool size). Half of all the guesses, at 10 billion a second, is the
  average time to crack it, from "about 10 seconds" to "10⁴⁹ times the age of the universe". The fill is a
  [`Container`](https://flet.dev/docs/controls/container) whose width
  [animates](https://flet.dev/docs/controls/container#flet.Container.animate), sized from the meter's own width
  ([`on_size_change`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.on_size_change)).
- **Copy** puts the password on the clipboard: the button's
  [`action`](https://flet.dev/docs/controls/actioncontrol#flet.ActionControl.action) is a
  [`CopyToClipboard`](https://flet.dev/docs/types/copytoclipboard), which the app runs inside the tap itself
  (browsers allow a page to write to the clipboard only then). The button turns green and says "Copied" for a moment.

|                                                                    Android                                                                    |                                                                     iOS                                                                     |                                                                     Web                                                                      |
|:---------------------------------------------------------------------------------------------------------------------------------------------:|:-------------------------------------------------------------------------------------------------------------------------------------------:|:--------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/password-generator/android.gif" width="240" alt="Turning on symbols, a longer length, a passphrase and copying on Android"> | <img src="../.media/password-generator/ios.gif" width="240" alt="Turning on symbols, a longer length, a passphrase and copying on an iPhone"> | <img src="../.media/password-generator/web.gif" width="240" alt="Turning on symbols, a longer length, a passphrase and copying in a browser"> |

The same code runs on macOS, Windows and Linux too. Android 13 and later show their own preview of what was copied,
as in the recording.

The word list was written for this app: 1,024 short, common English words of 3 to 7 letters, lowercase, easy to spell,
no repeats. It is part of this repo, under its MIT license. To use a longer list, such as the
[EFF's large wordlist](https://www.eff.org/dice) (7,776 words, about 12.9 bits each), put one word per line in
`assets/words.txt`: the meter counts whatever list it finds. The monospaced font is
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) (SIL Open Font License, in `assets/fonts/`), loaded with
[`Page.fonts`](https://flet.dev/docs/controls/page#flet.Page.fonts).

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

- [Clipboard docs](https://flet.dev/docs/services/clipboard)
- [CopyToClipboard](https://flet.dev/docs/types/copytoclipboard)
- [ActionControl](https://flet.dev/docs/controls/actioncontrol)
- [Text](https://flet.dev/docs/controls/text)
- [Slider](https://flet.dev/docs/controls/slider)
- [Switch](https://flet.dev/docs/controls/switch)
- [Animation](https://flet.dev/docs/types/animation)
- [secrets module](https://docs.python.org/3/library/secrets.html)

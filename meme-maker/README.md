# Meme maker

Type a top and a bottom line, and [Pillow](https://python-pillow.org) draws the meme while you type: big upper-case
letters in the bold Anton font, outlined so they stay readable on any photo. A long line shrinks until it fits, then
splits into two balanced lines. On a phone or a computer it all runs inside the app: no upload.

- **Pillow does the drawing.** `ImageFont.truetype()` loads Anton, `font.getlength()` measures a line, and the size
  drops 2 px at a time until the line fits 92% of the photo's width. When it gets small, the words split into two
  lines of about the same width, which keep shrinking until both fit. `ImageDraw.text()` writes each line with
  `stroke_width` and `stroke_fill`, which make the outline.
- **The preview** is an [`Image`](https://flet.dev/docs/controls/image) whose
  [`src`](https://flet.dev/docs/controls/image#flet.Image.src) is the JPEG bytes Pillow just made, with
  [`gapless_playback`](https://flet.dev/docs/controls/image#flet.Image.gapless_playback) so it doesn't flicker. The
  drawing runs in a thread (`asyncio.to_thread`) and redraws at most 8 times a second: letters you type meanwhile
  wait, and the next frame shows the latest text. The chips under the preview show each line's font size and how
  long Pillow took.
- **Type** in the two [`TextField`](https://flet.dev/docs/controls/textfield)s. Their
  [`capitalization`](https://flet.dev/docs/controls/textfield#flet.TextField.capitalization) asks phone keyboards for
  capitals. On Android and iOS the chips and photos step aside while a field has the focus
  ([`on_focus`](https://flet.dev/docs/controls/textfield#flet.TextField.on_focus) and
  [`on_blur`](https://flet.dev/docs/controls/textfield#flet.TextField.on_blur)), so the meme stays in view above the
  keyboard.
- **Tap a photo** to put the same text on the vulture, the pug or the bear, which come with the app in `assets/`.
- **The + tile** picks your own photo with a [`PickFiles`](https://flet.dev/docs/types/pickfiles) action, which
  opens the dialog during the tap itself, the only time a browser (Safari above all) allows it. The photo arrives in
  [`FilePicker.on_result`](https://flet.dev/docs/services/filepicker#flet.FilePicker.on_result) with its
  [`bytes`](https://flet.dev/docs/types/filepickerfile#flet.FilePickerFile.bytes), on every platform. Big photos are
  shrunk to 1200 px, so a redraw stays quick. Pillow reads JPEG and PNG photos, but not HEIC (the format of an iPhone
  camera's photos): for a file it can't read, the app says so in a [`SnackBar`](https://flet.dev/docs/controls/snackbar).
- **The two round buttons** set the text to white with a black outline, or black with a white outline.
- **Save PNG** draws the full-size meme as a PNG (in a thread too) and hands it to
  [`save_file()`](https://flet.dev/docs/services/filepicker#flet.FilePicker.save_file): a save dialog on desktop, the
  system's "save to" screen on Android, the Files app's save sheet on iOS. In a browser the PNG is downloaded, and the
  button says "Downloaded".

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/meme-maker/android.gif" width="240" alt="Typing a top and a bottom line on a pug photo, switching photos and text color, picking a photo and saving the PNG on Android"> | <img src="../.media/meme-maker/ios.gif" width="240" alt="Typing a top and a bottom line on a pug photo, switching photos and text color and saving the PNG to Files on an iPhone"> | <img src="../.media/meme-maker/web.gif" width="240" alt="Typing both lines, switching photos and text color, picking a photo and downloading the PNG in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window (on Linux, the save and open dialogs
need [Zenity](https://help.gnome.org/users/zenity/stable/)).

Photos from [Unsplash](https://unsplash.com/license) (Unsplash License), via [Lorem Picsum](https://picsum.photos):
vulture by [Niko Virtanen](https://nikovirtanen.com), pug by
[Matthew Wiebe](https://unsplash.com/photos/2Ts5HnA67k8), bear by
[Adam Willoughby-Knox](https://unsplash.com/photos/_snqARKTgoc), and, picked in the web recording, the fjord by
[Alexey Topolyanskiy](https://unsplash.com/photos/-oWyJoSqBRM). The photo picked in the Android recording is NASA's
Apollo 11 crew portrait (public domain). [Anton](https://github.com/googlefonts/AntonFont) is by the Anton Project
Authors, under the SIL Open Font License (`assets/OFL.txt`).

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

On Android and iOS, `flet build` takes Pillow from [pypi.flet.dev](https://pypi.flet.dev), which has it built for
phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)). There's no static web
build (`flet build web`): it runs Python inside the browser and packs `assets/` for the browser only, so Python can't
open the photos and the font there. In a browser, serve it with `uv run flet run --web` (or deploy it as a server
app): Pillow then draws on the server.

## Learn more

- [Image docs](https://flet.dev/docs/controls/image)
- [TextField](https://flet.dev/docs/controls/textfield)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [PickFiles](https://flet.dev/docs/types/pickfiles)
- [FilePickerFile](https://flet.dev/docs/types/filepickerfile)
- [SnackBar](https://flet.dev/docs/controls/snackbar)
- [Container](https://flet.dev/docs/controls/container)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)

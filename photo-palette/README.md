# Photo palette

Find the main colors of a photo and copy them as hex codes. The colors come from k-means clustering written in a few
lines of [NumPy](https://numpy.org): start from a few random pixel colors, give every pixel to the closest one, move
each color to the average of its pixels, and repeat. No AI model and no server: it runs inside the app, in a few
milliseconds.

- [Pillow](https://python-pillow.org) makes a 96x72 copy of the photo (6,912 pixels). One broadcast subtraction gives
  every pixel's distance to all the centers at once, and `argmin` picks the nearest. After 12 rounds, counting each
  center's pixels gives its share of the photo. It runs in `asyncio.to_thread`, so the app never stalls, and the
  badge on the photo says how long it took.
- The colors show as tall swatches, biggest share first, with the share on top and the hex code turned on its side
  by a [`RotatedBox`](https://flet.dev/docs/controls/rotatedbox). Each swatch is a
  [`Container`](https://flet.dev/docs/controls/container) with
  [`animate`](https://flet.dev/docs/controls/container#flet.Container.animate) set, so a new color slides in by itself,
  each swatch a little later than the one before.
- The bar under the photo splits into the colors' shares. It's one `Container` whose
  [`gradient`](https://flet.dev/docs/controls/container#flet.Container.gradient) is a
  [`LinearGradient`](https://flet.dev/docs/types/lineargradient) with two
  [`stops`](https://flet.dev/docs/types/gradient#flet.Gradient.stops) per color that meet, so the colors don't blend.
- **Tap a swatch** to copy its hex code, and a [`SnackBar`](https://flet.dev/docs/controls/snackbar) confirms it.
  **Copy all** copies the whole palette (`#0360C1, #0652AD, ...`). Both copy with a
  [`CopyToClipboard`](https://flet.dev/docs/types/copytoclipboard) set as the control's
  [`action`](https://flet.dev/docs/controls/actioncontrol#flet.ActionControl.action): the app copies during the tap
  itself instead of waiting for Python, which is the only time a browser (Safari above all) lets a page write to the
  clipboard. On phones and desktop it works like
  [`Clipboard().set()`](https://flet.dev/docs/services/clipboard#flet.Clipboard.set).
- **Colors** picks how many colors to find, from 3 to 10. The [`Slider`](https://flet.dev/docs/controls/slider)
  shows the number in its [`label`](https://flet.dev/docs/controls/slider#flet.Slider.label) while you drag, and the
  palette is found again when you let go
  ([`on_change_end`](https://flet.dev/docs/controls/slider#flet.Slider.on_change_end)).
- **Tap a sample photo** (a jellyfish, petunias, lilies) to find its colors. They come with the app, so it works
  offline, in `photos/` rather than `assets/`: Python reads them itself, and a static web build gives Python no access
  to `assets/`. The photo fades over in an [`AnimatedSwitcher`](https://flet.dev/docs/controls/animatedswitcher).
- **The + tile** picks your own photo with a [`PickFiles`](https://flet.dev/docs/types/pickfiles) action, which
  opens the dialog during the tap itself too. The photo arrives in
  [`FilePicker.on_result`](https://flet.dev/docs/services/filepicker#flet.FilePicker.on_result) with its
  [`bytes`](https://flet.dev/docs/types/filepickerfile#flet.FilePickerFile.bytes), on every platform; tap the tile
  again to pick another. Pillow reads JPEG and PNG photos, but not HEIC (the format of an iPhone camera's photos):
  for a file it can't read, the app says so.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/photo-palette/android.gif" width="240" alt="Copying a color and the whole palette, then 10 and 5 colors of other photos, on Android"> | <img src="../.media/photo-palette/ios.gif" width="240" alt="Copying a color and the whole palette, then 10 and 5 colors of other photos, on an iPhone"> | <img src="../.media/photo-palette/web.gif" width="240" alt="Copying a color and the whole palette, changing the number of colors and picking a photo in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window. In a browser, copying needs a secure
page: `https`, or `localhost` as with `uv run flet run --web`. Browsers turn the clipboard off on plain `http` pages
from another address (a phone opening your computer's IP, for example), and there the app says so instead of
confirming a copy. Photos from [Unsplash](https://unsplash.com/license) (Unsplash License), via
[Lorem Picsum](https://picsum.photos): jellyfish by [Marat Gilyadzinov](https://unsplash.com/photos/wpTWYBll4_w),
petunias by [Steven Spassov](https://unsplash.com/photos/tVIqMgGlAG0), lilies by
[Cas Cornelissen](https://unsplash.com/photos/G2UTNecskWg), and, picked in the web recording, a fjord by
[Alexey Topolyanskiy](https://unsplash.com/photos/-oWyJoSqBRM).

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

On Android and iOS, `flet build` takes NumPy and Pillow from [pypi.flet.dev](https://pypi.flet.dev), which has them
built for phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)).

## Learn more

- [Clipboard docs](https://flet.dev/docs/services/clipboard)
- [CopyToClipboard](https://flet.dev/docs/types/copytoclipboard)
- [ClientAction](https://flet.dev/docs/types/clientaction)
- [Container](https://flet.dev/docs/controls/container)
- [LinearGradient](https://flet.dev/docs/types/lineargradient)
- [Slider](https://flet.dev/docs/controls/slider)
- [SnackBar](https://flet.dev/docs/controls/snackbar)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [PickFiles](https://flet.dev/docs/types/pickfiles)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)

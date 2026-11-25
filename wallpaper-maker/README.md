# Wallpaper maker

Python paints a phone wallpaper, then sets it as your Android home or lock screen. Every design is generated art:
NumPy paints it and Pillow turns it into an image, so there are no photos and nothing to download.

- **Three styles:** pick one in a [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton). *Aurora* paints
  curtains of light over two mountain ridges and a starry sky, *Silk* soft color fields that flow into each other,
  and *Dunes* a low sun over five rolling dunes. NumPy paints each one on a small 270 x 600 grid, mixing the colors in
  the OKLab color space so they blend without turning muddy, and Pillow scales it up smoothly to 1080 x 2400.
- **New design** paints new shapes in the same style and colors; **New colors** paints the same shapes with another
  of eight palettes. A random seed draws the shapes and the palette colors them, so each can change on its own.
- **The preview** shows the design in a phone frame
  ([`aspect_ratio`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.aspect_ratio)) with a mock clock
  and app icons. A new design fades in over the old one: each design is a new
  [`Image`](https://flet.dev/docs/controls/image) in an
  [`AnimatedSwitcher`](https://flet.dev/docs/controls/animatedswitcher). The background glow takes the palette's
  color through the [`Container`](https://flet.dev/docs/controls/container)'s
  [`animate`](https://flet.dev/docs/controls/container#flet.Container.animate).
- **Go back** to any of the last six designs by tapping its thumbnail.
- **Set as wallpaper** (on Android) opens a [`BottomSheet`](https://flet.dev/docs/controls/bottomsheet) that asks
  where it goes: **Home screen**, **Lock screen** or **Home and lock screens**. The app renders the full-size PNG with
  a touch of film grain (against color banding), saves it in the app's storage (`FLET_APP_STORAGE_DATA`), and hands it
  to Android's `WallpaperManager.setStream()` through
  [Pyjnius](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus), with `FLAG_SYSTEM`,
  `FLAG_LOCK` or both. A banner then says where it went.
- **Kept between launches:** Android restarts the app a moment after its wallpaper changes, so the app saves the
  thumbnail row and the shown design with
  [`SharedPreferences.set()`](https://flet.dev/docs/services/sharedpreferences#flet.SharedPreferences.set) after every
  change and repaints them at start ([`get()`](https://flet.dev/docs/services/sharedpreferences#flet.SharedPreferences.get)).
  The app comes back showing the same design, with the banner again.

| Android | Web |
| :---: | :---: |
| <img src="../.media/wallpaper-maker/android.gif" width="240" alt="Painting new designs, setting a Dunes design as the home and lock screen, then the Android home screen"> | <img src="../.media/wallpaper-maker/web.gif" width="240" alt="Painting new designs and styles in a browser, where setting the wallpaper says Android only"> |

The same code runs on iOS, macOS, Windows and Linux too, and paints the same art there. It sets the wallpaper only
on Android, through Android's own Java API, so on the other platforms **Set as wallpaper** says so in the banner
instead.

Pyjnius is an Android-only dependency in `pyproject.toml` (marker `platform_system == 'Android'`), pinned to `1.7.0`
(the Flet build of it), and the `android.permission.SET_WALLPAPER` permission is set under
`[tool.flet.android.permission]`.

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

Only Android sets the wallpaper (`flet debug android` above, or `flet build apk` below); everywhere else the app
paints and previews the designs.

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

- [Pyjnius in Flet apps](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus)
- [SharedPreferences](https://flet.dev/docs/services/sharedpreferences)
- [Image](https://flet.dev/docs/controls/image)
- [AnimatedSwitcher](https://flet.dev/docs/controls/animatedswitcher)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [BottomSheet](https://flet.dev/docs/controls/bottomsheet)
- [ListTile](https://flet.dev/docs/controls/listtile)
- [Container](https://flet.dev/docs/controls/container)

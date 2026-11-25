# Mandelbrot dive

Dive into the Mandelbrot set: tap anywhere and the app zooms 3× around your finger, with endless detail at every
depth. The set comes from one tiny rule: take a number, square it, add a constant `c`, and repeat. Points `c` where
the numbers stay small belong to the set (black); the others are colored by how fast they fly off. It's a few lines of
[NumPy](https://numpy.org) and [Pillow](https://python-pillow.org), and it runs inside the app: no server.

- NumPy runs `z = z * z + c` for every pixel at once. Pixels that escape get a smooth count from the log of their
  size and leave the arrays, so each round only touches the points still undecided. Deeper views get more
  iterations (the **Iterations** number) to keep their edges sharp.
- The counts pick colors from a 1,024-color palette, and Pillow saves the array as PNG bytes, which an
  [`Image`](https://flet.dev/docs/controls/image) shows as they are (its
  [`src`](https://flet.dev/docs/controls/image#flet.Image.src) takes bytes), with
  [`gapless_playback`](https://flet.dev/docs/controls/image#flet.Image.gapless_playback) so it doesn't flicker
  between views.
- **Tap the picture** to zoom in 3×: the point you tapped stays under your finger. A
  [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) reports where
  ([`on_tap_up`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_tap_up)). A copy of the old
  picture zooms in at once ([`scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.scale) with
  [`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale)), then fades
  away ([`animate_opacity`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_opacity)) over a
  quick half-resolution preview, and the full view follows. The math runs in a thread (`asyncio.to_thread`), so the
  app keeps animating while NumPy works. The panel shows the **Zoom**, how long the full view took to **Render**, and
  the coordinates of the center.
- **Hold the picture** to zoom out 3× around your finger
  ([`on_long_press_start`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_long_press_start));
  with a mouse, a right-click does it too
  ([`on_secondary_tap_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_secondary_tap_down)).
  **Back** returns to the view before your last move, and **Reset** to the whole set.
- **Jump to** a famous place: the **Seahorses** of the seahorse valley, the **Elephants** of the elephant valley, a
  **Mini set** (a tiny copy of the whole set) and a **Spiral** 2,187× deep.
- **Tap a palette** to recolor the view: Classic, Fire, Ice or Neon. Each swatch is a
  [`Container`](https://flet.dev/docs/controls/container) with a
  [`gradient`](https://flet.dev/docs/controls/container#flet.Container.gradient) of the palette's colors. The app
  keeps the escape counts of the view on screen, so a new palette only repaints them, without NumPy iterating again.
- The window can take any size: when the picture's size changes
  ([`on_size_change`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.on_size_change)), the view is
  drawn again for its new shape. The zoom stops at 4,782,969× (3¹⁴), where views need over a thousand iterations and
  get slow; a [`SnackBar`](https://flet.dev/docs/controls/snackbar) says so.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/mandelbrot-dive/android.gif" width="240" alt="Tapping into the seahorse valley, a new palette, zooming out and a jump to a spiral on Android"> | <img src="../.media/mandelbrot-dive/ios.gif" width="240" alt="Tapping into the seahorse valley, a new palette, zooming out and a jump to a spiral on an iPhone"> | <img src="../.media/mandelbrot-dive/web.gif" width="240" alt="Clicking into the seahorse valley, the Fire palette, holding to zoom out, the Spiral in Neon and Reset in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window.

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
built for phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)). The static
website runs Python in the browser with [Pyodide](https://pyodide.org), which ships both; it has no threads, so there
`asyncio.to_thread` runs the drawing on the main loop.

## Learn more

- [Image docs](https://flet.dev/docs/controls/image)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [TapEvent](https://flet.dev/docs/types/tapevent)
- [LongPressStartEvent](https://flet.dev/docs/types/longpressstartevent)
- [Stack](https://flet.dev/docs/controls/stack)
- [Scale](https://flet.dev/docs/types/scale)
- [Container](https://flet.dev/docs/controls/container)
- [LinearGradient](https://flet.dev/docs/types/lineargradient)
- [ProgressBar](https://flet.dev/docs/controls/progressbar)
- [SnackBar](https://flet.dev/docs/controls/snackbar)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)

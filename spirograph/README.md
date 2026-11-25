# Spirograph

The spirograph toy in a Python app: a small toothed wheel rolls inside a toothed ring, and a pen in the wheel draws
loops that close into a pattern. NumPy computes the pen's whole path in a few lines, and a
[`Canvas`](https://flet.dev/docs/controls/canvas) draws it as a glowing line while the wheel rolls around the ring.

- `spirograph()` is the math: `math.gcd(ring, wheel)` says when the curve closes (the wheel goes around
  `wheel / gcd` times, and the curve has `ring / gcd` petals), then `np.linspace`, `np.cos` and `np.sin` give every
  point of the path at once.
- **Ring teeth, Wheel teeth and Pen offset** are three [`Slider`](https://flet.dev/docs/controls/slider)s. While one
  moves ([`on_change`](https://flet.dev/docs/controls/slider#flet.Slider.on_change)), the gears resize and a faint
  preview of the new curve shows; when you let go
  ([`on_change_end`](https://flet.dev/docs/controls/slider#flet.Slider.on_change_end)), the pen draws it. The counters
  show the petals and the laps.
- The line is [`Points`](https://flet.dev/docs/controls/canvas/points) shapes in
  [`POLYGON`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.POLYGON) mode, each piece stroked four
  times, from wide and faint to thin and white, which makes it glow. A
  [`PaintLinearGradient`](https://flet.dev/docs/types/paintlineargradient) on each piece
  ([`gradient`](https://flet.dev/docs/types/paint#flet.Paint.gradient)) runs the colors along the curve.
- The pen draws about 30 frames a second in a task started with
  [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task). The line grows in about a dozen pieces:
  finished pieces go to a Canvas marked as an
  [isolated control](https://flet.dev/docs/cookbook/custom-controls#isolated-controls), which `page.update()` skips,
  so each frame only sends the newest piece, the wheel and the pen.
- **Draw** draws the curve again, **Random** picks a new design (3 to 16 laps) and draws it, and the four **color**
  swatches recolor the line, even while it draws.
- **Stack** keeps each curve on the board when you change the design, so new curves draw on top of the old ones (up
  to five stay; the oldest goes first). Each kept curve gets a canvas of its own that is never compared again, so a
  full board draws as smoothly as an empty one. **Clear** empties the board.
- The board fills the room it gets and redraws at the new size when the canvas reports one
  ([`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize)), so it fits a phone, a resized
  window or a browser.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/spirograph/android.gif" width="240" alt="Drawing a flower, dragging a slider, recoloring and stacking random designs on Android"> | <img src="../.media/spirograph/ios.gif" width="240" alt="Drawing a flower, dragging a slider, recoloring and stacking random designs on an iPhone"> | <img src="../.media/spirograph/web.gif" width="240" alt="Dragging a slider, recoloring and stacking random designs in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window, driven with the mouse.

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

- [Canvas docs](https://flet.dev/docs/controls/canvas)
- [Points](https://flet.dev/docs/controls/canvas/points)
- [PointMode](https://flet.dev/docs/types/pointmode)
- [Paint](https://flet.dev/docs/types/paint)
- [PaintLinearGradient](https://flet.dev/docs/types/paintlineargradient)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)
- [Slider](https://flet.dev/docs/controls/slider)
- [Custom controls](https://flet.dev/docs/cookbook/custom-controls)

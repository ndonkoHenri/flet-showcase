# Harmonograph

The old drawing machine in a Python app: two pendulums swing at right angles, one left-right and one forward-back,
and together they move a pen over a sheet of paper. Friction slowly calms them, so the line spirals inward into a
figure that looks woven. NumPy computes the pen's whole path in a few lines, and a
[`Canvas`](https://flet.dev/docs/controls/canvas) draws it as ink while two little pendulums under the paper swing
along.

- `harmonograph()` is the math: `np.linspace` gives the time of every point, each pendulum is two `np.sin` waves a
  hair apart in speed (that's what slowly turns the figure), and `np.exp(-friction * t)` makes both swings die down.
- The ink is one [`Points`](https://flet.dev/docs/controls/canvas/points) shape in
  [`POLYGON`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.POLYGON) mode. About 30 times a second, a
  task started with [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task) replaces it with a longer
  slice of the path, and a small nib marks where the pen is. When the figure is done, the task ends: nothing is
  redrawn until you change something.
- **The ratio chips** (2:3, 3:4, 1:2, 5:4) pick how many times each pendulum swings for the other. Each ratio has its
  own ink: the old figure fades out
  ([`animate_opacity`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_opacity)) and the pen
  draws the new one on a fresh sheet.
- **Phase** and **Friction** are two [`Slider`](https://flet.dev/docs/controls/slider)s. While one moves
  ([`on_change`](https://flet.dev/docs/controls/slider#flet.Slider.on_change)), NumPy recomputes every point and the
  finished figure bends with it, live. Less friction keeps the pendulums swinging longer, so the figure fills the
  paper; more friction pulls it into a tight knot.
- The two little pendulums are small canvases with a [`Line`](https://flet.dev/docs/controls/canvas/line) for the
  rod, a [`Circle`](https://flet.dev/docs/controls/canvas/circle) for the bob and an
  [`Arc`](https://flet.dev/docs/controls/canvas/arc) that shows how far each one still swings. The panel shows the
  ratio, how much swing is left and how many points the pen has drawn.
- **Pause** stops the pen where it is and **play** lets it go on from there (one
  [`IconButton`](https://flet.dev/docs/controls/iconbutton) with a
  [`selected_icon`](https://flet.dev/docs/controls/iconbutton#flet.IconButton.selected_icon)); **Draw again** starts
  the figure over. On desktop and in a browser, **Space** pauses and **R** draws again
  ([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)).
- The paper's grain is drawn on a Canvas marked as an
  [isolated control](https://flet.dev/docs/cookbook/custom-controls#isolated-controls), which `page.update()` skips,
  so each frame only sends the ink. The figure fits whatever room the paper gets
  ([`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize)), so it suits a phone, a resized
  window or a browser.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/harmonograph/android.gif" width="240" alt="Drawing a 2:3 figure, switching to 3:4, bending the phase and pausing on Android"> | <img src="../.media/harmonograph/ios.gif" width="240" alt="Drawing a 2:3 figure, switching to 3:4, bending the phase and pausing on an iPhone"> | <img src="../.media/harmonograph/web.gif" width="240" alt="Switching ratios, dragging the sliders and drawing again in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window, driven with the mouse and the keys.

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
- [Arc](https://flet.dev/docs/controls/canvas/arc)
- [Paint](https://flet.dev/docs/types/paint)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)
- [Slider](https://flet.dev/docs/controls/slider)
- [IconButton](https://flet.dev/docs/controls/iconbutton)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [Custom controls](https://flet.dev/docs/cookbook/custom-controls)

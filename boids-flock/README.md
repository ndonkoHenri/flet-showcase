# Boids flock

150 birds flock on the screen from three simple rules, Craig Reynolds' classic boids: don't crowd your neighbors
(separation), fly the way they fly (alignment) and stay close to them (cohesion). Nobody leads, yet within seconds
the birds gather into flocks that turn and swirl together. NumPy steers every bird at once, and one
[`Canvas`](https://flet.dev/docs/controls/canvas) draws each frame.

- `flock_step()` is the whole simulation. Positions and velocities are two NumPy arrays of shape (birds, 2); one
  subtraction gives the offset from every bird to every other bird, and `dist < VIEW` says who sees whom. Averages
  over that table give each bird its neighbors' mean heading (alignment) and middle (cohesion), the closest ones
  push it away (separation), and the three pushes are added to its velocity, with its speed kept between a min and
  a max. Birds near a side turn back softly.
- Each bird is an arrowhead colored by the way it flies, so a flock that flies together shares one color, and a
  short, fading trail shows where it came from. A frame is a few dozen
  [`Points`](https://flet.dev/docs/controls/canvas/points) shapes in the canvas
  [`shapes`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.shapes): one per color, drawn as line segments
  with [`PointMode.LINES`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.LINES), instead of hundreds
  of controls. The canvas tells the app its size through
  [`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize), so the sky fits any screen.
- **Tap the sky** (click it on a computer) and the birds near that point burst away, faster than usual, then
  regroup. A [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) set as the canvas
  [`content`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.content) gets the point from
  [`on_tap_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_tap_down)'s
  [`local_position`](https://flet.dev/docs/types/tapevent#flet.TapEvent.local_position), and a white ring
  ([`Circle`](https://flet.dev/docs/controls/canvas/circle)) shows where.
- **Each rule has a [`Slider`](https://flet.dev/docs/controls/slider)** from 0 to 2 times its usual strength. Tap a
  rule's name ([`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click) of a chip) to switch
  it off and on: without alignment every bird flies its own way and the colors break into confetti, until you
  switch it back on.
- **Birds** sets how many there are, from 20 to 300: new birds join at random spots, and the last ones fly off.
  **Pause** freezes the sky (and **Resume** goes on), and **Reset** scatters 150 fresh birds with every rule back at
  1.0. The top corner shows how long Python takes for each frame.
- The birds move in a small loop, 30 frames a second, started with
  [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task). In a browser, it pauses while the page is
  disconnected ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)), goes on when it
  reconnects ([`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops when the session
  ends ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)), so a closed tab doesn't keep the server
  busy.

|                                                                     Android                                                                     |                                                                       iOS                                                                       |                                                                     Web                                                                     |
|:-----------------------------------------------------------------------------------------------------------------------------------------------:|:-----------------------------------------------------------------------------------------------------------------------------------------------:|:-------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/boids-flock/android.gif" width="240" alt="Tapping the flock twice, switching Alignment off and on, then 300 birds on Android"> | <img src="../.media/boids-flock/ios.gif" width="240" alt="Tapping the flock twice, switching Alignment off and on, then 300 birds on an iPhone"> | <img src="../.media/boids-flock/web.gif" width="240" alt="Clicking the flock, switching Alignment off and on, then 300 birds in a browser"> |

The same code runs on macOS, Windows and Linux too, with the mouse, in a phone-shaped window.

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
- [Circle](https://flet.dev/docs/controls/canvas/circle)
- [PointMode](https://flet.dev/docs/types/pointmode)
- [Paint](https://flet.dev/docs/types/paint)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [TapEvent](https://flet.dev/docs/types/tapevent)
- [Slider](https://flet.dev/docs/controls/slider)

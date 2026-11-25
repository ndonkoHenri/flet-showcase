# Double pendulum

A double pendulum is a pendulum hanging from another pendulum. It follows a few exact laws of physics, yet it's
famous for being unpredictable: start two of them almost the same way, and after a few seconds they do completely
different things. That's chaos. This app releases two of them, the pink one a thousandth of a degree further out,
and lets you watch them swing as one, then split.

- Both pendulums live in one NumPy array of shape (2, 4): two angles and two angular speeds each. `derivs()` gets
  the accelerations of both from the real equations of motion in one call, and `rk4()` moves them forward with
  Runge-Kutta steps of 1/240 s. The steps have a fixed size, so the motion is the same on every device, however
  fast it draws.
- One [`Canvas`](https://flet.dev/docs/controls/canvas) draws each frame, about 30 times a second: fading
  [`Path`](https://flet.dev/docs/controls/canvas/path) trails behind the lower bobs, then the rods
  ([`Points`](https://flet.dev/docs/controls/canvas/points) with
  [`PointMode.POLYGON`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.POLYGON)) and the bobs
  ([`Circle`](https://flet.dev/docs/controls/canvas/circle)), with a soft glow from the paint's
  [`blur_image`](https://flet.dev/docs/types/paint#flet.Paint.blur_image). The app replaces the canvas
  [`shapes`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.shapes) each frame and sizes them from the
  room the canvas reports through
  [`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize).
- The chart under them plots the gap between the lower bobs on a log scale, from a hundredth of a millimeter to
  meters, in a second canvas. Its line fades from cyan to pink with a
  [`PaintLinearGradient`](https://flet.dev/docs/types/paintlineargradient). Chaos makes the gap grow
  exponentially, so the line climbs almost straight, and the title says when they split (the gap passes 25 cm).
- **Release** sets them swinging, **Pause** and **Resume** stop and go on, and **Restart** starts over from the same
  pose.
- **Apart by** ([`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton)) picks how much further out the
  pink one starts: 0.001°, 0.01°, 0.1° or 1°. A start ten times further apart splits them sooner, but only
  by a few seconds: the gap grows exponentially, so a smaller one catches up fast.
- **Drag a bob** (finger or mouse) to pose both pendulums: the middle bob turns the upper arms, the lower bob the
  lower arms, in whole degrees. A [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) set as the
  canvas [`content`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.content) picks the bob nearest to the
  touch in [`on_pan_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_down) and
  moves it in [`on_pan_start`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_start) and
  [`on_pan_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_update). Grab them
  while they swing to catch them where they are.
- The frames come from a small loop started with
  [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task). In a browser, it pauses while the page is
  disconnected ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)), goes on when it
  reconnects ([`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops when the session
  ends ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)).

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/double-pendulum/android.gif" width="240" alt="Dragging the lower bob, releasing both pendulums and watching them split on Android"> | <img src="../.media/double-pendulum/ios.gif" width="240" alt="Dragging the lower bob, releasing both pendulums and watching them split on an iPhone"> | <img src="../.media/double-pendulum/web.gif" width="240" alt="Dragging the lower bob, releasing both pendulums and watching them split in a browser"> |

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

## Learn more

- [Canvas docs](https://flet.dev/docs/controls/canvas)
- [Path](https://flet.dev/docs/controls/canvas/path)
- [Points](https://flet.dev/docs/controls/canvas/points)
- [Circle](https://flet.dev/docs/controls/canvas/circle)
- [Paint](https://flet.dev/docs/types/paint)
- [PaintLinearGradient](https://flet.dev/docs/types/paintlineargradient)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragStartEvent](https://flet.dev/docs/types/dragstartevent)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [Segment](https://flet.dev/docs/controls/segment)

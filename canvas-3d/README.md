# 3D on a 2D Canvas

A shaded donut, cube or sphere spins on a flat [`Canvas`](https://flet.dev/docs/controls/canvas). A canvas only
draws flat shapes, so the 3D is a trick of math: turn every corner in space, make the far ones a little smaller, paint
the faces from back to front and color each one by how much it faces a lamp. NumPy does that for hundreds of faces
at once, 30 times a second.

- `project()` is the whole renderer. NumPy turns every corner of the mesh with one rotation matrix built from two
  angles, divides by the distance to the eye for perspective, and sorts the faces from far to near with
  `np.argsort` (the painter's algorithm). Each face's brightness is the dot product of its normal with the light's
  direction, plus a small shine, and picks a color from a 256-step ramp.
- In **solid** mode, each face turned toward the eye is a filled four-corner
  [`Path`](https://flet.dev/docs/controls/canvas/path) in the canvas
  [`shapes`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.shapes); faces turned away are skipped.
- **Wireframe** shows every edge instead, the hidden side faint: a few
  [`Points`](https://flet.dev/docs/controls/canvas/points) shapes drawn as line segments with
  [`PointMode.LINES`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.LINES), one per shade of the
  light, instead of one shape per face.
- **Drag to spin it**, with a finger or the mouse. A [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector)
  over the canvas turns the solid by each
  [`on_pan_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_update)'s
  [`local_delta`](https://flet.dev/docs/types/dragupdateevent#flet.DragUpdateEvent.local_delta): sideways spins it,
  up and down tilts it. On release, it keeps the finger's
  [`velocity`](https://flet.dev/docs/types/dragendevent#flet.DragEndEvent.velocity) and slowly calms down.
- **Torus, Cube, Sphere** switch the solid ([`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click)
  of a container), and the new one grows in. The badge in the corner shows its number of faces and the frames per
  second.
- **Auto-spin** ([`Switch`](https://flet.dev/docs/controls/switch)) on: after a flick, the solid settles back into a
  gentle spin and springs back to its resting tilt. Off: it slows to a stop and stays where you leave it, so you can
  look at it from any side.
- The [`Slider`](https://flet.dev/docs/controls/slider) under them moves the lamp around the solid, and the four dots
  change the light's color (mint, amber, violet, rose).
- The canvas tells the app its size through
  [`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize), so the solid stays centered on
  any screen. The frames come from a small loop started with
  [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task). In a browser, it pauses while the page is
  disconnected ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)), goes on when it
  reconnects ([`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops when the session
  ends ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)).

| Android | iOS | Web |
|:---:|:---:|:---:|
| <img src="../.media/canvas-3d/android.gif" width="240" alt="Flicking the torus, then a wireframe cube and an amber sphere on Android"> | <img src="../.media/canvas-3d/ios.gif" width="240" alt="Flicking the torus, then a wireframe cube and an amber sphere on an iPhone"> | <img src="../.media/canvas-3d/web.gif" width="240" alt="Dragging the torus with the mouse, then a wireframe cube and an amber sphere in a browser"> |

The same code runs on macOS, Windows and Linux too, where you drag with the mouse.

The code is in two files:

- `main.py`: the Flet app, with the canvas, the controls, the drag and the frame loop.
- `renderer.py`: the 3D math with NumPy (the solids, `project()` and the shading) and the canvas shapes it draws.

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
- [PointMode](https://flet.dev/docs/types/pointmode)
- [Paint](https://flet.dev/docs/types/paint)
- [PaintRadialGradient](https://flet.dev/docs/types/paintradialgradient)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [DragEndEvent](https://flet.dev/docs/types/dragendevent)
- [Switch](https://flet.dev/docs/controls/switch)
- [Slider](https://flet.dev/docs/controls/slider)

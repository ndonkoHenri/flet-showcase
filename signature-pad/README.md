# Signature pad

Sign with your finger or the mouse, and the ink behaves like a real pen: it stays smooth, thins out when you move
fast and gets bold when you slow down. Undo a stroke, pick another ink, and save the signature as a transparent PNG.

- A [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) over a
  [`Canvas`](https://flet.dev/docs/controls/canvas) follows the pen: each
  [`on_pan_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_update) adds one
  smooth curve, a [`Path`](https://flet.dev/docs/controls/canvas/path) whose
  [`elements`](https://flet.dev/docs/controls/canvas/path#flet.canvas.Path.elements) are a `MoveTo` and a
  `QuadraticTo`, from the last midpoint, through the last touch, to the new midpoint. That's why the line never looks
  jagged.
- **Thin when fast, bold when slow:** the speed is the distance between two
  [`local_position`](https://flet.dev/docs/types/dragupdateevent#flet.DragUpdateEvent.local_position)s divided by
  the time between their
  [`timestamp`](https://flet.dev/docs/types/dragupdateevent#flet.DragUpdateEvent.timestamp)s, and it sets each
  curve's [`stroke_width`](https://flet.dev/docs/types/paint#flet.Paint.stroke_width), from 7.5 px down to 1 px.
  The **Pen** meter at the top shows the width as you write. A tap
  ([`on_tap_up`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_tap_up)) leaves a dot, for
  the "i"s.
- The ink is spread over three canvases marked
  [isolated](https://flet.dev/docs/cookbook/custom-controls#isolated-controls): the finished strokes, the stroke being
  drawn, and its newest dozen pieces, the only ones sent with each touch. Each one goes out with its own
  [`update()`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.update), so a long signature stays as
  quick as the first stroke.
- **Undo** takes back the last stroke and **Clear** all of them. The three round buttons switch to blue, black or
  red ink: the whole signature takes the new [`color`](https://flet.dev/docs/types/paint#flet.Paint.color).
- **Save PNG** asks the ink canvas for a picture of itself:
  [`capture()`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.capture), then
  [`get_capture()`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.get_capture) returns PNG bytes,
  transparent around the ink. [Pillow](https://python-pillow.org) trims the empty space, and the card under
  the buttons shows the result ([`Image.src`](https://flet.dev/docs/controls/image#flet.Image.src) takes bytes) with
  its size. [`FilePicker`](https://flet.dev/docs/services/filepicker)'s
  [`save_file()`](https://flet.dev/docs/services/filepicker#flet.FilePicker.save_file) then saves `signature.png`:
  on phones and desktop you pick where it goes, in a browser it's downloaded. The guide line and its labels sit on
  another canvas under the ink, so they stay out of the PNG.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/signature-pad/android.gif" width="240" alt="Drawing straight strokes, undoing one, switching to black ink and saving on Android"> | <img src="../.media/signature-pad/ios.gif" width="240" alt="Drawing straight strokes, undoing one, switching to black ink and saving on an iPhone"> | <img src="../.media/signature-pad/web.gif" width="240" alt="Signing Ada Lovelace with the mouse, then saving the PNG in a browser"> |

The phone recordings are drawn with straight swipes by a test tool, so they show lines rather than handwriting; a
finger draws curves as smooth as the mouse in the browser. The same code runs on macOS, Windows and Linux too, in a
phone-shaped column. With a mouse, the pointer turns into a crosshair over the pad
([`mouse_cursor`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.mouse_cursor)), and Ctrl+Z
(Cmd+Z on a Mac) undoes the last stroke
([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)). In a browser the PNG is
captured at one pixel per point, on phones and desktop at three, for a sharper picture.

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

On Android and iOS, `flet build` takes Pillow from [pypi.flet.dev](https://pypi.flet.dev), which has it built for
phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)).

## Learn more

- [Canvas docs](https://flet.dev/docs/controls/canvas)
- [Path](https://flet.dev/docs/controls/canvas/path)
- [Paint](https://flet.dev/docs/types/paint)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [Isolated controls](https://flet.dev/docs/cookbook/custom-controls#isolated-controls)

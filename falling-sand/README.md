# Falling sand

Pour sand with your finger and watch it fall, slide and pile up into dunes. The box is a
[NumPy](https://numpy.org) grid of 100 cells across, and every grain follows two rules: if there is air below, fall;
if not, slide down to the side when there is room. NumPy applies them to all the grains at once, 8 times per frame,
30 frames a second.

- `settle()` is the whole simulation: `(above > 0) & (below == 0)` compares every row with the row under it and finds
  every grain with air below, and one assignment moves them all down. Blocked grains slide down-left or down-right
  the same way, in a random order, so the piles grow evenly on both sides.
- Each frame, [Pillow](https://python-pillow.org) turns the grid into a tiny palette PNG (one pixel per cell, empty
  cells transparent, a few KB), and one [`Image`](https://flet.dev/docs/controls/image) shows it: its
  [`src`](https://flet.dev/docs/controls/image#flet.Image.src) takes the bytes as they are, it scales them up with
  sharp pixels ([`filter_quality`](https://flet.dev/docs/controls/image#flet.Image.filter_quality)
  [`NONE`](https://flet.dev/docs/types/filterquality#flet.FilterQuality.NONE)) and
  [`gapless_playback`](https://flet.dev/docs/controls/image#flet.Image.gapless_playback) keeps the old frame until
  the new one is ready, so nothing flickers. One image instead of thousands of shapes.
- **Drag in the box** to pour. A [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) reports where
  the finger (or mouse) is ([`on_pan_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_down),
  [`on_pan_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_update)) and the app
  pours there until it lifts ([`on_pan_end`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_end),
  [`on_pan_cancel`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_cancel)). The sand's
  color moves slowly around the rainbow while you pour, so the piles grow in colored layers; the dot on **Sand**
  shows the color coming next.
- **Sand** and **Eraser** are the two [`Segment`](https://flet.dev/docs/controls/segment)s of a
  [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton): the app reads its
  [`selected`](https://flet.dev/docs/controls/segmentedbutton#flet.SegmentedButton.selected) value while you drag.
  The eraser empties a disk of cells, and the grains above it fall into the hole. The
  [`Slider`](https://flet.dev/docs/controls/slider) next to it sets the brush size, from 1 to 8 cells.
- **Pause** freezes time: the grains stop where they are, and sand you pour meanwhile hangs in the air until you
  press **Play**. **Shake** jolts the box (its [`offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.offset),
  [animated](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset)) and lets the top grains
  roll sideways for a moment, so the dunes slump into soft hills. **Clear** empties the box.
- An empty grid takes the box's shape, with square cells, from
  [`on_size_change`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.on_size_change).
- The simulation runs in a small loop started with
  [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task), which redraws only when a grain moved. In a
  browser, it pauses while the page is disconnected
  ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)), goes on when it reconnects
  ([`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops when the session ends
  ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)), so a closed tab doesn't keep the server
  busy.

| Android | iOS | Web |
|:---:|:---:|:---:|
| <img src="../.media/falling-sand/android.gif" width="240" alt="Pouring two rainbow dunes, shaking them flat, erasing a band and pouring sand while paused on Android"> | <img src="../.media/falling-sand/ios.gif" width="240" alt="Pouring two rainbow dunes, shaking them flat, erasing a band and pouring sand while paused on an iPhone"> | <img src="../.media/falling-sand/web.gif" width="240" alt="Pouring, shaking, erasing and pausing with the mouse in a browser"> |

The same code runs on macOS, Windows and Linux too, poured with the mouse, in a phone-shaped window.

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

- [Image docs](https://flet.dev/docs/controls/image)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [Segment](https://flet.dev/docs/controls/segment)
- [Slider](https://flet.dev/docs/controls/slider)
- [FilterQuality](https://flet.dev/docs/types/filterquality)

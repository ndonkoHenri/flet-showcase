# World clocks

Analog clocks for the cities you pick, all showing one moment in time. Python's own
[`zoneinfo`](https://docs.python.org/3/library/zoneinfo.html) turns that one timestamp into each city's local time
(`datetime.fromtimestamp(moment, ZoneInfo("Asia/Tokyo"))`), daylight saving time included, so the clocks can never
drift apart:

- Each clock is two [`Canvas`](https://flet.dev/docs/controls/canvas) controls in a
  [`Stack`](https://flet.dev/docs/controls/stack). The face (rim, ticks, a sun by day, a moon and stars by night) is
  light by day and dark at night, with a soft hour-long dawn and dusk. It is redrawn only when its daylight changes,
  or when [`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize) reports a new size. The
  hands are three [`Line`](https://flet.dev/docs/controls/canvas/line) shapes, redrawn about 30 times a second.
- **Drag the time slider** to travel through the reference city's day. Its track shows that day's night and daylight;
  [`on_change`](https://flet.dev/docs/controls/slider#flet.Slider.on_change) moves the shared moment, every hand
  sweeps along, and a line reads "9:00 in Berlin is 17:00 in Tokyo", with "the next day" when the date flips.
- **Tap a clock** to make it the reference: the slider now spans its day, and every other card shows how many hours
  it is ahead or behind, and whether it's already tomorrow there.
- **Now** eases every hand back to the real time, and the pill reads **Live** again.
- **Cities** opens a [`BottomSheet`](https://flet.dev/docs/controls/bottomsheet) with 20 well-known cities as
  [`Chip`](https://flet.dev/docs/controls/chip)s: tap one to add or remove its clock
  ([`on_select`](https://flet.dev/docs/controls/chip#flet.Chip.on_select)). Two to six clocks fit on screen.
- **12 h / 24 h** in a [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton) switches every time on
  screen between `5:00 PM` and `17:00`.
- The clock loop runs with [`page.run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task). In a browser, it
  pauses while the tab is away ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect),
  [`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops when the session ends
  ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)).

|                                                              Android                                                               |                                                                iOS                                                                 |                                                                Web                                                                 |
|:----------------------------------------------------------------------------------------------------------------------------------:|:----------------------------------------------------------------------------------------------------------------------------------:|:----------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/world-clocks/android.gif" width="240" alt="Dragging through the day, picking Tokyo, adding cities and going back to now on Android"> | <img src="../.media/world-clocks/ios.gif" width="240" alt="Dragging through the day, picking Tokyo, adding cities and going back to now on an iPhone"> | <img src="../.media/world-clocks/web.gif" width="240" alt="Dragging through the day, picking Tokyo, adding cities and going back to now in a browser"> |

The same code runs on macOS, Windows and Linux too. On wide windows, the app keeps a phone-sized column in the
middle. The time zone rules come from the [`tzdata`](https://pypi.org/project/tzdata/) package, since Android and
Windows don't ship them in a form `zoneinfo` can read.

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
- [Line](https://flet.dev/docs/controls/canvas/line)
- [Circle](https://flet.dev/docs/controls/canvas/circle)
- [Path](https://flet.dev/docs/controls/canvas/path)
- [Points](https://flet.dev/docs/controls/canvas/points)
- [Shadow](https://flet.dev/docs/controls/canvas/shadow)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)
- [Slider](https://flet.dev/docs/controls/slider)
- [Chip](https://flet.dev/docs/controls/chip)
- [BottomSheet](https://flet.dev/docs/controls/bottomsheet)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [zoneinfo](https://docs.python.org/3/library/zoneinfo.html), in Python's standard library

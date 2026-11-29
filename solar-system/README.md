# Solar system

The eight planets orbit the Sun at their real speeds, starting where they are today. Speed time up and the inner
planets race round while the outer ones barely move; drag the slider to any year from 1900 to 2200.

- Each planet's angle is its angle on January 1, 2000 plus `360 * years / period` degrees, with the real orbital
  periods, from Mercury's 0.24 years to Neptune's 164.8 (circular orbits, a good picture but not an ephemeris).
  Distances use `math.log`, so Neptune sits only 4.5 times as far out as Mercury instead of 78 times, and the
  whole system fits on a phone screen.
- An async loop started with [`page.run_task()`](https://flet.dev/docs/controls/page#flet.Page.run_task) moves the
  date by speed × elapsed time and redraws the planets on a [`Canvas`](https://flet.dev/docs/controls/canvas)
  30 times a second: a [`Circle`](https://flet.dev/docs/controls/canvas/circle) with a
  [`PaintRadialGradient`](https://flet.dev/docs/types/paintradialgradient) for each planet, and a trail of
  [`Arc`](https://flet.dev/docs/controls/canvas/arc)s as long as the ground it covered in the last 0.3 seconds.
  When a planet laps faster than that, its trail turns into a glowing ring.
- The stars, the orbits and the Sun sit on a second Canvas under the planets, marked
  [`@ft.control(isolated=True)`](https://flet.dev/docs/cookbook/custom-controls#isolated-controls):
  `page.update()` skips it, so each frame only sends the planets.
- **3 mo/s, 1 yr/s and 5 yr/s** set how fast the date runs. **Pause** stops the clock, and the **calendar** button
  goes back to today.
- **Drag the slider** to scrub through the years
  ([`on_change_start`](https://flet.dev/docs/controls/slider#flet.Slider.on_change_start),
  [`on_change`](https://flet.dev/docs/controls/slider#flet.Slider.on_change),
  [`on_change_end`](https://flet.dev/docs/controls/slider#flet.Slider.on_change_end)): the planets follow, and
  dragging backwards flips their trails. At 2200 the clock stops; play starts over from today.
- In a browser, the loop pauses while the tab is closed
  ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect),
  [`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops when the session ends
  ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)).

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/solar-system/android.gif" width="240" alt="Speeding time up to 5 years a second, then scrubbing back to 1925 on Android"> | <img src="../.media/solar-system/ios.gif" width="240" alt="Speeding time up to 5 years a second, then scrubbing back to 1925 on an iPhone"> | <img src="../.media/solar-system/web.gif" width="240" alt="Speeding time up to 5 years a second, then scrubbing back to 1925 in a browser"> |

The same code runs on macOS, Windows and Linux too.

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
- [Custom controls cookbook](https://flet.dev/docs/cookbook/custom-controls)
- [Circle](https://flet.dev/docs/controls/canvas/circle)
- [Arc](https://flet.dev/docs/controls/canvas/arc)
- [PaintRadialGradient](https://flet.dev/docs/types/paintradialgradient)
- [Slider](https://flet.dev/docs/controls/slider)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)

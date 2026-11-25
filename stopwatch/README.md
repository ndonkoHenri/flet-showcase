# Stopwatch

A stopwatch with laps: start it, take laps while it runs, stop it, and carry on or reset. Each lap goes on top of the
list with its own time and the total, and the fastest lap turns green, the slowest red.

- **Start** sets the clock running. A loop started once with
  [`page.run_task(clock_loop)`](https://flet.dev/docs/controls/page#flet.Page.run_task) redraws it while it runs:
  `clock_loop()` is a `while` loop that puts the time on the clock, then waits with `await asyncio.sleep(0.03)`. That's
  about 30 redraws a second, while the buttons keep working.
- **The time comes from the system's clock, not from counting loops.** Start notes `time.monotonic()`, and every
  redraw shows the seconds since then. A slow frame can't make the stopwatch fall behind, and a monotonic clock
  doesn't jump when the device's date or time zone changes.
- Each redraw sends just the clock with
  [`face.update()`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.update), not the whole page, which
  keeps a fast loop cheap. Every digit sits in a fixed-width cell, so the numbers don't jiggle as they change.
- **Lap** (left button) ends the current lap. The line under the clock shows the lap in progress, and the list shows
  each finished lap's own time and the total when it ended. With two laps or more, the fastest is green and the
  slowest red.
- **Stop** keeps the time: **Start** carries on from there, and the left button becomes **Reset**, which clears the
  time and the laps. The buttons ([`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click))
  dip a little when pressed
  ([`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale)).
- **On a keyboard,** Space starts and stops, L takes a lap and R resets
  ([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)). That's how it works on
  desktop and in a browser on a computer, along with the mouse.
- In a browser, the loop pauses its redraws while the tab is away
  ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect),
  [`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and ends with the session
  ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)). The time itself keeps going, like a real
  stopwatch.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/stopwatch/android.gif" width="240" alt="Starting the stopwatch, taking four laps and stopping it on Android"> | <img src="../.media/stopwatch/ios.gif" width="240" alt="Starting the stopwatch, taking four laps and stopping it on an iPhone"> | <img src="../.media/stopwatch/web.gif" width="240" alt="Starting the stopwatch, taking laps with the mouse and the L key, and stopping it with Space in a browser"> |

The same code runs on macOS, Windows and Linux too, with the mouse or the keyboard.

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

- [Async apps cookbook](https://flet.dev/docs/cookbook/async-apps)
- [Page](https://flet.dev/docs/controls/page)
- [Container](https://flet.dev/docs/controls/container)
- [Animation](https://flet.dev/docs/types/animation)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)

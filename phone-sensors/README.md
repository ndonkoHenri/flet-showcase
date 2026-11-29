# Phone sensors

Python asks Android for every sensor the phone has, through
[Pyjnius](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus), and shows the main
ones live: a bubble level, the gyroscope, a compass and the air pressure with an altitude.

- **Live tiles at the top** come from Flet's own sensor services:
  [`Accelerometer`](https://flet.dev/docs/services/accelerometer),
  [`Gyroscope`](https://flet.dev/docs/services/gyroscope),
  [`Magnetometer`](https://flet.dev/docs/services/magnetometer) and
  [`Barometer`](https://flet.dev/docs/services/barometer), each asked for a reading every 100 ms
  ([`interval`](https://flet.dev/docs/services/accelerometer#flet.Accelerometer.interval)). Each
  [`on_reading`](https://flet.dev/docs/services/accelerometer#flet.Accelerometer.on_reading) handler only stores the
  latest values ([`x`](https://flet.dev/docs/types/accelerometerreadingevent#flet.AccelerometerReadingEvent.x), ...,
  [`pressure`](https://flet.dev/docs/types/barometerreadingevent#flet.BarometerReadingEvent.pressure)), and a small loop
  redraws the screen 10 times a second. The bubble floats to the high side of the level and glides there with
  [`animate_position`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_position), the
  compass needle turns the short way with
  [`animate_rotation`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_rotation), and the
  altitude comes from the pressure (the standard atmosphere).
- **Scan** asks Android's `SensorManager` for its whole list: Pyjnius reaches the running activity (Flet names its
  class in the `MAIN_ACTIVITY_HOST_CLASS_NAME` environment variable), gets the sensor service, and loops over
  `getSensorList(Sensor.TYPE_ALL)` like a Python list. The rows slide in one by one
  ([`animate_offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset)), sorted by
  Android's groups: motion, position, environment and the rest. The four the tiles read get a **LIVE** badge, the
  others show their power draw. **Rescan** reads the list again.
- **The colored bar** under the count shows how many sensors each group has, in the groups' colors.
- **Tap a sensor** to open a [`BottomSheet`](https://flet.dev/docs/controls/bottomsheet) with what Android says about
  it: its type, range, resolution, fastest rate, power draw and whether it wakes the phone. Each row is a
  [`Container`](https://flet.dev/docs/controls/container) whose
  [`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click) finds its sensor in
  [`data`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.data).
- **No sensor?** Where the platform has no such sensor, its tile says so: the services report it with
  [`on_error`](https://flet.dev/docs/services/accelerometer#flet.Accelerometer.on_error).

| Android | Web |
| :---: | :---: |
| <img src="../.media/phone-sensors/android.gif" width="240" alt="Scanning the sensors of an Android emulator while it tilts in a circle, then scrolling the list and opening a sensor's details"> | <img src="../.media/phone-sensors/web.gif" width="240" alt="The bubble level and the gyroscope following a tilt in a browser, with the sensor list marked Android only"> |

The sensor list comes from Android's own Java API, so it shows on Android only. The same code runs on iOS, where the
four live tiles work on an iPhone (the iOS simulator has no sensors), and in a browser, which shares the accelerometer
and gyroscope only, on a phone (the web recording uses Chromium's sensor emulation). On macOS, Windows and Linux there
are no motion sensors to read, so the app shows the empty tiles and explains where the list comes from.

Pyjnius is set for Android builds only, under `[tool.flet.android] dependencies` in `pyproject.toml`, pinned to
`1.7.0` (the Flet build of it). iOS asks the user before an app reads the barometer, so `pyproject.toml` sets the
`NSMotionUsageDescription` message under `[tool.flet.ios.info]`.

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

Only Android lists the sensors (`flet debug android` above, or `flet build apk` below); phones and phone browsers
show the live tiles.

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

- [Pyjnius in Flet apps](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus)
- [Accelerometer](https://flet.dev/docs/services/accelerometer)
- [Gyroscope](https://flet.dev/docs/services/gyroscope)
- [Magnetometer](https://flet.dev/docs/services/magnetometer)
- [Barometer](https://flet.dev/docs/services/barometer)
- [AccelerometerReadingEvent](https://flet.dev/docs/types/accelerometerreadingevent)
- [SensorErrorEvent](https://flet.dev/docs/types/sensorerrorevent)
- [BottomSheet](https://flet.dev/docs/controls/bottomsheet)
- [Container](https://flet.dev/docs/controls/container)

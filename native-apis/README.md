# Native device info

Python reads the phone's own values straight from its native classes: Java on Android with
[Pyjnius](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus), Objective-C on iOS
with Pyobjus. Both libraries by the Kivy team turn a native class into a Python object, so `Build.MODEL` and
`UIDevice.currentDevice()` read like Python, and each row shows the call it made under its value.

- **On Android**, `autoclass("android.os.Build")` gives the device model and maker, `Build$VERSION` the Android
  version and API level, and `BatteryManager` the battery level and whether it's charging. The battery and the
  vibrator are system services: the app gets them from the running activity, which Flet names in the
  `MAIN_ACTIVITY_HOST_CLASS_NAME` environment variable, and `cast()` tells Pyjnius which class each one is.
- **On iOS**, `autoclass("UIDevice").currentDevice()` gives the device name, model, system name and version, the
  battery level and the battery state, once `setBatteryMonitoringEnabled_(True)` has turned battery monitoring on.
  `UTF8String()` turns each `NSString` into a Python string.
- **Read all** clears the card and reads every value again, one row after the other, each fading in with
  [`animate_opacity`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_opacity).
- **Tap a row** to make that one call again: each row is a [`Container`](https://flet.dev/docs/controls/container)
  with an [`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click) handler that finds its call
  in [`data`](https://flet.dev/docs/controls/basecontrol#flet.BaseControl.data). Unplug or charge the phone, then
  tap Battery to see the new level.
- **Vibrate** (on Android) buzzes the phone for 300 ms with `Vibrator.vibrate(VibrationEffect.createOneShot(...))`,
  and a [`SnackBar`](https://flet.dev/docs/controls/snackbar) says so.
- **The console** under the card shows the last call and what Python got back from it (`'Google'`, `36`, `True`),
  so you see that the native values arrive as plain Python strings, numbers and booleans.

|                                                                    Android                                                                     |                                                                     iOS                                                                      |
|:----------------------------------------------------------------------------------------------------------------------------------------------:|:--------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/native-apis/android.gif" width="240" alt="Reading the device info on Android, vibrating, then reading the battery again at 42%, unplugged"> | <img src="../.media/native-apis/ios.gif" width="240" alt="Reading the device info on an iPhone simulator, tapping rows and reading everything again"> |

The iOS simulator has no battery, so its level reads "Not reported" and its state "Unknown"; an iPhone shows both.
The same code runs on macOS, Windows, Linux and in a browser too, but there's no phone there to call: the app says
so, and shows the code that runs on Android and iOS instead.

Pyjnius and Pyobjus are platform-only dependencies in `pyproject.toml`: `pyjnius==1.7.0` (the Flet build of it) with
the marker `platform_system == 'Android'`, and `pyobjus==1.2.4` with `platform_system == 'iOS'`. The
`android.permission.VIBRATE` permission is set under `[tool.flet.android.permission]`. The code font is
[JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) (SIL Open Font License, in `assets/fonts/`), loaded with
[`Page.fonts`](https://flet.dev/docs/controls/page#flet.Page.fonts).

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

Only Android and iOS read the native values (`flet debug` above, or `flet build apk|ipa|ios-simulator` below);
everywhere else the app explains where they come from.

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

- [Pyjnius and Pyobjus in Flet apps](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus)
- [Pyjnius documentation](https://pyjnius.readthedocs.io/en/latest/quickstart.html)
- [Pyobjus documentation](https://pyobjus.readthedocs.io/en/latest/quickstart.html)
- [Container](https://flet.dev/docs/controls/container)
- [SnackBar](https://flet.dev/docs/controls/snackbar)
- [PagePlatform](https://flet.dev/docs/types/pageplatform)
- [TextStyle](https://flet.dev/docs/types/textstyle)

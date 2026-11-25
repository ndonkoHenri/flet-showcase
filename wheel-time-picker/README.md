# Wheel time picker

An alarm clock whose time is set with iOS-style wheels. Flick the hour, minute and AM/PM wheels, and the big clock
above follows every turn and says when the alarm would ring. Save alarms into a list, switch them on and off, change
or delete them, and the app keeps them for the next launch.

- **The wheels** are three [`CupertinoPicker`](https://flet.dev/docs/controls/cupertinopicker)s, each filled with one
  `Text` per row. [`looping`](https://flet.dev/docs/controls/cupertinopicker#flet.CupertinoPicker.looping) lets the
  hours and minutes roll around (after 12 comes 1 again), and
  [`item_extent`](https://flet.dev/docs/controls/cupertinopicker#flet.CupertinoPicker.item_extent) sets the height of
  a row. The band behind the middle row is the card's own (the wheels'
  [`selection_overlay`](https://flet.dev/docs/controls/cupertinopicker#flet.CupertinoPicker.selection_overlay) is
  transparent), and a [`ShaderMask`](https://flet.dev/docs/controls/shadermask) with a
  [`LinearGradient`](https://flet.dev/docs/types/lineargradient) and
  [`DST_IN`](https://flet.dev/docs/types/blendmode#flet.BlendMode.DST_IN) fades the rows out at the top and bottom.
- **The readout:** [`on_change`](https://flet.dev/docs/controls/cupertinopicker#flet.CupertinoPicker.on_change) fires
  each time a new row settles in the middle. The handler reads
  [`selected_index`](https://flet.dev/docs/controls/cupertinopicker#flet.CupertinoPicker.selected_index) and updates
  the big clock and the "Rings in 7 h 12 min" line, worked out with Python's `datetime`.
- **Repeat days:** tap the round day buttons. Their color fades in with
  [`animate`](https://flet.dev/docs/controls/container#flet.Container.animate), and the summary reads Once, Weekdays,
  Weekends, Every day or the days' names.
- **Set alarm** adds the alarm to the list and slides a banner down from the top
  ([`animate_offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset) with
  [`EASE_OUT_BACK`](https://flet.dev/docs/types/animationcurve#flet.AnimationCurve.EASE_OUT_BACK)). It hides after
  three seconds, or when you tap it.
- **The list** shows each alarm with its repeat days and "rings in" countdown, refreshed every minute. A
  [`Switch`](https://flet.dev/docs/controls/switch) turns an alarm on or off; it is
  [`adaptive`](https://flet.dev/docs/controls/switch#flet.Switch.adaptive), so iPhones and Macs get the iOS-style one.
  The bin deletes it, and a [`SnackBar`](https://flet.dev/docs/controls/snackbar) offers to
  [undo](https://flet.dev/docs/controls/snackbar#flet.SnackBar.action) that.
- **Change an alarm:** tap it, and the wheels show its time: new wheels, built at its rows, take the old ones' place.
  **Save changes** updates the alarm, **Cancel** goes back to a new one.
- **Ringing:** while the app is open, an alarm that is due shows an
  [`AlertDialog`](https://flet.dev/docs/controls/alertdialog) with a **Stop** button
  ([`show_dialog()`](https://flet.dev/docs/controls/basepage#flet.BasePage.show_dialog)), and an alarm that doesn't
  repeat switches itself off. A loop started with [`run_task()`](https://flet.dev/docs/controls/page#flet.Page.run_task)
  checks the clock; it pauses while a browser tab is closed
  ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)) and stops when the session ends
  ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)). The app makes no sound and doesn't ring when
  it is closed: a real alarm clock would also schedule a notification.
- **Kept between launches:** after each change, the app saves the alarms as JSON with
  [`SharedPreferences.set()`](https://flet.dev/docs/services/sharedpreferences#flet.SharedPreferences.set) and reads
  them back with [`get()`](https://flet.dev/docs/services/sharedpreferences#flet.SharedPreferences.get) at start (on
  the web, in the browser's `localStorage`, so each browser keeps its own alarms).

| Android | iOS | Web |
|:---:|:---:|:---:|
| <img src="../.media/wheel-time-picker/android.gif" width="240" alt="Turning the wheels to 6:46 AM, picking weekdays, setting the alarm, then switching it off and on again on Android"> | <img src="../.media/wheel-time-picker/ios.gif" width="240" alt="Turning the wheels to 6:44 AM, picking weekdays, setting the alarm, then switching it off and on again on an iPhone"> | <img src="../.media/wheel-time-picker/web.gif" width="240" alt="Turning the wheels with the mouse wheel, setting an alarm and changing it in a browser"> |

The same code runs on macOS, Windows and Linux too. With a mouse, turn a wheel with the scroll wheel (or a two-finger
swipe on a trackpad): mouse drags don't move it.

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

- [CupertinoPicker docs](https://flet.dev/docs/controls/cupertinopicker)
- [ShaderMask](https://flet.dev/docs/controls/shadermask)
- [Switch](https://flet.dev/docs/controls/switch)
- [SnackBar](https://flet.dev/docs/controls/snackbar)
- [AlertDialog](https://flet.dev/docs/controls/alertdialog)
- [SharedPreferences](https://flet.dev/docs/services/sharedpreferences)
- [LinearGradient](https://flet.dev/docs/types/lineargradient)
- [AnimationCurve](https://flet.dev/docs/types/animationcurve)

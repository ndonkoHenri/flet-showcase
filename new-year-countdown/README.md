# New Year countdown

A flip-clock countdown to New Year 2027: big split-flap cards show the days, hours, minutes and seconds left until
midnight on New Year's Eve, and each digit folds down in 3D when it changes. A quick timer below uses the same cards
and ends in confetti.

- Each card is a [`Stack`](https://flet.dev/docs/controls/stack) of four halves: two that stay, and two flaps that
  fold over them. Every half shows the whole digit, clipped to its top or bottom part
  ([`clip_behavior`](https://flet.dev/docs/controls/container#flet.Container.clip_behavior)).
- A flap folds with a [`transform`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.transform): a
  [`Matrix4`](https://flet.dev/docs/types/matrix4) gets perspective from
  [`set_entry(3, 2, 0.004)`](https://flet.dev/docs/types/matrix4#flet.Matrix4.set_entry) and tilts with
  [`rotate_x`](https://flet.dev/docs/types/matrix4#flet.Matrix4.rotate_x) around the card's middle edge
  ([`alignment`](https://flet.dev/docs/types/transform#flet.Transform.alignment)). Python sends a new angle 30 times
  a second, and only the cards whose digit changed flip.
- **10 s, 1 min, 5 min** start a quick timer on four smaller cards. **Pause** keeps the seconds left and **Resume**
  carries on from there; **Reset** flips the cards back to 00:00.
- At zero, "Time's up!" springs in
  ([`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale) with
  [`ELASTIC_OUT`](https://flet.dev/docs/types/animationcurve#flet.AnimationCurve.ELASTIC_OUT)) and 90 small
  containers burst out as confetti: each is thrown up with
  [`animate_position`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_position), spun with
  [`animate_rotation`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_rotation), then falls
  and fades. At midnight on New Year's Eve, the countdown does the same with "Happy New Year!".
- One loop started with [`run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task) drives both clocks. In a
  browser it pauses when the tab goes away
  ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)) and stops when the session ends
  ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)).
- On a phone the countdown takes two rows; in a wide window the four groups sit in one
  ([`wrap`](https://flet.dev/docs/controls/row#flet.Row.wrap)), and the timer panel stays narrow
  ([`max_width`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.max_width)).

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/new-year-countdown/android.gif" width="240" alt="A 10-second timer paused, resumed and ending in confetti on Android"> | <img src="../.media/new-year-countdown/ios.gif" width="240" alt="A 10-second timer paused, resumed and ending in confetti on an iPhone"> | <img src="../.media/new-year-countdown/web.gif" width="240" alt="A 10-second timer paused, resumed and ending in confetti in a browser"> |

The same code runs on macOS, Windows and Linux too. The countdown uses the clock of the device that runs the
Python code: your phone or computer, or the server when the app is hosted with `flet run --web`.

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

- [Animations cookbook](https://flet.dev/docs/cookbook/animations)
- [Async apps cookbook](https://flet.dev/docs/cookbook/async-apps)
- [Transform](https://flet.dev/docs/types/transform)
- [Matrix4](https://flet.dev/docs/types/matrix4)
- [Stack](https://flet.dev/docs/controls/stack)
- [Animation](https://flet.dev/docs/types/animation)
- [AnimationCurve](https://flet.dev/docs/types/animationcurve)

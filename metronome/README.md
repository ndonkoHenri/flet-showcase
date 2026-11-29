# Metronome

A metronome that clicks a steady beat while a pendulum swings in time. There are no sound files: NumPy makes every
click, and flet-audio plays them. Drag the dial for 60 to 200 beats per minute, pick 2, 3 or 4 beats per bar, and
press **Start**.

- NumPy writes about 12 seconds of clicks into one WAV: each click is a short sine tone with an overtone that dies
  away in a few milliseconds, placed every `60 / BPM` seconds, with a higher, louder one on beat one. Python's `wave`
  module packs it into bytes, and [`flet_audio.Audio`](https://flet.dev/docs/services/audio) plays them
  ([`src`](https://flet.dev/docs/services/audio#flet_audio.Audio.src),
  [`play()`](https://flet.dev/docs/services/audio#flet_audio.Audio.play)).
- The pendulum is a [`Canvas`](https://flet.dev/docs/controls/canvas) redrawn 60 times a second. Its angle is
  `SWING * cos(pi * beats since the first click)`, timed from the playback position the player reports
  ([`get_current_position()`](https://flet.dev/docs/services/audio#flet_audio.Audio.get_current_position)), so it
  reaches a side on every click. That side glows, the beat's dot lights up and a ring in the dial pulses, so it
  keeps time with the sound off too. The weight slides up the rod for slow tempos and down for fast ones, like on a
  wind-up metronome.
- **Drag around the dial** (a [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector)'s
  [`on_pan_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_update)), **tap its
  track** to jump to a tempo, or use the **-** and **+** buttons for one beat per minute. The tempo's Italian name
  follows along, from Larghetto to Presto.
- **2/4, 3/4 or 4/4** sets the beats per bar: one dot per beat, beat one in coral.
- A new tempo or meter starts on a coming beat, without a doubled click or a jump: the new clicks load into a second
  player while the first keeps clicking, and the two swap just after a click (the new sound is silent up to the next
  beat). The same swap starts fresh clicks before the 12 seconds run out.
  [`release_mode=STOP`](https://flet.dev/docs/services/audio/types/releasemode#flet_audio.ReleaseMode.STOP) keeps
  each sound loaded between swaps.
- **Stop** lets the pendulum settle in the middle. On a computer, **Space** starts and stops it, the **arrow keys**
  change the tempo by one, and **2**, **3** and **4** pick the beats per bar
  ([`page.on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)).

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/metronome/android.gif" width="240" alt="Starting the metronome, dragging the dial faster, switching to 3/4 and slowing down on Android"> | <img src="../.media/metronome/ios.gif" width="240" alt="Starting the metronome, dragging the dial faster, switching to 3/4 and slowing down on an iPhone"> | <img src="../.media/metronome/web.gif" width="240" alt="Starting the metronome, dragging the dial faster, switching to 3/4 and slowing down in a browser"> |

The recordings are silent (GIFs have no sound): run the app to hear it. The same code runs on macOS, Windows and Linux
too, where the keys work as in a browser. On iOS and macOS, flet-audio can't play bytes yet, so the app writes
each sound to a `.wav` file there first.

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

- [Audio docs](https://flet.dev/docs/services/audio)
- [Canvas](https://flet.dev/docs/controls/canvas)
- [ReleaseMode](https://flet.dev/docs/services/audio/types/releasemode)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [TapEvent](https://flet.dev/docs/types/tapevent)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [PaintLinearGradient](https://flet.dev/docs/types/paintlineargradient)

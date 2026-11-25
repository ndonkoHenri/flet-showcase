# Morse code

Type a message and see and hear it in Morse code, or key your own and watch it decoded. There are no sound files:
NumPy writes every beep, and a lamp flashes while each dot and dash lights up in time with the sound.

- **Type** a message (letters and digits, up to 16): each letter shows up at once as its dots and dashes, and a
  signal strip on a [`Canvas`](https://flet.dev/docs/controls/canvas) draws the whole message's on/off pattern as
  [`Rect`](https://flet.dev/docs/controls/canvas/rect)s. The
  [`TextField`](https://flet.dev/docs/controls/textfield) upper-cases as you type
  ([`capitalization`](https://flet.dev/docs/controls/textfield#flet.TextField.capitalization)).
- **Transmit** turns the message into sound with the usual timing: a dot lasts 1.2 / WPM seconds, a dash three dots,
  with one dot of silence between signals, three between letters and seven between words. NumPy writes an
  `np.sin()` tone for each dot and dash into one sound, with 5 ms fades so the beeps don't click, and Python's
  `wave` module turns it into WAV bytes that [`flet_audio.Audio`](https://flet.dev/docs/services/audio) plays
  ([`src`](https://flet.dev/docs/services/audio#flet_audio.Audio.src),
  [`on_loaded`](https://flet.dev/docs/services/audio#flet_audio.Audio.on_loaded),
  [`play()`](https://flet.dev/docs/services/audio#flet_audio.Audio.play)).
- While it plays, an async loop redraws the screen 60 times a second from the time since `play()` started: the lamp
  glows (a [`RadialGradient`](https://flet.dev/docs/types/radialgradient) and two
  [`BoxShadow`](https://flet.dev/docs/types/boxshadow)s), its card turns amber, the letter sounding now is framed and
  its dots and dashes light up one by one, and the strip fills up behind a moving line.
- **Stop** (the same button) ends a message early, and **Repeat**
  ([`IconButton.selected`](https://flet.dev/docs/controls/iconbutton#flet.IconButton.selected)) sends it again and
  again until you stop it.
- **Speed and tone**: two [`Slider`](https://flet.dev/docs/controls/slider)s pick 5 to 25 words per minute and a 400
  to 1000 Hz tone; letting go of the tone slider
  ([`on_change_end`](https://flet.dev/docs/controls/slider#flet.Slider.on_change_end)) plays a dash to hear it.
- **Key** ([`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton)) turns the app around: press and hold
  the key to send your own Morse code. A [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) starts a
  looping tone ([`ReleaseMode.LOOP`](https://flet.dev/docs/services/audio/types/releasemode#flet_audio.ReleaseMode.LOOP),
  [`resume()`](https://flet.dev/docs/services/audio#flet_audio.Audio.resume)) and lights the lamp
  on [`on_tap_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_tap_down), and stops it
  on [`on_tap_up`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_tap_up). A press shorter
  than two dots is a dot, a longer one a dash (the dot grows into a dash while you hold), three dots of silence end
  the letter and seven a word, at the speed the slider sets. The letter you are keying is decoded live.
- On a computer, the Space bar is the key too: a
  [`KeyboardListener`](https://flet.dev/docs/controls/keyboardlistener) around it hears
  [`on_key_down`](https://flet.dev/docs/controls/keyboardlistener#flet.KeyboardListener.on_key_down) and
  [`on_key_up`](https://flet.dev/docs/controls/keyboardlistener#flet.KeyboardListener.on_key_up), and gets the focus
  ([`focus()`](https://flet.dev/docs/controls/keyboardlistener#flet.KeyboardListener.focus)) when you switch to Key.

|                                                                  Android                                                                  |                                                                    iOS                                                                    |                                                                  Web                                                                   |
|:-----------------------------------------------------------------------------------------------------------------------------------------:|:-----------------------------------------------------------------------------------------------------------------------------------------:|:--------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/morse-code/android.gif" width="240" alt="Transmitting SOS with a flashing lamp, then keying SOS by hand on Android"> | <img src="../.media/morse-code/ios.gif" width="240" alt="Transmitting SOS with a flashing lamp, then keying SOS by hand on an iPhone"> | <img src="../.media/morse-code/web.gif" width="240" alt="Transmitting SOS with a flashing lamp, then keying SOS by hand in a browser"> |

The recordings are silent (GIFs have no sound): run the app to hear it. The same code runs on macOS, Windows and
Linux too, where the Space bar works as the key as in a browser. On iOS and macOS, flet-audio can't play bytes yet,
so the app writes each sound to a `.wav` file there first.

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
- [ReleaseMode](https://flet.dev/docs/services/audio/types/releasemode)
- [Canvas](https://flet.dev/docs/controls/canvas)
- [Rect](https://flet.dev/docs/controls/canvas/rect)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [KeyboardListener](https://flet.dev/docs/controls/keyboardlistener)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [Slider](https://flet.dev/docs/controls/slider)
- [TextField](https://flet.dev/docs/controls/textfield)
- [TapEvent](https://flet.dev/docs/types/tapevent)
- [KeyDownEvent](https://flet.dev/docs/types/keydownevent)
- [RadialGradient](https://flet.dev/docs/types/radialgradient)

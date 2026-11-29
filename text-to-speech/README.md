# Text to speech

Type a sentence, tap the speaker button, and the phone reads it out loud with its own speech engine, called
straight from Python: Android's `TextToSpeech` with
[Pyjnius](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus) and iOS's
`AVSpeechSynthesizer` with Pyobjus. Both libraries by the Kivy team turn a native class into a Python object, and the
app wraps each engine in a small class with the same methods (`say`, `has`, `use`, `speaking`, `stop`).

- **On Android**, `TextToSpeech(activity, None)` starts the engine; the app gets the running activity from the class
  Flet names in the `MAIN_ACTIVITY_HOST_CLASS_NAME` environment variable. `setPitch`, `setSpeechRate` and
  `setLanguage` set the voice and `speak()` reads the text. `speak()` takes a `CharSequence`, and Pyjnius only matches
  a Python string to `java.lang.String`, so the app wraps the text with
  `cast("java.lang.CharSequence", String(text))`.
- **On iOS**, Pyobjus loads AVFoundation, and each sentence is an `AVSpeechUtterance` with its voice, pitch multiplier
  and rate, read by `speakUtterance_()`.
- **The speaker button** says the sentence ([`on_click`](https://flet.dev/docs/controls/iconbutton#flet.IconButton.on_click)),
  and so does Enter in the field ([`shift_enter`](https://flet.dev/docs/controls/textfield#flet.TextField.shift_enter)
  and [`on_submit`](https://flet.dev/docs/controls/textfield#flet.TextField.on_submit); Shift+Enter starts a new
  line). While the phone speaks, the button stops it.
- **You can see it speak:** neither engine calls Python back when a sentence ends, so an async loop started with
  [`page.run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task) asks `isSpeaking()` 15 times a second.
  For as long as it says yes, the sentence lights up with a glowing
  [`shadow`](https://flet.dev/docs/types/textstyle#flet.TextStyle.shadow), a row of bars dances and a timer runs;
  then the app shows how long the phone spoke.
- **Pitch and Speed** sliders go from 0.5× to 2× in steps of 0.1
  ([`divisions`](https://flet.dev/docs/controls/slider#flet.Slider.divisions)), and the round arrow sets both back to
  1×.
- **English, Français, Deutsch** switch the voice, and only the voices the phone has installed get a chip. When the
  field is empty or still holds the last language's sample sentence, a sample in the new language takes its place.
- Both engines take a moment to start, so the app says a silent word first (volume 0) until the engine takes it, and
  loads each voice the same way: the first tap speaks at once. The first native calls take a few seconds on Android,
  so the status says "Starting the voice engine…" while they run.
- On a phone, the on-screen keyboard leaves no room for the big sentence, so the app hides it while the field has the
  focus ([`on_focus`](https://flet.dev/docs/controls/textfield#flet.TextField.on_focus),
  [`on_blur`](https://flet.dev/docs/controls/textfield#flet.TextField.on_blur)). The speaker button takes the focus
  ([`focus()`](https://flet.dev/docs/controls/iconbutton#flet.IconButton.focus)), which closes the keyboard, so the
  sentence lights up in view.

| Android | iOS |
|:---:|:---:|
| <img src="../.media/text-to-speech/android.gif" width="240" alt="Typing a sentence and hearing it spoken, then in French, higher and faster, on Android"> | <img src="../.media/text-to-speech/ios.gif" width="240" alt="Typing a sentence and hearing it spoken, then in French, higher and faster, on an iPhone"> |

The recordings have no sound: the lit sentence, the dancing bars and the timer show when the phone speaks. The same
code runs on macOS, Windows, Linux and in a browser too, but those have no phone speech engine to call: the app says
so instead of speaking.

Pyjnius and Pyobjus are platform-only dependencies in `pyproject.toml`: `pyjnius==1.7.0` (the Flet build of it) with
the marker `platform_system == 'Android'`, and `pyobjus==1.2.4` with `platform_system == 'iOS'`.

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

Only Android and iOS speak (`flet debug` above, or `flet build apk|ipa|ios-simulator` below); everywhere else the
app runs and explains that the voice comes from the phone.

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
- [Android TextToSpeech](https://developer.android.com/reference/android/speech/tts/TextToSpeech)
- [AVSpeechSynthesizer](https://developer.apple.com/documentation/avfaudio/avspeechsynthesizer)
- [TextField](https://flet.dev/docs/controls/textfield)
- [Slider](https://flet.dev/docs/controls/slider)
- [IconButton](https://flet.dev/docs/controls/iconbutton)
- [PagePlatform](https://flet.dev/docs/types/pageplatform)

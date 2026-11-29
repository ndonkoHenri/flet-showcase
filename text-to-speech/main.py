import asyncio
import os
import random
from dataclasses import dataclass

import flet as ft

BG, PANEL, EDGE, FIELD = "#09091A", "#13132A", "#25254A", "#0D0D20"
INK, DIM, MUTED = "#F5F3FF", "#7F7BA8", "#A09EC0"
VIOLET, CYAN, GREEN, AMBER, RED = "#8B5CF6", "#22D3EE", "#4ADE80", "#FBBF24", "#F87171"
BARS = 26  # the voice bars under the sentence
PLACEHOLDER = "Type a sentence below"


@dataclass(frozen=True)
class Voice:
    locale: str  # Android: the java.util.Locale constant
    code: str  # iOS: the language code
    sample: str  # a sentence to try in this language


VOICES = {
    "English": Voice("US", "en-US", "Hello! I'm a Python app, and I can talk."),
    "Français": Voice("FRANCE", "fr-FR", "Bonjour ! Je parle aussi français."),
    "Deutsch": Voice("GERMANY", "de-DE", "Hallo! Ich spreche auch Deutsch."),
}


class Speaker:
    """The phone's own speech engine. AndroidSpeaker and IOSSpeaker call the native APIs with the
    same methods: say(), has(), use(), speaking() and stop()."""

    name = ""  # the engine's name, for the stage

    async def quiet(self, timeout: float = 6.0):
        """Wait until the current sentence has started and finished (or `timeout`)."""
        loop = asyncio.get_running_loop()
        end, started = loop.time() + timeout, False
        while loop.time() < end:
            now_speaking = self.speaking()
            if started and not now_speaking:
                return
            started = started or now_speaking
            await asyncio.sleep(0.05)

    async def ready(self, timeout: float = 10.0) -> bool:
        """Wait for the engine, which starts in the background: say a silent word until it takes it."""
        loop = asyncio.get_running_loop()
        end = loop.time() + timeout
        while loop.time() < end:
            if self.say("Ready", volume=0.0):
                await self.quiet(3.0)
                return True
            await asyncio.sleep(0.1)
        return False


class AndroidSpeaker(Speaker):
    """Android's TextToSpeech, called from Python with pyjnius."""

    def __init__(self):
        from jnius import autoclass, cast

        self.cast = cast
        self.JString = autoclass("java.lang.String")
        self.Locale = autoclass("java.util.Locale")
        self.Bundle = autoclass("android.os.Bundle")
        # Flet names the class that holds the running Android activity in this variable.
        activity = autoclass(os.environ["MAIN_ACTIVITY_HOST_CLASS_NAME"]).mActivity
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        self.flush = TextToSpeech.QUEUE_FLUSH  # a new sentence cuts the one playing
        # No OnInitListener (it would need a Java class written in Python): ready() finds out by trying.
        self.tts = TextToSpeech(activity, None)
        self.name = self.tts.getDefaultEngine()  # e.g. com.google.android.tts
        self.count = 0

    def say(self, text: str, pitch: float = 1.0, rate: float = 1.0, volume: float = 1.0) -> bool:
        """Start speaking; False while the engine isn't ready."""
        self.tts.setPitch(pitch)
        self.tts.setSpeechRate(rate)
        params = self.Bundle()
        params.putFloat("volume", volume)  # TextToSpeech.Engine.KEY_PARAM_VOLUME
        self.count += 1
        # speak() takes a CharSequence, and pyjnius only matches a Python str to java.lang.String.
        line = self.cast("java.lang.CharSequence", self.JString(text))
        return self.tts.speak(line, self.flush, params, f"line-{self.count}") == 0  # SUCCESS

    def has(self, voice: Voice) -> bool:
        """The phone has this voice installed."""
        # LANG_AVAILABLE (0) or better; LANG_MISSING_DATA is -1, LANG_NOT_SUPPORTED -2.
        return self.tts.isLanguageAvailable(getattr(self.Locale, voice.locale)) >= 0

    def use(self, voice: Voice):
        self.tts.setLanguage(getattr(self.Locale, voice.locale))

    def speaking(self) -> bool:
        return bool(self.tts.isSpeaking())

    def stop(self):
        self.tts.stop()


class IOSSpeaker(Speaker):
    """iOS's AVSpeechSynthesizer, called from Python with pyobjus."""

    name = "AVSpeechSynthesizer"

    def __init__(self):
        from pyobjus import autoclass, objc_str
        from pyobjus.dylib_manager import load_framework

        load_framework("/System/Library/Frameworks/AVFoundation.framework")
        self.objc_str = objc_str
        self.Utterance = autoclass("AVSpeechUtterance")
        self.Voice = autoclass("AVSpeechSynthesisVoice")
        self.synth = autoclass("AVSpeechSynthesizer").alloc().init()
        self.voice = self.Voice.voiceWithLanguage_(objc_str("en-US"))

    def say(self, text: str, pitch: float = 1.0, rate: float = 1.0, volume: float = 1.0) -> bool:
        line = self.Utterance.speechUtteranceWithString_(self.objc_str(text))
        line.setVoice_(self.voice)
        line.setPitchMultiplier_(pitch)  # 0.5 to 2.0, like Android's pitch
        line.setRate_(min(1.0, 0.5 * rate))  # AVSpeechUtteranceDefaultSpeechRate is 0.5
        line.setVolume_(volume)
        self.stop()  # a new sentence cuts the one playing
        self.synth.speakUtterance_(line)
        return True

    def has(self, voice: Voice) -> bool:
        return self.Voice.voiceWithLanguage_(self.objc_str(voice.code)) is not None

    def use(self, voice: Voice):
        self.voice = self.Voice.voiceWithLanguage_(self.objc_str(voice.code))

    def speaking(self) -> bool:
        return bool(self.synth.isSpeaking())

    def stop(self):
        self.synth.stopSpeakingAtBoundary_(0)  # AVSpeechBoundaryImmediate


def mix(a: str, b: str, k: float) -> str:
    """The color k of the way from a to b (#RRGGBB)."""
    ca, cb = int(a[1:], 16), int(b[1:], 16)
    parts = [round(((ca >> s) & 255) * (1 - k) + ((cb >> s) & 255) * k) for s in (16, 8, 0)]
    return "#{:02X}{:02X}{:02X}".format(*parts)


def bar_heights(rng: random.Random) -> list[float]:
    """A lively, uneven dance, tallest in the middle: a sign that the phone speaks, not its real
    loudness (neither engine reports that)."""
    middle = (BARS - 1) / 2
    return [
        6 + 50 * (1 - abs(i - middle) / (middle + 2)) ** 0.7 * rng.uniform(0.2, 1.0)
        for i in range(BARS)
    ]


def sentence_text() -> ft.Text:
    """The big sentence: dim while typed, lit by `light` while spoken."""
    return ft.Text(
        PLACEHOLDER,
        size=26,
        weight=ft.FontWeight.W_800,
        color=DIM,
        text_align=ft.TextAlign.CENTER,
        max_lines=5,
        overflow=ft.TextOverflow.ELLIPSIS,
    )


def card(*controls: ft.Control, expand: bool = False) -> ft.Container:
    """A rounded panel; its controls stack up and fill its width."""
    return ft.Container(
        expand=expand,
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        border_radius=22,
        bgcolor=PANEL,
        border=ft.Border.all(1, EDGE),
        content=ft.Column(
            spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=list(controls)
        ),
    )


def voice_bars() -> ft.Row:
    """The bars under the sentence, from violet to cyan; `watch` makes them dance."""
    return ft.Row(
        height=60,
        spacing=4,
        alignment=ft.MainAxisAlignment.CENTER,
        controls=[
            ft.Container(
                width=5,
                height=6,
                border_radius=3,
                bgcolor=mix(VIOLET, CYAN, i / (BARS - 1)),
                animate=ft.Animation(110, ft.AnimationCurve.EASE_OUT),
            )
            for i in range(BARS)
        ],
    )


def sentence_field(
    on_change: ft.ControlEventHandler[ft.TextField], on_submit: ft.ControlEventHandler[ft.TextField]
) -> ft.TextField:
    """Where the sentence is typed; Enter speaks it, Shift+Enter starts a new line."""
    return ft.TextField(
        hint_text="Type something to say",
        multiline=True,
        min_lines=2,
        max_lines=2,
        shift_enter=True,
        text_size=17,
        filled=True,
        fill_color=FIELD,
        border_radius=16,
        border_color=EDGE,
        focused_border_color=VIOLET,
        on_change=on_change,
        on_submit=on_submit,
        expand=True,
    )


def round_button(button: ft.IconButton) -> ft.Container:
    """The speaker button on a round violet-to-cyan background."""
    return ft.Container(
        width=56,
        height=56,
        border_radius=28,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[VIOLET, CYAN]
        ),
        content=button,
    )


def value_text() -> ft.Text:
    """The pitch or speed, next to its name."""
    return ft.Text(size=15, weight=ft.FontWeight.W_800, color=CYAN)


def setting(icon: ft.IconData, name: str, value: ft.Control) -> ft.Row:
    """An icon, a setting's name and its value on the right."""
    return ft.Row(
        spacing=8,
        controls=[
            ft.Icon(icon, size=18, color=MUTED),
            ft.Text(name, size=15, weight=ft.FontWeight.W_700, color=INK, expand=True),
            value,
        ],
    )


def slider(on_change: ft.ControlEventHandler[ft.Slider]) -> ft.Slider:
    """A pitch or speed slider: 0.5x to 2x in steps of 0.1."""
    return ft.Slider(
        min=0.5,
        max=2.0,
        value=1.0,
        divisions=15,
        on_change=on_change,
        padding=ft.Padding.symmetric(horizontal=12),
        active_color=VIOLET,
        inactive_color=EDGE,
        thumb_color=INK,
    )


def language_chip(name: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A voice button; `paint_chips` colors it."""
    return ft.Container(
        data=name,
        expand=True,
        height=42,
        border_radius=14,
        alignment=ft.Alignment.CENTER,
        on_click=on_click,
        animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        content=ft.Text(name, size=15, weight=ft.FontWeight.W_800, no_wrap=True),
    )


async def main(page: ft.Page):
    page.title = "Text to speech"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=VIOLET)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    on_android = not page.web and page.platform == ft.PagePlatform.ANDROID
    on_ios = not page.web and page.platform == ft.PagePlatform.IOS
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if not page.web and page.platform in desktop:
        page.window.width, page.window.height = 420, 860  # phone-shaped
    loop = asyncio.get_running_loop()
    rng = random.Random()

    speaker: Speaker | None = None
    state = {"voice": "English", "lit": False, "watching": False}

    def show_sentence(text: str):
        """The typed text on the stage, smaller when it's long."""
        sentence.value = text or PLACEHOLDER
        sentence.size = 26 if len(text) <= 60 else 21

    def show_voice():
        """The pitch and speed next to their sliders."""
        pitch_value.value = f"{pitch_slider.value:.1f}×"
        rate_value.value = f"{rate_slider.value:.1f}×"

    def set_status(text: str, color: str):
        status_text.value, status_dot.bgcolor = text, color

    def light(on: bool):
        """Light the sentence and turn the speaker button into a stop button, or back."""
        state["lit"] = on
        sentence.color = INK if on else DIM
        sentence.style = (
            ft.TextStyle(shadow=ft.BoxShadow(blur_radius=24, color=VIOLET)) if on else None
        )
        speak_button.icon = ft.Icons.STOP_ROUNDED if on else ft.Icons.VOLUME_UP_ROUNDED
        for bar in bars.controls:
            bar.height = 6

    # Neither engine calls Python back when it's done, so ask isSpeaking() 15 times a second.
    async def watch():
        """Keep the sentence lit, the bars dancing and the timer running while the phone speaks."""
        state["watching"] = True
        started = None
        give_up = loop.time() + 4.0  # the engine starts within a moment, or it didn't take it
        while True:
            now, speaking = loop.time(), speaker.speaking()
            if speaking and started is None:
                started = now
                light(True)
            if started is not None and not speaking:
                set_status(f"Spoke for {now - started:.1f} s", VIOLET)
                break
            if started is None and now > give_up:
                set_status("The voice engine didn't answer", RED)
                break
            if started is not None:
                set_status(f"Speaking  {now - started:.1f} s", CYAN)
                for bar, height in zip(bars.controls, bar_heights(rng)):
                    bar.height = height
            page.update()
            await asyncio.sleep(1 / 15)
        state["watching"] = False
        light(False)
        page.update()

    async def speak():
        """Say the field's text, or stop the sentence playing."""
        if speaker is None:
            return
        await speak_button.focus()  # takes the focus from the field: the keyboard closes
        if state["lit"]:
            speaker.stop()
        elif not (text := field.value.strip()):
            set_status("Type something to say first", MUTED)
        elif speaker.say(text, pitch_slider.value, rate_slider.value):
            set_status("Speaking…", CYAN)
            show_sentence(text)
            if not state["watching"]:
                page.run_task(watch)
        else:
            set_status("The voice engine isn't ready yet", RED)

    def handle_language(e: ft.Event[ft.Container]):
        old, state["voice"] = VOICES[state["voice"]], e.control.data
        voice = VOICES[state["voice"]]
        if speaker is not None:
            speaker.use(voice)
        if field.value.strip() in ("", old.sample):  # offer a sentence in the new language
            field.value = voice.sample
            show_sentence(voice.sample)
        paint_chips()

    def reset_voice():
        """Pitch and speed back to normal."""
        pitch_slider.value = rate_slider.value = 1.0
        show_voice()

    def paint_chips():
        """Fill the chosen language's chip."""
        for chip in language_chips.controls:
            on = chip.data == state["voice"]
            chip.bgcolor = VIOLET if on else FIELD
            chip.border = ft.Border.all(1, VIOLET if on else EDGE)
            chip.content.color = ft.Colors.WHITE if on else MUTED

    if on_android:
        subtitle = "Android's TextToSpeech, from Python"
    elif on_ios:
        subtitle = "iOS's AVSpeechSynthesizer, from Python"
    else:  # a computer (macOS, Windows, Linux) or a browser
        subtitle = "The phone's own voice, from Python"

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                spacing=12,
                margin=ft.Margin.only(left=16, right=16, top=8, bottom=12),
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text("Text to speech", size=28, weight=ft.FontWeight.W_900),
                            ft.Text(subtitle, size=15, color=MUTED),
                        ],
                    ),
                    stage := card(
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(ft.Icons.RECORD_VOICE_OVER_ROUNDED, size=16, color=MUTED),
                                engine_text := ft.Text(
                                    "Speech engine"
                                    if on_android or on_ios
                                    else "No speech engine here",
                                    size=12,
                                    weight=ft.FontWeight.W_700,
                                    color=MUTED,
                                ),
                            ],
                        ),
                        ft.Container(
                            expand=True,
                            alignment=ft.Alignment.CENTER,
                            content=(sentence := sentence_text()),
                        ),
                        bars := voice_bars(),
                        ft.Row(
                            spacing=8,
                            controls=[
                                status_dot := ft.Container(width=9, height=9, border_radius=5),
                                status_text := ft.Text(
                                    size=14, weight=ft.FontWeight.W_700, color=MUTED, expand=True
                                ),
                            ],
                        ),
                        expand=True,
                    ),
                    card(
                        ft.Row(
                            spacing=10,
                            controls=[
                                field := sentence_field(lambda: show_sentence(field.value), speak),
                                round_button(
                                    speak_button := ft.IconButton(
                                        ft.Icons.VOLUME_UP_ROUNDED,
                                        icon_size=28,
                                        icon_color=ft.Colors.WHITE,
                                        on_click=speak,
                                    )
                                ),
                            ],
                        )
                    ),
                    card(
                        setting(ft.Icons.GRAPHIC_EQ_ROUNDED, "Pitch", pitch_value := value_text()),
                        pitch_slider := slider(show_voice),
                        setting(ft.Icons.SPEED_ROUNDED, "Speed", rate_value := value_text()),
                        rate_slider := slider(show_voice),
                        ft.Row(
                            spacing=6,
                            controls=[
                                language_chips := ft.Row(
                                    spacing=6,
                                    expand=True,
                                    controls=[
                                        language_chip(name, handle_language) for name in VOICES
                                    ],
                                ),
                                ft.IconButton(
                                    ft.Icons.RESTART_ALT_ROUNDED,
                                    icon_color=MUTED,
                                    tooltip="Normal pitch and speed",
                                    on_click=reset_voice,
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
    )
    paint_chips()
    show_voice()

    if not (on_android or on_ios):
        set_status("Android and iOS only: this calls the phone's own voice engine", RED)
        page.update()
        return

    def show_stage(visible: bool):
        """Hide the stage while typing: the on-screen keyboard leaves no room for it."""
        stage.visible = visible

    field.on_focus = lambda: show_stage(False)
    field.on_blur = lambda: show_stage(True)

    # The first native calls take a few seconds and block the app: say so before they start.
    set_status("Starting the voice engine…", AMBER)
    page.update()
    await asyncio.sleep(0.1)  # let the status reach the screen
    try:
        engine = AndroidSpeaker() if on_android else IOSSpeaker()
        if not await engine.ready():
            raise TimeoutError("it didn't answer")
    except Exception as error:  # noqa: BLE001 (a Java or Objective-C error, shown instead of a crash)
        set_status(f"Couldn't start the voice engine: {error}"[:120], RED)
        page.update()
        return

    engine_text.value = engine.name
    installed = [name for name, voice in VOICES.items() if engine.has(voice)] or ["English"]
    for name in installed[1:]:  # each voice loads once now, silently, not on its first tap
        engine.use(VOICES[name])
        engine.say("OK", volume=0.0)
        await engine.quiet(3.0)
    engine.use(VOICES[state["voice"]])  # the language tapped meanwhile, if any
    for chip in language_chips.controls:
        chip.visible = chip.data in installed
    speaker = engine  # taps use it from now on, not while the voices above load
    set_status("Ready", GREEN)
    page.update()


if __name__ == "__main__":
    ft.run(main)

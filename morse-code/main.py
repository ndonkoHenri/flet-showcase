import asyncio
import contextlib
import io
import os
import tempfile
import wave
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import flet as ft
import flet.canvas as cv
import flet_audio as fta
import numpy as np

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
CODES = ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- "
CODES += ".-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----."
MORSE = dict(zip(LETTERS, CODES.split()))  # "S": "...", "O": "---", ...
LETTER_FOR_CODE = {code: letter for letter, code in MORSE.items()}
RATE = 22050  # sound samples per second
LEAD = 0.1  # seconds of silence before the first signal
WPM, PITCH = 10, 600  # starting speed (words per minute) and tone (Hz)
MAX_LETTERS = 16  # the longest message, so the dots and dashes fit on a phone

BG, PANEL, CELL, LINE, DIM = "#06080F", "#0E1322", "#141A2B", "#1C2438", "#2A3350"
INK, MUTED, AMBER = "#F8FAFC", "#8B95A8", "#FBBF24"
GLOW, WARM, NOW = "#FFF7D6", "#2B1F06", "#2A2210"  # the lamp's core, its lit card, the letter now


@dataclass
class Signal:
    start: int  # in dots from the start of the message
    length: int  # 1 for a dot, 3 for a dash
    letter: int  # index of the letter in the message
    symbol: int  # index of the dot or dash in its letter


def clean(text: str) -> str:
    """Upper case, only what Morse code has, single spaces."""
    return " ".join("".join(c for c in word if c in MORSE) for word in text.upper().split())


def signals(text: str) -> tuple[list[Signal], int]:
    """Every dot and dash of a message with its start time, in dots, and the message's length."""
    sigs, t = [], 0
    for i, letter in enumerate(text):
        if letter == " ":
            t += 4  # 3 after the letter + 4 = 7 between words
            continue
        for k, mark in enumerate(MORSE[letter]):
            length = 1 if mark == "." else 3
            sigs.append(Signal(t, length, i, k))
            t += length + 1  # 1 dot of silence after every signal
        t += 2  # + 2 = 3 between letters
    return sigs, max(0, t - 3)


def synth(sigs: list[Signal], total: int, wpm: int, pitch: int) -> np.ndarray:
    """A sine tone for every dot and dash, with 5 ms fades so the beeps don't click."""
    unit = 1.2 / wpm  # one dot, in seconds
    wav = np.zeros(int((LEAD + total * unit + 0.1) * RATE))
    for s in sigs:
        a = int((LEAD + s.start * unit) * RATE)
        t = np.arange(int(s.length * unit * RATE)) / RATE
        fade = np.minimum(1, np.minimum(t, t[::-1]) / 0.005)
        wav[a : a + len(t)] = np.sin(2 * np.pi * pitch * t) * fade
    return wav


def to_wav(samples: np.ndarray) -> bytes:
    """16-bit mono WAV bytes in memory, at 45% loudness."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((samples * 0.45 * 32767).astype(np.int16).tobytes())
    return buffer.getvalue()


# The key's steady tone at each pitch the slider offers, made once for every session:
# one second holds a whole number of waves, so it loops without a click.
ONE_SECOND = np.arange(RATE) / RATE
KEY_TONES = {
    pitch: to_wav(np.sin(2 * np.pi * pitch * ONE_SECOND)) for pitch in range(400, 1001, 100)
}


def pretty(code: str) -> str:
    """Dots and dashes as bullets and long dashes, easier to read than . and -."""
    return code.replace(".", "•").replace("-", "−")


def letter_cell(letter: str, code: str, lit: bool = False) -> ft.Container:
    """A letter over its dots and dashes; `data` holds those shapes, to light them one by one."""
    marks = [
        ft.Container(
            width=10 if mark == "." else 20,
            height=10,
            border_radius=5,
            bgcolor=AMBER if lit else DIM,
            animate=ft.Animation(90),
        )
        for mark in code
    ]
    return ft.Container(
        data=marks,
        padding=ft.Padding.symmetric(horizontal=4, vertical=5),
        border_radius=10,
        bgcolor=CELL,
        border=ft.Border.all(1, LINE),
        animate=ft.Animation(120),
        content=ft.Column(
            spacing=5,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(letter, size=17, weight=ft.FontWeight.W_800),
                ft.Row(spacing=3, tight=True, controls=marks),
            ],
        ),
    )


def message_cells(text: str, lit: bool = False) -> list[ft.Control]:
    """One cell per character, so cell i is the text's character i; a slash between words."""
    return [
        ft.Container(
            width=14,
            height=50,
            alignment=ft.Alignment.CENTER,
            content=ft.Text("/", size=20, weight=ft.FontWeight.W_700, color=DIM),
        )
        if letter == " "
        else letter_cell(letter, MORSE[letter], lit)
        for letter in text
    ]


def caption(value: str) -> ft.Text:
    """A card's small amber title."""
    return ft.Text(value, size=12, weight=ft.FontWeight.W_800, color=AMBER)


def key_face() -> ft.Container:
    """The big amber key to press and hold."""
    return ft.Container(
        height=56,
        border_radius=18,
        bgcolor=AMBER,
        alignment=ft.Alignment.CENTER,
        content=ft.Row(
            tight=True,
            controls=[
                ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED_ROUNDED, color=BG),
                ft.Text("Press and hold", size=17, weight=ft.FontWeight.W_800, color=BG),
            ],
        ),
    )


def setting(icon: ft.IconData, value: ft.Text, slider: ft.Slider) -> ft.Column:
    """An icon and the setting's value over its slider."""
    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            ft.Row(
                spacing=6,
                margin=ft.Margin.only(left=12),
                controls=[ft.Icon(icon, size=18, color=AMBER), value],
            ),
            slider,
        ],
    )


async def main(page: ft.Page):
    page.title = "Morse code"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    # Amber buttons, sliders and cursor; near-white text.
    page.dark_theme = ft.Theme(
        color_scheme_seed=AMBER,
        color_scheme=ft.ColorScheme(primary=AMBER, on_primary=BG, on_surface=INK),
    )
    phone = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)  # also in a browser
    loop = asyncio.get_running_loop()
    state = {
        "mode": "type",  # "type": text becomes Morse code; "key": your taps become text
        "text": "",  # the typed message, cleaned
        "keyed": "",  # the letters decoded from the key
        "pattern": "",  # the dots and dashes of the letter being keyed
        "wpm": WPM,
        "pitch": PITCH,
        "sending": None,  # the transmit task
        "timer": None,  # while the key is held: the dash timer; after: the letter-gap timer
        "down_at": None,  # when the key went down
        "sounds": 0,  # messages loaded so far, to name their files on iOS and macOS
        "strip": (340.0, 30.0),  # the signal strip's size
    }

    def playable(name: str, wav: bytes) -> bytes | str:
        """In-memory WAV bytes, or a .wav file on iOS and macOS, which can't play bytes yet."""
        if page.web or page.platform not in (ft.PagePlatform.IOS, ft.PagePlatform.MACOS):
            return wav
        path = os.path.join(tempfile.gettempdir(), f"morse-{name}.wav")
        with open(path, "wb") as f:
            f.write(wav)
        return path

    # One player for messages, loaded anew for each one, and one looping tone for the key.
    loaded = asyncio.Event()
    message_sound = fta.Audio(release_mode=fta.ReleaseMode.STOP, on_loaded=loaded.set)
    key_sound = fta.Audio(
        src=playable(f"key-{PITCH}", KEY_TONES[PITCH]), release_mode=fta.ReleaseMode.LOOP
    )

    async def play(samples: np.ndarray):
        """Load a sound and start it; the lights keep time even if it is late or blocked."""
        state["sounds"] += 1  # a new file name each time on iOS and macOS, so it reloads
        loaded.clear()
        message_sound.src = playable(f"message-{state['sounds']}", to_wav(samples))
        page.update()
        with contextlib.suppress(TimeoutError, RuntimeError):  # a slow load, or a blocked sound
            await asyncio.wait_for(loaded.wait(), 1.5)
            await asyncio.wait_for(message_sound.play(), 0.5)

    def light(on: bool):
        """The lamp and its card glow amber, or go dark."""
        lamp.gradient = ft.RadialGradient(
            colors=[GLOW, AMBER, "#F59E0B"] if on else ["#2B3248", "#161B2B", "#0B0F1A"],
            stops=[0.0, 0.55, 1.0],
        )
        lamp.shadow = []
        if on:  # a tight glow and a wide one
            lamp.shadow = [
                ft.BoxShadow(
                    blur_radius=60, spread_radius=14, color=ft.Colors.with_opacity(0.55, AMBER)
                ),
                ft.BoxShadow(
                    blur_radius=140, spread_radius=36, color=ft.Colors.with_opacity(0.22, AMBER)
                ),
            ]
        lamp.border = ft.Border.all(3, GLOW if on else LINE)
        lamp_card.bgcolor = WARM if on else PANEL
        lamp_card.border = ft.Border.all(1, ft.Colors.with_opacity(0.6, AMBER) if on else LINE)
        now_letter.color = now_code.color = AMBER if on else INK

    def draw_strip(text: str, played: float):
        """The message's on/off pattern, lit up to `played` (in dots; -1: nothing yet)."""
        sigs, total = signals(text)
        w, h = state["strip"]
        scale = w / max(total, 1)
        shapes = []
        for s in sigs:
            x, width = s.start * scale, max(2.0, s.length * scale - 1)
            shapes.append(cv.Rect(x, 4, width, h - 8, border_radius=2, paint=ft.Paint(color=DIM)))
            if played > s.start:
                lit = min(width, (played - s.start) * scale)
                shapes.append(
                    cv.Rect(x, 4, lit, h - 8, border_radius=2, paint=ft.Paint(color=AMBER))
                )
        if 0 <= played < total:  # the line where the sound is
            x = played * scale
            shapes.append(cv.Line(x, 0, x, h, paint=ft.Paint(color=INK, stroke_width=2)))
        strip.shapes = shapes

    def dot() -> float:
        """How long a dot lasts at the chosen speed, in seconds."""
        return 1.2 / state["wpm"]

    def show():
        """Draw the current mode at rest: the message, or what the key decoded so far."""
        if state["mode"] == "type":
            text = state["text"]
            cells.controls = message_cells(text) or [
                ft.Text("Dots and dashes show up here", color=MUTED)
            ]
            draw_strip(text, -1)
            seconds = signals(text)[1] * dot()
            info.value = f"{seconds:.1f} s at {state['wpm']} WPM" if text else f"{state['wpm']} WPM"
            status.value = "Ready to transmit" if text else "Type a message"
            now_letter.value = now_code.value = ""
        else:
            keyed, pattern = state["keyed"], state["pattern"]
            if state["down_at"] is not None:  # held: a dot so far, a dash once held long enough
                pattern += "-" if loop.time() - state["down_at"] >= 2 * dot() else "."
            cells.controls = message_cells(keyed, lit=True)
            if pattern:  # the letter being keyed, framed
                cells.controls.append(
                    pending := letter_cell(LETTER_FOR_CODE.get(pattern, "?"), pattern, True)
                )
                pending.bgcolor, pending.border = NOW, ft.Border.all(1.5, AMBER)
            if not cells.controls:
                cells.controls = [ft.Text("Decoded letters show up here", color=MUTED)]
            draw_strip(keyed, signals(keyed)[1])
            info.value = f"Dash: hold {2 * dot():.2f} s or more"
            now_letter.value = LETTER_FOR_CODE.get(pattern, "?") if pattern else ""
            now_code.value = pretty(pattern)
        page.update()

    # ---- Type mode: the message as sound and light ----
    def handle_change(e: ft.Event[ft.TextField]):
        state["text"] = clean(e.control.value)
        show()

    def highlight(index: int):
        """Frame the letter that is sounding now."""
        for i, box in enumerate(cells.controls):
            if box.data:  # a letter, not a word's slash
                box.border = ft.Border.all(1.5, AMBER) if i == index else ft.Border.all(1, LINE)
                box.bgcolor = NOW if i == index else CELL

    async def send_once():
        """Play the message once, lighting the lamp, the strip and each dot and dash in time."""
        text, wpm = state["text"], state["wpm"]
        sigs, total = signals(text)
        unit = 1.2 / wpm
        show()
        status.value = f"Transmitting at {wpm} WPM"
        await play(synth(sigs, total, wpm, state["pitch"]))

        start, done, current = loop.time(), 0, None  # done: signals finished; current: sounding
        while done < len(sigs):
            played = (loop.time() - start - LEAD) / unit  # where the sound is, in dots
            while done < len(sigs) and sigs[done].start + sigs[done].length <= played:
                s = sigs[done]
                cells.controls[s.letter].data[s.symbol].bgcolor = AMBER
                done += 1
            on = done < len(sigs) and sigs[done].start <= played
            if on and current is not sigs[done]:
                current = sigs[done]
                cells.controls[current.letter].data[current.symbol].bgcolor = GLOW
                highlight(current.letter)
                now_letter.value = text[current.letter]
                now_code.value = pretty(MORSE[now_letter.value])
            light(on)
            draw_strip(text, played)
            page.update()
            await asyncio.sleep(1 / 60)
        highlight(-1)

    def set_sending(on: bool):
        """Turn Transmit into Stop, and lock what can't change mid-message."""
        transmit_button.content = "Stop" if on else "Transmit"
        transmit_button.icon = ft.Icons.STOP_ROUNDED if on else ft.Icons.WIFI_TETHERING_ROUNDED
        field.read_only = on
        speed.disabled = tone.disabled = mode.disabled = on
        page.update()

    async def transmit():
        """Send the message, again and again while Repeat is on, until done or stopped."""
        set_sending(True)
        try:
            while True:
                await send_once()
                if not repeat_button.selected:
                    break
                status.value = "Again in a moment"
                page.update()
                await asyncio.sleep(1.2)
            status.value = f"Sent: {state['text']}"
        except asyncio.CancelledError:
            await message_sound.pause()
            show()
            status.value = "Stopped"
            raise
        finally:
            state["sending"] = None
            light(False)
            set_sending(False)

    def stop_sending():
        """Stop the message playing now, if any."""
        if state["sending"]:
            state["sending"].cancel()

    def handle_transmit_click(e: ft.Event[ft.FilledButton]):
        if state["sending"]:
            stop_sending()
        elif state["text"]:
            state["sending"] = page.run_task(transmit)

    def handle_repeat_click(e: ft.Event[ft.IconButton]):
        e.control.selected = not e.control.selected

    # ---- Key mode: press and hold to send, decoded as you go ----
    def start_timer(task: Callable[[], Awaitable[None]] | None):
        """Cancel the key's running timer, if any, and start `task` (an async function) instead."""
        if state["timer"]:
            state["timer"].cancel()
        state["timer"] = page.run_task(task) if task else None

    async def grow_dash():
        """While the key is held, its dot turns into a dash after two dots' time."""
        await asyncio.sleep(2 * dot() + 0.01)  # a hair late, to be sure
        show()

    async def end_letter():
        """After 3 dots of silence the letter is done, after 7 a word."""
        await asyncio.sleep(3 * dot())
        pattern, state["pattern"] = state["pattern"], ""
        if letter := LETTER_FOR_CODE.get(pattern):
            state["keyed"] = (state["keyed"] + letter)[-MAX_LETTERS:]
            status.value = f"Heard {letter}: {pretty(pattern)}"
        else:
            status.value = f"Not a letter: {pretty(pattern)}"
        show()
        await asyncio.sleep(4 * dot())
        if state["keyed"] and not state["keyed"].endswith(" "):
            state["keyed"] += " "
            show()

    def press_key():
        """The key goes down: the tone and the lamp go on."""
        if state["down_at"] is not None:
            return
        state["down_at"] = loop.time()
        page.run_task(key_sound.resume)
        start_timer(grow_dash)
        light(True)
        show()

    def release_key():
        """The key goes up: a short press was a dot, a long one a dash."""
        if state["down_at"] is None:
            return
        held = loop.time() - state["down_at"]
        state["down_at"] = None
        state["pattern"] += "." if held < 2 * dot() else "-"
        page.run_task(key_sound.pause)
        start_timer(end_letter)
        light(False)
        show()

    def handle_key_down(e: ft.KeyDownEvent):
        if e.key == " ":
            press_key()

    def handle_key_up(e: ft.KeyUpEvent):
        if e.key == " ":
            release_key()

    def clear_keyed():
        """Start the decoded message over."""
        start_timer(None)
        state["keyed"] = state["pattern"] = ""
        status.value = "Listening for your key"
        show()

    # ---- Mode, speed and tone ----
    async def handle_mode_change(e: ft.Event[ft.SegmentedButton]):
        state["mode"] = e.control.selected[0]
        typing = state["mode"] == "type"
        field.visible = transmit_row.visible = typing
        key_hint.visible = keyboard.visible = not typing
        cells_title.value = "DOTS AND DASHES" if typing else "DECODED"
        status.value = "Listening for your key"  # show() puts its own in type mode
        show()
        if not typing:
            await keyboard.focus()  # so Space works as the key on a computer

    def handle_speed_change(e: ft.Event[ft.Slider]):
        state["wpm"] = int(e.control.value)
        speed_text.value = f"{state['wpm']} WPM"
        show()

    def handle_tone_change(e: ft.Event[ft.Slider]):
        state["pitch"] = int(e.control.value)
        tone_text.value = f"{state['pitch']} Hz"

    async def handle_tone_change_end(e: ft.Event[ft.Slider]):
        key_sound.src = playable(f"key-{state['pitch']}", KEY_TONES[state["pitch"]])
        await play(synth([Signal(0, 3, 0, 0)], 3, state["wpm"], state["pitch"]))  # a dash

    def handle_strip_resize(e: cv.CanvasResizeEvent):
        state["strip"] = (e.width, e.height)
        if not state["sending"]:
            show()

    page.on_disconnect = page.on_close = stop_sending

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                expand=True,
                max_width=408,  # fills a phone, stays phone-shaped on wide windows
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=0,
                                controls=[
                                    ft.Text("Morse code", size=26, weight=ft.FontWeight.W_900),
                                    ft.Text("See it, hear it, key it", size=14, color=MUTED),
                                ],
                            ),
                            mode := ft.SegmentedButton(
                                selected=["type"],
                                show_selected_icon=False,
                                on_change=handle_mode_change,
                                segments=[
                                    ft.Segment("type", ft.Icon(ft.Icons.KEYBOARD_ROUNDED), "Type"),
                                    ft.Segment("key", ft.Icon(ft.Icons.TOUCH_APP_ROUNDED), "Key"),
                                ],
                            ),
                        ]
                    ),
                    field := ft.TextField(
                        hint_text="Type a message",
                        max_length=MAX_LETTERS,
                        text_style=ft.TextStyle(
                            size=20, weight=ft.FontWeight.W_700, letter_spacing=2
                        ),
                        hint_style=ft.TextStyle(size=17, color=MUTED),
                        filled=True,
                        fill_color=PANEL,
                        border_radius=16,
                        border_color=LINE,
                        focused_border_color=AMBER,
                        capitalization=ft.TextCapitalization.CHARACTERS,
                        autocorrect=False,
                        enable_suggestions=False,
                        prefix_icon=ft.Icon(ft.Icons.KEYBOARD_ROUNDED, color=MUTED),
                        on_change=handle_change,
                    ),
                    key_hint := ft.Container(
                        visible=False,
                        height=56,
                        bgcolor=PANEL,
                        border_radius=16,
                        border=ft.Border.all(1, LINE),
                        padding=ft.Padding.only(left=16, right=4),
                        content=ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.TOUCH_APP_ROUNDED, color=MUTED),
                                ft.Text(
                                    "Tap for a dot, hold for a dash"
                                    if phone
                                    else "Click or hold Space: tap a dot, hold a dash",
                                    size=14,
                                    expand=True,
                                ),
                                ft.IconButton(
                                    ft.Icons.BACKSPACE_OUTLINED,
                                    icon_color=MUTED,
                                    tooltip="Clear",
                                    on_click=clear_keyed,
                                ),
                            ]
                        ),
                    ),
                    lamp_card := ft.Container(
                        expand=True,
                        bgcolor=PANEL,
                        border_radius=24,
                        border=ft.Border.all(1, LINE),
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
                        # A Stack, not a Column: when a phone's keyboard leaves little room,
                        # the card's parts overlap and get cut off instead of overflowing.
                        content=ft.Stack(
                            alignment=ft.Alignment(0, -0.3),  # the lamp, a bit above the middle
                            controls=[
                                lamp := ft.Container(
                                    width=100, height=100, shape=ft.BoxShape.CIRCLE
                                ),
                                ft.Row(
                                    left=0,
                                    right=0,
                                    top=0,
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        caption("SIGNAL LAMP"),
                                        info := ft.Text(
                                            size=14, weight=ft.FontWeight.W_700, color=MUTED
                                        ),
                                    ],
                                ),
                                ft.Column(
                                    left=0,
                                    right=0,
                                    bottom=0,
                                    spacing=8,
                                    tight=True,
                                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                    controls=[
                                        ft.Row(
                                            height=44,
                                            spacing=14,
                                            alignment=ft.MainAxisAlignment.CENTER,
                                            controls=[
                                                now_letter := ft.Text(
                                                    size=34, weight=ft.FontWeight.W_900
                                                ),
                                                now_code := ft.Text(
                                                    size=26,
                                                    weight=ft.FontWeight.W_900,
                                                    style=ft.TextStyle(letter_spacing=6),
                                                ),
                                            ],
                                        ),
                                        strip := cv.Canvas(
                                            height=30, on_resize=handle_strip_resize
                                        ),
                                        status := ft.Text(
                                            size=14, weight=ft.FontWeight.W_700, color=MUTED
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=20,
                        border=ft.Border.all(1, LINE),
                        padding=ft.Padding.only(left=12, right=12, top=10, bottom=12),
                        content=ft.Column(
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                cells_title := caption("DOTS AND DASHES"),
                                cells := ft.Row(wrap=True, spacing=5, run_spacing=8),
                            ],
                        ),
                    ),
                    ft.Row(
                        spacing=0,
                        controls=[
                            setting(
                                ft.Icons.SPEED_ROUNDED,
                                speed_text := ft.Text(f"{WPM} WPM"),
                                speed := ft.Slider(
                                    min=5,
                                    max=25,
                                    divisions=4,
                                    value=WPM,
                                    on_change=handle_speed_change,
                                ),
                            ),
                            setting(
                                ft.Icons.MUSIC_NOTE_ROUNDED,
                                tone_text := ft.Text(f"{PITCH} Hz"),
                                tone := ft.Slider(
                                    min=400,
                                    max=1000,
                                    divisions=6,
                                    value=PITCH,
                                    on_change=handle_tone_change,
                                    on_change_end=handle_tone_change_end,
                                ),
                            ),
                        ],
                    ),
                    transmit_row := ft.Row(
                        controls=[
                            transmit_button := ft.FilledButton(
                                "Transmit",
                                icon=ft.Icons.WIFI_TETHERING_ROUNDED,
                                height=56,
                                expand=True,
                                on_click=handle_transmit_click,
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=18),
                                    text_style=ft.TextStyle(size=17, weight=ft.FontWeight.W_800),
                                ),
                            ),
                            repeat_button := ft.IconButton(
                                ft.Icons.REPEAT_ROUNDED,
                                icon_color=MUTED,
                                icon_size=28,
                                selected_icon=ft.Icons.REPEAT_ON_ROUNDED,
                                selected_icon_color=AMBER,
                                tooltip="Repeat",
                                on_click=handle_repeat_click,
                            ),
                        ]
                    ),
                    # On a computer, Space works as the key too.
                    keyboard := ft.KeyboardListener(
                        visible=False,
                        on_key_down=handle_key_down,
                        on_key_up=handle_key_up,
                        content=ft.GestureDetector(
                            on_tap_down=press_key,
                            on_tap_up=release_key,
                            on_tap_cancel=release_key,
                            content=key_face(),
                        ),
                    ),
                ],
            ),
        )
    )
    light(False)
    show()


if __name__ == "__main__":
    ft.run(main)

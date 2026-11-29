import asyncio
import io
import math
import os
import tempfile
import wave
from collections.abc import Awaitable
from dataclasses import dataclass

import flet as ft
import flet.canvas as cv
import flet_audio as fta
import numpy as np

RATE = 22050  # sound samples per second
LOW, HIGH = 60, 200  # the dial's range, in beats per minute
SWING = math.radians(27)  # how far the pendulum swings to each side
PREP = 0.45  # a new tempo starts on the first beat at least this far away: time to make its sound
# A new sound starts this long after the old one's last click, well before the old one's next click
# (players take ~0.2 s to react on some phones); the new sound is silent up to the next beat.
SWITCH_AFTER = 0.1
FPS = 60

BG, PANEL, LINE, DIM = "#08090F", "#10131E", "#1D2234", "#2A3048"
INK, MUTED, CORAL, SKY, VIOLET = "#F8FAFC", "#8B94A9", "#FF7A59", "#5EC8FF", "#9B8CFF"
TEMPOS = [(66, "Larghetto"), (76, "Adagio"), (108, "Andante"), (120, "Moderato")]
TEMPOS += [(156, "Allegro"), (176, "Vivace"), (HIGH + 1, "Presto")]  # (up to, name)


def tempo_name(bpm: int) -> str:
    """The Italian name musicians use for a tempo."""
    return next(name for top, name in TEMPOS if bpm < top)


def click(freq: float, decay: float) -> np.ndarray:
    """A short woodblock-like click: a tone and a faster-fading overtone, with a 1 ms attack."""
    t = np.arange(int(0.07 * RATE)) / RATE
    tone = np.sin(2 * np.pi * freq * t)
    tone += 0.5 * np.sin(2 * np.pi * 2.71 * freq * t) * np.exp(-t / (decay / 2))
    tone *= np.exp(-t / decay) * np.minimum(1.0, t / 0.001)  # the attack keeps it from popping
    return tone / np.abs(tone).max()


TICK = 0.5 * click(1300, 0.010)
ACCENT = 0.85 * click(2100, 0.014)  # beat one: higher, louder and a little longer


@dataclass
class Run:
    """A stretch of steady clicks: one WAV of about 12 s of clicks at `bpm`, played by one player."""

    bpm: int
    beats: int  # beats per bar
    first: int  # the first click's place in the bar (0: beat one)
    side: int  # +1: the pendulum is on the right at the first click, -1: on the left
    lead: float  # seconds of silence before the first click
    floor: float  # lowest phase shown: -0.5 swings out from the middle, 0 waits at the side
    player: int  # which of the two players plays it
    anchor: float = math.inf  # loop time of the first click, known once it plays

    @property
    def period(self) -> float:
        """Seconds per beat."""
        return 60 / self.bpm

    @property
    def count(self) -> int:
        """Clicks in the WAV."""
        return max(16, math.ceil(12 * self.bpm / 60))

    def phase(self, now: float) -> float:
        """Beats since the first click: the pendulum is at a side on every whole number."""
        return (now - self.anchor) / self.period


def clicks(run: Run) -> np.ndarray:
    """The run's sound: `lead` seconds of silence, then a click every beat, the accent on beat one."""
    period = run.period
    wav = np.zeros(int((run.lead + run.count * period + 0.1) * RATE))
    for k in range(run.count):  # a click on every beat
        hit = ACCENT if (run.first + k) % run.beats == 0 else TICK
        s = int((run.lead + k * period) * RATE)
        wav[s : s + len(hit)] += hit
    return wav


def to_wav(samples: np.ndarray) -> bytes:
    """16-bit mono WAV bytes in memory."""
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(pcm.tobytes())
    return buffer.getvalue()


async def quietly(action: Awaitable):
    """Await a player call, ignoring it failing (no sound yet, or a browser that blocks it)."""
    try:
        await asyncio.wait_for(action, 0.5)
    except (TimeoutError, RuntimeError):  # RuntimeError: the client reported an error
        pass


# ---- Drawing: plain functions of the canvas size ----


def stroke(color: str, width: float, opacity: float = 1.0) -> ft.Paint:
    """Paint for round-ended lines."""
    return ft.Paint(
        color=ft.Colors.with_opacity(opacity, color),
        stroke_width=width,
        style=ft.PaintingStyle.STROKE,
        stroke_cap=ft.StrokeCap.ROUND,
        stroke_join=ft.StrokeJoin.ROUND,
    )


def polygon(points: list[tuple[float, float]], paint: ft.Paint) -> cv.Path:
    """A closed shape through the points."""
    lines = [cv.Path.LineTo(*p) for p in points[1:]]
    return cv.Path(elements=[cv.Path.MoveTo(*points[0]), *lines, cv.Path.Close()], paint=paint)


def glow(x: float, y: float, radius: float, color: str, opacity: float) -> cv.Circle:
    """A soft round light that fades out to its edge."""
    colors = [ft.Colors.with_opacity(opacity, color), ft.Colors.with_opacity(0, color)]
    gradient = ft.PaintRadialGradient(center=ft.Offset(x, y), radius=radius, colors=colors)
    return cv.Circle(x, y, radius, paint=ft.Paint(gradient=gradient))


def pendulum_frame(size: tuple[float, float]) -> tuple[float, float, float]:
    """The pendulum's center x, pivot y and rod length."""
    w, h = size
    pivot = h - max(30.0, h * 0.15)
    return w / 2, pivot, pivot - max(14.0, h * 0.06)


def weight_at(rod: float, bpm: float) -> float:
    """How far up the rod the weight sits: high for slow tempos, low for fast ones."""
    return rod * (0.32 + 0.52 * (HIGH - bpm) / (HIGH - LOW))


def rod_end(size: tuple[float, float], angle: float, length: float) -> tuple[float, float]:
    """The point `length` up the rod when it leans by `angle`."""
    cx, pivot, _ = pendulum_frame(size)
    return cx + length * math.sin(angle), pivot - length * math.cos(angle)


def housing_shapes(size: tuple[float, float]) -> list[cv.Shape]:
    """The metronome's wooden body, its tempo scale and the arc the rod swings along."""
    w, h = size
    cx, pivot, rod = pendulum_frame(size)
    top, base = h * 0.2, h - 4
    half = min(w * 0.36, h * 0.44)
    body = [(cx - half * 0.34, top), (cx + half * 0.34, top), (cx + half, base), (cx - half, base)]
    face = [(cx - half * 0.22, top + 12), (cx + half * 0.22, top + 12)]
    face += [(cx + half * 0.7, base - 14), (cx - half * 0.7, base - 14)]
    marks = []
    for bpm in range(LOW, HIGH + 1, 20):
        y = pivot - weight_at(rod, bpm)
        if y > top + 18:
            marks += [(cx - 18, y), (cx - 9, y), (cx + 9, y), (cx + 18, y)]
    wood = ft.PaintLinearGradient(begin=(cx, top), end=(cx, base), colors=["#1C2134", "#121522"])
    r = rod + 7
    return [
        polygon(body, ft.Paint(gradient=wood)),
        polygon(body, stroke(LINE, 1.5)),
        polygon(face, ft.Paint(color="#0A0C14")),
        cv.Points(points=marks, point_mode=cv.PointMode.LINES, paint=stroke(DIM, 2)),
        cv.Arc(
            cx - r, pivot - r, 2 * r, 2 * r, -math.pi / 2 - SWING, 2 * SWING, paint=stroke(DIM, 2)
        ),
        cv.Rect(cx - half - 2, base - 6, 2 * half + 4, 10, 5, paint=ft.Paint(color=LINE)),
    ]


def pendulum_shapes(
    size: tuple[float, float], angles: list[float], bpm: int, flash: float, color: str, side: int
) -> list[cv.Shape]:
    """The rod at angles[0] with a short trail of earlier angles, its weight, and the beat's glow."""
    cx, pivot, rod = pendulum_frame(size)
    shapes = []
    if flash > 0.02:  # the side the pendulum just reached glows on the beat
        x, y = rod_end(size, side * SWING, rod)
        shapes += [glow(x, y, 54, color, 0.7 * flash), glow(x, y, 18, INK, 0.6 * flash)]
    for earlier, opacity in zip(angles[:0:-1], (0.05, 0.09, 0.15)):  # oldest, faintest first
        shapes.append(cv.Line(cx, pivot, *rod_end(size, earlier, rod), stroke(INK, 4, opacity)))
    angle = angles[0]
    ux, uy = math.sin(angle), -math.cos(angle)  # along the rod, up
    px, py = math.cos(angle), math.sin(angle)  # across it
    d = weight_at(rod, bpm)

    def corner(along: float, across: float) -> tuple[float, float]:
        return cx + ux * (d + along) + px * across, pivot + uy * (d + along) + py * across

    weight = [corner(-15, -18), corner(-15, 18), corner(15, 12), corner(15, -12)]
    # Three colors need stops, or the canvas stops painting on phones.
    shine = ft.PaintLinearGradient(
        begin=weight[0],
        end=weight[1],
        colors=["#FFB199", CORAL, "#E2553A"],
        color_stops=[0, 0.5, 1],
    )
    tip = rod_end(size, angle, rod)
    return shapes + [
        cv.Line(cx, pivot, *tip, stroke("#E7EAF2", 4.5)),
        cv.Circle(*tip, 4.5, paint=ft.Paint(color=INK)),
        polygon(weight, ft.Paint(gradient=shine)),
        cv.Line(*corner(-2, -9), *corner(-2, 9), stroke("#7A2A1B", 2.5, 0.6)),
        cv.Circle(cx, pivot, 9, paint=ft.Paint(color="#2B3149")),
        cv.Circle(cx, pivot, 3.5, paint=ft.Paint(color=MUTED)),
    ]


def dial_frame(size: tuple[float, float]) -> tuple[float, float, float]:
    """The dial's center and track radius."""
    w, h = size
    return w / 2, h / 2, min(w, h) / 2 - 24


def dial_angle(bpm: float) -> float:
    """60 BPM at the bottom left, round over the top to 200 at the bottom right."""
    return math.radians(135 + 270 * (bpm - LOW) / (HIGH - LOW))


def bpm_at(size: tuple[float, float], x: float, y: float) -> int:
    """The tempo under a finger at (x, y) on the dial."""
    cx, cy, _ = dial_frame(size)
    a = (math.degrees(math.atan2(y - cy, x - cx)) - 135) % 360
    if a > 270:  # in the gap at the bottom: the nearer end
        a = 270 if a < 315 else 0
    return round(LOW + a / 270 * (HIGH - LOW))


def dial_shapes(size: tuple[float, float], bpm: int, pulse: cv.Circle) -> list[cv.Shape]:
    """The track, the part up to `bpm` in color, the ticks, the beat's pulse ring and the knob."""
    cx, cy, r = dial_frame(size)

    def at(value: float, radius: float) -> tuple[float, float]:
        return cx + radius * math.cos(dial_angle(value)), cy + radius * math.sin(dial_angle(value))

    ticks = []
    for tick in range(LOW, HIGH + 1, 10):
        ticks += [at(tick, r + 12), at(tick, r + (19 if tick % 50 == 0 else 16))]
    filled = stroke(CORAL, 14)
    filled.gradient = ft.PaintLinearGradient(
        begin=(cx - r, cy), end=(cx + r, cy), colors=[SKY, VIOLET, CORAL], color_stops=[0, 0.5, 1]
    )
    pulse.x, pulse.y, pulse.radius = cx, cy, r - 24
    style = ft.TextStyle(size=13, weight=ft.FontWeight.W_700, color=MUTED)
    (low_x, low_y), (high_x, high_y), (kx, ky) = (at(v, r) for v in (LOW, HIGH, bpm))
    sweep = max(0.01, dial_angle(bpm) - dial_angle(LOW))
    box = (cx - r, cy - r, 2 * r, 2 * r)
    return [
        cv.Arc(*box, dial_angle(LOW), math.radians(270), paint=stroke(LINE, 14)),
        cv.Arc(*box, dial_angle(LOW), sweep, paint=filled),
        cv.Points(points=ticks, point_mode=cv.PointMode.LINES, paint=stroke(DIM, 2)),
        pulse,
        cv.Text(low_x, low_y + 22, str(LOW), style=style, alignment=ft.Alignment.CENTER),
        cv.Text(high_x, high_y + 22, str(HIGH), style=style, alignment=ft.Alignment.CENTER),
        cv.Circle(kx, ky, 20, paint=ft.Paint(color=ft.Colors.with_opacity(0.16, INK))),
        cv.Circle(kx, ky, 11, paint=ft.Paint(color=INK)),
    ]


# ---- Page-free controls ----


def label(text: str, size: int, color: str, weight: ft.FontWeight = ft.FontWeight.W_700) -> ft.Text:
    """Text in one of the app's sizes, colors and weights."""
    return ft.Text(text, size=size, color=color, weight=weight)


def beat_dot() -> ft.Container:
    """One dot per beat of the bar; the playing one grows and glows."""
    animation = ft.Animation(110, ft.AnimationCurve.EASE_OUT)
    return ft.Container(
        width=16, height=16, border_radius=8, animate=animation, animate_scale=animation
    )


def meter_chip(beats: int, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A chip that picks how many beats a bar has."""
    return ft.Container(
        data=beats,
        width=58,
        height=54,
        border_radius=16,
        alignment=ft.Alignment.CENTER,
        on_click=on_click,
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        content=label(f"{beats}/4", 17, MUTED, ft.FontWeight.W_800),
    )


def step_button(
    icon: ft.IconData, align: ft.Alignment, on_click: ft.ControlEventHandler[ft.IconButton]
) -> ft.IconButton:
    """A round button beside the dial that nudges the tempo by one."""
    return ft.IconButton(icon, align=align, on_click=on_click, icon_color=INK, bgcolor=PANEL)


async def main(page: ft.Page):
    page.title = "Metronome"
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=CORAL)
    page.theme = ft.Theme(
        system_overlay_style=ft.SystemOverlayStyle(  # light status bar icons on the dark page
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        )
    )
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    phone = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    hint = "Clicks made with NumPy" if phone else "Space starts it, arrow keys set the tempo"
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 430, 860  # phone-shaped

    loop = asyncio.get_running_loop()
    state = {
        "bpm": 100,
        "beats": 4,
        "wanted": (100, 4),  # the tempo and beats of the latest sound made
        "playing": False,
        "run": None,  # the Run playing now
        "hold": None,  # the beat the pendulum waits at while a new sound takes over
        "gen": 0,  # goes up on every start, stop and switch, so stale tasks give up
        "lit": None,  # the run and beat whose dot is lit
        "angle": 0.0,  # the pendulum's angle on the last frame
        "rest": 0.0,  # its angle when stopped, to settle back from
        "stopped_at": -10.0,
        "looping": False,  # the swing loop runs
        "files": [0, 0],  # sounds written to files per player (iOS and macOS)
        "pendulum": (340.0, 320.0),  # canvas sizes, until they report theirs
        "dial": (370.0, 250.0),
    }
    still: list[cv.Shape] = []  # the housing, drawn again only when the canvas resizes
    pulse = cv.Circle(0, 0, 0, paint=stroke(CORAL, 2.5, 0.12))  # the dial's ring, on every beat

    # ---- Sound: two players take turns, so a new tempo loads while the old one clicks ----
    ready = [asyncio.Event(), asyncio.Event()]
    locks = [asyncio.Lock(), asyncio.Lock()]  # one load at a time into each player
    players = [fta.Audio(release_mode=fta.ReleaseMode.STOP, on_loaded=r.set) for r in ready]

    def playable(wav: bytes, player: int) -> bytes | str:
        """In-memory WAV bytes, or a .wav file on iOS and macOS, which can't play bytes yet."""
        if page.web or page.platform not in (ft.PagePlatform.IOS, ft.PagePlatform.MACOS):
            return wav
        state["files"][player] += 1  # two names per player, so each load is a new file
        name = f"metronome-{player}-{state['files'][player] % 2}.wav"
        path = os.path.join(tempfile.gettempdir(), name)
        with open(path, "wb") as f:
            f.write(wav)
        return path

    async def load(run: Run, gen: int) -> bool:
        """Make the run's clicks and load them into its player; False if superseded meanwhile."""
        wav = await asyncio.to_thread(lambda: to_wav(clicks(run)))
        async with locks[run.player]:
            if gen != state["gen"]:
                return False
            player, src = players[run.player], playable(wav, run.player)
            if player.src != src:
                ready[run.player].clear()
                player.src = src
                page.update()
                try:  # the pendulum keeps time even if the sound is late or blocked
                    await asyncio.wait_for(ready[run.player].wait(), 1.5)
                except TimeoutError:
                    pass
        return gen == state["gen"]

    async def file_start(player: fta.Audio, fallback: float) -> float:
        """Loop time at which the player's sound began, from the position it reports.

        play() can return before or after the sound really starts (tenths of a second on some
        phones), and the position stays 0 until it does; then it says where the sound is.
        """
        for _ in range(6):
            sent = loop.time()
            try:
                position = await asyncio.wait_for(player.get_current_position(), 0.5)
            except (TimeoutError, RuntimeError):
                return fallback
            if position and position.in_milliseconds > 0:
                return (sent + loop.time()) / 2 - position.in_milliseconds / 1000
            await asyncio.sleep(0.03)
        return fallback  # not playing, or a browser that blocks the sound

    async def toggle():
        """Start the metronome, or stop it."""
        if state["playing"]:
            await stop()
            return
        gen = state["gen"] = state["gen"] + 1
        state["playing"] = True
        start_button.content, start_button.icon = "Stop", ft.Icons.STOP_ROUNDED
        if not state["looping"]:
            state["looping"] = True
            page.run_task(swing)
        page.update()
        bpm, beats = state["wanted"] = state["bpm"], state["beats"]
        # The first click comes half a beat in, once the pendulum swung out from the middle.
        run = Run(bpm, beats, 0, 1, lead=30 / bpm, floor=-0.5, player=0)
        if not await load(run, gen):
            return
        await quietly(players[0].play())
        run.anchor = await file_start(players[0], loop.time()) + run.lead
        if gen == state["gen"]:
            state["run"] = run
            retime()  # the dial or the beats changed while it loaded

    async def stop():
        """Stop the clicks and let the pendulum settle in the middle."""
        if not state["playing"]:
            return
        state["playing"], state["gen"], state["hold"] = False, state["gen"] + 1, None
        state["rest"], state["stopped_at"], state["run"] = state["angle"], loop.time(), None
        state["lit"] = None
        start_button.content, start_button.icon = "Start", ft.Icons.PLAY_ARROW_ROUNDED
        show_beat(-1, state["beats"])
        page.update()
        await asyncio.gather(*(quietly(player.pause()) for player in players if player.src))

    def switch(new_bar: bool):
        """Carry the running metronome over to the dial's tempo and the beats on a coming beat."""
        old = state["run"]
        gen = state["gen"] = state["gen"] + 1
        lead = old.period - SWITCH_AFTER  # the new sound's silence before its first click
        n = max(1, math.ceil((loop.time() + PREP + lead - old.anchor) / old.period))  # old beat
        bpm, beats = state["wanted"] = state["bpm"], state["beats"]
        first = 0 if new_bar or beats != old.beats else (old.first + n) % beats
        new = Run(bpm, beats, first, old.side * (-1) ** n, lead, 0.0, 1 - old.player)
        state["hold"] = n  # the pendulum waits at that side until the new sound takes over
        page.run_task(take_over, old, new, n, gen)

    def retime():
        """Switch to the dial's tempo and the chosen beats, if the metronome runs and they changed."""
        if state["run"] is not None and (state["bpm"], state["beats"]) != state["wanted"]:
            switch(new_bar=state["beats"] != state["wanted"][1])

    async def take_over(old: Run, new: Run, n: int, gen: int):
        """Start the new sound just after the old one's click before beat `n`, and pause the old."""
        if not await load(new, gen):
            return
        due = old.anchor + n * old.period - new.lead  # when the new sound must start
        # Loading took longer than planned: switch a few beats later, that far into the new sound.
        late = max(0, math.ceil((loop.time() + 0.02 - due) / old.period))
        state["hold"] = n + late
        await asyncio.sleep(max(0.0, due + late * old.period - loop.time()))
        if gen != state["gen"]:
            return
        skip = ft.Duration(milliseconds=round(late * new.period * 1000))
        await asyncio.gather(
            quietly(players[new.player].play(skip)), quietly(players[old.player].pause())
        )
        if gen != state["gen"]:  # stopped meanwhile
            await quietly(players[new.player].pause())
            return
        # play(skip) starts `late` beats into the sound, so the sound began that long before now.
        new.anchor = (
            await file_start(players[new.player], loop.time() - late * new.period) + new.lead
        )
        if gen == state["gen"]:
            state["run"], state["hold"] = new, None

    # ---- The pendulum: one clock for the swing, the lit beat and the glows ----
    def angle_at(now: float) -> float:
        run = state["run"]
        if run is None:  # stopped (or about to start): settle back to the middle
            k = min(1.0, max(0.0, (now - state["stopped_at"]) / 0.7))
            return state["rest"] * (1 - k * k * (3 - 2 * k))
        shown = run.phase(now) if state["hold"] is None else min(run.phase(now), state["hold"])
        return run.side * SWING * math.cos(math.pi * max(run.floor, shown))

    def draw_pendulum(now: float, flash: float = 0.0, color: str = CORAL, side: int = 1):
        angles = [angle_at(now - k * 0.016) for k in range(4)]  # now, and a short trail
        state["angle"] = angles[0]
        moving = pendulum_shapes(state["pendulum"], angles, state["bpm"], flash, color, side)
        pendulum.shapes = still + moving

    def handle_pendulum_resize(e: cv.CanvasResizeEvent):
        state["pendulum"] = (e.width, e.height)
        still[:] = housing_shapes(state["pendulum"])
        if not state["looping"]:
            draw_pendulum(loop.time())
            page.update()

    def show_beat(pos: int, beats: int):
        """Light the dot of beat `pos` (none for -1), with one dot per beat of the bar."""
        if len(dots.controls) != beats:
            dots.controls = [beat_dot() for _ in range(beats)]
        for i, dot in enumerate(dots.controls):
            color = CORAL if i == 0 else SKY
            dot.bgcolor = color if i == pos else ft.Colors.with_opacity(0.18, color)
            dot.scale = 1.45 if i == pos else 1
            shadow = ft.BoxShadow(blur_radius=14, color=ft.Colors.with_opacity(0.7, color))
            dot.shadow = [shadow] if i == pos else []
        beat_text.value = f"Beat {pos + 1} of {beats}" if pos >= 0 else f"{beats} beats per bar"

    async def swing():
        """Redraw the pendulum, the dots and the pulse 60 times a second, on the sound's clock."""
        next_frame = loop.time()
        while True:
            now = loop.time()
            run, flash, color, side = state["run"], 0.0, CORAL, 1
            if run is not None:
                raw = run.phase(now)
                if raw >= 0:
                    beat = int(raw if state["hold"] is None else min(raw, state["hold"]))
                    pos = (run.first + beat) % run.beats
                    color, side = (CORAL if pos == 0 else SKY), run.side * (-1) ** beat
                    flash = math.exp(-(now - run.anchor - beat * run.period) / 0.16)
                    if state["lit"] != (id(run), beat):
                        state["lit"] = (id(run), beat)
                        show_beat(pos, run.beats)
                # A new sound takes over before this one runs out of clicks.
                left = run.anchor + (run.count - 1) * run.period - now
                if state["hold"] is None and left < PREP + 2 * run.period:
                    switch(new_bar=False)
            draw_pendulum(now, flash, color, side)
            pulse.paint = stroke(color, 2.5, 0.12 + 0.6 * flash)
            page.update()
            if not state["playing"] and now - state["stopped_at"] > 0.75:
                state["looping"] = False
                return
            next_frame = max(next_frame + 1 / FPS, loop.time() - 0.05)  # no rush after a hiccup
            await asyncio.sleep(max(0.004, next_frame - loop.time()))

    # ---- The tempo: drag or tap the dial, the - and + buttons, or the arrow keys ----
    def handle_dial_resize(e: cv.CanvasResizeEvent):
        state["dial"] = (e.width, e.height)
        dial.shapes = dial_shapes(state["dial"], state["bpm"], pulse)
        page.update()

    def set_bpm(bpm: int):
        """Show a new tempo on the dial, and slide the pendulum's weight to it."""
        bpm = min(HIGH, max(LOW, bpm))
        if bpm == state["bpm"]:
            return
        state["bpm"] = bpm
        bpm_text.value, name_text.value = str(bpm), tempo_name(bpm)
        dial.shapes = dial_shapes(state["dial"], bpm, pulse)
        if not state["looping"]:
            draw_pendulum(loop.time())
        page.update()

    def nudge(step: int):
        """One BPM slower or faster; a running metronome follows on a coming beat."""
        set_bpm(state["bpm"] + step)
        retime()

    def handle_pan(e: ft.DragStartEvent | ft.DragUpdateEvent):
        set_bpm(bpm_at(state["dial"], e.local_position.x, e.local_position.y))

    def handle_dial_tap_up(e: ft.TapEvent[ft.GestureDetector]):
        """A tap on the track jumps to that tempo."""
        cx, cy, r = dial_frame(state["dial"])
        x, y = e.local_position.x, e.local_position.y
        if abs(math.hypot(x - cx, y - cy) - r) < 36:
            set_bpm(bpm_at(state["dial"], x, y))
            retime()

    # ---- Beats per bar ----
    def set_beats(beats: int):
        """Pick 2, 3 or 4 beats a bar; a running metronome starts a new bar on a coming beat."""
        state["beats"] = beats
        for chip in chips.controls:
            on = chip.data == beats
            chip.bgcolor = CORAL if on else PANEL
            chip.border = ft.Border.all(1, CORAL if on else LINE)
            chip.content.color = BG if on else MUTED
        if state["run"] is None:
            show_beat(-1, beats)
        retime()
        page.update()

    def handle_chip_click(e: ft.Event[ft.Container]):
        set_beats(e.control.data)

    def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.ctrl or e.alt or e.meta:  # leave shortcuts alone
            return
        if e.key == " ":
            page.run_task(toggle)
        elif e.key in ("Arrow Up", "Arrow Right", "Arrow Down", "Arrow Left"):
            nudge(1 if e.key in ("Arrow Up", "Arrow Right") else -1)
        elif e.key in ("2", "3", "4"):
            set_beats(int(e.key))

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=420,  # phone-shaped, centered on wide windows
                expand=True,
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=0,
                                controls=[
                                    label("Metronome", 28, INK, ft.FontWeight.W_900),
                                    label(hint, 15, MUTED, ft.FontWeight.NORMAL),
                                ],
                            ),
                            ft.Icon(ft.Icons.MUSIC_NOTE_ROUNDED, size=30, color=CORAL),
                        ],
                    ),
                    ft.Container(
                        expand=True,
                        bgcolor=PANEL,
                        border_radius=24,
                        border=ft.Border.all(1, LINE),
                        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
                        content=ft.Column(
                            spacing=6,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        label("PENDULUM", 12, CORAL, ft.FontWeight.W_800),
                                        beat_text := label("", 14, MUTED),
                                    ],
                                ),
                                pendulum := cv.Canvas(
                                    expand=True, resize_interval=0, on_resize=handle_pendulum_resize
                                ),
                                dots := ft.Row(
                                    alignment=ft.MainAxisAlignment.CENTER, spacing=16, height=28
                                ),
                            ],
                        ),
                    ),
                    ft.Stack(
                        height=250,
                        fit=ft.StackFit.EXPAND,
                        controls=[
                            ft.GestureDetector(
                                drag_interval=16,
                                on_pan_start=handle_pan,
                                on_pan_update=handle_pan,
                                on_pan_end=retime,  # the new tempo starts on a coming beat
                                on_tap_up=handle_dial_tap_up,
                                content=(
                                    dial := cv.Canvas(
                                        resize_interval=0, on_resize=handle_dial_resize
                                    )
                                ),
                            ),
                            ft.Container(
                                alignment=ft.Alignment.CENTER,
                                ignore_interactions=True,  # drags go through to the dial
                                content=ft.Column(
                                    tight=True,
                                    spacing=0,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        bpm_text := label("100", 58, INK, ft.FontWeight.W_900),
                                        label("BPM", 13, MUTED, ft.FontWeight.W_800),
                                        name_text := label("Andante", 16, CORAL),
                                    ],
                                ),
                            ),
                            step_button(
                                ft.Icons.REMOVE, ft.Alignment.CENTER_LEFT, lambda: nudge(-1)
                            ),
                            step_button(ft.Icons.ADD, ft.Alignment.CENTER_RIGHT, lambda: nudge(1)),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            chips := ft.Row(
                                spacing=8,
                                controls=[meter_chip(b, handle_chip_click) for b in (2, 3, 4)],
                            ),
                            start_button := ft.FilledButton(
                                "Start",
                                icon=ft.Icons.PLAY_ARROW_ROUNDED,
                                on_click=toggle,
                                height=54,
                                expand=True,
                                style=ft.ButtonStyle(
                                    bgcolor=CORAL,
                                    color=BG,
                                    icon_color=BG,
                                    shape=ft.RoundedRectangleBorder(radius=18),
                                    text_style=ft.TextStyle(size=17, weight=ft.FontWeight.W_800),
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )
    )
    set_beats(4)  # paints the chips and the dots

    # The loop outlives a closed browser tab: stop the clicks when the visitor leaves.
    page.on_disconnect = stop
    page.on_close = stop
    page.on_keyboard_event = handle_keyboard_event


if __name__ == "__main__":
    ft.run(main)

import asyncio
import time

import flet as ft

GO, STOP, INK, MUTED = "#1F9D55", "#E5383B", "#1B1B1F", "#8A8A94"
TICK = 0.03  # seconds between two redraws of the clock: about 30 a second


def clock_text(seconds: float) -> str:
    """A time as 00:04.37 (minutes, seconds, hundredths), or as 1:02:03 past an hour."""
    hundredths = int(seconds * 100)  # cut, not rounded, like a real stopwatch
    minutes, hundredths = divmod(hundredths, 6000)
    s, hundredths = divmod(hundredths, 100)
    if minutes < 60:
        return f"{minutes:02}:{s:02}.{hundredths:02}"
    return f"{minutes // 60}:{minutes % 60:02}:{s:02}"


def digit_cell(ch: str) -> ft.Container:
    """One character of the big clock, in a fixed-width cell so the digits don't jiggle."""
    return ft.Container(
        width=18 if ch in ":." else 46,
        alignment=ft.Alignment.CENTER,
        content=ft.Text(ch, size=72, weight=ft.FontWeight.W_300, color=INK),
    )


def round_button(
    label: str, color: str, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A big round button with a tinted background."""
    return ft.Container(
        width=96,
        height=96,
        border_radius=48,
        bgcolor=ft.Colors.with_opacity(0.15, color),
        alignment=ft.Alignment.CENTER,
        animate_scale=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
        animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        on_click=on_click,
        content=ft.Text(label, size=19, weight=ft.FontWeight.W_700, color=color),
    )


def lap_row(lap: str, split: str, total: str, color: str, size: int = 19) -> ft.Container:
    """A line of the lap list: the lap, its own time and the total time when it ended."""
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=12, horizontal=4),
        border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.GREY_200)),
        content=ft.Row(
            controls=[
                ft.Text(lap, size=size, color=color, weight=ft.FontWeight.W_600, expand=True),
                ft.Text(split, size=size, color=color, expand=True, text_align=ft.TextAlign.END),
                ft.Text(total, size=size, color=MUTED, expand=True, text_align=ft.TextAlign.END),
            ]
        ),
    )


async def main(page: ft.Page):
    page.title = "Stopwatch"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
        keys_hint = ""
    else:  # ft.PagePlatform.MACOS, WINDOWS, LINUX, or a browser on a computer
        keys_hint = "Space: start or stop\nL: lap   R: reset"

    # `banked` holds the seconds of earlier runs, so Start after Stop carries on.
    watch = {"running": False, "started": 0.0, "banked": 0.0, "online": True, "closed": False}
    laps = []  # the total time at the end of each lap, in seconds

    def elapsed() -> float:
        """Seconds on the stopwatch, read from the system's monotonic clock."""
        if watch["running"]:
            return watch["banked"] + time.monotonic() - watch["started"]
        return watch["banked"]

    def show(total: float):
        """Put a time on the big clock, and the current lap's own time under it."""
        text = clock_text(total)
        if len(text) != len(clock.controls):  # past an hour the clock drops the hundredths
            clock.controls = [digit_cell(ch) for ch in text]
        for cell, ch in zip(clock.controls, text):
            cell.content.value = ch
        lap_start = laps[-1] if laps else 0.0
        lap_clock.value = f"Lap {len(laps) + 1}  {clock_text(total - lap_start)}"

    def show_laps():
        """List the laps, newest first, the fastest in green and the slowest in red."""
        splits = [total - before for before, total in zip([0.0, *laps], laps)]
        fastest = min(splits) if len(splits) > 1 else None
        slowest = max(splits) if len(splits) > 1 else None
        rows = []
        for number, (split, total) in enumerate(zip(splits, laps), start=1):
            color = GO if split == fastest else STOP if split == slowest else INK
            rows.append(lap_row(f"Lap {number}", clock_text(split), clock_text(total), color))
        lap_list.controls = rows[::-1]

    def paint_buttons():
        """Label the buttons for what they do next."""
        color = STOP if watch["running"] else GO
        start_button.bgcolor = ft.Colors.with_opacity(0.15, color)
        start_button.content.value = "Stop" if watch["running"] else "Start"
        start_button.content.color = color
        can_reset = not watch["running"] and elapsed() > 0
        lap_button.content.value = "Reset" if can_reset else "Lap"
        idle = not watch["running"] and not can_reset  # at 00:00.00 there's nothing to do
        lap_button.content.color = ft.Colors.GREY_400 if idle else INK

    async def clock_loop():
        """About 30 times a second: redraw the clock while it runs."""
        while not watch["closed"]:
            # Paused by Stop, or while a web tab is closed: nobody is looking then.
            if watch["running"] and watch["online"]:
                show(elapsed())
                face.update()  # sends just the clock, not the whole page
            await asyncio.sleep(TICK)

    def start():
        """Run the clock from where it stands."""
        watch.update(running=True, started=time.monotonic())

    def stop():
        """Stop the clock and keep its time."""
        watch.update(banked=elapsed(), running=False)
        show(watch["banked"])

    def lap():
        """End the current lap at the time on the clock."""
        laps.append(elapsed())
        show_laps()

    def reset():
        """Clear the time and the laps."""
        watch["banked"] = 0.0
        laps.clear()
        show_laps()
        show(0.0)

    async def bounce(button: ft.Container):
        """Update the page with the button shrunk a little, then let it spring back."""
        button.scale = 0.9
        page.update()
        await asyncio.sleep(0.12)
        button.scale = 1
        button.update()

    async def start_or_stop():
        """The right button and Space: start the clock, or stop it while it runs."""
        if watch["running"]:
            stop()
        else:
            start()
        paint_buttons()
        await bounce(start_button)

    async def lap_or_reset():
        """The left button: take a lap while the clock runs, or reset it once stopped."""
        if watch["running"]:
            lap()
        elif elapsed() > 0:
            reset()
        else:
            return  # nothing to lap or reset at 00:00.00
        paint_buttons()
        await bounce(lap_button)

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.key == " ":
            await start_or_stop()
        elif (e.key == "L" and watch["running"]) or (e.key == "R" and not watch["running"]):
            await lap_or_reset()

    page.on_keyboard_event = handle_keyboard_event

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=430,
                expand=True,
                padding=ft.Padding.only(left=22, right=22, top=12, bottom=12),
                content=ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        ft.Text("Stopwatch", size=30, weight=ft.FontWeight.W_800, color=INK),
                        ft.Container(
                            height=200,
                            alignment=ft.Alignment.CENTER,
                            content=(
                                face := ft.Column(
                                    tight=True,
                                    spacing=6,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        clock := ft.Row(
                                            spacing=0,
                                            alignment=ft.MainAxisAlignment.CENTER,
                                            controls=[digit_cell(ch) for ch in clock_text(0)],
                                        ),
                                        lap_clock := ft.Text(
                                            "Lap 1  00:00.00", size=20, color=MUTED
                                        ),
                                    ],
                                )
                            ),
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                lap_button := round_button("Lap", INK, lap_or_reset),
                                ft.Text(
                                    keys_hint, size=13, color=MUTED, text_align=ft.TextAlign.CENTER
                                ),
                                start_button := round_button("Start", GO, start_or_stop),
                            ],
                        ),
                        ft.Container(height=24),
                        lap_row("Lap", "Lap time", "Total", MUTED, size=14),
                        lap_list := ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True),
                    ],
                ),
            ),
        )
    )
    paint_buttons()
    page.update()

    # The loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends. The time itself goes on, like a real stopwatch.
    page.on_disconnect = lambda: watch.update(online=False)
    page.on_connect = lambda: watch.update(online=True)
    page.on_close = lambda: watch.update(closed=True)
    page.run_task(clock_loop)


if __name__ == "__main__":
    ft.run(main)

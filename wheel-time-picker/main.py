import asyncio
import json
from datetime import datetime, timedelta

import flet as ft

BG, PANEL, RAISED, EDGE = "#0B0D14", "#151925", "#1E2331", "#272D3D"
INK, MUTED, ACCENT, GREEN = "#F5F7FB", "#8A93A6", "#FF9F0A", "#30D158"
ITEM = 44  # height of one wheel row
WHEEL_HEIGHT = 212
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # Monday first, like weekday()
STORAGE_KEY = "wheel_time_picker.alarms"  # the alarms as one JSON text in SharedPreferences


def time_of_day(alarm: dict) -> tuple[int, int]:
    """An alarm's hour (on the 24-hour clock) and minute."""
    return alarm["hour"] % 12 + (12 if alarm["pm"] else 0), alarm["minute"]


def clock(alarm: dict) -> str:
    """An alarm's time, like 6:45 (without AM or PM)."""
    return f"{alarm['hour']}:{alarm['minute']:02d}"


def half(alarm: dict) -> str:
    """An alarm's AM or PM."""
    return "PM" if alarm["pm"] else "AM"


def next_ring(now: datetime, alarm: dict) -> datetime:
    """The next moment an alarm rings: today or later, on one of its repeat days if it has some."""
    hour, minute = time_of_day(alarm)
    ring = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if ring <= now:
        ring += timedelta(days=1)
    while alarm["days"] and ring.weekday() not in alarm["days"]:
        ring += timedelta(days=1)
    return ring


def rings_in(alarm: dict) -> str:
    """How long until an alarm rings, like "rings in 7 h 12 min"."""
    now = datetime.now()
    minutes = max(1, int((next_ring(now, alarm) - now).total_seconds() // 60))
    days, rest = divmod(minutes, 24 * 60)
    if days:
        return f"rings in {days} d {rest // 60} h"
    if rest < 60:
        return f"rings in {rest} min"
    return f"rings in {rest // 60} h {rest % 60} min"


def is_due(alarm: dict, now: datetime) -> bool:
    """Whether a switched-on alarm rings at this minute."""
    on_day = not alarm["days"] or now.weekday() in alarm["days"]
    return alarm["on"] and on_day and time_of_day(alarm) == (now.hour, now.minute)


def repeat_summary(days: list[int]) -> str:
    """The repeat days in words: Once, Weekdays, Weekends, Every day or like Mon, Wed."""
    if not days:
        return "Once"
    if len(days) == 7:
        return "Every day"
    if days == [0, 1, 2, 3, 4]:
        return "Weekdays"
    if days == [5, 6]:
        return "Weekends"
    return ", ".join(DAY_NAMES[day] for day in days)


def time_text(
    alarm: dict,
    size: float,
    half_size: float,
    weight: ft.FontWeight,
    color: str = INK,
    half_color: str = ACCENT,
) -> ft.Text:
    """An alarm's time in thin digits, with a smaller, bolder AM or PM after it."""
    half_style = ft.TextStyle(size=half_size, weight=ft.FontWeight.W_600, color=half_color)
    spans = [ft.TextSpan(f" {half(alarm)}", style=half_style)]
    return ft.Text(clock(alarm), size=size, weight=weight, color=color, spans=spans)


def wheel(
    labels: list[str],
    index: int,
    on_change: ft.ControlEventHandler[ft.CupertinoPicker],
    width: float,
    looping: bool = True,
    size: float = 30,
) -> ft.CupertinoPicker:
    """A wheel of labels that starts at `index` and reports each new row it settles on.

    A looping wheel rolls around: after its last row comes the first one again.
    """
    return ft.CupertinoPicker(
        width=width,
        height=WHEEL_HEIGHT,
        item_extent=ITEM,
        selected_index=index,
        looping=looping,
        squeeze=1.25,
        diameter_ratio=1.3,
        on_change=on_change,
        # The card draws its own band behind the middle row.
        selection_overlay=ft.Container(bgcolor=ft.Colors.TRANSPARENT),
        controls=[
            ft.Text(label, size=size, weight=ft.FontWeight.W_500, color=INK) for label in labels
        ],
    )


def wheels_card(wheel_row: ft.Row) -> ft.Container:
    """The card around the wheels: a band behind the middle row; rows fade out at the edges."""
    band = ft.Container(
        left=14,
        right=14,
        top=(WHEEL_HEIGHT - ITEM) / 2,
        height=ITEM,
        border_radius=14,
        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.WHITE),
    )
    fade = ft.LinearGradient(  # clear at the top and the bottom
        begin=ft.Alignment.TOP_CENTER,
        end=ft.Alignment.BOTTOM_CENTER,
        stops=[0.0, 0.3, 0.7, 1.0],
        colors=[ft.Colors.TRANSPARENT, ft.Colors.WHITE, ft.Colors.WHITE, ft.Colors.TRANSPARENT],
    )
    return ft.Container(
        height=WHEEL_HEIGHT,
        bgcolor=PANEL,
        border_radius=28,
        border=ft.Border.all(1, EDGE),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=ft.Stack(
            [
                band,
                # DST_IN keeps the wheels where the gradient is white.
                ft.ShaderMask(shader=fade, blend_mode=ft.BlendMode.DST_IN, content=wheel_row),
            ],
            fit=ft.StackFit.EXPAND,
        ),
    )


def banner_card(
    title: ft.Text, subtitle: ft.Text, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """The "Alarm set" banner, hidden above the screen until it slides down; a tap hides it."""
    check = ft.Container(
        width=42,
        height=42,
        border_radius=21,
        bgcolor=GREEN,
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.CHECK_ROUNDED, size=26, color=BG),
    )
    return ft.Container(
        on_click=on_click,
        left=12,
        right=12,
        top=6,
        offset=ft.Offset(0, -1.8),
        opacity=0,
        animate_offset=ft.Animation(500, ft.AnimationCurve.EASE_OUT_BACK),
        animate_opacity=ft.Animation(250),
        bgcolor=RAISED,
        border_radius=22,
        border=ft.Border.all(1, EDGE),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        shadow=ft.BoxShadow(blur_radius=30, offset=ft.Offset(0, 10), color="#99000000"),
        content=ft.Row([check, ft.Column([title, subtitle], expand=True, spacing=1)], spacing=12),
    )


def day_chip(day: int, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A round button for one repeat day; its color fades when it is picked."""
    return ft.Container(
        data=day,
        width=42,
        height=42,
        border_radius=21,
        bgcolor=RAISED,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        on_click=on_click,
        content=ft.Text(DAY_NAMES[day][0], size=16, weight=ft.FontWeight.W_700, color=INK),
    )


def section(title: str, size: float, trailing: ft.Text) -> ft.Row:
    """A bold section title, with a line of text at the other end."""
    return ft.Row([ft.Text(title, size=size, weight=ft.FontWeight.W_800, expand=True), trailing])


def alarm_tile(
    alarm: dict,
    editing: bool,
    on_edit: ft.ControlEventHandler[ft.Container],
    on_toggle: ft.ControlEventHandler[ft.Switch],
    on_delete: ft.ControlEventHandler[ft.IconButton],
) -> ft.Container:
    """A saved alarm: its time, repeat days and countdown, an on/off switch and a delete button."""
    color = INK if alarm["on"] else MUTED
    when = rings_in(alarm) if alarm["on"] else "off"
    details = ft.Text(f"{repeat_summary(alarm['days'])} · {when}", size=14, color=MUTED)
    return ft.Container(
        data=alarm,
        bgcolor=PANEL,
        border_radius=22,
        border=ft.Border.all(1.5 if editing else 1, ACCENT if editing else EDGE),
        padding=ft.Padding.only(left=18, right=4, top=8, bottom=8),
        on_click=on_edit,
        content=ft.Row(
            spacing=4,
            controls=[
                ft.Column(
                    [time_text(alarm, 34, 15, ft.FontWeight.W_300, color, color), details],
                    expand=True,
                    spacing=0,
                ),
                ft.Switch(
                    data=alarm,
                    value=alarm["on"],
                    adaptive=True,  # an iOS-style switch on iPhones and Macs
                    active_color=ft.Colors.WHITE,
                    active_track_color=GREEN,
                    on_change=on_toggle,
                ),
                ft.IconButton(
                    ft.Icons.DELETE_OUTLINE_ROUNDED,
                    data=alarm,
                    tooltip="Delete",
                    icon_color=MUTED,
                    on_click=on_delete,
                ),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "Alarm"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed=ACCENT,
        color_scheme=ft.ColorScheme(on_surface=INK),
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        ),
    )
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 430, 900  # phone-shaped

    prefs = ft.SharedPreferences()  # keeps the alarms between launches
    alarms: list[dict] = []  # {"hour", "minute", "pm", "days", "on"}, from morning to night
    draft = {"hour": 7, "minute": 0, "pm": False, "days": []}  # what the wheels and chips show
    # editing: the saved alarm the wheels show, if any; banners: counts the "Alarm set" banners.
    state = {"editing": None, "banners": 0, "online": True, "closed": False}

    def show_draft():
        """Show the wheels' time, when it would ring and its repeat days."""
        readout.value, readout.spans[0].text = clock(draft), f" {half(draft)}"
        ring_text.value = rings_in(draft).capitalize()
        repeat_text.value = repeat_summary(draft["days"])
        for chip in day_row.controls:
            picked = chip.data in draft["days"]
            chip.bgcolor = ACCENT if picked else RAISED
            chip.content.color = BG if picked else INK
        page.update()

    def show_alarms():
        """Redraw the list of saved alarms and the editor's title and button."""
        editing = state["editing"]
        title_text.value = "Edit alarm" if editing else "New alarm"
        set_button.content = "Save changes" if editing else "Set alarm"
        set_button.icon = ft.Icons.CHECK_ROUNDED if editing else ft.Icons.ALARM_ADD_ROUNDED
        cancel_button.visible = editing is not None
        count_text.value = f"{sum(alarm['on'] for alarm in alarms)} of {len(alarms)} on"
        if alarms:
            alarm_list.controls = [
                alarm_tile(alarm, alarm is editing, handle_edit, handle_toggle, handle_delete)
                for alarm in alarms
            ]
        else:
            alarm_list.controls = [
                ft.Text("No alarms yet. Turn the wheels and tap Set alarm.", color=MUTED)
            ]
        page.update()

    async def save_and_show():
        """Redraw the list, then write every alarm to SharedPreferences."""
        alarms.sort(key=time_of_day)  # from morning to night
        show_alarms()
        await prefs.set(STORAGE_KEY, json.dumps(alarms))

    def handle_hour_change(e: ft.Event[ft.CupertinoPicker]):
        draft["hour"] = e.control.selected_index + 1
        show_draft()  # the big readout follows the wheel

    def handle_minute_change(e: ft.Event[ft.CupertinoPicker]):
        draft["minute"] = e.control.selected_index
        show_draft()

    def handle_half_change(e: ft.Event[ft.CupertinoPicker]):
        draft["pm"] = e.control.selected_index == 1
        show_draft()

    def handle_day_click(e: ft.Event[ft.Container]):
        draft["days"] = sorted(set(draft["days"]) ^ {e.control.data})
        show_draft()

    def turn_wheels():
        """Turn the wheels to the draft's time."""
        # A wheel starts at its selected_index: new wheels, built at the draft's rows, take
        # the old ones' place.
        wheel_row.controls = [
            wheel([str(h) for h in range(1, 13)], draft["hour"] - 1, handle_hour_change, 96),
            ft.Text(":", size=30, color=MUTED, width=14, text_align=ft.TextAlign.CENTER),
            wheel([f"{m:02d}" for m in range(60)], draft["minute"], handle_minute_change, 96),
            wheel(["AM", "PM"], int(draft["pm"]), handle_half_change, 98, looping=False, size=24),
        ]

    def handle_edit(e: ft.Event[ft.Container]):
        alarm = e.control.data
        state["editing"] = alarm
        draft.update(alarm, days=list(alarm["days"]))
        turn_wheels()
        show_alarms()
        show_draft()

    def stop_editing():
        """Go back to making a new alarm; the wheels stay where they are."""
        state["editing"] = None
        show_alarms()

    def hide_banner():
        """Slide the banner back up, out of sight."""
        banner.offset, banner.opacity = ft.Offset(0, -1.8), 0
        page.update()

    async def show_banner(title: str, subtitle: str):
        """Slide the banner down for three seconds, unless a newer one takes over."""
        state["banners"] += 1
        number = state["banners"]
        banner_title.value, banner_subtitle.value = title, subtitle
        banner.offset, banner.opacity = ft.Offset(0, 0), 1
        page.update()
        await asyncio.sleep(3)
        if state["banners"] == number:
            hide_banner()

    async def handle_set_click(e: ft.Event[ft.FilledButton]):
        alarm = state["editing"]
        if alarm is None:
            alarm = {}
            alarms.append(alarm)
        alarm.update(draft, days=list(draft["days"]), on=True)
        state["editing"] = None
        await save_and_show()
        await show_banner(
            f"Alarm set for {clock(alarm)} {half(alarm)}",
            f"{repeat_summary(alarm['days'])} · {rings_in(alarm)}",
        )

    async def handle_toggle(e: ft.Event[ft.Switch]):
        e.control.data["on"] = e.control.value
        await save_and_show()

    async def handle_delete(e: ft.Event[ft.IconButton]):
        alarm = e.control.data
        # By identity, not value: two alarms with the same time are still two alarms.
        index = next((i for i, x in enumerate(alarms) if x is alarm), None)
        if index is None:  # a quick second tap on the same row
            return
        alarms.pop(index)
        if state["editing"] is alarm:
            state["editing"] = None

        async def handle_undo(e: ft.Event[ft.SnackBarAction]):
            alarms.append(alarm)
            await save_and_show()

        page.show_dialog(
            ft.SnackBar(
                ft.Text(f"Deleted {clock(alarm)} {half(alarm)}"),
                action=ft.SnackBarAction(label="Undo", on_click=handle_undo),
                behavior=ft.SnackBarBehavior.FLOATING,
                persist=False,
            )
        )
        await save_and_show()

    async def ring(due: list[dict]):
        """Show the alarms that ring now; the ones that don't repeat switch off."""
        for alarm in due:
            if not alarm["days"]:
                alarm["on"] = False
        times = ", ".join(f"{clock(alarm)} {half(alarm)}" for alarm in due)
        stop = ft.FilledButton(
            "Stop",
            width=160,
            style=ft.ButtonStyle(bgcolor=ACCENT, color=BG),
            on_click=lambda: page.pop_dialog(),
        )
        page.show_dialog(
            ft.AlertDialog(
                bgcolor=RAISED,
                icon=ft.Icon(ft.Icons.ALARM_ON_ROUNDED, size=44, color=ACCENT),
                title=ft.Text(
                    times, size=34, weight=ft.FontWeight.W_300, text_align=ft.TextAlign.CENTER
                ),
                content=ft.Text("Time to get up!", size=17, text_align=ft.TextAlign.CENTER),
                actions_alignment=ft.MainAxisAlignment.CENTER,
                actions=[stop],
            )
        )
        await save_and_show()

    async def tick():
        """Each new minute: refresh every "rings in" line and ring the alarms that are due."""
        last_minute = datetime.now().replace(second=0, microsecond=0)
        while not state["closed"]:
            await asyncio.sleep(1)
            minute = datetime.now().replace(second=0, microsecond=0)
            if minute == last_minute or not state["online"]:
                continue
            last_minute = minute
            show_draft()
            if due := [alarm for alarm in alarms if is_due(alarm, minute)]:
                await ring(due)
            else:
                show_alarms()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Stack(
                max_width=440,  # fills a phone, stays phone-shaped on wide windows
                expand=True,
                controls=[
                    ft.ListView(
                        left=0,
                        right=0,
                        top=0,
                        bottom=0,
                        spacing=14,
                        padding=ft.Padding.only(left=16, right=16, top=6, bottom=16),
                        controls=[
                            ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text(
                                                "ALARM",
                                                size=13,
                                                weight=ft.FontWeight.W_800,
                                                color=ACCENT,
                                            ),
                                            title_text := ft.Text(
                                                size=30, weight=ft.FontWeight.W_900
                                            ),
                                        ],
                                        expand=True,
                                        spacing=0,
                                    ),
                                    cancel_button := ft.TextButton(
                                        "Cancel",
                                        visible=False,
                                        style=ft.ButtonStyle(color=ACCENT),
                                        on_click=stop_editing,
                                    ),
                                ]
                            ),
                            ft.Row(
                                [readout := time_text(draft, 76, 26, ft.FontWeight.W_200)],
                                alignment=ft.MainAxisAlignment.CENTER,
                            ),
                            ft.Row(
                                [
                                    ft.Icon(ft.Icons.BEDTIME_ROUNDED, size=18, color=MUTED),
                                    ring_text := ft.Text(size=16, color=MUTED),
                                ],
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=6,
                            ),
                            wheels_card(
                                wheel_row := ft.Row(
                                    alignment=ft.MainAxisAlignment.CENTER, spacing=0
                                )
                            ),
                            section(
                                "Repeat",
                                17,
                                repeat_text := ft.Text(
                                    size=16, weight=ft.FontWeight.W_700, color=ACCENT
                                ),
                            ),
                            day_row := ft.Row(
                                [day_chip(day, handle_day_click) for day in range(7)],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                spacing=0,
                            ),
                            set_button := ft.FilledButton(
                                "Set alarm",
                                icon=ft.Icons.ALARM_ADD_ROUNDED,
                                height=58,
                                style=ft.ButtonStyle(
                                    bgcolor=ACCENT,
                                    color=BG,
                                    shape=ft.RoundedRectangleBorder(radius=18),
                                    text_style=ft.TextStyle(size=18, weight=ft.FontWeight.W_800),
                                ),
                                on_click=handle_set_click,
                            ),
                            section("Alarms", 20, count_text := ft.Text(size=15, color=MUTED)),
                            alarm_list := ft.Column(spacing=10),
                        ],
                    ),
                    banner := banner_card(
                        banner_title := ft.Text(size=17, weight=ft.FontWeight.W_800),
                        banner_subtitle := ft.Text(size=14, color=MUTED),
                        on_click=hide_banner,
                    ),
                ],
            ),
        )
    )
    if stored := await prefs.get(STORAGE_KEY):
        alarms.extend(json.loads(stored))
    turn_wheels()
    show_alarms()
    show_draft()

    # The clock loop outlives a closed browser tab, so pause it while the user is away
    # and stop it when the session ends.
    page.on_disconnect = lambda e: state.update(online=False)
    page.on_connect = lambda e: state.update(online=True)
    page.on_close = lambda e: state.update(closed=True)
    page.run_task(tick)


if __name__ == "__main__":
    ft.run(main)

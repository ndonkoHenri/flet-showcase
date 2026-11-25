import asyncio
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import flet as ft

INK, MUTED, CARD, LINE = "#16151D", "#6E6E80", "#F5F6FA", "#E4E5EC"
CONSOLE, CONSOLE_TEXT = "#16151D", "#9BE7B4"
WIDTH = 380  # the width of the phone-shaped layout
STEP = 0.25  # seconds between rows when the app reads them all
BUZZ_MS = 300  # how long Android vibrates

# JetBrains Mono (SIL Open Font License, see assets/fonts/OFL.txt): the same code font everywhere.
MONO = ft.TextStyle(font_family="JetBrains Mono", font_family_fallback=["monospace", "Menlo"])

# UIDevice.batteryState, as Objective-C numbers it.
IOS_BATTERY_STATES = {0: "Unknown", 1: "On battery", 2: "Charging", 3: "Full"}

# What the console shows where there's no phone to call: the two libraries side by side.
PHONE_CODE = """\
# Android: Java classes, with pyjnius
from jnius import autoclass
Build = autoclass("android.os.Build")
Build.MODEL

# iOS: Objective-C classes, with pyobjus
from pyobjus import autoclass
device = autoclass("UIDevice").currentDevice()
device.systemVersion.UTF8String()"""


@dataclass(frozen=True)
class NativeCall:
    """One native call: its label, its code as the app shows it, and how to run it."""

    label: str
    code: str
    run: Callable[[], Any]
    show: Callable[[Any], str] = str  # how the row writes the value the call returns


@dataclass
class Bridge:
    """What one phone platform offers: its library, the values it reads, and Android's vibrator."""

    library: str
    icon: ft.IconData
    color: str
    reads: list[NativeCall]
    vibrate: NativeCall | None = None  # None on iOS: UIDevice has no vibrate call


def android_bridge() -> Bridge:
    """Java classes through pyjnius: Build, BatteryManager and Vibrator."""
    from jnius import autoclass, cast

    # Flet names the class that holds the running Android activity in this variable.
    activity = autoclass(os.environ["MAIN_ACTIVITY_HOST_CLASS_NAME"]).mActivity
    Build = autoclass("android.os.Build")
    Version = autoclass("android.os.Build$VERSION")
    Context = autoclass("android.content.Context")
    BatteryManager = autoclass("android.os.BatteryManager")
    VibrationEffect = autoclass("android.os.VibrationEffect")
    # getSystemService() returns a plain Object: cast() gives pyjnius the class to call.
    battery = cast(BatteryManager, activity.getSystemService(Context.BATTERY_SERVICE))
    vibrator = cast("android.os.Vibrator", activity.getSystemService(Context.VIBRATOR_SERVICE))
    CAPACITY = BatteryManager.BATTERY_PROPERTY_CAPACITY

    def vibrate() -> bool:
        """Buzz once, if the device has a vibrator; returns whether it has one."""
        if vibrator.hasVibrator():
            vibrator.vibrate(
                VibrationEffect.createOneShot(BUZZ_MS, VibrationEffect.DEFAULT_AMPLITUDE)
            )
        return vibrator.hasVibrator()

    return Bridge(
        library="pyjnius",
        icon=ft.Icons.ANDROID,
        color="#1E9E5A",
        reads=[
            NativeCall("Device", "Build.MODEL", lambda: Build.MODEL),
            NativeCall("Maker", "Build.MANUFACTURER", lambda: Build.MANUFACTURER),
            NativeCall("Android", "Version.RELEASE", lambda: Version.RELEASE),
            NativeCall("API level", "Version.SDK_INT", lambda: Version.SDK_INT),
            NativeCall(
                "Battery",
                "battery.getIntProperty(CAPACITY)",
                lambda: battery.getIntProperty(CAPACITY),
                show=lambda level: f"{level}%",
            ),
            NativeCall(
                "Charging",
                "battery.isCharging()",
                battery.isCharging,
                show=lambda charging: "Yes" if charging else "No",
            ),
        ],
        vibrate=NativeCall(
            "Vibrate",
            "vibrator.vibrate(effect)",
            vibrate,
            show=lambda buzzed: f"Buzzed for {BUZZ_MS} ms" if buzzed else "No vibrator here",
        ),
    )


def ios_bridge() -> Bridge:
    """Objective-C classes through pyobjus: UIDevice."""
    from pyobjus import autoclass

    device = autoclass("UIDevice").currentDevice()
    device.setBatteryMonitoringEnabled_(True)  # without it, batteryLevel is always -1.0

    def text(value: Any) -> str:
        """An NSString as a Python str (UTF8String() returns str or bytes)."""
        utf8 = value.UTF8String()
        return utf8.decode() if isinstance(utf8, bytes) else utf8

    def battery_level(level: float) -> str:
        """A 0.0-1.0 level as a percentage; -1.0 means iOS doesn't know it."""
        return f"{level:.0%}" if level >= 0 else "Not reported"

    return Bridge(
        library="pyobjus",
        icon=ft.Icons.PHONE_IPHONE,
        color="#1F6FEB",
        reads=[
            NativeCall("Device", "device.name.UTF8String()", lambda: text(device.name)),
            NativeCall("Model", "device.model.UTF8String()", lambda: text(device.model)),
            NativeCall("System", "device.systemName.UTF8String()", lambda: text(device.systemName)),
            NativeCall(
                "Version", "device.systemVersion.UTF8String()", lambda: text(device.systemVersion)
            ),
            NativeCall(
                "Battery", "device.batteryLevel", lambda: device.batteryLevel, show=battery_level
            ),
            NativeCall(
                "Battery state",
                "device.batteryState",
                lambda: device.batteryState,
                show=lambda state: IOS_BATTERY_STATES.get(state, str(state)),
            ),
        ],
    )


def run(call: NativeCall) -> tuple[str, str]:
    """Run a native call: its value as the row shows it, and as Python prints it."""
    try:
        value = call.run()
        return call.show(value), repr(value)
    except Exception as error:  # noqa: BLE001 (a Java or Objective-C error, shown like a value)
        return "Failed", f"{type(error).__name__}: {error}"


def call_row(
    call: NativeCall, value: ft.Text, color: str, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A tappable row: the label and the value read from the phone, the call under them."""
    return ft.Container(
        data=call,
        on_click=on_click,
        ink=True,
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        content=ft.Column(
            spacing=2,
            controls=[
                ft.Row(controls=[ft.Text(call.label, size=15, color=MUTED), value]),
                ft.Text(call.code, size=13, color=color, style=MONO),
            ],
        ),
    )


def value_text() -> ft.Text:
    """The bold value of a row, faded in each time it's read."""
    return ft.Text(
        size=17,
        weight=ft.FontWeight.W_800,
        color=INK,
        expand=True,  # fills the row beside the label, so the value sits on the right
        text_align=ft.TextAlign.RIGHT,
        animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
    )


def phone_bridge(page: ft.Page) -> Bridge | None:
    """The bridge for this phone, or None where Python can't reach a phone's own classes."""
    if page.web:  # Python runs on a server, or in the browser with Pyodide
        return None
    match page.platform:
        case ft.PagePlatform.ANDROID | ft.PagePlatform.ANDROID_TV:
            return android_bridge()
        case ft.PagePlatform.IOS:
            return ios_bridge()
        case ft.PagePlatform.MACOS | ft.PagePlatform.WINDOWS | ft.PagePlatform.LINUX:
            return None


def screen(*controls: ft.Control) -> ft.SafeArea:
    """The phone-shaped column the app lives in, centered on wide windows."""
    return ft.SafeArea(
        content=ft.Column(
            width=WIDTH,
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=list(controls),
        )
    )


def header(bridge: Bridge | None) -> ft.Row:
    """The app icon, the title and the library that reads the values."""
    return ft.Row(
        spacing=14,
        controls=[
            ft.Container(
                width=56,
                height=56,
                border_radius=18,
                bgcolor=bridge.color if bridge else MUTED,
                alignment=ft.Alignment.CENTER,
                content=ft.Icon(
                    bridge.icon if bridge else ft.Icons.DEVICES, size=32, color=ft.Colors.WHITE
                ),
            ),
            ft.Column(
                spacing=0,
                controls=[
                    ft.Text("Native info", size=28, weight=ft.FontWeight.W_900, color=INK),
                    ft.Text(
                        f"read from Python with {bridge.library}"
                        if bridge
                        else "for Android and iOS",
                        size=15,
                        color=MUTED,
                    ),
                ],
            ),
        ],
    )


def no_phone(reason: str) -> list[ft.Control]:
    """Where there's no phone to call: why, and the code that runs on one."""
    return [
        ft.Container(
            padding=18,
            border_radius=20,
            bgcolor=CARD,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.PHONELINK_OFF, color=INK),
                            ft.Text(
                                "No phone to call here",
                                size=18,
                                weight=ft.FontWeight.W_800,
                                color=INK,
                            ),
                        ],
                    ),
                    ft.Text(
                        f"{reason} The values come from the phone's own Java (Android) and "
                        "Objective-C (iOS) classes, so run the app on a phone or an emulator "
                        "with flet debug android or flet debug ios.",
                        size=15,
                        color=MUTED,
                    ),
                ],
            ),
        ),
        ft.Container(
            padding=18,
            border_radius=20,
            bgcolor=CONSOLE,
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Text("What runs on a phone", size=13, color=ft.Colors.GREY_500),
                    ft.Text(PHONE_CODE, size=12, color=CONSOLE_TEXT, style=MONO),
                ],
            ),
        ),
    ]


async def main(page: ft.Page):
    page.title = "Native info"
    page.padding = ft.Padding.only(left=12, right=12, top=8, bottom=16)
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.fonts = {"JetBrains Mono": "fonts/JetBrainsMono-Regular.ttf"}

    try:
        bridge = phone_bridge(page)
        reason = f"This app runs {'in a browser' if page.web else 'on a computer'} now."
    except ImportError as error:  # Python runs on a computer and the phone only shows the app
        bridge, reason = None, f"Python can't import {error.name}: it runs on a computer here."
    if bridge is None:
        page.add(screen(header(None), *no_phone(reason)))
        return

    # Each value Text, by the call that fills it.
    values = {call: value_text() for call in bridge.reads}

    def echo(call: NativeCall, result: str):
        """Show the last call and what Python got back in the console."""
        last_call.value, last_result.value = f">>> {call.code}", result
        page.update()

    async def read(call: NativeCall):
        """Read one value again: fade it out, call the phone, fade the new value in."""
        values[call].opacity = 0
        page.update()
        await asyncio.sleep(0.15)
        values[call].value, result = run(call)
        values[call].opacity = 1
        echo(call, result)

    async def read_all():
        """Clear every row, then fill them one by one; Read all waits until the last one."""
        read_button.disabled = True
        for value in values.values():
            value.opacity = 0
        page.update()
        for call in values:
            await asyncio.sleep(STEP)
            await read(call)
        read_button.disabled = False
        page.update()

    async def handle_row_click(e: ft.Event[ft.Container]):
        await read(e.control.data)

    def vibrate():
        """Buzz the phone, show the call in the console and its outcome in a snack bar."""
        shown, _ = run(bridge.vibrate)
        echo(bridge.vibrate, f"# {shown}")
        page.show_dialog(ft.SnackBar(ft.Text(shown), duration=ft.Duration(seconds=2)))

    page.add(
        screen(
            header(bridge),
            ft.Container(
                border_radius=20,
                bgcolor=CARD,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=ft.Column(
                    spacing=0,
                    controls=[
                        call_row(call, value, bridge.color, handle_row_click)
                        for call, value in values.items()
                    ],
                ),
            ),
            ft.Text("Tap a row to call it again.", size=13, color=MUTED),
            ft.Row(
                controls=[
                    read_button := ft.FilledButton(
                        "Read all",
                        icon=ft.Icons.REFRESH,
                        expand=True,
                        style=ft.ButtonStyle(bgcolor=bridge.color),
                        on_click=read_all,
                    ),
                    ft.OutlinedButton(
                        "Vibrate",
                        icon=ft.Icons.VIBRATION,
                        expand=True,
                        visible=bridge.vibrate is not None,
                        style=ft.ButtonStyle(color=bridge.color),
                        on_click=vibrate,
                    ),
                ]
            ),
            ft.Container(
                padding=16,
                border_radius=20,
                bgcolor=CONSOLE,
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Text("last native call", size=13, color=ft.Colors.GREY_500),
                        last_call := ft.Text(">>>", size=14, color=CONSOLE_TEXT, style=MONO),
                        last_result := ft.Text(size=14, color=ft.Colors.WHITE, style=MONO),
                    ],
                ),
            ),
        )
    )
    await read_all()


if __name__ == "__main__":
    ft.run(main)

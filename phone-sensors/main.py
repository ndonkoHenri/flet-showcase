import asyncio
import math
import os
from dataclasses import dataclass

import flet as ft

BG, PANEL, EDGE = "#060A13", "#0E1522", "#1C2638"
INK, MUTED, FAINT = "#F1F5F9", "#8B98AE", "#5B6880"
LIVE = "#4ADE80"
BOLD = ft.FontWeight.W_800
GROUPS = {"Motion": "#38BDF8", "Position": "#A78BFA", "Environment": "#FBBF24", "Other": "#F472B6"}
LEVEL, BUBBLE = 136, 28  # the bubble level's size and its bubble's
REACH = LEVEL / 2 - BUBBLE / 2 - 5  # how far the bubble can travel from the middle
DIRECTIONS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

# Android's sensor types (Sensor.TYPE_*): the group Android's docs put them in, an icon, the unit.
TYPES: dict[int, tuple[str, ft.IconData, str]] = {
    1: ("Motion", ft.Icons.SCREEN_ROTATION_ROUNDED, "m/s²"),  # accelerometer
    4: ("Motion", ft.Icons.THREESIXTY_ROUNDED, "rad/s"),  # gyroscope
    9: ("Motion", ft.Icons.ARROW_DOWNWARD_ROUNDED, "m/s²"),  # gravity
    10: ("Motion", ft.Icons.DIRECTIONS_RUN_ROUNDED, "m/s²"),  # linear acceleration
    11: ("Motion", ft.Icons.THREED_ROTATION_ROUNDED, ""),  # rotation vector
    15: ("Motion", ft.Icons.THREED_ROTATION_ROUNDED, ""),  # game rotation vector
    16: ("Motion", ft.Icons.THREESIXTY_ROUNDED, "rad/s"),  # gyroscope, uncalibrated
    17: ("Motion", ft.Icons.VIBRATION_ROUNDED, ""),  # significant motion
    18: ("Motion", ft.Icons.DIRECTIONS_WALK_ROUNDED, ""),  # step detector
    19: ("Motion", ft.Icons.DIRECTIONS_WALK_ROUNDED, "steps"),  # step counter
    29: ("Motion", ft.Icons.VIBRATION_ROUNDED, ""),  # stationary detect
    30: ("Motion", ft.Icons.VIBRATION_ROUNDED, ""),  # motion detect
    35: ("Motion", ft.Icons.SCREEN_ROTATION_ROUNDED, "m/s²"),  # accelerometer, uncalibrated
    2: ("Position", ft.Icons.EXPLORE_ROUNDED, "µT"),  # magnetic field
    3: ("Position", ft.Icons.NAVIGATION_ROUNDED, "°"),  # orientation
    8: ("Position", ft.Icons.SOCIAL_DISTANCE_ROUNDED, "cm"),  # proximity
    14: ("Position", ft.Icons.EXPLORE_ROUNDED, "µT"),  # magnetic field, uncalibrated
    20: ("Position", ft.Icons.THREED_ROTATION_ROUNDED, ""),  # geomagnetic rotation vector
    36: ("Position", ft.Icons.DEVICES_FOLD_ROUNDED, "°"),  # hinge angle
    5: ("Environment", ft.Icons.LIGHT_MODE_ROUNDED, "lx"),  # light
    6: ("Environment", ft.Icons.SPEED_ROUNDED, "hPa"),  # pressure
    7: ("Environment", ft.Icons.THERMOSTAT_ROUNDED, "°C"),  # temperature
    12: ("Environment", ft.Icons.WATER_DROP_ROUNDED, "%"),  # relative humidity
    13: ("Environment", ft.Icons.THERMOSTAT_ROUNDED, "°C"),  # ambient temperature
    21: ("Other", ft.Icons.FAVORITE_ROUNDED, "bpm"),  # heart rate
    31: ("Other", ft.Icons.FAVORITE_ROUNDED, ""),  # heart beat
}
UNKNOWN_TYPE = ("Other", ft.Icons.SENSORS_ROUNDED, "")  # a vendor's own sensor types
LIVE_TYPES = {1, 2, 4, 6}  # what Flet streams: accelerometer, magnetic field, gyroscope, pressure


@dataclass(frozen=True)
class SensorInfo:
    """One sensor, as Android's SensorManager describes it."""

    name: str
    vendor: str
    type: int
    kind: str  # "accelerometer", "magnetic field"...
    group: str
    icon: ft.IconData
    unit: str
    power: float  # mA
    resolution: float
    max_range: float
    min_delay: int  # µs between readings at the fastest rate; 0: only on change, -1: one shot
    wake_up: bool


def list_sensors() -> list[SensorInfo]:
    """Every sensor Android reports, asked from Python through pyjnius (Android only)."""
    from jnius import autoclass, cast

    # Flet names the class that holds the running Android activity in this variable.
    activity = autoclass(os.environ["MAIN_ACTIVITY_HOST_CLASS_NAME"]).mActivity
    service = activity.getSystemService("sensor")  # Context.SENSOR_SERVICE
    manager = cast("android.hardware.SensorManager", service)
    Sensor = autoclass("android.hardware.Sensor")
    found = []
    for s in manager.getSensorList(Sensor.TYPE_ALL):  # a java.util.List, iterable in Python
        group, icon, unit = TYPES.get(s.getType(), UNKNOWN_TYPE)
        found.append(
            SensorInfo(
                name=s.getName(),
                vendor=s.getVendor(),
                type=s.getType(),
                kind=s.getStringType().rsplit(".", 1)[-1].replace("_", " "),  # android.sensor.light
                group=group,
                icon=icon,
                unit=unit,
                power=s.getPower(),
                resolution=s.getResolution(),
                max_range=s.getMaximumRange(),
                min_delay=s.getMinDelay(),
                wake_up=s.isWakeUpSensor(),
            )
        )
    order = list(GROUPS)
    return sorted(found, key=lambda s: (order.index(s.group), s.type, s.name))


def tilt_degrees(x: float, y: float, z: float) -> float:
    """How far the phone is tilted from lying flat."""
    return math.degrees(math.atan2(math.hypot(x, y), z))


def heading_degrees(x: float, y: float) -> float:
    """Compass heading of a phone lying flat, from the magnetic field."""
    return (math.degrees(math.atan2(-x, y)) + 360) % 360


def altitude_m(pressure: float) -> float:
    """Height above sea level from the air pressure (the standard atmosphere)."""
    return 44330 * (1 - (pressure / 1013.25) ** (1 / 5.255))


def fastest_rate(min_delay: int) -> str:
    """Android's minimum delay between readings, as a rate."""
    if min_delay > 0:
        return f"{1_000_000 / min_delay:g} Hz"
    return "On change" if min_delay == 0 else "Once"


def reading(value: str, unit: str) -> list[ft.TextSpan]:
    """A big value and its small unit."""
    return [
        ft.TextSpan(value, ft.TextStyle(size=19, weight=BOLD, color=INK)),
        ft.TextSpan(f" {unit}", ft.TextStyle(size=12, weight=ft.FontWeight.W_600, color=MUTED)),
    ]


def no_reading(missing: bool) -> list[ft.TextSpan]:
    """What a tile says before its first reading, or where the sensor is missing."""
    return [
        ft.TextSpan("No sensor" if missing else "No data yet", ft.TextStyle(size=13, color=FAINT))
    ]


def dot(size: float, color: str) -> ft.Container:
    """A small round dot."""
    return ft.Container(width=size, height=size, border_radius=size / 2, bgcolor=color)


def segment(count: int, color: str) -> ft.Container:
    """One group's part of the bar over the list, as long as its count."""
    return ft.Container(expand=count, height=6, border_radius=3, bgcolor=color)


def label(text: str, icon: ft.IconData, color: str) -> ft.Row:
    """A tile's title: a colored icon and small capitals."""
    return ft.Row(
        spacing=5,
        controls=[
            ft.Icon(icon, size=14, color=color),
            ft.Text(text, size=11, weight=BOLD, color=MUTED, max_lines=1),
        ],
    )


class AxisBar:
    """A thin track that a value fills from the middle: to the right when positive, else left."""

    def __init__(self, full: float, name: str = ""):
        self.full = full  # the value that fills one half
        half = {"height": 4, "bgcolor": GROUPS["Motion"], "animate_offset": ft.Animation(220)}
        self.neg = ft.Container(offset=ft.Offset(1, 0), **half)
        self.pos = ft.Container(offset=ft.Offset(-1, 0), **half)
        self.value = ft.Text(
            "0.00", size=15, weight=ft.FontWeight.W_700, expand=True, text_align=ft.TextAlign.RIGHT
        )
        tracks = [
            ft.Container(
                expand=True,
                height=4,
                bgcolor=EDGE,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                content=fill,
            )
            for fill in (self.neg, self.pos)
        ]
        self.control = ft.Column(
            spacing=3,
            controls=[
                ft.Row(visible=bool(name), controls=[ft.Text(name, color=MUTED), self.value]),
                ft.Row(spacing=1, controls=tracks),
            ],
        )

    def set(self, value: float):
        """Show a new value: its text and how much of the track it fills."""
        share = max(-1.0, min(1.0, value / self.full))
        self.value.value = f"{value:.2f}"
        self.pos.offset = ft.Offset(-1 + max(share, 0), 0)
        self.neg.offset = ft.Offset(1 + min(share, 0), 0)


def ring(size: float, color: str, width: float = 1) -> ft.Container:
    """A circle centered on the bubble level."""
    middle = (LEVEL - size) / 2
    return ft.Container(
        width=size,
        height=size,
        left=middle,
        top=middle,
        border_radius=size / 2,
        border=ft.Border.all(width, color),
    )


def bubble_dot() -> ft.Container:
    """The level's green bubble, in the middle; it glides to each new place."""
    return ft.Container(
        width=BUBBLE,
        height=BUBBLE,
        border_radius=BUBBLE / 2,
        left=(LEVEL - BUBBLE) / 2,
        top=(LEVEL - BUBBLE) / 2,
        gradient=ft.RadialGradient(
            center=ft.Alignment(-0.35, -0.35),
            radius=0.9,
            colors=["#F0FFF4", LIVE, "#15803D"],
            stops=[0, 0.5, 1],  # 3+ colors need stops on iOS and Android
        ),
        animate_position=ft.Animation(240, ft.AnimationCurve.EASE_OUT),
    )


def accel_tile(bubble: ft.Container, axes: list[AxisBar], status: ft.Row) -> ft.Container:
    """The big tile: the bubble level, the three axes and the tilt."""
    level = ft.Container(
        width=LEVEL,
        height=LEVEL,
        border_radius=LEVEL / 2,
        gradient=ft.RadialGradient(colors=["#13243B", "#0A1322"]),
        content=ft.Stack(
            controls=[
                ring(LEVEL, "#26344C", 1.5),
                ring(LEVEL * 0.66, EDGE),
                ring(BUBBLE + 10, ft.Colors.with_opacity(0.55, LIVE), 1.5),
                bubble,
            ]
        ),
    )
    title = label("ACCELEROMETER", ft.Icons.SCREEN_ROTATION_ROUNDED, GROUPS["Motion"])
    return ft.Container(
        bgcolor=PANEL,
        border_radius=22,
        border=ft.Border.all(1, EDGE),
        padding=14,
        content=ft.Row(
            spacing=16,
            controls=[
                level,
                ft.Column(
                    expand=True, spacing=7, controls=[title, *[a.control for a in axes], status]
                ),
            ],
        ),
    )


def compass_needle() -> ft.Container:
    """A red-and-white needle that turns the short way to each new heading."""
    return ft.Container(
        width=6,
        height=38,
        border_radius=3,
        rotate=ft.Rotate(0),
        animate_rotation=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,
            colors=["#F87171", "#F87171", INK, INK],
            stops=[0, 0.5, 0.5, 1],
        ),
    )


def compass_dial(needle: ft.Container) -> ft.Container:
    """A small round compass around its needle."""
    return ft.Container(
        width=48,
        height=48,
        border_radius=24,
        border=ft.Border.all(1.5, "#2B3A55"),
        bgcolor="#0A1322",
        alignment=ft.Alignment.CENTER,
        content=ft.Stack(alignment=ft.Alignment.CENTER, controls=[needle, dot(8, INK)]),
    )


def small_tile(
    title: str, icon: ft.IconData, color: str, visual: ft.Control, value: ft.Text
) -> ft.Container:
    """One of the three small live tiles: a title, a picture of the value, the value."""
    return ft.Container(
        expand=True,
        height=128,
        bgcolor=PANEL,
        border_radius=20,
        border=ft.Border.all(1, EDGE),
        padding=ft.Padding.only(left=10, right=10, top=11, bottom=9),
        content=ft.Column(
            spacing=0,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                label(title, icon, color),
                ft.Container(height=50, alignment=ft.Alignment.CENTER_LEFT, content=visual),
                value,
            ],
        ),
    )


def sensor_icon(sensor: SensorInfo) -> ft.Container:
    """The sensor's icon on a tint of its group's color."""
    color = GROUPS[sensor.group]
    return ft.Container(
        width=38,
        height=38,
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        bgcolor=ft.Colors.with_opacity(0.15, color),
        content=ft.Icon(sensor.icon, size=20, color=color),
    )


def sensor_row(sensor: SensorInfo, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A row of the list; it starts hidden below its place, ready to slide in."""
    if sensor.type in LIVE_TYPES:  # the ones the tiles above read live
        badge = ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
            border_radius=10,
            bgcolor=ft.Colors.with_opacity(0.14, LIVE),
            content=ft.Row(
                tight=True,
                spacing=4,
                controls=[dot(6, LIVE), ft.Text("LIVE", size=11, weight=BOLD, color=LIVE)],
            ),
        )
    else:
        badge = ft.Text(f"{sensor.power:g} mA", size=12, color=FAINT)
    return ft.Container(
        data=sensor,
        on_click=on_click,
        bgcolor=PANEL,
        border_radius=16,
        border=ft.Border.all(1, EDGE),
        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        opacity=0,
        offset=ft.Offset(0, 0.35),
        animate_opacity=ft.Animation(260),
        animate_offset=ft.Animation(360, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=ft.Row(
            spacing=12,
            controls=[
                sensor_icon(sensor),
                ft.Column(
                    expand=True,
                    spacing=1,
                    controls=[
                        ft.Text(sensor.name, size=15, weight=ft.FontWeight.W_700, max_lines=1),
                        ft.Text(
                            f"{sensor.kind} · {sensor.vendor}",
                            size=12.5,
                            color=MUTED,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                badge,
            ],
        ),
    )


def detail_sheet(sensor: SensorInfo) -> ft.BottomSheet:
    """A sheet with what Android says about one sensor."""
    unit = f" {sensor.unit}" if sensor.unit else ""
    facts = {
        "Type": f"{sensor.kind} ({sensor.type})",
        "Range": f"{sensor.max_range:g}{unit}",
        "Resolution": f"{sensor.resolution:g}{unit}",
        "Fastest rate": fastest_rate(sensor.min_delay),
        "Power": f"{sensor.power:g} mA",
        "Wakes the phone": "Yes" if sensor.wake_up else "No",
    }
    return ft.BottomSheet(
        bgcolor=PANEL,
        show_drag_handle=True,
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, bottom=24),
            content=ft.Column(
                tight=True,
                spacing=10,
                controls=[
                    ft.ListTile(
                        leading=sensor_icon(sensor),
                        title=ft.Text(sensor.name, weight=BOLD),
                        subtitle=ft.Text(f"{sensor.group} · {sensor.vendor}", color=MUTED),
                        content_padding=0,
                    ),
                    *[
                        ft.Row([ft.Text(name, color=MUTED, expand=True), ft.Text(value)])
                        for name, value in facts.items()
                    ],
                ],
            ),
        ),
    )


async def main(page: ft.Page):
    page.title = "Phone sensors"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=10)
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(
        color_scheme_seed=GROUPS["Motion"],
        system_overlay_style=ft.SystemOverlayStyle(  # light status bar icons on the dark page
            status_bar_icon_brightness=ft.Brightness.LIGHT, status_bar_brightness=ft.Brightness.DARK
        ),
    )

    # Android's sensor list needs pyjnius, so it's Android only. Flet's sensor services stream
    # the live values where the platform has them: browsers share motion only, desktops nothing.
    every_sensor = {"acc", "gyro", "mag", "pressure"}
    if page.web:
        on_android, streamed = False, {"acc", "gyro"}
    else:
        match page.platform:
            case ft.PagePlatform.ANDROID:
                on_android, streamed = True, every_sensor
            case ft.PagePlatform.ANDROID_TV:
                on_android, streamed = True, set()
            case ft.PagePlatform.IOS:
                on_android, streamed = False, every_sensor
            case ft.PagePlatform.MACOS | ft.PagePlatform.WINDOWS | ft.PagePlatform.LINUX:
                on_android, streamed = False, set()

    # The latest readings, written by the sensor handlers and drawn 10 times a second.
    live = dict.fromkeys(every_sensor)
    missing = every_sensor - streamed  # sensors this device doesn't have
    state = {"needle": 0.0, "online": True, "closed": False}  # needle: unwrapped angle so far
    axes = [AxisBar(6, name) for name in "xyz"]
    gyro_bars = [AxisBar(0.6) for _ in range(3)]

    def draw_live():
        """Move the bubble, the bars and the needle to the latest readings."""
        if acc := live["acc"]:
            x, y, z = acc
            dx, dy = x * 15, -y * 15  # the bubble floats to the high side
            if (dist := math.hypot(dx, dy)) > REACH:
                dx, dy = dx * REACH / dist, dy * REACH / dist
            bubble.left, bubble.top = (LEVEL - BUBBLE) / 2 + dx, (LEVEL - BUBBLE) / 2 + dy
            for axis, value in zip(axes, acc):
                axis.set(value)
            is_level = (tilt := tilt_degrees(x, y, z)) < 1.5
            tilt_text.value = "Level" if is_level else f"Tilted {tilt:.1f}°"
            tilt_text.color = tilt_icon.color = LIVE if is_level else MUTED
            tilt_icon.icon = ft.Icons.CHECK_CIRCLE_ROUNDED if is_level else ft.Icons.ROTATE_RIGHT
        elif "acc" in missing:
            tilt_text.value = "No accelerometer here"
        if gyro := live["gyro"]:
            for bar, value in zip(gyro_bars, gyro):
                bar.set(value)
            gyro_value.spans = reading(f"{math.hypot(*gyro):.2f}", "rad/s")
        elif "gyro" in missing:
            gyro_value.spans = no_reading(True)
        if mag := live["mag"]:
            heading = heading_degrees(*mag[:2])
            state["needle"] += (-heading - state["needle"] + 180) % 360 - 180  # the short way
            needle.rotate = ft.Rotate(math.radians(state["needle"]))
            direction = DIRECTIONS[int(heading + 22.5) // 45 % 8]
            compass_value.spans = reading(f"{heading:.0f}°", direction)
        elif "mag" in missing:
            compass_value.spans = no_reading(True)
        if pressure := live["pressure"]:
            pressure_value.spans = reading(f"{pressure:.1f}", "hPa")
            altitude_value.spans = reading(f"{altitude_m(pressure):.0f}", "m alt.")
        elif "pressure" in missing:
            altitude_value.spans = no_reading(True)
        page.update()

    async def draw_loop():
        """Redraw the live tiles 10 times a second while someone is looking."""
        while not state["closed"]:
            if state["online"]:
                draw_live()
            await asyncio.sleep(0.1)  # 10 frames a second is plenty for numbers

    def handle_accelerometer(e: ft.AccelerometerReadingEvent):
        live["acc"] = (e.x, e.y, e.z)

    def handle_gyroscope(e: ft.GyroscopeReadingEvent):
        live["gyro"] = (e.x, e.y, e.z)

    def handle_magnetometer(e: ft.MagnetometerReadingEvent):
        live["mag"] = (e.x, e.y, e.z)

    def handle_barometer(e: ft.BarometerReadingEvent):
        live["pressure"] = e.pressure

    def handle_sensor_error(e: ft.SensorErrorEvent):
        missing.add(e.control.data)  # each service's data names its reading

    services = {
        "acc": (ft.Accelerometer, handle_accelerometer),
        "gyro": (ft.Gyroscope, handle_gyroscope),
        "mag": (ft.Magnetometer, handle_magnetometer),
        "pressure": (ft.Barometer, handle_barometer),
    }
    page.services.extend(  # page.services keeps them alive for the page's lifetime
        service(
            data=name,
            interval=ft.Duration(milliseconds=100),
            on_reading=handle_reading,
            on_error=handle_sensor_error,
            cancel_on_error=False,  # one bad sample shouldn't end the stream
        )
        for name, (service, handle_reading) in services.items()
        if name in streamed
    )

    def handle_row_click(e: ft.Event[ft.Container]):
        page.show_dialog(detail_sheet(e.control.data))

    async def scan():
        """Ask Android for its sensors, then slide the rows in one by one."""
        scan_button.disabled, scan_button.content = True, "Scanning"
        rows.controls.clear()
        empty.visible, empty_text.value, count_text.value = True, "Asking Android...", "0"
        page.update()
        await asyncio.sleep(0.1)  # draw that first: the first pyjnius lookups take seconds
        try:
            sensors = list_sensors()  # on the app's own thread, where pyjnius finds its classes
        except Exception as error:  # noqa: BLE001 (a Java error, shown instead of a crash)
            sensors, empty_text.value = [], f"Couldn't read the sensors: {error}"
        groups = {g: n for g in GROUPS if (n := sum(s.group == g for s in sensors))}
        group_bar.controls = [segment(n, GROUPS[g]) for g, n in groups.items()]
        rows.controls = [sensor_row(s, handle_row_click) for s in sensors]
        empty.visible = not sensors
        page.update()
        for n, row in enumerate(rows.controls, 1):
            await asyncio.sleep(0.05)
            row.opacity, row.offset = 1, ft.Offset(0, 0)
            count_text.value = str(n)
            page.update()
        scan_button.disabled, scan_button.content = False, "Rescan"
        page.update()

    hint = "The sensor list comes from Android's own SensorManager, so it's Android only"
    if on_android:
        hint = "Tap Scan to ask Android for every sensor"
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=420,  # phone-shaped, centered on wide windows
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Column(
                        spacing=0,
                        controls=[
                            ft.Text("Every sensor", size=28, weight=ft.FontWeight.W_900),
                            ft.Text("Android's SensorManager, from Python", color=MUTED),
                        ],
                    ),
                    accel_tile(
                        bubble := bubble_dot(),
                        axes,
                        ft.Row(
                            spacing=4,
                            controls=[
                                tilt_icon := ft.Icon(ft.Icons.SENSORS, size=14, color=MUTED),
                                tilt_text := ft.Text(
                                    "No data yet", size=13, weight=ft.FontWeight.W_700, color=MUTED
                                ),
                            ],
                        ),
                    ),
                    ft.Row(
                        spacing=8,
                        controls=[
                            small_tile(
                                "GYRO",
                                ft.Icons.THREESIXTY_ROUNDED,
                                GROUPS["Motion"],
                                ft.Column(spacing=9, controls=[b.control for b in gyro_bars]),
                                gyro_value := ft.Text(spans=no_reading("gyro" in missing)),
                            ),
                            small_tile(
                                "COMPASS",
                                ft.Icons.EXPLORE_ROUNDED,
                                GROUPS["Position"],
                                compass_dial(needle := compass_needle()),
                                compass_value := ft.Text(spans=no_reading("mag" in missing)),
                            ),
                            small_tile(
                                "PRESSURE",
                                ft.Icons.SPEED_ROUNDED,
                                GROUPS["Environment"],
                                pressure_value := ft.Text(spans=reading("-", "hPa")),
                                altitude_value := ft.Text(spans=no_reading("pressure" in missing)),
                            ),
                        ],
                    ),
                    ft.Row(
                        controls=[
                            label("ALL SENSORS", ft.Icons.SENSORS_ROUNDED, MUTED),
                            count_text := ft.Text("0", size=20, weight=BOLD, expand=True),
                            scan_button := ft.FilledButton(
                                "Scan",
                                icon=ft.Icons.RADAR_ROUNDED,
                                disabled=not on_android,
                                on_click=scan,
                            ),
                        ]
                    ),
                    group_bar := ft.Row(spacing=3, controls=[segment(1, EDGE)]),
                    ft.Stack(
                        expand=True,
                        fit=ft.StackFit.EXPAND,
                        controls=[
                            empty := ft.Container(
                                alignment=ft.Alignment.CENTER,
                                padding=20,
                                content=(
                                    empty_text := ft.Text(
                                        hint, size=15, color=MUTED, text_align=ft.TextAlign.CENTER
                                    )
                                ),
                            ),
                            rows := ft.Column(spacing=8, scroll=ft.ScrollMode.HIDDEN),
                        ],
                    ),
                ],
            ),
        )
    )

    # The loop outlives a closed browser tab: pause it while nobody looks, stop it at the end.
    page.on_disconnect = lambda: state.update(online=False)
    page.on_connect = lambda: state.update(online=True)
    page.on_close = lambda: state.update(closed=True)
    if streamed:
        page.run_task(draw_loop)


if __name__ == "__main__":
    ft.run(main)

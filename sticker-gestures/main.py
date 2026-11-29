import asyncio
import math
from dataclasses import dataclass

import flet as ft

BG, PANEL, EDGE = "#FAF6F0", "#FFFFFF", "#EDE6DC"
INK, MUTED, ACCENT = "#1C1917", "#78716C", "#F43F5E"
MIN_SCALE, MAX_SCALE = 0.4, 3.0
STEP_SCALE, STEP_DEGREES = 1.15, 15  # what the toolbar buttons and the mouse wheel change
# A pug in a blanket by Matthew Wiebe on Unsplash (Unsplash License), via Lorem Picsum.
PHOTO = "pug.jpg"


@dataclass(frozen=True)
class Design:
    """What a sticker looks like: an icon on a circle, or words on a rounded card."""

    name: str
    bgcolor: str
    icon: ft.IconData | None = None
    text: str = ""
    color: str = ft.Colors.WHITE
    width: float = 74
    height: float = 74


DESIGNS = {
    d.name: d
    for d in [
        Design("cup", "#F59E0B", icon=ft.Icons.COFFEE_ROUNDED),
        Design("heart", ACCENT, icon=ft.Icons.FAVORITE_ROUNDED, width=78, height=78),
        Design("Zzz", "#8B5CF6", text="Zzz", width=104, height=58),
        Design("star", "#0EA5E9", icon=ft.Icons.STAR_ROUNDED, width=62, height=62),
        Design("SO COZY", "#FDE047", text="SO COZY", color=INK, width=160, height=54),
        Design("paw", "#F97316", icon=ft.Icons.PETS_ROUNDED, width=66, height=66),
        Design("WOW", "#22C55E", text="WOW!", width=112, height=56),
    ]
}
# The photo at the start: design, center (as a share of the photo's width and height), scale, degrees.
START = [
    ("cup", 0.16, 0.14, 1.0, -10),
    ("heart", 0.8, 0.2, 0.8, 12),
    ("Zzz", 0.76, 0.5, 1.0, -6),
    ("star", 0.13, 0.62, 1.0, 14),
    ("SO COZY", 0.3, 0.86, 1.0, -8),
]
GESTURE_ICONS = {
    "Drag": ft.Icons.OPEN_WITH_ROUNDED,
    "Pinch": ft.Icons.PINCH_ROUNDED,
    "Twist": ft.Icons.ROTATE_RIGHT_ROUNDED,
    "Pinch and twist": ft.Icons.PINCH_ROUNDED,
}


def shadow(lifted: bool) -> ft.BoxShadow:
    """A sticker's shadow: bigger while a finger holds it."""
    return ft.BoxShadow(
        blur_radius=26 if lifted else 10,
        offset=ft.Offset(0, 12 if lifted else 4),
        color=ft.Colors.with_opacity(0.45 if lifted else 0.3, "#000000"),
    )


class Sticker:
    """A sticker on the photo: where its center is, how big and how turned, and its Container."""

    def __init__(self, design: Design, x: float, y: float, scale: float = 1, degrees: float = 0):
        self.design = design
        self.x, self.y, self.scale, self.angle = x, y, scale, math.radians(degrees)
        self.base_scale, self.base_angle = scale, self.angle  # at the start of a gesture
        if design.icon:
            content = ft.Icon(design.icon, size=design.width * 0.5, color=ft.Colors.WHITE)
        else:
            content = ft.Text(
                design.text,
                size=design.height * 0.45,
                weight=ft.FontWeight.W_900,
                color=design.color,
                italic=True,
                no_wrap=True,
            )
        self.view = ft.Container(
            width=design.width,
            height=design.height,
            bgcolor=design.bgcolor,
            alignment=ft.Alignment.CENTER,
            content=content,
            border_radius=design.height / 2 if design.icon else 16,
            border=ft.Border.all(4, ft.Colors.WHITE),
            shadow=shadow(False),
        )
        self.place()

    def place(self):
        """Draw the sticker where it is, as big and as turned as it is."""
        self.view.left = self.x - self.design.width / 2
        self.view.top = self.y - self.design.height / 2
        self.view.scale, self.view.rotate = self.scale, self.angle

    def contains(self, x: float, y: float) -> bool:
        """Is (x, y) on the sticker, as it is drawn (moved, scaled and turned)?"""
        dx, dy = x - self.x, y - self.y
        cos, sin = math.cos(-self.angle), math.sin(-self.angle)
        lx, ly = (dx * cos - dy * sin) / self.scale, (dx * sin + dy * cos) / self.scale
        if self.design.icon:  # a circle
            return math.hypot(lx, ly) <= self.design.width / 2
        return abs(lx) <= self.design.width / 2 and abs(ly) <= self.design.height / 2


def gesture_name(e: ft.ScaleUpdateEvent) -> str:
    """Which gesture the fingers make: one finger drags, two pinch, twist or both."""
    if e.pointer_count < 2:
        return "Drag"
    pinch, twist = abs(e.scale - 1) > 0.06, abs(e.rotation) > 0.08
    return "Pinch and twist" if pinch and twist else "Twist" if twist else "Pinch"


def stat(label: str, value: ft.Text) -> ft.Column:
    """One live number of the panel, with its label above it."""
    return ft.Column(
        expand=True,
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[ft.Text(label, size=11, weight=ft.FontWeight.W_800, color=MUTED), value],
    )


def divider() -> ft.Container:
    """A thin line between two numbers of the panel."""
    return ft.Container(width=1, height=34, bgcolor=EDGE)


def big_number(text: str) -> ft.Text:
    """A live number of the panel."""
    return ft.Text(text, size=24, weight=ft.FontWeight.W_900, color=INK)


def tool(
    icon: ft.IconData, tooltip: str, on_click: ft.ControlEventHandler[ft.IconButton]
) -> ft.IconButton:
    """A toolbar button that works on the selected sticker."""
    return ft.IconButton(icon, tooltip=tooltip, disabled=True, on_click=on_click)


async def main(page: ft.Page):
    page.title = "Sticker studio"
    page.padding = ft.Padding.only(left=16, right=16, top=8, bottom=12)
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)

    stickers: list[Sticker] = []  # bottom to top
    state = {"active": None, "selected": None, "w": 0.0, "h": 0.0}

    def restack():
        """Draw the photo, then the stickers in their order (the last one on top)."""
        board.controls = [photo, *[s.view for s in stickers]]

    def reset():
        """Put the starting stickers back where they were."""
        w, h = state["w"], state["h"]
        stickers[:] = [Sticker(DESIGNS[n], x * w, y * h, s, d) for n, x, y, s, d in START]
        select(None)
        restack()
        show_event(0, 1, 0)
        show_gesture(ft.Icons.TOUCH_APP_ROUNDED, "Touch a sticker to move it")
        page.update()

    def show_gesture(icon: ft.IconData, text: str):
        """Say which gesture (or button) moved which sticker."""
        gesture_icon.icon, gesture_text.value = icon, text

    def show_event(fingers: int, scale: float, rotation: float):
        """Show the scale event's numbers in the panel."""
        fingers_value.value = str(fingers)
        scale_value.value = f"{scale:.2f}×"
        rotation_value.value = f"{math.degrees(rotation):+.0f}°" if abs(rotation) > 0.004 else "0°"

    def select(sticker: Sticker | None):
        """Outline the sticker the toolbar works on, and turn the toolbar on or off."""
        if old := state["selected"]:
            old.view.border = ft.Border.all(4, ft.Colors.WHITE)
        state["selected"] = sticker
        if sticker:
            sticker.view.border = ft.Border.all(4, ACCENT)
        for button in tools.controls:
            button.disabled = sticker is None

    def sticker_at(x: float, y: float) -> Sticker | None:
        """The topmost sticker under (x, y)."""
        return next((s for s in reversed(stickers) if s.contains(x, y)), None)

    def handle_size(e: ft.LayoutSizeChangeEvent[ft.GestureDetector]):
        first = not state["w"]
        state["w"], state["h"] = e.width, e.height
        if first:  # the photo has a size now: put each sticker at its spot on it
            reset()

    def handle_scale_start(e: ft.ScaleStartEvent):
        sticker = sticker_at(e.local_focal_point.x, e.local_focal_point.y)
        state["active"] = sticker
        select(sticker)
        if sticker:
            sticker.base_scale, sticker.base_angle = sticker.scale, sticker.angle
            sticker.view.shadow = shadow(True)
            show_event(e.pointer_count, 1, 0)
        page.update()

    def handle_scale_update(e: ft.ScaleUpdateEvent):
        if not (sticker := state["active"]):
            return
        sticker.x += e.focal_point_delta.x  # one finger or two: the sticker follows their middle
        sticker.y += e.focal_point_delta.y
        sticker.scale = min(MAX_SCALE, max(MIN_SCALE, sticker.base_scale * e.scale))
        sticker.angle = sticker.base_angle + e.rotation
        sticker.place()
        name = gesture_name(e)
        show_gesture(GESTURE_ICONS[name], f"{name}: {sticker.design.name}")
        show_event(e.pointer_count, e.scale, e.rotation)
        page.update()

    def handle_scale_end(e: ft.ScaleEndEvent):
        if sticker := state["active"]:
            sticker.view.shadow = shadow(False)
            state["active"] = None
            fingers_value.value = str(e.pointer_count)
            page.update()

    async def to_front(sticker: Sticker):
        """Draw the sticker on top of the others, with a little pop."""
        stickers.remove(sticker)
        stickers.append(sticker)  # last = drawn on top
        restack()
        select(sticker)
        show_gesture(ft.Icons.FLIP_TO_FRONT_ROUNDED, f"To the front: {sticker.design.name}")
        sticker.view.animate_scale = ft.Animation(160, ft.AnimationCurve.EASE_OUT)
        sticker.view.scale = sticker.scale * 1.18
        page.update()
        await asyncio.sleep(0.17)
        sticker.view.animate_scale = ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK)
        sticker.view.scale = sticker.scale
        page.update()
        await asyncio.sleep(0.27)
        sticker.view.animate_scale = None  # gestures resize it at once again
        page.update()

    def handle_tap_down(e: ft.TapEvent[ft.GestureDetector]):
        select(sticker_at(e.local_position.x, e.local_position.y))  # what the toolbar works on
        page.update()

    async def handle_double_tap_down(e: ft.TapEvent[ft.GestureDetector]):
        if sticker := sticker_at(e.local_position.x, e.local_position.y):
            await to_front(sticker)

    def step(sticker: Sticker, label: str, scale_by: float = 1, degrees: float = 0):
        """Resize or turn a sticker one step, for the toolbar and the mouse wheel."""
        sticker.scale = min(MAX_SCALE, max(MIN_SCALE, sticker.scale * scale_by))
        sticker.angle += math.radians(degrees)
        sticker.place()
        select(sticker)
        show_gesture(ft.Icons.TUNE_ROUNDED, f"{label}: {sticker.design.name}")
        page.update()

    def step_selected(label: str, scale_by: float = 1, degrees: float = 0):
        """Resize or turn the selected sticker one step."""
        if sticker := state["selected"]:
            step(sticker, label, scale_by, degrees)

    def handle_scroll(e: ft.ScrollEvent):
        if sticker := sticker_at(e.local_position.x, e.local_position.y):
            bigger = e.scroll_delta.y < 0  # the wheel rolled away from the user
            step(sticker, "Wheel", STEP_SCALE if bigger else 1 / STEP_SCALE)

    async def bring_selected_to_front():
        """Draw the selected sticker on top of the others."""
        if sticker := state["selected"]:
            await to_front(sticker)

    def remove_selected():
        """Peel the selected sticker off the photo."""
        if sticker := state["selected"]:
            stickers.remove(sticker)
            select(None)
            restack()
            show_gesture(ft.Icons.DELETE_ROUNDED, f"Removed: {sticker.design.name}")
            page.update()

    def handle_add_click(e: ft.Event[ft.PopupMenuItem]):
        sticker = Sticker(e.control.data, state["w"] / 2, state["h"] / 2, degrees=-6)
        stickers.append(sticker)
        restack()
        select(sticker)
        show_gesture(ft.Icons.ADD_ROUNDED, f"Added: {sticker.design.name}")
        page.update()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                max_width=440,  # phone-shaped, centered on wide windows
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Column(
                                expand=True,
                                spacing=0,
                                controls=[
                                    ft.Text(
                                        "Sticker studio",
                                        size=28,
                                        weight=ft.FontWeight.W_900,
                                        color=INK,
                                    ),
                                    ft.Text("Drag, pinch, twist, double-tap", size=15, color=MUTED),
                                ],
                            ),
                            ft.PopupMenuButton(
                                icon=ft.Icons.ADD_CIRCLE_ROUNDED,
                                icon_color=ACCENT,
                                icon_size=32,
                                tooltip="Add a sticker",
                                items=[
                                    ft.PopupMenuItem(
                                        d.name,
                                        icon=ft.Icon(d.icon or ft.Icons.TITLE, color=d.bgcolor),
                                        data=d,
                                        on_click=handle_add_click,
                                    )
                                    for d in DESIGNS.values()
                                ],
                            ),
                            ft.IconButton(
                                ft.Icons.RESTART_ALT_ROUNDED,
                                tooltip="Start over",
                                icon_color=MUTED,
                                on_click=reset,
                            ),
                        ]
                    ),
                    ft.Container(
                        expand=True,
                        border_radius=28,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        bgcolor="#D6CFC4",
                        content=ft.GestureDetector(
                            on_size_change=handle_size,
                            size_change_interval=0,
                            on_scale_start=handle_scale_start,
                            on_scale_update=handle_scale_update,
                            on_scale_end=handle_scale_end,
                            on_tap_down=handle_tap_down,
                            on_double_tap_down=handle_double_tap_down,
                            on_scroll=handle_scroll,
                            content=(
                                board := ft.Stack(
                                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                    controls=[
                                        photo := ft.Image(
                                            src=PHOTO,
                                            fit=ft.BoxFit.COVER,
                                            left=0,
                                            top=0,
                                            right=0,
                                            bottom=0,
                                        )
                                    ],
                                )
                            ),
                        ),
                    ),
                    ft.Container(
                        bgcolor=PANEL,
                        border_radius=22,
                        border=ft.Border.all(1, EDGE),
                        padding=12,
                        content=ft.Column(
                            spacing=8,
                            controls=[
                                ft.Row(
                                    controls=[
                                        stat("FINGERS", fingers_value := big_number("0")),
                                        divider(),
                                        stat("SCALE", scale_value := big_number("1.00×")),
                                        divider(),
                                        stat("ROTATION", rotation_value := big_number("0°")),
                                    ]
                                ),
                                ft.Row(
                                    spacing=8,
                                    controls=[
                                        gesture_icon := ft.Icon(
                                            ft.Icons.TOUCH_APP_ROUNDED, size=20, color=ACCENT
                                        ),
                                        gesture_text := ft.Text(
                                            "Touch a sticker to move it",
                                            size=15,
                                            weight=ft.FontWeight.W_600,
                                            color=INK,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            expand=True,
                                        ),
                                    ],
                                ),
                                ft.Divider(height=1, color=EDGE),
                                tools := ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        tool(
                                            ft.Icons.ZOOM_OUT_ROUNDED,
                                            "Smaller",
                                            lambda: step_selected(
                                                "Smaller", scale_by=1 / STEP_SCALE
                                            ),
                                        ),
                                        tool(
                                            ft.Icons.ZOOM_IN_ROUNDED,
                                            "Bigger",
                                            lambda: step_selected("Bigger", scale_by=STEP_SCALE),
                                        ),
                                        tool(
                                            ft.Icons.ROTATE_LEFT_ROUNDED,
                                            "Turn left",
                                            lambda: step_selected(
                                                "Turn left", degrees=-STEP_DEGREES
                                            ),
                                        ),
                                        tool(
                                            ft.Icons.ROTATE_RIGHT_ROUNDED,
                                            "Turn right",
                                            lambda: step_selected(
                                                "Turn right", degrees=STEP_DEGREES
                                            ),
                                        ),
                                        tool(
                                            ft.Icons.FLIP_TO_FRONT_ROUNDED,
                                            "To the front",
                                            bring_selected_to_front,
                                        ),
                                        tool(
                                            ft.Icons.DELETE_OUTLINE_ROUNDED,
                                            "Remove",
                                            remove_selected,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")

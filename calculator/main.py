import asyncio
import operator
from decimal import Decimal

import flet as ft

ACCENT = "#E00050"
ROWS = ["AC ± % ÷", "7 8 9 ×", "4 5 6 −", "1 2 3 +", "0 . ="]
OPS = {"+": operator.add, "−": operator.sub, "×": operator.mul, "÷": operator.truediv}
MAX_DIGITS = 9  # like a pocket calculator, so a typed number always fits the display
HISTORY_LINES = 3

# The keyboard keys (desktop and web) that press each keypad label, besides the digits.
# Number pad keys arrive as "Numpad 7", "Numpad Add"..., the app drops the "Numpad " part.
KEYBOARD = {
    "+": ["+", "Add"],
    "−": ["-", "Subtract"],
    "×": ["*", "Multiply"],
    "÷": ["/", "Divide"],
    "%": ["%"],
    ".": [".", ",", "Decimal"],
    "=": ["=", "Enter", "Equal"],
    "AC": ["Escape", "Delete"],
    "⌫": ["Backspace"],
}
LABEL_FOR_KEY = {name: label for label, names in KEYBOARD.items() for name in names}
# Some platforms report Shift and "=" as "=" with Shift held: these get the shifted symbol.
WITH_SHIFT = {"=": "+", "8": "×", "5": "%"}


def as_text(value: Decimal) -> str:
    """A result as display text: 36, 4.5 or 0.33333333 (8 decimals at most)."""
    if abs(value) >= 10**15:
        return f"{value:.6e}"
    text = f"{value:.8f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def grouped(text: str) -> str:
    """Display text with thousands separators: 12345.6 becomes 12,345.6."""
    if text == "Error" or "e" in text:
        return text
    sign = "-" if text.startswith("-") else ""
    whole, dot, decimals = text.lstrip("-").partition(".")
    return f"{sign}{int(whole):,}{dot}{decimals}"


class Calculator:
    """The calculator's numbers, with no UI. Decimal keeps 0.1 + 0.2 at 0.3."""

    def __init__(self):
        self.history: list[str] = []  # finished sums, oldest first
        self.clear()

    def clear(self):
        """Start a new calculation."""
        self.entry = "0"  # the big number, as typed or as the last result
        self.total: Decimal | None = None  # the number before the operation
        self.op: str | None = None  # the operation waiting for its second number
        self.fresh = True  # the next digit starts a new number

    @property
    def expression(self) -> str:
        """The pending part shown above the entry, like "36 +"."""
        return f"{grouped(as_text(self.total))} {self.op}" if self.op else ""

    def press(self, label: str):
        """Apply one key: a keypad label, or "⌫" for backspace."""
        if self.entry == "Error":
            self.clear()
        if label.isdigit() or label == ".":
            self.type_digit(label)
        elif label in OPS:
            self.choose_op(label)
        elif label == "=" and self.op:
            self.calculate()
        elif label == "AC":
            if self.entry == "0" and not self.op:  # a second AC clears the history too
                self.history.clear()
            self.clear()
        elif label == "⌫" and not self.fresh:  # a result wasn't typed, so it stays
            self.entry = self.entry[:-1].rstrip("-") or "0"
        elif label == "±" and self.entry != "0":
            self.entry = self.entry.removeprefix("-") if self.entry[0] == "-" else f"-{self.entry}"
        elif label == "%":
            self.entry = as_text(Decimal(self.entry) / 100)

    def type_digit(self, digit: str):
        """Add a digit or the decimal point to the entry."""
        if self.fresh:
            self.entry, self.fresh = "0", False
        if digit == "." and "." in self.entry:
            return
        if sum(char.isdigit() for char in self.entry) == MAX_DIGITS:
            return
        self.entry = digit if self.entry == "0" and digit != "." else self.entry + digit

    def choose_op(self, op: str):
        """Remember the entry and the operation; a pending one is worked out first."""
        if self.op and not self.fresh:
            self.calculate()
        if self.entry != "Error":
            self.total, self.op, self.fresh = Decimal(self.entry), op, True

    def calculate(self):
        """Work out "total op entry", show the result and add the sum to the history."""
        try:
            result = as_text(OPS[self.op](self.total, Decimal(self.entry)))
        except ZeroDivisionError:  # Decimal raises it for 1 ÷ 0 and 0 ÷ 0
            result = "Error"
        line = f"{self.expression} {grouped(self.entry)} = {grouped(result)}"
        self.history = (self.history + [line])[-HISTORY_LINES:]
        self.clear()
        self.entry = result


def kind(label: str) -> str:
    """Which family a key belongs to, for its colors: "op", "fn" or "digit"."""
    if label in OPS or label == "=":
        return "op"
    if label in ("AC", "±", "%"):
        return "fn"
    return "digit"


def key(label: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """One round key; its data is its label, so a single handler serves every key."""
    return ft.Container(
        data=label,
        content=ft.Text(label, size=32, weight=ft.FontWeight.W_500),
        expand=2 if label == "0" else 1,  # the 0 key is two keys wide
        height=80,
        border_radius=40,
        alignment=ft.Alignment.CENTER,
        animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(110, ft.AnimationCurve.EASE_OUT),
        on_click=on_click,
    )


def build_keypad(on_click: ft.ControlEventHandler[ft.Container]) -> ft.Column:
    """Turn each string of ROWS into a row of keys."""
    keypad = ft.Column(spacing=12)
    for row in ROWS:
        keys = ft.Row(spacing=12)
        for label in row.split():
            keys.controls.append(key(label, on_click))
        keypad.controls.append(keys)
    return keypad


async def main(page: ft.Page):
    page.title = "Calculator"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 430, 860  # phone-shaped

    calc = Calculator()

    def paint(button: ft.Container, pressed: bool = False):
        """Color a key for its kind; a pending operation's key is shown inverted."""
        active = button.data == calc.op and calc.fresh
        family = kind(button.data)
        if family == "op":
            button.bgcolor = ft.Colors.WHITE if active else ("#B0003F" if pressed else ACCENT)
            button.content.color = ACCENT if active else ft.Colors.WHITE
        elif family == "fn":
            button.bgcolor = ft.Colors.GREY_400 if pressed else ft.Colors.GREY_200
            button.content.color = ft.Colors.GREY_900
        else:
            button.bgcolor = ft.Colors.GREY_300 if pressed else ft.Colors.GREY_100
            button.content.color = ft.Colors.GREY_900
        button.border = ft.Border.all(2, ACCENT) if active else None
        button.scale = 0.92 if pressed else 1

    def show():
        """Show the calculator's state: history, pending operation, entry and keys."""
        history.controls = [
            ft.Text(line, size=16, color=ft.Colors.GREY_400, no_wrap=True) for line in calc.history
        ]
        expression.value = calc.expression
        backspace.disabled = calc.fresh  # nothing typed to delete
        entry.value = grouped(calc.entry)
        length = len(entry.value)
        entry.size = 84 if length <= 7 else 64 if length <= 9 else 50 if length <= 12 else 40
        for button in buttons.values():
            paint(button)
        page.update()

    def apply(label: str):
        """Press one key of the calculator and show the result."""
        calc.press(label)
        show()

    async def tap(label: str):
        """Flash a keypad key, then apply it: taps and the keyboard both end up here."""
        if button := buttons.get(label):
            paint(button, pressed=True)
            button.update()
            await asyncio.sleep(0.08)
        apply(label)

    async def handle_key_click(e: ft.Event[ft.Container]):
        await tap(e.control.data)

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.ctrl or e.alt or e.meta:  # leave shortcuts like Ctrl+R alone
            return
        name = e.key.removeprefix("Numpad ")
        if e.shift:
            name = WITH_SHIFT.get(name, name)
        if label := name if name.isdigit() else LABEL_FOR_KEY.get(name):
            await tap(label)

    page.on_keyboard_event = handle_keyboard_event
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                expand=True,
                max_width=430,  # phone-shaped, centered on wide windows
                padding=ft.Padding.only(left=18, right=18, top=8, bottom=16),
                content=ft.Column(
                    expand=True,
                    spacing=12,
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.CALCULATE_ROUNDED, color=ACCENT, size=26),
                                ft.Text("Calculator", size=22, weight=ft.FontWeight.W_700),
                            ]
                        ),
                        ft.Container(
                            expand=True,
                            alignment=ft.Alignment.BOTTOM_RIGHT,
                            padding=ft.Padding.only(right=8, bottom=8),
                            content=ft.Column(
                                spacing=0,
                                horizontal_alignment=ft.CrossAxisAlignment.END,
                                alignment=ft.MainAxisAlignment.END,
                                controls=[
                                    history := ft.Column(
                                        spacing=2, horizontal_alignment=ft.CrossAxisAlignment.END
                                    ),
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        controls=[
                                            backspace := ft.IconButton(
                                                ft.Icons.BACKSPACE_OUTLINED,
                                                icon_color=ft.Colors.GREY_600,
                                                disabled_color=ft.Colors.GREY_300,
                                                tooltip="Backspace",
                                                on_click=lambda: apply("⌫"),
                                            ),
                                            expression := ft.Text(
                                                size=26, color=ft.Colors.GREY_500, no_wrap=True
                                            ),
                                        ],
                                    ),
                                    entry := ft.Text(
                                        weight=ft.FontWeight.W_300,
                                        color=ft.Colors.GREY_900,
                                        no_wrap=True,
                                    ),
                                ],
                            ),
                        ),
                        keypad := build_keypad(handle_key_click),
                    ],
                ),
            ),
        )
    )
    buttons = {button.data: button for row in keypad.controls for button in row.controls}
    show()


if __name__ == "__main__":
    ft.run(main)

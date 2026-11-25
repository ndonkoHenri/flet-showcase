import csv
import io
from collections.abc import Awaitable
from datetime import datetime

import flet as ft

ACCENT = "#E00050"
MUTED = ft.Colors.GREY_700
SUBJECT = "Flet 1.1.2 is out"
TEXT = "Flet 1.1.2 is out: build iOS, Android, desktop and web apps in Python."
LINK = "https://flet.dev"
FILE_NAME = "share-history.csv"

# What the share sheet does where the app runs.
NOTES = {
    ft.PagePlatform.ANDROID: "Android's share sheet opens and reports the app you pick.",
    ft.PagePlatform.ANDROID_TV: "Android's share sheet opens and reports the app you pick.",
    ft.PagePlatform.IOS: "The iPhone's share sheet opens and reports the action you pick.",
    ft.PagePlatform.MACOS: "macOS opens its share menu and reports the service you pick.",
    ft.PagePlatform.WINDOWS: "Windows opens its Share window, but can't say how it ended.",
    ft.PagePlatform.LINUX: "Linux has no share sheet: text and links open an email draft, "
    "and files can't be shared.",
}
WEB_NOTE = (
    "Text and link open the browser's share menu inside your click; browsers without one "
    "(Firefox, Chrome on Linux) do nothing. Where the browser can't share the file, it downloads."
)
# How each status shows in the results: its icon, its color and its details.
STATUS = {
    "open": (ft.Icons.HOURGLASS_TOP_ROUNDED, ft.Colors.GREY_500, "The share sheet is open"),
    "success": (ft.Icons.CHECK_CIRCLE_ROUNDED, ft.Colors.GREEN_600, "Shared"),
    "dismissed": (ft.Icons.CANCEL_ROUNDED, ft.Colors.GREY_600, "Closed without sharing"),
    "unavailable": (ft.Icons.HELP_ROUNDED, ft.Colors.BLUE_600, "No result on this platform"),
    "sent": (ft.Icons.SEND_ROUNDED, ft.Colors.BLUE_600, "The browser reports no result"),
    "downloaded": (
        ft.Icons.DOWNLOAD_DONE_ROUNDED,
        ft.Colors.GREEN_600,
        "Can't share files: downloaded instead",
    ),
    "error": (ft.Icons.ERROR_ROUNDED, ft.Colors.RED_600, "Something went wrong"),
}


def history_csv(history: list[dict[str, str]]) -> bytes:
    """The share history as a CSV file: one row per share, oldest first."""
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=["time", "call", "status", "details"])
    writer.writeheader()
    writer.writerows(history)
    return text.getvalue().encode()


def result_row(entry: dict[str, str]) -> ft.Container:
    """One line of the results: the call, how it ended and the details."""
    icon, color, _ = STATUS[entry["status"]]
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        border_radius=14,
        bgcolor=ft.Colors.GREY_100,
        content=ft.Row(
            spacing=10,
            controls=[
                ft.Icon(icon, color=color, size=22),
                ft.Column(
                    spacing=0,
                    expand=True,
                    controls=[
                        ft.Text(
                            f"{entry['call']} → {entry['status']}", size=15, font_family="monospace"
                        ),
                        ft.Text(
                            entry["details"],
                            size=13,
                            color=MUTED,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
                ft.Text(entry["time"], size=12, color=MUTED),
            ],
        ),
    )


def share_tile(
    label: str,
    icon: ft.IconData,
    on_click: ft.ControlEventHandler[ft.FilledButton],
    action: ft.ShareText | None = None,
    disabled: bool = False,
) -> ft.FilledButton:
    """A tall button with an icon over its label."""
    return ft.FilledButton(
        content=ft.Column(
            spacing=4,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[ft.Icon(icon, size=24), ft.Text(label, size=15, weight=ft.FontWeight.W_600)],
        ),
        height=72,
        expand=True,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=16)),
        action=action,
        disabled=disabled,
        on_click=on_click,
    )


async def main(page: ft.Page):
    page.title = "Share"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT, color_scheme=ft.ColorScheme(primary=ACCENT))
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    width = min(page.width or 420, 440) - 40  # the column's width: phone-shaped everywhere
    share = ft.Share()  # kept here: Flet drops a service nothing refers to
    file_picker = ft.FilePicker()  # downloads the file in browsers that can't share it
    history: list[dict[str, str]] = []  # every share of this session, oldest first
    # Linux shares text and links as an email draft, but has nothing for files.
    can_share_files = page.web or page.platform != ft.PagePlatform.LINUX

    def web_action(text: str) -> ft.ShareText | None:
        """In a browser, a ShareText action: the client opens the share menu inside the click."""
        # Browsers open the share menu only while they handle a click, which is over by the
        # time a call from Python arrives (Safari ignores it). Phones and desktop don't mind.
        return ft.ShareText(text, subject=SUBJECT) if page.web else None

    def show_history():
        """Show the history, newest first."""
        results.controls = [result_row(entry) for entry in reversed(history)] or [
            ft.Text("Results show up here.", color=MUTED)
        ]
        page.update()

    def add_entry(call: str, status: str) -> dict[str, str]:
        """Add a share to the history and show it."""
        time = datetime.now().strftime("%H:%M:%S")
        entry = {"time": time, "call": call, "status": status, "details": STATUS[status][2]}
        history.append(entry)
        show_history()
        return entry

    async def run_share(
        call: str, sharing: Awaitable[ft.ShareResult], download: bytes | None = None
    ):
        """Show `call` as open, wait until the share sheet closes and show how it ended.

        In a browser that can't share them, the `download` bytes are downloaded instead.
        """
        tiles.disabled = True  # one share sheet at a time
        entry = add_entry(call, "open")
        try:
            result = await sharing
            entry["status"] = result.status.value
            entry["details"] = STATUS[entry["status"]][2]
            # On success, raw names what was picked: an app on Android, an action on iOS.
            if result.status == ft.ShareResultStatus.SUCCESS and result.raw:
                entry["details"] = result.raw
        except RuntimeError as error:  # the platform couldn't share it
            if page.web and download:
                await file_picker.save_file(file_name=FILE_NAME, src_bytes=download)
                entry["status"], entry["details"] = "downloaded", STATUS["downloaded"][2]
            else:
                entry["status"], entry["details"] = "error", str(error)
        tiles.disabled = False
        show_history()

    def handle_message_change(e: ft.Event[ft.TextField]):
        text_tile.disabled = not message.value.strip()  # a share sheet needs some text
        text_tile.action = web_action(message.value)  # keep the click's text up to date
        page.update()

    async def handle_text_click(e: ft.Event[ft.FilledButton]):
        if page.web:  # the ShareText action already opened the menu
            add_entry("ShareText", "sent")
        else:
            await run_share("share_text", share.share_text(message.value, subject=SUBJECT))

    async def handle_link_click(e: ft.Event[ft.FilledButton]):
        if page.web:
            add_entry("ShareText", "sent")
        else:
            await run_share("share_uri", share.share_uri(LINK))

    async def handle_file_click(e: ft.Event[ft.FilledButton]):
        data = history_csv(history)
        csv_file = ft.ShareFile.from_bytes(data, mime_type="text/csv", name=FILE_NAME)
        sharing = share.share_files([csv_file], subject=FILE_NAME)
        await run_share("share_files", sharing, download=data)

    def clear_history():
        """Forget every share."""
        history.clear()
        show_history()

    page.add(
        ft.SafeArea(
            expand=True,
            minimum_padding=ft.Padding.symmetric(vertical=12),
            content=ft.Column(
                width=width,
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                scroll=ft.ScrollMode.AUTO,
                controls=[
                    ft.Text("Share", size=30, weight=ft.FontWeight.W_800),
                    ft.Container(
                        border_radius=24,
                        bgcolor=ft.Colors.GREY_100,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=ft.Column(
                            spacing=0,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                # Photo by Christian Joudrey on Unsplash (Unsplash License).
                                ft.Image(src="mountains.jpg", height=140, fit=ft.BoxFit.COVER),
                                ft.Container(
                                    padding=16,
                                    content=ft.Column(
                                        spacing=8,
                                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                        controls=[
                                            ft.Text(
                                                "RELEASE",
                                                size=13,
                                                weight=ft.FontWeight.W_800,
                                                color=ACCENT,
                                            ),
                                            ft.Text(SUBJECT, size=22, weight=ft.FontWeight.W_800),
                                            message := ft.TextField(
                                                value=TEXT,
                                                label="Message",
                                                multiline=True,
                                                max_lines=3,
                                                filled=True,
                                                bgcolor=ft.Colors.WHITE,
                                                border_radius=12,
                                                on_change=handle_message_change,
                                            ),
                                            ft.Row(
                                                spacing=6,
                                                controls=[
                                                    ft.Icon(
                                                        ft.Icons.LINK_ROUNDED,
                                                        color=ft.Colors.BLUE_700,
                                                        size=18,
                                                    ),
                                                    ft.Text(
                                                        LINK, size=15, color=ft.Colors.BLUE_700
                                                    ),
                                                ],
                                            ),
                                        ],
                                    ),
                                ),
                            ],
                        ),
                    ),
                    tiles := ft.Row(
                        spacing=10,
                        controls=[
                            text_tile := share_tile(
                                "Text",
                                ft.Icons.CHAT_BUBBLE_ROUNDED,
                                handle_text_click,
                                action=web_action(TEXT),
                            ),
                            share_tile(
                                "Link",
                                ft.Icons.LINK_ROUNDED,
                                handle_link_click,
                                action=web_action(LINK),
                            ),
                            share_tile(
                                "File",
                                ft.Icons.DESCRIPTION_ROUNDED,
                                handle_file_click,
                                disabled=not can_share_files,
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color=MUTED, size=18),
                            ft.Text(
                                WEB_NOTE if page.web else NOTES[page.platform],
                                size=13,
                                color=MUTED,
                                expand=True,
                            ),
                        ],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Results", size=18, weight=ft.FontWeight.W_700),
                            ft.TextButton("Clear", on_click=clear_history),
                        ],
                    ),
                    results := ft.Column(spacing=8),
                ],
            ),
        )
    )
    show_history()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")

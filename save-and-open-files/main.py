import os
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import flet as ft

ACCENT, INK, MUTED = "#E00050", "#1F1B24", "#6E6B80"
# Written into the folder on the first launch, so the list isn't empty.
SAMPLES = {
    "welcome.txt": "Hi! This note is a plain text file in the app's own folder.\n"
    "Tap a file to open it, edit it and save it again.\n",
    "groceries.txt": "- coffee beans\n- oat milk\n- bananas\n- bread\n",
}


def size_text(size: int) -> str:
    """A file size in bytes or KB: 512 B, 1.4 KB."""
    return f"{size / 1024:.1f} KB" if size >= 1024 else f"{size} B"


def file_name(typed: str) -> str:
    """A safe file name from what the user typed: My list -> My list.txt."""
    name = re.sub(r"[^\w .-]", "", typed).strip(" .") or "untitled"
    return name if "." in name else f"{name}.txt"


def free_path(folder: Path, name: str) -> Path:
    """A path for `name` in the folder that overwrites nothing: notes.txt, notes (2).txt..."""
    path, stem, suffix, number = folder / name, Path(name).stem, Path(name).suffix, 2
    while path.exists():
        path, number = folder / f"{stem} ({number}){suffix}", number + 1
    return path


def shown_path(path: Path) -> str:
    """A folder's path, with the home folder written as ~, as in ~/Library/..."""
    home = Path(os.path.expanduser("~"))
    # A home right under the root is a system folder (Android's /data): show the full path then.
    if home.parent != Path(home.anchor) and path.is_relative_to(home):
        return str("~" / path.relative_to(home))
    return str(path)


def file_tile(
    path: Path,
    on_open: ft.ControlEventHandler[ft.ListTile],
    on_export: ft.ControlEventHandler[ft.IconButton],
    on_delete: ft.ControlEventHandler[ft.IconButton],
) -> ft.ListTile:
    """A file in the list: its name, size and date, with Export and Delete buttons."""
    info = path.stat()
    saved = datetime.fromtimestamp(info.st_mtime).strftime("%b %d, %H:%M")
    return ft.ListTile(
        leading=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED, color=ACCENT),
        title=ft.Text(path.name, size=16, weight=ft.FontWeight.W_600, color=INK),
        subtitle=ft.Text(f"{size_text(info.st_size)} · {saved}", size=13, color=MUTED),
        trailing=ft.Row(
            tight=True,
            spacing=0,
            controls=[
                ft.IconButton(ft.Icons.SAVE_ALT, tooltip="Export", data=path, on_click=on_export),
                ft.IconButton(
                    ft.Icons.DELETE_OUTLINE, tooltip="Delete", data=path, on_click=on_delete
                ),
            ],
        ),
        bgcolor=ft.Colors.WHITE,
        shape=ft.RoundedRectangleBorder(radius=14),
        content_padding=ft.Padding.only(left=14, right=4),
        data=path,
        on_click=on_open,
    )


async def main(page: ft.Page):
    page.title = "My files"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT, color_scheme=ft.ColorScheme(primary=ACCENT))
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    if page.web:
        # A browser gives the app no folder on the visitor's device: keep this visit's files
        # in a temporary folder of their own, removed when the session ends.
        folder = Path(tempfile.mkdtemp(prefix="my-files-"))
        page.on_close = lambda: shutil.rmtree(folder, ignore_errors=True)
        where = "No app folder in a browser: files last for this visit"
    else:
        # The app's own storage folder (set by `flet run` and built apps), else the temp folder.
        data_dir = os.environ.get("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
        folder = Path(data_dir) / "my-files"
        where = shown_path(folder)
    if page.web or not folder.exists():
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in SAMPLES.items():
            (folder / name).write_text(text, encoding="utf-8")

    def toast(message: str):
        """Show a short message at the bottom."""
        page.show_dialog(ft.SnackBar(message))

    def show_files():
        """List the files in the folder, newest first, with their total size."""
        paths = [p for p in folder.iterdir() if p.is_file()]
        paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        files.controls = [
            file_tile(p, handle_open, handle_export, handle_delete) for p in paths
        ] or [ft.Text("No files yet: write a note or import one.", color=MUTED)]
        total = sum(p.stat().st_size for p in paths)
        summary.value = f"{len(paths)} file{'' if len(paths) == 1 else 's'} · {size_text(total)}"
        page.update()

    def open_editor(path: Path | None = None):
        """Show the editor with a file's text, or empty for a new note."""

        def save():
            path_now = folder / file_name(name_field.value)
            if path_now != path and path_now.exists():
                path_now = free_path(folder, path_now.name)  # don't overwrite another file
            path_now.write_text(text_field.value, encoding="utf-8")
            if path and path != path_now:
                path.unlink(missing_ok=True)  # renamed: the old file goes
            page.pop_dialog()
            show_files()
            toast(f"Saved {path_now.name}")

        page.show_dialog(
            ft.AlertDialog(
                title=(
                    name_field := ft.TextField(
                        value=path.name if path else "",
                        label="File name",
                        hint_text="notes.txt",
                        autofocus=path is None,
                    )
                ),
                content=(
                    text_field := ft.TextField(
                        value=path.read_text(encoding="utf-8") if path else "",
                        hint_text="Write something…",
                        multiline=True,
                        min_lines=6,
                        max_lines=10,
                        width=360,
                    )
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda: page.pop_dialog()),
                    ft.FilledButton("Save", icon=ft.Icons.SAVE, on_click=save),
                ],
            )
        )

    def handle_open(e: ft.Event[ft.ListTile]):
        path: Path = e.control.data
        try:
            open_editor(path)
        except UnicodeDecodeError:
            toast(f"{path.name} isn't a text file")

    async def handle_export(e: ft.Event[ft.IconButton]):
        path: Path = e.control.data
        data = path.read_bytes()
        if not data:  # save_file() needs some bytes on phones and in browsers
            toast(f"{path.name} is empty: nothing to export")
            return
        # Phones and browsers need the bytes; desktop writes them to the path the user picks.
        saved = await file_picker.save_file(file_name=path.name, src_bytes=data)
        if page.web:
            toast(f"Downloading {path.name}")
        else:
            toast(f"Exported {path.name}" if saved else "Export canceled")

    def handle_delete(e: ft.Event[ft.IconButton]):
        path: Path = e.control.data
        data, info = path.read_bytes(), path.stat()
        path.unlink()
        show_files()

        def undo():
            restored = free_path(folder, path.name)  # a new file may have taken its name
            restored.write_bytes(data)
            os.utime(restored, ns=(info.st_atime_ns, info.st_mtime_ns))  # keep its date
            show_files()

        page.show_dialog(
            ft.SnackBar(
                f"Deleted {path.name}",
                action="Undo",
                on_action=undo,
                persist=False,  # with an action, it would stay until tapped
            )
        )

    def handle_result(e: ft.FilePickerResultEvent):
        if not e.files:  # canceled
            return
        for file in e.files:
            free_path(folder, file.name).write_bytes(file.bytes)
        show_files()
        toast(f"Imported {', '.join(file.name for file in e.files)}")

    # Opened by the app itself during the tap: a browser opens a file dialog only while it
    # handles the user's click.
    file_picker = ft.FilePicker(on_result=handle_result)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=440,
                expand=True,
                padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
                content=ft.Column(
                    expand=True,
                    spacing=14,
                    controls=[
                        ft.Text("My files", size=30, weight=ft.FontWeight.W_800, color=INK),
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                            border_radius=12,
                            bgcolor=INK,
                            content=ft.Text(
                                where,
                                size=13,
                                font_family="monospace",
                                color="#FF7AB2",
                                selectable=True,
                            ),
                        ),
                        ft.Row(
                            spacing=12,
                            controls=[
                                ft.FilledButton(
                                    "New note",
                                    icon=ft.Icons.EDIT_NOTE,
                                    height=52,
                                    expand=True,
                                    on_click=lambda: open_editor(),
                                ),
                                ft.OutlinedButton(
                                    "Import",
                                    icon=ft.Icons.FILE_OPEN_OUTLINED,
                                    height=52,
                                    expand=True,
                                    action=ft.PickFiles(
                                        file_picker,
                                        allow_multiple=True,
                                        with_data=True,  # the bytes, on every platform
                                    ),
                                ),
                            ],
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(
                                    "In the folder", size=18, weight=ft.FontWeight.W_700, color=INK
                                ),
                                summary := ft.Text(size=15, color=MUTED),
                            ],
                        ),
                        ft.Container(
                            expand=True,
                            padding=8,
                            border_radius=18,
                            bgcolor=ft.Colors.GREY_100,
                            content=(files := ft.ListView(spacing=8)),
                        ),
                    ],
                ),
            ),
        )
    )
    show_files()


if __name__ == "__main__":
    ft.run(main)

import time

import flet as ft

FONT_SIZE = 20  # the text size at 100% zoom
ZOOM_STEP = 2  # 10% each time
MIN_FONT_SIZE = 10
MAX_FONT_SIZE = 40
NO_WRAP_WIDTH = 2400  # with word wrap off, the page is this wide and scrolls sideways
TYPING_PAUSE = 1.0  # seconds without typing that end one undo step

WELCOME = (
    "Welcome to Notes!\n\n"
    "The File, Edit and View menus at the top work like in any desktop app: start a new note, "
    "open a sample, undo a change, zoom, or switch to dark mode.\n\n"
    "Right-click (or long-press) the note's tab for its own menu: color the note, copy it or "
    "clear it."
)
SAMPLES = {
    "Shopping list": "- Coffee beans\n- Oat milk\n- Bananas\n- Basil for the pasta",
    "Meeting notes": (
        "Done: menu bar, dark mode.\n"
        "Next: right-click menu, zoom.\n"
        "Question: should word wrap be on by default?"
    ),
    "Long lines": (
        "This line is long on purpose, so you can see what View › Word wrap does: with wrap on, "
        "it breaks at the edge of the window; with wrap off, it runs on and the page scrolls "
        "sideways, like in a code editor."
    ),
}
NOTE_COLORS = {
    "Plain": ft.Colors.SURFACE_CONTAINER_LOW,
    "Yellow": ft.Colors.with_opacity(0.35, ft.Colors.AMBER),
    "Teal": ft.Colors.with_opacity(0.3, ft.Colors.TEAL),
}


def menu_item(
    label: str,
    icon: ft.IconData,
    on_click: ft.ControlEventHandler[ft.MenuItemButton],
    keys: str = "",
) -> ft.MenuItemButton:
    """An item of the menu bar's menus, with an icon and its keyboard shortcut."""
    return ft.MenuItemButton(
        # The label and its shortcut share the content, the shortcut pushed to the right.
        content=ft.Row(
            width=200,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[ft.Text(label), ft.Text(keys, color=ft.Colors.OUTLINE)],
        ),
        leading=ft.Icon(icon),
        on_click=on_click,
    )


async def main(page: ft.Page):
    page.title = "Notes"
    page.padding = 0
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.theme_mode = ft.ThemeMode.LIGHT

    mac = page.platform in (ft.PagePlatform.MACOS, ft.PagePlatform.IOS)
    has_keyboard = page.web or page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    )
    # A browser keeps Ctrl+N and Ctrl +/-/0 for itself, so the app's own shortcuts are desktop only.
    app_shortcuts = has_keyboard and not page.web
    clipboard = ft.Clipboard()  # kept in a variable, so Flet doesn't drop the service

    history: list[tuple[str, str]] = []  # earlier (name, text) pairs, the last one comes back first
    current_text = WELCOME
    last_typed = 0.0
    caret_after_edit: int | None = None  # where the cursor goes once the field shows a new text

    def keys(key: str, app_shortcut: bool = False) -> str:
        """The shortcut shown in a menu: none on phones, nor for app shortcuts in a browser."""
        if not has_keyboard or (app_shortcut and not app_shortcuts):
            return ""
        return f"⌘{key}" if mac else f"Ctrl+{key}"

    def selected_range() -> tuple[int, int]:
        """Where the selection starts and ends (the same place when it's only the cursor)."""
        selection = editor.selection
        if selection is None or not selection.is_valid:
            return len(editor.value), len(editor.value)
        return min(selection.start, len(editor.value)), min(selection.end, len(editor.value))

    def show(message: str | None = None):
        """Update the status bar: the last action, where the cursor is, words and zoom."""
        if message:
            status.value = message
        start, end = selected_range()
        before = editor.value[:start]
        line = before.count("\n") + 1
        column = start - before.rfind("\n")
        where = f"{end - start} selected" if end > start else f"Ln {line}, Col {column}"
        words = len(editor.value.split())
        zoom = round(editor.text_size / FONT_SIZE * 100)
        position.value = f"{where}   ·   {words} words   ·   {zoom}%"
        undo_item.disabled = not history
        page.update()

    async def put_text(name: str, text: str, message: str, caret: int | None = None):
        """Show a note, with the cursor at `caret` (or at the end), back in the editor."""
        nonlocal current_text, last_typed, caret_after_edit
        note_name.value = name
        editor.value = current_text = text
        last_typed = 0.0  # typing after this starts a new undo step
        # The field reports a selection once it shows the new text: handle_selection_change
        # then puts the cursor at `caret`.
        if caret is not None and caret < len(text):
            caret_after_edit = caret
        show(message)
        await editor.focus()

    async def edit(text: str, message: str, caret: int | None = None, name: str | None = None):
        """Change the text (and the note's name) as one step that Undo can take back."""
        history.append((note_name.value, current_text))
        await put_text(name or note_name.value, text, message, caret)

    def handle_change(e: ft.Event[ft.TextField]):
        nonlocal current_text, last_typed
        if time.monotonic() - last_typed > TYPING_PAUSE:
            history.append((note_name.value, current_text))  # a new burst of typing: one step
        last_typed = time.monotonic()
        current_text = e.control.value
        show("Editing")

    def handle_selection_change(e: ft.TextSelectionChangeEvent[ft.TextField]):
        nonlocal caret_after_edit
        if caret_after_edit is not None:
            e.control.selection = ft.TextSelection(
                base_offset=caret_after_edit, extent_offset=caret_after_edit
            )
            caret_after_edit = None
        show()

    async def undo():
        """Bring back the note as it was before the last change."""
        if history:
            name, text = history.pop()
            await put_text(name, text, "Undid the last change")

    async def new_note():
        """Start an empty note."""
        await edit("", "New note", name="Untitled")

    async def handle_open_sample(e: ft.Event[ft.MenuItemButton]):
        await edit(SAMPLES[e.control.data], f"Opened “{e.control.data}”", name=e.control.data)

    async def copy() -> bool:
        """Put the selected text on the clipboard; False when nothing is selected."""
        start, end = selected_range()
        if start == end:
            show("Select some text first")
            return False
        await clipboard.set(editor.value[start:end])
        show(f"Copied {end - start} characters")
        return True

    async def cut():
        """Copy the selected text, then remove it."""
        start, end = selected_range()
        if await copy():
            text = editor.value[:start] + editor.value[end:]
            await edit(text, f"Cut {end - start} characters", start)

    async def paste():
        """Put the clipboard's text where the cursor is, in place of any selection."""
        try:
            pasted = await clipboard.get()
        except RuntimeError:  # a browser that wasn't allowed to read the clipboard
            pasted = None
        if not pasted:
            show("No text to paste")
            return
        start, end = selected_range()
        text = editor.value[:start] + pasted + editor.value[end:]
        await edit(text, f"Pasted {len(pasted)} characters", start + len(pasted))

    async def select_all():
        """Select the whole text."""
        await editor.focus()
        editor.selection = ft.TextSelection(base_offset=0, extent_offset=len(editor.value))
        show("Selected everything")

    async def copy_note():
        """Put the whole note on the clipboard."""
        await clipboard.set(editor.value)
        show(f"Copied “{note_name.value}”")

    async def clear_note():
        """Empty the note, as a step Undo can take back."""
        await edit("", f"Cleared “{note_name.value}”")

    def handle_color_click(e: ft.Event[ft.PopupMenuItem]):
        tab.bgcolor = editor.fill_color = NOTE_COLORS[e.control.data]
        for item in note_menu.primary_items + note_menu.secondary_items:
            if item.data in NOTE_COLORS:
                item.checked = item.data == e.control.data
        show(f"{e.control.data} note")

    def zoom(size: int):
        """Set the text size, within limits, and show it as a percentage."""
        editor.text_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, size))
        show(f"Zoom {round(editor.text_size / FONT_SIZE * 100)}%")

    def toggle_dark_mode():
        """Switch between the light and the dark theme."""
        dark = page.theme_mode != ft.ThemeMode.DARK
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        dark_item.leading.icon = ft.Icons.CHECK_BOX if dark else ft.Icons.CHECK_BOX_OUTLINE_BLANK
        show("Dark mode on" if dark else "Dark mode off")

    def toggle_word_wrap():
        """Wrap long lines at the window's edge, or let them run on and scroll sideways."""
        wrap = not editor.expand  # the field fills the window's width only while it wraps
        editor.expand = wrap
        editor.width = None if wrap else NO_WRAP_WIDTH
        editor_row.scroll = None if wrap else ft.ScrollMode.AUTO
        wrap_item.leading.icon = ft.Icons.CHECK_BOX if wrap else ft.Icons.CHECK_BOX_OUTLINE_BLANK
        show("Word wrap on" if wrap else "Word wrap off")

    def note_menu_items() -> list[ft.PopupMenuItem]:
        """The items of the note's own menu: its colors, Copy note and Clear note."""
        return [
            *[
                ft.PopupMenuItem(
                    content=f"{color} note",
                    data=color,
                    checked=color == "Plain",
                    on_click=handle_color_click,
                )
                for color in NOTE_COLORS
            ],
            ft.PopupMenuItem(),  # a divider
            ft.PopupMenuItem(content="Copy note", icon=ft.Icons.COPY, on_click=copy_note),
            ft.PopupMenuItem(
                content="Clear note", icon=ft.Icons.DELETE_OUTLINE, on_click=clear_note
            ),
        ]

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        # Ctrl+Z, X, C, V and A need no code here: the text field handles them itself.
        if not (e.meta if mac else e.ctrl) or e.shift or e.alt:
            return
        match e.key:
            case "N":
                await new_note()
            case "=":
                zoom(editor.text_size + ZOOM_STEP)
            case "-":
                zoom(editor.text_size - ZOOM_STEP)
            case "0":
                zoom(FONT_SIZE)

    if app_shortcuts:
        page.on_keyboard_event = handle_keyboard_event

    page.add(
        ft.Column(
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.MenuBar(
                    controls=[
                        ft.SubmenuButton(
                            content=ft.Text("File"),
                            controls=[
                                menu_item(
                                    "New",
                                    ft.Icons.NOTE_ADD_OUTLINED,
                                    new_note,
                                    keys("N", app_shortcut=True),
                                ),
                                ft.SubmenuButton(
                                    content=ft.Text("Open sample"),
                                    leading=ft.Icon(ft.Icons.FOLDER_OPEN_OUTLINED),
                                    controls=[
                                        ft.MenuItemButton(
                                            content=ft.Text(name),
                                            leading=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED),
                                            data=name,
                                            on_click=handle_open_sample,
                                        )
                                        for name in SAMPLES
                                    ],
                                ),
                            ],
                        ),
                        ft.SubmenuButton(
                            content=ft.Text("Edit"),
                            controls=[
                                undo_item := menu_item("Undo", ft.Icons.UNDO, undo, keys("Z")),
                                ft.Divider(height=1),
                                menu_item("Cut", ft.Icons.CONTENT_CUT, cut, keys("X")),
                                menu_item("Copy", ft.Icons.COPY, copy, keys("C")),
                                menu_item("Paste", ft.Icons.PASTE, paste, keys("V")),
                                menu_item("Select all", ft.Icons.SELECT_ALL, select_all, keys("A")),
                            ],
                        ),
                        ft.SubmenuButton(
                            content=ft.Text("View"),
                            controls=[
                                ft.SubmenuButton(
                                    content=ft.Text("Zoom"),
                                    leading=ft.Icon(ft.Icons.ZOOM_IN),
                                    controls=[
                                        menu_item(
                                            "Zoom in",
                                            ft.Icons.ZOOM_IN,
                                            lambda: zoom(editor.text_size + ZOOM_STEP),
                                            keys("=", app_shortcut=True),
                                        ),
                                        menu_item(
                                            "Zoom out",
                                            ft.Icons.ZOOM_OUT,
                                            lambda: zoom(editor.text_size - ZOOM_STEP),
                                            keys("-", app_shortcut=True),
                                        ),
                                        menu_item(
                                            "Actual size",
                                            ft.Icons.FIT_SCREEN,
                                            lambda: zoom(FONT_SIZE),
                                            keys("0", app_shortcut=True),
                                        ),
                                    ],
                                ),
                                dark_item := menu_item(
                                    "Dark mode", ft.Icons.CHECK_BOX_OUTLINE_BLANK, toggle_dark_mode
                                ),
                                wrap_item := menu_item(
                                    "Word wrap", ft.Icons.CHECK_BOX, toggle_word_wrap
                                ),
                            ],
                        ),
                    ]
                ),
                ft.Container(
                    expand=True,
                    padding=20,
                    content=ft.Column(
                        spacing=0,
                        controls=[
                            # A right-click on the tab opens the note's own menu.
                            note_menu := ft.ContextMenu(
                                content=(
                                    tab := ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                                        border_radius=ft.BorderRadius.only(
                                            top_left=12, top_right=12
                                        ),
                                        bgcolor=NOTE_COLORS["Plain"],
                                        content=ft.Row(
                                            tight=True,
                                            controls=[
                                                ft.Icon(ft.Icons.DESCRIPTION_OUTLINED, size=18),
                                                note_name := ft.Text(
                                                    "Welcome", weight=ft.FontWeight.W_600
                                                ),
                                            ],
                                        ),
                                    )
                                ),
                                # A long press works with a finger too, for phones.
                                primary_trigger=ft.ContextMenuTrigger.LONG_PRESS,
                                primary_items=note_menu_items(),
                                secondary_items=note_menu_items(),
                            ),
                            editor_row := ft.Row(
                                expand=True,
                                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                                controls=[
                                    editor := ft.TextField(
                                        value=WELCOME,
                                        multiline=True,
                                        fit_parent_size=True,
                                        expand=True,
                                        text_size=FONT_SIZE,
                                        border=ft.NoInputBorder(),
                                        filled=True,
                                        fill_color=NOTE_COLORS["Plain"],
                                        border_radius=ft.BorderRadius.only(
                                            top_right=14, bottom_left=14, bottom_right=14
                                        ),
                                        content_padding=24,
                                        on_change=handle_change,
                                        on_selection_change=handle_selection_change,
                                    )
                                ],
                            ),
                        ],
                    ),
                ),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=20, vertical=8),
                    bgcolor=ft.Colors.SURFACE_CONTAINER,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            status := ft.Text("Ready", color=ft.Colors.ON_SURFACE_VARIANT),
                            position := ft.Text(color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                    ),
                ),
            ],
        )
    )
    show()
    if page.web:  # a right-click opens the app's menu, not the browser's
        await ft.BrowserContextMenu().disable()


if __name__ == "__main__":
    ft.run(main)

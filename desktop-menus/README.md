# Desktop menus

A small notes editor with the menus people expect from a desktop app: a **File, Edit and View** menu bar with
submenus, icons and keyboard shortcuts, and a right-click menu on the note's tab. Every item runs a Python function.

- **The menu bar** is a [`MenuBar`](https://flet.dev/docs/controls/menubar). Each menu is a
  [`SubmenuButton`](https://flet.dev/docs/controls/submenubutton) with
  [`controls`](https://flet.dev/docs/controls/submenubutton#flet.SubmenuButton.controls), and each item is a
  [`MenuItemButton`](https://flet.dev/docs/controls/menuitembutton) with an icon as its
  [`leading`](https://flet.dev/docs/controls/menuitembutton#flet.MenuItemButton.leading) control and its shortcut
  shown on the right.
- **Menus inside menus**: a `SubmenuButton` inside a menu opens a submenu, like **File › Open sample** (a shopping
  list, meeting notes, a note with long lines) and **View › Zoom** (Zoom in, Zoom out, Actual size).
- **File › New** starts an empty note. **Edit › Undo** brings back the note as it was before the last change: a new
  note, a sample, a cut, a paste, a cleared note or a burst of typing. It is grayed out when there's nothing to undo.
- **Edit › Cut, Copy, Paste and Select all** work on the text field's
  [`selection`](https://flet.dev/docs/controls/textfield#flet.TextField.selection), which
  [`on_selection_change`](https://flet.dev/docs/controls/textfield#flet.TextField.on_selection_change) keeps up to
  date, through the [`Clipboard`](https://flet.dev/docs/services/clipboard) service. The status bar shows the line
  and column, or how much is selected, with the word count and the zoom.
- **View › Zoom** changes the editor's
  [`text_size`](https://flet.dev/docs/controls/formfieldcontrol#flet.FormFieldControl.text_size) in 10% steps,
  **Dark mode** switches the page's
  [`theme_mode`](https://flet.dev/docs/controls/basepage#flet.BasePage.theme_mode), and **Word wrap** off lets long
  lines run on while the editor [scrolls](https://flet.dev/docs/controls/scrollablecontrol#flet.ScrollableControl.scroll)
  sideways. Both show a check box when they're on.
- **Keyboard shortcuts**: on desktop, **Ctrl+N**, **Ctrl+=**, **Ctrl+-** and **Ctrl+0** (⌘ on macOS) reach the
  app through [`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event). Ctrl+Z, X, C,
  V and A need no code: the text field handles them itself.
- **Right-click the note's tab** (or long-press it) for its own menu: a
  [`ContextMenu`](https://flet.dev/docs/controls/contextmenu) around the tab with
  [`secondary_items`](https://flet.dev/docs/controls/contextmenu#flet.ContextMenu.secondary_items) for the right
  button and [`primary_items`](https://flet.dev/docs/controls/contextmenu#flet.ContextMenu.primary_items) for a
  [`LONG_PRESS`](https://flet.dev/docs/types/contextmenutrigger#flet.ContextMenuTrigger.LONG_PRESS). It colors the
  note plain, yellow or teal (the current color has a
  [check mark](https://flet.dev/docs/controls/popupmenubutton#flet.PopupMenuItem.checked)), copies the whole note,
  or clears it. Right-clicking inside the text opens the text field's own Cut, Copy and Paste menu.

| Windows | Web |
| :---: | :---: |
| <img src="../.media/desktop-menus/windows.gif" width="320" alt="Opening a sample, coloring the note from its tab's right-click menu, zooming in, switching to dark mode, clearing the note and undoing it on Windows"> | <img src="../.media/desktop-menus/web.gif" width="320" alt="The same steps in a browser"> |

The same code runs on macOS (with ⌘ shortcuts) and Linux too. In a browser, the browser keeps Ctrl+N and
Ctrl +/-/0 for itself, so the app shows those shortcuts only on desktop, and it turns off the browser's own
right-click menu with [`BrowserContextMenu`](https://flet.dev/docs/services/browsercontextmenu). On phones the menus
open with a tap, and a long press on the tab opens its menu.

## Run it

With [uv](https://docs.astral.sh/uv/):

```bash
uv run flet run           # desktop
uv run flet run --web     # browser
```

To try it on a phone, [debug](https://flet.dev/docs/cli/flet-debug) it on a connected device or emulator:

```bash
uv run flet debug android   # Android device or emulator
uv run flet debug ios       # iPhone or iOS simulator
```

To share it, [build](https://flet.dev/docs/publish) a package for any platform (desktop apps build on their own OS):

```bash
uv run flet build apk             # Android
uv run flet build ipa             # iOS
uv run flet build ios-simulator   # iOS simulator
uv run flet build macos           # macOS app
uv run flet build windows         # Windows app
uv run flet build linux           # Linux app
uv run flet build web             # static website
```

## Learn more

- [MenuBar docs](https://flet.dev/docs/controls/menubar)
- [ContextMenu docs](https://flet.dev/docs/controls/contextmenu)
- [SubmenuButton](https://flet.dev/docs/controls/submenubutton)
- [MenuItemButton](https://flet.dev/docs/controls/menuitembutton)
- [PopupMenuItem](https://flet.dev/docs/controls/popupmenubutton)
- [ContextMenuTrigger](https://flet.dev/docs/types/contextmenutrigger)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [TextField](https://flet.dev/docs/controls/textfield)
- [Clipboard](https://flet.dev/docs/services/clipboard)

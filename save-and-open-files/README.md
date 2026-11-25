# Save and open files

A tiny files manager. Every app on a phone gets its own private folder, and Flet tells your Python code where it is:
from there, plain Python (`open()`, `pathlib`, `os.listdir()`) writes, reads and lists files, just like on a computer.
When a file should leave the app or come in from elsewhere, [`FilePicker`](https://flet.dev/docs/services/filepicker)
opens the system's own save and open dialogs.

- **The folder** is `my-files` inside the app's data folder, which `flet run` and built apps name in the
  [`FLET_APP_STORAGE_DATA`](https://flet.dev/docs/reference/environment-variables#flet_app_storage_data) environment
  variable (a temp folder otherwise). The dark line at the top shows its path. On the first launch the app writes two
  sample notes there, so the list isn't empty.
- **The list** reads the folder with `Path.iterdir()` and shows each file with its size and date from `stat()`,
  newest first, and the number of files and their total size above it.
- **New note** opens an editor: a file name and the text. **Save** writes `<name>.txt` with `Path.write_text()`.
  A name that's already taken gets a number, `notes (2).txt`, so nothing is overwritten.
- **Tap a file** ([`on_click`](https://flet.dev/docs/controls/listtile#flet.ListTile.on_click)) to open it in the same
  editor. Change the text or the name and save: a new name renames the file. A file that isn't text (an imported photo)
  says so instead of opening.
- **Delete** removes the file, and the snack bar's [Undo](https://flet.dev/docs/controls/snackbar#flet.SnackBar.on_action)
  writes it back with its old date. The snack bar sets
  [`persist=False`](https://flet.dev/docs/controls/snackbar#flet.SnackBar.persist), so it still goes away by itself.
- **Export** hands the file's bytes to
  [`FilePicker.save_file()`](https://flet.dev/docs/services/filepicker#flet.FilePicker.save_file): the phone's save
  dialog lets you put a copy in Downloads, Files or a cloud drive; on desktop the bytes land at the path you pick.
- **Import** opens the system picker with a [`PickFiles`](https://flet.dev/docs/types/pickfiles) action, which the
  client runs inside your tap, as Safari on the iPhone requires. You can pick
  [several files](https://flet.dev/docs/types/pickfiles#flet.PickFiles.allow_multiple), they arrive at the picker's
  [`on_result`](https://flet.dev/docs/services/filepicker#flet.FilePicker.on_result) with their
  [bytes](https://flet.dev/docs/types/filepickerfile#flet.FilePickerFile.bytes)
  ([`with_data=True`](https://flet.dev/docs/types/pickfiles#flet.PickFiles.with_data)), and the app copies them into
  its folder.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/save-and-open-files/android.gif" width="240" alt="Writing a note, opening a file, deleting and exporting on Android"> | <img src="../.media/save-and-open-files/ios.gif" width="240" alt="Writing a note, opening a file, deleting and exporting on an iPhone"> | <img src="../.media/save-and-open-files/web.gif" width="240" alt="Writing a note, importing files and exporting one in a browser"> |

The same code runs on macOS, Windows and Linux too, where the files live in the app's data folder on your computer
(on Linux, the save and open dialogs need [Zenity](https://help.gnome.org/users/zenity/stable/)).

The web is different: a browser gives a page no folder on your device. The app
([`page.web`](https://flet.dev/docs/controls/page#flet.Page.web)) then keeps each visit's files in a temporary folder
of their own and deletes it when the session ends ([`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close)).
With `flet run --web` that folder is on the computer serving the app; in a static web build Python runs in the
browser and its files live in memory, gone after a reload. So in a browser, **Export** downloads the file and
**Import** is how your own files get in.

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

- [FilePicker docs](https://flet.dev/docs/services/filepicker)
- [PickFiles](https://flet.dev/docs/types/pickfiles)
- [FilePickerFile](https://flet.dev/docs/types/filepickerfile)
- [FilePickerResultEvent](https://flet.dev/docs/types/filepickerresultevent)
- [Environment variables](https://flet.dev/docs/reference/environment-variables)
- [ListTile](https://flet.dev/docs/controls/listtile)
- [AlertDialog](https://flet.dev/docs/controls/alertdialog)
- [SnackBar](https://flet.dev/docs/controls/snackbar)

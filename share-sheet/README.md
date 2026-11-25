# Share sheet

Send something from your app to any other app: the phone's own share sheet already lists every chat, mail app and
cloud drive the user has. This app opens it from Python with a message, a link or a file, and shows how each share
ended: shared (and to what), closed, or a platform that can't tell.

- **Text** shares the message from the card with [`Share`](https://flet.dev/docs/services/share)'s
  [`share_text()`](https://flet.dev/docs/services/share#flet.Share.share_text), with a subject for mail apps. The
  message is a [`TextField`](https://flet.dev/docs/controls/textfield) you can edit; its
  [`on_change`](https://flet.dev/docs/controls/textfield#flet.TextField.on_change) turns **Text** off while it's empty
  ([`disabled`](https://flet.dev/docs/controls/control#flet.Control.disabled)), since a share sheet needs some text.
- **Link** shares `https://flet.dev` with [`share_uri()`](https://flet.dev/docs/services/share#flet.Share.share_uri).
  On iOS the sheet shows the page's title and preview.
- **File** builds `share-history.csv` from the results (with Python's `csv` module), wraps the bytes with
  [`ShareFile.from_bytes()`](https://flet.dev/docs/types/sharefile#flet.ShareFile.from_bytes) and shares it with
  [`share_files()`](https://flet.dev/docs/services/share#flet.Share.share_files): mail it, save it to Files or Drive.
- **Results** lists every share, newest first. Each call returns a [`ShareResult`](https://flet.dev/docs/types/shareresult):
  its [`status`](https://flet.dev/docs/types/shareresult#flet.ShareResult.status) is
  [`SUCCESS`](https://flet.dev/docs/types/shareresultstatus#flet.ShareResultStatus.SUCCESS),
  [`DISMISSED`](https://flet.dev/docs/types/shareresultstatus#flet.ShareResultStatus.DISMISSED) or
  [`UNAVAILABLE`](https://flet.dev/docs/types/shareresultstatus#flet.ShareResultStatus.UNAVAILABLE), and on success
  [`raw`](https://flet.dev/docs/types/shareresult#flet.ShareResult.raw) names what was picked (the app on Android,
  `com.apple.UIKit.activity.CopyToPasteboard` for Copy on iOS). **Clear** empties the list.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/share-sheet/android.gif" width="240" alt="Sharing text and closing the sheet, sharing a link to Messages, then sharing a CSV file on Android"> | <img src="../.media/share-sheet/ios.gif" width="240" alt="Sharing text and closing the sheet, copying a link, then sharing a CSV file on an iPhone"> | <img src="../.media/share-sheet/web.gif" width="240" alt="Sharing text and a link in a browser without a share menu, then downloading the CSV file instead"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped column, and a note under the buttons says what
the platform does ([`page.platform`](https://flet.dev/docs/controls/page#flet.Page.platform) and
[`page.web`](https://flet.dev/docs/controls/page#flet.Page.web) decide). macOS opens its share menu and reports the
service you pick. Windows opens its Share window but can't say how it ended (`UNAVAILABLE`). Linux has no share
sheet: text and links open a draft in your mail app, and **File** is off. In a browser, **Text** and **Link** carry a
[`ShareText`](https://flet.dev/docs/types/sharetext) client action in their
[`action`](https://flet.dev/docs/controls/actioncontrol#flet.ActionControl.action): browsers open the share menu
(the [Web Share API](https://developer.mozilla.org/docs/Web/API/Navigator/share)) only while they handle a click, so
the browser opens it right away, before Python hears about the click, and reports no result. Browsers without the
Web Share API (Firefox and Chrome on desktop Linux, like the headless Chrome in the recording) do nothing there.
**File** calls `share_files()` from Python; where the browser can't share files, the app downloads the CSV instead
with [`FilePicker`](https://flet.dev/docs/services/filepicker)'s
[`save_file()`](https://flet.dev/docs/services/filepicker#flet.FilePicker.save_file), and the result says so.

Photo by [Christian Joudrey](https://unsplash.com/photos/mWRR1xj95hg) on [Unsplash](https://unsplash.com/license)
(Unsplash License), via [Lorem Picsum](https://picsum.photos).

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

- [Share docs](https://flet.dev/docs/services/share)
- [ShareFile](https://flet.dev/docs/types/sharefile)
- [ShareResult](https://flet.dev/docs/types/shareresult)
- [ShareResultStatus](https://flet.dev/docs/types/shareresultstatus)
- [ShareText](https://flet.dev/docs/types/sharetext)
- [ClientAction](https://flet.dev/docs/types/clientaction)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [TextField](https://flet.dev/docs/controls/textfield)

# Scan a document

Turn a photo of a page into a clean scan. The app finds the page, pulls it flat and straight, then cleans it to
crisp black and white. It's a handful of lines of [OpenCV](https://opencv.org) and [NumPy](https://numpy.org),
running inside the app: no AI model, no server, no upload.

- **Find the page** looks for bright paper on a darker background: `cv2.threshold()` with Otsu's method picks the
  brightness that splits them, and the biggest contour (`cv2.findContours()`), simplified to 4 points, gives the
  page's corners. The rest of the photo is dimmed and the corners get a dot each, drawn on a
  [`Canvas`](https://flet.dev/docs/controls/canvas) over the photo: one [`Path`](https://flet.dev/docs/controls/canvas/path)
  for the outline, another with the page cut out of it for the dimming, and a
  [`Circle`](https://flet.dev/docs/controls/canvas/circle) per corner. The canvas places them with the size it
  reports ([`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize)), so they stay on the
  page in any window.
- **Drag a corner** to fix it, with a finger or the mouse. A
  [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) on the canvas picks the corner nearest to where
  the drag starts ([`on_pan_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_down))
  and moves it along ([`on_pan_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_pan_update)).
  When OpenCV can't find a page, the corners start inside the photo's edges, ready to drag.
- **Pull it flat** maps the 4 corners onto a flat sheet with `cv2.getPerspectiveTransform()` and
  `cv2.warpPerspective()`, 1100 px on its long side, like a scanner. On screen the corners move out to the sheet's
  corners in 10 frames, each one a JPEG from `cv2.imencode()` that an [`Image`](https://flet.dev/docs/controls/image)
  shows as it is (its [`src`](https://flet.dev/docs/controls/image#flet.Image.src) takes bytes, and
  [`gapless_playback`](https://flet.dev/docs/controls/image#flet.Image.gapless_playback) keeps the old frame up
  until the next one is ready).
- **Clean it up** turns the flat page black and white with `cv2.adaptiveThreshold()`, which compares each pixel
  with its own neighborhood, so shadows and uneven light even out.
- **Save the scan** writes it as a PNG with [`FilePicker`](https://flet.dev/docs/services/filepicker)'s
  [`save_file()`](https://flet.dev/docs/services/filepicker#flet.FilePicker.save_file). On desktop and phones you
  pick where it goes; in a browser it's downloaded.
- The 4 tiles under the status show each step done so far (the
  [`image`](https://flet.dev/docs/controls/container#flet.Container.image) of a
  [`Container`](https://flet.dev/docs/controls/container)). **Tap a tile** to look at that step again: go back to
  the outline, move a corner and pull it flat once more.
- **Pick a photo** opens [`pick_files()`](https://flet.dev/docs/services/filepicker#flet.FilePicker.pick_files),
  which hands the app the file's [`bytes`](https://flet.dev/docs/types/filepickerfile#flet.FilePickerFile.bytes) on
  every platform. Big photos are shrunk to 1600 px first. OpenCV reads JPEG and PNG photos, but not HEIC (the format
  of an iPhone camera's photos): for a file it can't read, the app says so. A light page on a darker surface works
  best.

|                                                                                      Android                                                                                       |                                                                                       iOS                                                                                        |                                                                                Web                                                                                |
|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------:|:--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------:|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/document-scanner/android.gif" width="240" alt="Finding the page in a photo, dragging a corner, pulling it flat and cleaning it to black and white on Android"> | <img src="../.media/document-scanner/ios.gif" width="240" alt="Finding the page in a photo, dragging a corner, pulling it flat and cleaning it to black and white on an iPhone"> | <img src="../.media/document-scanner/web.gif" width="240" alt="Finding the page, dragging a corner with the mouse, pulling it flat and cleaning it in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window. The sample photo was made for this
app: a made-up notice laid on *Weatherworn top of wooden table*
([Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Weatherworn_top_of_wooden_table.jpg), CC0).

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
```

On Android and iOS, `flet build` takes opencv-python and numpy from [pypi.flet.dev](https://pypi.flet.dev), which has
them built for phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)). There's
no static web build (`flet build web`): it runs Python inside the browser, where OpenCV isn't available. In a browser,
serve it with `uv run flet run --web` (or deploy it as a server app): the scan then runs on the server.

## Learn more

- [Canvas docs](https://flet.dev/docs/controls/canvas)
- [Path](https://flet.dev/docs/controls/canvas/path)
- [Circle](https://flet.dev/docs/controls/canvas/circle)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [Image](https://flet.dev/docs/controls/image)
- [Stack](https://flet.dev/docs/controls/stack)
- [FilePicker](https://flet.dev/docs/services/filepicker)
- [FilePickerFile](https://flet.dev/docs/types/filepickerfile)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)

# Sticker gestures

Stickers on a photo of a pug in a blanket: one finger moves a sticker, two fingers pinch it bigger or smaller and
twist it round. A single [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) over the photo handles
every touch, and a panel under the photo shows, live, what each gesture reports.

- **Drag, pinch and twist** all come through the same scale events:
  [`on_scale_start`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_scale_start) finds the
  topmost sticker under the fingers,
  [`on_scale_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_scale_update) moves it by
  [`focal_point_delta`](https://flet.dev/docs/types/scaleupdateevent#flet.ScaleUpdateEvent.focal_point_delta),
  multiplies its size at the start by
  [`scale`](https://flet.dev/docs/types/scaleupdateevent#flet.ScaleUpdateEvent.scale) and adds
  [`rotation`](https://flet.dev/docs/types/scaleupdateevent#flet.ScaleUpdateEvent.rotation) (in radians) to its angle,
  and [`on_scale_end`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_scale_end) sets it down.
  A one-finger drag is a scale gesture too, so there's no separate pan handler. Each sticker is a
  [`Container`](https://flet.dev/docs/controls/container) in a [`Stack`](https://flet.dev/docs/controls/stack), drawn
  through its [`left`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.left),
  [`scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.scale) and
  [`rotate`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.rotate), and it casts a bigger shadow
  while a finger holds it.
- **The panel** shows the event's
  [`pointer_count`](https://flet.dev/docs/types/scaleupdateevent#flet.ScaleUpdateEvent.pointer_count), scale and
  rotation, and names the gesture: a drag, a pinch, a twist, or a pinch and twist at once.
- **Double-tap** a sticker to bring it to the front:
  [`on_double_tap_down`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_double_tap_down) gives
  the tap's [`local_position`](https://flet.dev/docs/types/tapevent#flet.TapEvent.local_position), the app finds the
  topmost sticker there (undoing its move, scale and turn to test the point), and moves it to the end of the Stack's
  [`controls`](https://flet.dev/docs/controls/stack#flet.Stack.controls), so it's drawn on top, with a little pop.
- **The toolbar** works on the sticker you touched last (outlined in red): smaller, bigger, turn left, turn right, to
  the front, and remove.
- **Add a sticker** from the [`PopupMenuButton`](https://flet.dev/docs/controls/popupmenubutton) at the top (the five
  on the photo, a paw and WOW!), and **start over** with the button next to it.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/sticker-gestures/android.gif" width="240" alt="Dragging, pinching and twisting stickers on a photo of a pug on Android, double-tapping the cup to the front, then pinching and twisting SO COZY at once"> | <img src="../.media/sticker-gestures/ios.gif" width="240" alt="Dragging, pinching and twisting stickers on a photo of a pug on an iPhone simulator, then double-tapping the cup to the front"> | <img src="../.media/sticker-gestures/web.gif" width="240" alt="Dragging stickers with the mouse in a browser, resizing one with the wheel, turning one with the toolbar and adding a paw sticker"> |

The same code runs on macOS, Windows and Linux too. A mouse has one pointer, so it drags; the mouse wheel over a
sticker makes it bigger or smaller ([`on_scroll`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_scroll)),
and the toolbar turns it. A double-click brings a sticker to the front, like a double-tap.

The photo, in `assets/`, is by [Matthew Wiebe](https://unsplash.com/photos/2Ts5HnA67k8) on
[Unsplash](https://unsplash.com/license) (Unsplash License), via [Lorem Picsum](https://picsum.photos).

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

- [GestureDetector docs](https://flet.dev/docs/controls/gesturedetector)
- [ScaleStartEvent](https://flet.dev/docs/types/scalestartevent)
- [ScaleUpdateEvent](https://flet.dev/docs/types/scaleupdateevent)
- [ScaleEndEvent](https://flet.dev/docs/types/scaleendevent)
- [TapEvent](https://flet.dev/docs/types/tapevent)
- [ScrollEvent](https://flet.dev/docs/types/scrollevent)
- [Stack](https://flet.dev/docs/controls/stack)
- [PopupMenuButton](https://flet.dev/docs/controls/popupmenubutton)

# Flip cards

Flashcards that turn over in real 3D. Tap a card and it rotates around its vertical middle, in perspective, to show
the answer and a short note on its back. Mark it **Know it** or **Again**, and the card is thrown off the deck while
the next one rises from underneath. Two decks: capitals of the world and Spanish words.

- **Tap a card** (or click it, or press Space): it flips. The card's
  [`transform`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.transform) is a
  [`Transform`](https://flet.dev/docs/types/transform) built from a [`Matrix4`](https://flet.dev/docs/types/matrix4):
  [`set_entry(3, 2, 0.0009)`](https://flet.dev/docs/types/matrix4#flet.Matrix4.set_entry) adds the perspective, so
  the near edge grows and the far edge shrinks, then
  [`rotate_y`](https://flet.dev/docs/types/matrix4#flet.Matrix4.rotate_y) turns the card. Past 90 degrees the front
  is hidden, the back is shown and the angle drops by pi, so the answer reads the right way round instead of mirrored.
- **The animation is plain Python.** A transform has no built-in animation, so a short async loop sets a new matrix
  about 60 times a second with an ease-in-out curve, and the card darkens a little while it's edge-on.
- **Know it** and **Again** keep score: the two counters and the progress bar update, and the card flies off to the
  right or the left with the same `Matrix4` plus
  [`translate`](https://flet.dev/docs/types/matrix4#flet.Matrix4.translate) and
  [`rotate_z`](https://flet.dev/docs/types/matrix4#flet.Matrix4.rotate_z). The next card without a score rises from
  the deck with [`scale`](https://flet.dev/docs/types/matrix4#flet.Matrix4.scale).
- **Swipe the card** (or drag it with the mouse) to move between cards: it follows your finger
  ([`on_horizontal_drag_update`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_horizontal_drag_update)
  gives the [`primary_delta`](https://flet.dev/docs/types/dragupdateevent#flet.DragUpdateEvent.primary_delta)), tilts
  the way it moves, and when you let go
  ([`on_horizontal_drag_end`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_horizontal_drag_end))
  far enough, or with a quick flick the same way
  ([`primary_velocity`](https://flet.dev/docs/types/dragendevent#flet.DragEndEvent.primary_velocity)), it goes to
  the next or the previous card; otherwise it slides back. The arrows next to the card count do the same, and so do
  the left and right arrow keys
  ([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)).
- **Shuffle** (top right) starts over with the cards in a random order, and the
  [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton) switches between the decks.
- When every card has a score, a [dialog](https://flet.dev/docs/controls/basepage#flet.BasePage.show_dialog) says
  how many you knew and offers to **Practice** only the cards you marked Again, or to **Start over**.

|                                                          Android                                                          |                                                           iOS                                                            |                                                          Web                                                          |
|:-------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------:|:---------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/flip-cards/android.gif" width="240" alt="Flipping capitals cards, scoring them and swiping on Android"> | <img src="../.media/flip-cards/ios.gif" width="240" alt="Flipping capitals cards, scoring them and swiping on an iPhone"> | <img src="../.media/flip-cards/web.gif" width="240" alt="Flipping and dragging cards with the mouse in a browser"> |

The same code runs on macOS, Windows and Linux too, with the mouse, Space and the arrow keys.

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

- [Matrix4 docs](https://flet.dev/docs/types/matrix4)
- [Transform](https://flet.dev/docs/types/transform)
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [DragUpdateEvent](https://flet.dev/docs/types/dragupdateevent)
- [DragEndEvent](https://flet.dev/docs/types/dragendevent)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [AlertDialog](https://flet.dev/docs/controls/alertdialog)
- [Async apps cookbook](https://flet.dev/docs/cookbook/async-apps)

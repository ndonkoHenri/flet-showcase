# Fractal tree

A tree grown from one rule: a branch is a line, and from its tip two shorter branches grow, turned left and right.
Each of those is a smaller copy of the whole tree, so the code is one Python function that calls itself. Eleven
levels of it make 2,047 branches, all drawn on one [`Canvas`](https://flet.dev/docs/controls/canvas).

- **Drag the depth slider** (1 to 11 levels, a [`Slider`](https://flet.dev/docs/controls/slider) with
  [`divisions`](https://flet.dev/docs/controls/slider#flet.Slider.divisions)): the tree grows out of its tips level by
  level, and the badge counts the branches and leaf tips.
- **Drag the angle slider** to turn every pair of branches further apart or closer together: the crown opens up like
  an umbrella or narrows into a cypress.
- Each level is one [`Points`](https://flet.dev/docs/controls/canvas/points) shape in
  [`LINES`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.LINES) mode, thinner and lighter as it goes
  up ([`stroke_width`](https://flet.dev/docs/types/paint#flet.Paint.stroke_width)), and the leaves are round
  [`POINTS`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.POINTS) dots on the tips, so a full tree with
  falling leaves is under 20 shapes.
- Every branch gets a small random twist of its angle and length, so the tree looks grown rather than mirrored.
  **New tree** rolls new twists and the tree grows again from its trunk.
- **Wind** ([`Switch`](https://flet.dev/docs/controls/switch)) turns each branch by a sine wave that grows with its
  level, so the trunk barely moves while the twigs swing.
- **Spring, Summer, Autumn, Winter** recolor the sky, the hill, the bark and the leaves over 0.7 s: autumn leaves
  fall and drift with the wind, winter is bare with frost on the tips and snow, spring is pink blossom.
- The animation is an async loop started with [`page.run_task`](https://flet.dev/docs/controls/page#flet.Page.run_task)
  that redraws about 30 times a second while something moves and sleeps while the tree stands still. In a browser it
  also sleeps while the tab is closed ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect),
  [`on_connect`](https://flet.dev/docs/controls/page#flet.Page.on_connect)) and stops for good with
  [`on_close`](https://flet.dev/docs/controls/page#flet.Page.on_close).
- The canvas reports its size with
  [`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize), and the app scales the tree so it
  fits at every angle and depth.

| Android | iOS | Web |
|:---:|:---:|:---:|
| <img src="../.media/fractal-tree/android.gif" width="240" alt="Growing a fractal tree to depth 11, then wind and the seasons on Android"> | <img src="../.media/fractal-tree/ios.gif" width="240" alt="Growing a fractal tree to depth 11, then wind and the seasons on an iPhone"> | <img src="../.media/fractal-tree/web.gif" width="240" alt="Growing a fractal tree, then wind, seasons and a new tree in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window.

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

- [Canvas docs](https://flet.dev/docs/controls/canvas)
- [Points](https://flet.dev/docs/controls/canvas/points)
- [PointMode](https://flet.dev/docs/types/pointmode)
- [Paint](https://flet.dev/docs/types/paint)
- [CanvasResizeEvent](https://flet.dev/docs/types/canvasresizeevent)
- [Slider](https://flet.dev/docs/controls/slider)
- [Switch](https://flet.dev/docs/controls/switch)
- [Async apps cookbook](https://flet.dev/docs/cookbook/async-apps)

# Maze solver

Watch two classic algorithms at work. A randomized depth-first search digs a maze while you watch, then A* explores
it cell by cell and the shortest path lights up in gold. Move the start and the goal, pick a bigger or smaller maze,
and solve it again. Everything is drawn on a Flet Canvas in plain Python.

- **New maze** replays a randomized depth-first search: dig into a random neighbor you haven't visited, back up when
  there is none. A violet snake (the search's stack) wanders off, backs up at every dead end and leaves corridors
  behind. Each corridor piece is a line between two cell centers: one
  [`Points`](https://flet.dev/docs/controls/canvas/points) shape in
  [`LINES`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.LINES) mode holds a whole frame's worth, and
  the snake is one in [`POLYGON`](https://flet.dev/docs/types/pointmode#flet.canvas.PointMode.POLYGON) mode.
- **Solve with A\*** runs Python's `heapq` with a guess, the Manhattan distance to the goal: `heappop` always returns
  the most promising cell, and a `came_from` dictionary walks the path back from the goal. The app then replays what
  A* explored: each cell flashes white and settles into a color from cyan (first) to pink (last). The shortest path
  draws itself in gold, the explored cells fade back
  ([`animate_opacity`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_opacity)), and the
  pill at the top shows how many milliseconds Python took to find it.
- **Tap a cell** to move the goal (pink) there, **long-press one** to move the start (green): a
  [`GestureDetector`](https://flet.dev/docs/controls/gesturedetector) over the maze turns the
  [`on_tap_up`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_tap_up) and
  [`on_long_press_start`](https://flet.dev/docs/controls/gesturedetector#flet.GestureDetector.on_long_press_start)
  positions into a row and a column. Solve again to see A* head for the new goal.
- **Small, Medium, Large** in a [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton) carve a new maze
  of 11 × 16, 15 × 22 or 21 × 31 cells. The cell size follows the board's size
  ([`on_resize`](https://flet.dev/docs/controls/canvas#flet.canvas.Canvas.on_resize)), so the maze fills any window
  and is redrawn when the window changes.
- The board is six [`Canvas`](https://flet.dev/docs/controls/canvas)es marked
  [isolated](https://flet.dev/docs/cookbook/custom-controls#isolated-controls), each sent only when it changes. The
  newest corridors and explored cells go on a small canvas, sent every frame, and move to a bigger one in batches,
  so a frame sends one small shape instead of the whole maze.

| Android | iOS | Web |
|:---:|:---:|:---:|
| <img src="../.media/maze-solver/android.gif" width="240" alt="Carving a maze, solving it, moving the goal and start and solving again on Android"> | <img src="../.media/maze-solver/ios.gif" width="240" alt="Carving a maze, solving it, moving the goal and start and solving again on an iPhone"> | <img src="../.media/maze-solver/web.gif" width="240" alt="Picking a medium maze, solving it, moving the goal and solving again in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped column. With a mouse, click a cell to move the
goal and hold the button down on one to move the start.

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
- [GestureDetector](https://flet.dev/docs/controls/gesturedetector)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [Isolated controls](https://flet.dev/docs/cookbook/custom-controls#isolated-controls)

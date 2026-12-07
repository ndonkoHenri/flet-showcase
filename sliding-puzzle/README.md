# Sliding puzzle

The 15 puzzle (or the smaller 8 puzzle): tap a tile next to the gap and it glides in. Shuffle the board, try to put
it back in order, or let IDA* find the shortest way home and play it for you. The solver is under 80 lines of plain
Python.

- **The board** is a [`Stack`](https://flet.dev/docs/controls/stack) of tiles, each a
  [`Container`](https://flet.dev/docs/controls/container) placed by `left` and `top`. With
  [`animate_position`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_position), changing
  those makes the tile glide to its new spot. The board's
  [`on_size_change`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.on_size_change) gives its width,
  so the tiles fit any screen. Each tile's color comes from its home spot: a solved board is one smooth gradient.
- **Tap a tile** next to the gap to slide it ([`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click)).
  On a computer, the arrow keys slide the tile on that side of the gap
  ([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)). The MOVES chip counts
  your moves.
- **Shuffle** makes 36 random moves, never undoing the last one, so the board looks scrambled but stays quick to
  solve.
- **Solve** runs IDA*: a depth-first search that drops a path once the moves made plus the Manhattan distance (how
  far every tile is from home) pass a bound, and raises the bound until the search reaches the goal. The search runs
  in a thread (`asyncio.to_thread`) while a [`ProgressRing`](https://flet.dev/docs/controls/progressring) says
  "Thinking…", then the tiles play the solution, one move at a time. The BEST and SEARCH chips show the shortest
  solution's length, the search time and how many boards it looked at.
- **Deep scrambles** can take IDA* minutes on the 4×4 board: after 3 million boards it gives up and says so. Shuffle
  again, or finish by hand.
- **3×3 or 4×4**: a [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton) builds a new board.
- **Solved**, by you or by IDA*, the board glows and a wave runs across the tiles, each popping with
  [`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale).

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/sliding-puzzle/android.gif" width="240" alt="Shuffling, sliding two tiles by hand, letting IDA* solve the 4x4 board in 32 moves, then shuffling and solving the 3x3 board on Android"> | <img src="../.media/sliding-puzzle/ios.gif" width="240" alt="Shuffling, sliding two tiles by hand, letting IDA* solve the 4x4 board in 32 moves, then shuffling and solving the 3x3 board on an iPhone"> | <img src="../.media/sliding-puzzle/web.gif" width="240" alt="Shuffling, sliding two tiles by hand, letting IDA* solve the 4x4 board, then shuffling and solving the 3x3 board in a browser"> |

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

The static website runs Python inside the browser, which has no threads: there the search runs without one, which
is quick for a shuffled board.

## Learn more

- [Stack docs](https://flet.dev/docs/controls/stack)
- [Container](https://flet.dev/docs/controls/container)
- [LayoutControl](https://flet.dev/docs/controls/layoutcontrol)
- [Animation](https://flet.dev/docs/types/animation)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [ProgressRing](https://flet.dev/docs/controls/progressring)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)

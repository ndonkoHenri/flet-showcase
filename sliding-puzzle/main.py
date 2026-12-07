import asyncio
import colorsys
import random
import sys
import time
from dataclasses import dataclass

import flet as ft

SHUFFLE_MOVES = 36  # random moves per shuffle: deep enough to look scrambled, quick to solve
MAX_BOARDS = 3_000_000  # the solver gives up after looking at this many boards
SHUFFLE_STEP = 0.055  # seconds between shuffle moves
SOLVE_STEP = 0.17  # seconds per move while the solution plays
HAND_MS = 200  # how long a tapped tile takes to slide
GAP, PAD = 8, 10  # between tiles; around them
# Which tile an arrow key slides into the gap: the one below the gap goes up, and so on.
ARROWS = {"Arrow Up": (1, 0), "Arrow Down": (-1, 0), "Arrow Left": (0, 1), "Arrow Right": (0, -1)}

BG, CARD, WELL, LINE = "#F4F2FB", "#FFFFFF", "#ECEAF5", "#E2DFEE"
INK, MUTED, ACCENT, GOOD, WARN = "#1E1B3A", "#7C7896", "#6366F1", "#10B981", "#F59E0B"


# ---- The puzzle and IDA* (plain Python, no Flet) ----
@dataclass(frozen=True)
class Grid:
    """The rules of an n x n puzzle, worked out once."""

    n: int
    goal: tuple[int, ...]  # 1, 2, 3... with the gap (0) last
    neighbors: list[list[int]]  # the cells next to each cell
    distance: list[list[int]]  # distance[tile][cell]: moves from cell to the tile's home


def make_grid(n: int) -> Grid:
    """The goal, neighbors and Manhattan distances of an n x n puzzle."""

    def near(cell: int) -> list[int]:
        """The cells above, below, left and right of `cell`, inside the board."""
        row, col = divmod(cell, n)
        spots = ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1))
        return [r * n + c for r, c in spots if 0 <= r < n and 0 <= c < n]

    cells = range(n * n)
    distance = [[0] * n * n] + [
        [abs((tile - 1) // n - cell // n) + abs((tile - 1) % n - cell % n) for cell in cells]
        for tile in range(1, n * n)
    ]
    return Grid(n, (*range(1, n * n), 0), [near(cell) for cell in cells], distance)


GRIDS = {n: make_grid(n) for n in (3, 4)}


class TooDeep(Exception):
    """The search looked at MAX_BOARDS boards without finding the goal."""


def ida_star(start: list[int], grid: Grid) -> tuple[list[int] | None, int]:
    """The shortest solution (the tiles to slide, in order), or None if it's too deep to find
    quickly, and how many boards the search looked at.

    Depth-first search that gives up on a path once moves made + Manhattan distance exceed a
    bound; the bound starts at the distance and grows to the smallest value that was over it.
    """
    board, path, seen = list(start), [], 0

    def search(moves: int, distance: int, bound: int, gap: int, came_from: int) -> int | bool:
        nonlocal seen
        seen += 1
        if seen > MAX_BOARDS:
            raise TooDeep
        if moves + distance > bound:
            return moves + distance
        if distance == 0:
            return True
        smallest = 1_000
        for cell in grid.neighbors[gap]:
            if cell == came_from:  # never undo the last move
                continue
            tile = board[cell]
            board[gap], board[cell] = tile, 0
            path.append(tile)
            moved = distance - grid.distance[tile][cell] + grid.distance[tile][gap]
            found = search(moves + 1, moved, bound, cell, gap)
            if found is True:
                return True
            smallest = min(smallest, found)
            path.pop()
            board[gap], board[cell] = 0, tile
        return smallest

    start_distance = bound = sum(grid.distance[tile][cell] for cell, tile in enumerate(board))
    try:
        while (found := search(0, start_distance, bound, board.index(0), -1)) is not True:
            bound = found
    except TooDeep:
        return None, seen
    return path, seen


def home_color(tile: int, n: int, lighten: float = 0.0) -> str:
    """The tile's color from its home spot: orange (top left) through pink and violet to blue
    (bottom right), so a solved board is one smooth gradient."""
    row, col = divmod(tile - 1, n)
    hue = (25 - (row + col) / (2 * n - 2) * 175 + (col - row) * 7) % 360
    rgb = colorsys.hls_to_rgb(hue / 360, 0.58, 0.82)
    return "#" + "".join(f"{round((v + (1 - v) * lighten) * 255):02X}" for v in rgb)


# ---- Page-free control builders ----
def make_tile(tile: int, n: int, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A numbered tile, colored by its home spot; it glides whenever its position changes."""
    return ft.Container(
        data=tile,
        on_click=on_click,
        border_radius=18,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[home_color(tile, n, 0.22), home_color(tile, n)],
        ),
        shadow=ft.BoxShadow(
            blur_radius=12,
            offset=ft.Offset(0, 5),
            color=ft.Colors.with_opacity(0.28, home_color(tile, n)),
        ),
        animate_position=ft.Animation(HAND_MS, ft.AnimationCurve.EASE_OUT_CUBIC),
        animate_scale=ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK),
        content=ft.Text(str(tile), weight=ft.FontWeight.W_800, color=ft.Colors.WHITE),
    )


def value_text(value: str) -> ft.Text:
    """The big number in a stat chip."""
    return ft.Text(value, size=21, weight=ft.FontWeight.W_800, color=INK, no_wrap=True)


def note_text(value: str = "") -> ft.Text:
    """The small line under a stat chip's number."""
    return ft.Text(value, size=12, color=MUTED, no_wrap=True)


def stat(label: str, color: str, value: ft.Text, note: ft.Text) -> ft.Container:
    """A chip with a label, a value and a note."""
    return ft.Container(
        expand=True,
        bgcolor=CARD,
        border_radius=16,
        border=ft.Border.all(1, LINE),
        padding=ft.Padding.only(left=12, right=8, top=8, bottom=8),
        content=ft.Column(
            spacing=0,
            tight=True,
            controls=[
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Container(width=7, height=7, border_radius=4, bgcolor=color),
                        ft.Text(label, size=11, weight=ft.FontWeight.W_800, color=MUTED),
                    ],
                ),
                value,
                note,
            ],
        ),
    )


def resting_shadow() -> ft.BoxShadow:
    """The board's soft shadow when it isn't glowing."""
    return ft.BoxShadow(
        blur_radius=28, offset=ft.Offset(0, 10), color=ft.Colors.with_opacity(0.12, INK)
    )


async def main(page: ft.Page):
    page.title = "Sliding puzzle"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    state = {
        "grid": GRIDS[4],
        "board": list(GRIDS[4].goal),
        "side": 340.0,
        "moves": 0,
        "busy": False,
    }
    tiles: dict[int, ft.Container] = {}  # by number, for the current size

    def tile_size() -> float:
        """How wide a tile is on the board as it's drawn now."""
        n = state["grid"].n
        return (state["side"] - 2 * PAD - (n - 1) * GAP) / n

    def spot(cell: int) -> tuple[float, float]:
        """The left and top of a cell on the board."""
        row, col = divmod(cell, state["grid"].n)
        step = tile_size() + GAP
        return PAD + col * step, PAD + row * step

    def layout():
        """Give every well and tile its spot and size; animate_position slides the moved ones."""
        size = tile_size()
        for cell, well in enumerate(board_stack.controls[: len(state["board"])]):
            well.left, well.top = spot(cell)
            well.width = well.height = size
        for cell, tile in enumerate(state["board"]):
            if tile:
                control = tiles[tile]
                control.left, control.top = spot(cell)
                control.width = control.height = size
                control.content.size = size * 0.4

    def new_board(n: int):
        """A solved n x n board: wells for every cell, a tile for every number."""
        grid = GRIDS[n]
        state["grid"], state["board"], state["moves"] = grid, list(grid.goal), 0
        tiles.clear()
        tiles.update({tile: make_tile(tile, n, handle_tile_click) for tile in grid.goal if tile})
        wells = [ft.Container(border_radius=18, bgcolor=WELL) for _ in grid.goal]
        board_stack.controls = [*wells, *tiles.values()]
        show_counts()
        layout()
        show_status("Solved", GOOD, ft.Icons.CHECK_CIRCLE_ROUNDED)

    def show_counts(best: str = "–", best_note: str = "", search: str = "–", search_note: str = ""):
        """Fill the three chips above the board."""
        moves_value.value = str(state["moves"])
        best_value.value, best_value_note.value = best, best_note
        search_value.value, search_value_note.value = search, search_note

    def show_status(text: str, color: str, icon: ft.IconData | None):
        """The pill under the board: an icon, or a spinner while the solver thinks."""
        status_text.value = text
        status_pill.border = ft.Border.all(1.5, color)
        status_icon.visible, thinking.visible = icon is not None, icon is None
        if icon:
            status_icon.icon, status_icon.color = icon, color
        page.update()

    def set_busy(busy: bool):
        """Lock the buttons while the board shuffles or solves itself."""
        state["busy"] = busy
        shuffle_button.disabled = solve_button.disabled = size_picker.disabled = busy
        size_picker.selected = [str(state["grid"].n)]  # undo a click that raced the lock

    def slide(tile: int, ms: int) -> bool:
        """Slide `tile` into the gap if it's next to it; False if it isn't."""
        board, grid = state["board"], state["grid"]
        cell, gap = board.index(tile), board.index(0)
        if gap not in grid.neighbors[cell]:
            return False
        board[gap], board[cell] = tile, 0
        tiles[tile].animate_position = ft.Animation(ms, ft.AnimationCurve.EASE_IN_OUT_CUBIC)
        layout()
        state["moves"] += 1
        moves_value.value = str(state["moves"])
        return True

    async def move_by_hand(tile: int):
        """A tap or an arrow key: slide the tile, and celebrate if that solved it."""
        if state["busy"] or not slide(tile, HAND_MS):
            return
        page.update()
        if tuple(state["board"]) == state["grid"].goal:
            show_status(f"You solved it in {state['moves']} moves", GOOD, ft.Icons.CELEBRATION)
            await glow()

    async def handle_tile_click(e: ft.Event[ft.Container]):
        await move_by_hand(e.control.data)

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.key not in ARROWS:
            return
        n, gap = state["grid"].n, state["board"].index(0)
        row, col = divmod(gap, n)
        row, col = row + ARROWS[e.key][0], col + ARROWS[e.key][1]
        if 0 <= row < n and 0 <= col < n:
            await move_by_hand(state["board"][row * n + col])

    page.on_keyboard_event = handle_keyboard_event

    def handle_size_change(e: ft.Event[ft.SegmentedButton]):
        if state["busy"]:  # it arrived while a shuffle or solve runs: keep the board, show its size
            e.control.selected = [str(state["grid"].n)]
            return
        new_board(int(e.control.selected[0]))

    def handle_board_size_change(e: ft.LayoutSizeChangeEvent):
        state["side"] = e.width
        layout()
        page.update()

    async def handle_shuffle_click():
        set_busy(True)
        state["moves"] = 0
        show_counts()
        show_status("Shuffling…", ACCENT, ft.Icons.SHUFFLE_ROUNDED)
        loop = asyncio.get_running_loop()
        start, came_from = loop.time(), -1
        for i in range(SHUFFLE_MOVES):
            gap = state["board"].index(0)
            near = [cell for cell in state["grid"].neighbors[gap] if cell != came_from]
            slide(state["board"][random.choice(near)], 120)  # never undo the last move
            came_from = gap
            page.update()
            await asyncio.sleep(max(0.0, start + (i + 1) * SHUFFLE_STEP - loop.time()))
        state["moves"] = 0
        show_counts()
        set_busy(False)
        show_status(f"Shuffled with {SHUFFLE_MOVES} random moves", ACCENT, ft.Icons.SHUFFLE_ROUNDED)

    async def handle_solve_click():
        if tuple(state["board"]) == state["grid"].goal:
            return
        set_busy(True)
        show_status("Thinking…", ACCENT, None)
        started = time.perf_counter()
        if sys.platform == "emscripten":  # a static web build (Pyodide) has no threads
            solution, seen = ida_star(state["board"], state["grid"])
        else:  # off the UI loop, so the app stays responsive while it searches
            solution, seen = await asyncio.to_thread(ida_star, state["board"], state["grid"])
        ms = (time.perf_counter() - started) * 1000
        if solution is None:
            show_counts(search=f"{ms / 1000:.1f} s", search_note=f"{seen:,} boards")
            set_busy(False)
            show_status("Too deep to solve quickly: shuffle again", WARN, ft.Icons.HOURGLASS_EMPTY)
            return
        show_counts(str(len(solution)), "moves", f"{ms:.1f} ms", f"{seen:,} boards")
        show_status(
            f"Found {len(solution)} moves, sliding…", ACCENT, ft.Icons.AUTO_FIX_HIGH_ROUNDED
        )
        loop = asyncio.get_running_loop()
        start = loop.time()
        for i, tile in enumerate(solution):  # a steady pace, whatever each update costs
            slide(tile, round(SOLVE_STEP * 1000) - 20)
            page.update()
            await asyncio.sleep(max(0.0, start + (i + 1) * SOLVE_STEP - loop.time()))
        set_busy(False)
        show_status(f"Solved in {len(solution)} moves", GOOD, ft.Icons.CHECK_CIRCLE_ROUNDED)
        await glow()

    async def glow():
        """A wave across the board, corner to corner: each tile pops, then settles."""
        n = state["grid"].n
        board_card.shadow = ft.BoxShadow(
            blur_radius=40, spread_radius=2, color=ft.Colors.with_opacity(0.45, ACCENT)
        )
        for wave in range(2 * n):
            for tile, control in tiles.items():
                row, col = divmod(tile - 1, n)
                control.scale = 1.1 if row + col == wave else 1
            page.update()
            await asyncio.sleep(0.09)
        board_card.shadow = resting_shadow()
        page.update()

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=460,  # phone-shaped, centered in a wide window
                padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
                content=ft.Column(
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            spacing=12,
                            controls=[
                                ft.Column(
                                    expand=True,
                                    spacing=0,
                                    controls=[
                                        ft.Text(
                                            "Sliding puzzle",
                                            size=26,
                                            weight=ft.FontWeight.W_800,
                                            color=INK,
                                        ),
                                        ft.Text(
                                            "IDA* finds the shortest solve", size=14, color=MUTED
                                        ),
                                    ],
                                ),
                                size_picker := ft.SegmentedButton(
                                    selected=["4"],
                                    show_selected_icon=False,
                                    on_change=handle_size_change,
                                    segments=[
                                        ft.Segment(value="3", label="3×3"),
                                        ft.Segment(value="4", label="4×4"),
                                    ],
                                ),
                            ],
                        ),
                        ft.Row(
                            spacing=8,
                            controls=[
                                stat(
                                    "MOVES",
                                    "#F97316",
                                    moves_value := value_text("0"),
                                    note_text("so far"),
                                ),
                                stat(
                                    "BEST",
                                    ACCENT,
                                    best_value := value_text("–"),
                                    best_value_note := note_text(),
                                ),
                                stat(
                                    "SEARCH",
                                    "#0EA5E9",
                                    search_value := value_text("–"),
                                    search_value_note := note_text(),
                                ),
                            ],
                        ),
                        ft.Container(
                            expand=True,
                            alignment=ft.Alignment.CENTER,
                            content=(
                                board_card := ft.Container(
                                    aspect_ratio=1,
                                    bgcolor=CARD,
                                    border_radius=26,
                                    border=ft.Border.all(1, LINE),
                                    shadow=resting_shadow(),
                                    animate=ft.Animation(400),
                                    content=(
                                        board_stack := ft.Stack(
                                            expand=True,
                                            size_change_interval=0,
                                            on_size_change=handle_board_size_change,
                                        )
                                    ),
                                )
                            ),
                        ),
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[
                                status_pill := ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                                    border_radius=20,
                                    bgcolor=CARD,
                                    animate=ft.Animation(250),
                                    content=ft.Row(
                                        spacing=8,
                                        tight=True,
                                        controls=[
                                            status_icon := ft.Icon(
                                                ft.Icons.CHECK_CIRCLE_ROUNDED, size=18
                                            ),
                                            thinking := ft.ProgressRing(
                                                width=16, height=16, stroke_width=2.5, color=ACCENT
                                            ),
                                            status_text := ft.Text(
                                                size=15, weight=ft.FontWeight.W_700, color=INK
                                            ),
                                        ],
                                    ),
                                )
                            ],
                        ),
                        ft.Row(
                            spacing=10,
                            controls=[
                                shuffle_button := ft.OutlinedButton(
                                    "Shuffle",
                                    icon=ft.Icons.SHUFFLE_ROUNDED,
                                    expand=True,
                                    height=54,
                                    on_click=handle_shuffle_click,
                                ),
                                solve_button := ft.FilledButton(
                                    "Solve",
                                    icon=ft.Icons.AUTO_FIX_HIGH_ROUNDED,
                                    expand=True,
                                    height=54,
                                    on_click=handle_solve_click,
                                ),
                            ],
                        ),
                    ],
                ),
            ),
        )
    )

    new_board(4)


if __name__ == "__main__":
    ft.run(main)

import asyncio
import math
import random
import time
from heapq import heappop, heappush

import flet as ft
import flet.canvas as cv

SIZES = {"Small": (16, 11), "Medium": (22, 15), "Large": (31, 21)}  # rows, columns
FIRST_SIZE = "Large"
FPS = 30
CARVE_SECONDS, PATH_SECONDS = 4.0, 1.0
SEARCH_SPEED, SEARCH_SECONDS = 100, 4.0  # the search shows 100 cells a second, for 4 s at most
WALL = 0.36  # wall thickness, as a fraction of a cell

BG, PANEL, CORRIDOR, DOTS = "#060913", "#0C1122", "#1C2647", "#1A2342"
INK, MUTED, SNAKE, SNAKE_HEAD = "#F1F5FF", "#8A94B2", "#8B5CF6", "#E9D5FF"
GREEN, PINK = "#34D399", "#FB7185"
TRAIL = ["#22D3EE", "#3B82F6", "#8B5CF6", "#EC4899"]  # visited cells, from first to last
GOLD_GLOW, GOLD, GOLD_CORE = "#F59E0B", "#FCD34D", "#FFFBEB"

Cell = tuple[int, int]
Step = tuple[Cell, Cell] | None  # dig from a cell into a new one, or None: back up one cell
Visit = tuple[Cell | None, Cell]  # where A* came from, and the cell


def carve_steps(rows: int, cols: int) -> list[Step]:
    """A randomized depth-first search: dig to a random new neighbor, back up at dead ends."""
    seen, stack, steps = {(0, 0)}, [(0, 0)], []
    while stack:
        row, col = stack[-1]
        options = [
            (r, c)
            for r, c in ((row + 1, col), (row - 1, col), (row, col + 1), (row, col - 1))
            if 0 <= r < rows and 0 <= c < cols and (r, c) not in seen
        ]
        if options:
            cell = random.choice(options)
            seen.add(cell)
            steps.append((stack[-1], cell))
            stack.append(cell)
        else:
            stack.pop()
            steps.append(None)
    return steps


def astar(
    passages: dict[Cell, list[Cell]], start: Cell, goal: Cell
) -> tuple[list[Visit], list[Cell]]:
    """A* by Manhattan distance: the cells in the order it visits them, and the shortest path."""

    def guess(cell: Cell) -> int:
        """Steps to the goal through walls: never too many, so A* finds the shortest path."""
        return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])

    cost, came_from, order, done = {start: 0}, {start: None}, [], set()
    queue = [(guess(start), start)]
    while queue:
        _, cell = heappop(queue)  # best guess first
        if cell in done:  # already visited by a shorter way
            continue
        done.add(cell)
        order.append((came_from[cell], cell))
        if cell == goal:
            break
        for nxt in passages[cell]:  # open neighbors
            if cost[cell] + 1 < cost.get(nxt, math.inf):
                cost[nxt], came_from[nxt] = cost[cell] + 1, cell
                heappush(queue, (cost[nxt] + guess(nxt), nxt))
    path, cell = [], goal
    while cell is not None:
        path.append(cell)
        cell = came_from[cell]
    return order, path[::-1]


def blend(stops: list[str], f: float) -> str:
    """The color at `f` (0..1) along a list of hex colors."""
    x = min(max(f, 0.0), 1.0) * (len(stops) - 1)
    i = min(int(x), len(stops) - 2)
    a, b = (tuple(int(c[k : k + 2], 16) for k in (1, 3, 5)) for c in stops[i : i + 2])
    return "#" + "".join(f"{round(u + (v - u) * (x - i)):02X}" for u, v in zip(a, b))


def stroke(color: str, width: float, opacity: float = 1.0) -> ft.Paint:
    """A line paint with round ends and corners."""
    return ft.Paint(
        color=ft.Colors.with_opacity(opacity, color),
        stroke_width=width,
        style=ft.PaintingStyle.STROKE,
        stroke_cap=ft.StrokeCap.ROUND,
        stroke_join=ft.StrokeJoin.ROUND,
    )


def fill(color: str, opacity: float = 1.0) -> ft.Paint:
    """A plain fill paint."""
    return ft.Paint(color=ft.Colors.with_opacity(opacity, color))


def value_text() -> ft.Text:
    """A big number in a stat card, "–" until there is one."""
    return ft.Text("–", size=22, weight=ft.FontWeight.W_800, color=INK)


def stat(label: str, value: ft.Text, color: str) -> ft.Container:
    """A small card: a colored dot and a label over `value`."""
    return ft.Container(
        expand=True,
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
        border_radius=14,
        bgcolor=PANEL,
        border=ft.Border.all(1, "#18213D"),
        content=ft.Column(
            spacing=0,
            controls=[
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Container(width=8, height=8, border_radius=4, bgcolor=color),
                        ft.Text(label, size=13, color=MUTED),
                    ],
                ),
                value,
            ],
        ),
    )


def tile(
    label: str,
    icon: ft.IconData,
    on_click: ft.ControlEventHandler[ft.Container],
    color: str,
    filled: bool = False,
) -> ft.Container:
    """A big rounded button in `color`; `filled` for the main one."""
    ink = BG if filled else INK
    return ft.Container(
        expand=True,
        height=56,
        border_radius=16,
        bgcolor=color if filled else PANEL,
        border=ft.Border.all(1.5, color),
        on_click=on_click,
        content=ft.Row(
            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=20, color=ink),
                ft.Text(label, size=15, weight=ft.FontWeight.W_700, color=ink),
            ],
        ),
    )


def header(pill: ft.Control) -> ft.Container:
    """The title, with the phase pill on the right."""
    return ft.Container(
        height=64,
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Column(
                    expand=True,
                    spacing=0,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Maze + A*", size=28, weight=ft.FontWeight.W_800, color=INK),
                        ft.Text("DFS digs it, A* solves it", size=15, color=MUTED),
                    ],
                ),
                pill,
            ],
        ),
    )


@ft.control(isolated=True)
class Layer(cv.Canvas):
    """A Canvas that page.update() skips: it's sent only when it changes, with its own update()."""


async def main(page: ft.Page):
    page.title = "Maze + A*"
    page.padding = 0
    page.bgcolor = BG
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.DARK
    page.dark_theme = ft.Theme(color_scheme_seed=SNAKE)

    state = {
        "run": 0,  # bumped by each new maze, search or move: older animations stop
        "rows": SIZES[FIRST_SIZE][0],
        "cols": SIZES[FIRST_SIZE][1],
        "start": (0, 0),
        "goal": (0, 0),
        "passages": None,  # each cell's open neighbors, once the maze is carved
        "dug": [],  # the corridors: pairs of cells
    }
    grid = {"pitch": 16.0, "left": 0.0, "top": 0.0, "width": 0.0, "height": 0.0}
    page.on_close = lambda: state.update(run=-1)  # stops the animations

    def fit_grid():
        """Size the cells so the maze fills the board, centered."""
        rows, cols = state["rows"], state["cols"]
        pitch = min(grid["width"] / (cols + WALL), grid["height"] / (rows + WALL))
        left, top = (grid["width"] - cols * pitch) / 2, (grid["height"] - rows * pitch) / 2
        grid.update(pitch=pitch, left=left, top=top)

    def center(cell: Cell) -> tuple[float, float]:
        """Where a cell's center is on the board."""
        p = grid["pitch"]
        return grid["left"] + (cell[1] + 0.5) * p, grid["top"] + (cell[0] + 0.5) * p

    def corridor() -> float:
        """How wide a corridor is."""
        return grid["pitch"] * (1 - WALL)

    def lines(pairs: list[tuple[Cell, Cell]], paint: ft.Paint) -> cv.Points:
        """One shape for many corridor pieces: a line between the centers of each pair of cells."""
        return cv.Points(
            points=[center(cell) for pair in pairs for cell in pair],
            point_mode=cv.PointMode.LINES,
            paint=paint,
        )

    def marker(cell: Cell, color: str, scale: float = 1.0) -> list[cv.Circle]:
        """A glowing dot on a cell."""
        x, y = center(cell)
        r = corridor() * scale
        return [
            cv.Circle(x, y, r * 0.75, paint=fill(color, 0.25)),
            cv.Circle(x, y, r * 0.42, paint=fill(color)),
        ]

    def ends() -> list[cv.Circle]:
        """The start (green) and goal (pink) markers."""
        return [*marker(state["start"], GREEN), *marker(state["goal"], PINK)]

    def send_layers():
        """Send every Canvas of the board: page.update() skips them."""
        for layer in (board, dug_old, dug_new, trail_old, trail_new, top):
            layer.update()
        trail_box.update()

    def draw_maze():
        """The panel and its dots, the corridors dug so far and the markers, without a search."""
        for text in (visited_text, path_text):
            show_count(text, None)
        p, w, rows, cols = grid["pitch"], grid["pitch"] - corridor(), state["rows"], state["cols"]
        board.shapes = [
            cv.Rect(
                grid["left"] - w / 2,
                grid["top"] - w / 2,
                cols * p + w,
                rows * p + w,
                border_radius=12,
                paint=fill(PANEL),
            ),
            cv.Points(
                points=[center((r, c)) for r in range(rows) for c in range(cols)],
                point_mode=cv.PointMode.POINTS,
                paint=ft.Paint(color=DOTS, stroke_width=3, stroke_cap=ft.StrokeCap.ROUND),
            ),
        ]
        dug_old.shapes = [lines(state["dug"], stroke(CORRIDOR, corridor()))] if state["dug"] else []
        dug_new.shapes, trail_old.shapes, trail_new.shapes = [], [], []
        top.shapes = ends() if state["passages"] else []
        trail_box.opacity = 1
        send_layers()

    def add_shape(new: Layer, old: Layer, shape: cv.Shape):
        """Add `shape` to `new`; at 10 shapes, all but the newest move to `old`."""
        new.shapes.append(shape)
        if len(new.shapes) >= 10:
            old.shapes.extend(new.shapes[:-1])
            new.shapes = new.shapes[-1:]
            old.update()

    def show_count(text: ft.Text, value: int | None):
        """Show a stat, "–" for none."""
        text.value = "–" if value is None else str(value)
        text.update()

    def show_phase(phase: str, color: str):
        """Show what's happening in the pill at the top."""
        phase_text.value = phase
        phase_pill.border, phase_dot.bgcolor = ft.Border.all(1.5, color), color
        phase_pill.update()

    async def frames(count: int, run: int):
        """Yield `count` frame numbers at FPS on a steady clock; stop if a newer run started."""
        loop = asyncio.get_running_loop()
        next_frame = loop.time()
        for frame in range(count):
            if state["run"] != run:
                return
            yield frame
            next_frame += 1 / FPS
            await asyncio.sleep(max(0.0, next_frame - loop.time()))

    async def new_maze():
        """Carve a new maze, step by step: the violet snake is the search's stack."""
        state["run"] += 1
        run, rows, cols = state["run"], state["rows"], state["cols"]
        steps = carve_steps(rows, cols)
        passages: dict[Cell, list[Cell]] = {(r, c): [] for r in range(rows) for c in range(cols)}
        state.update(start=(0, 0), goal=(rows - 1, cols - 1), passages=None, dug=[])
        fit_grid()
        draw_maze()
        snake = cv.Points(  # the search's stack: a cell is added as it's dug, removed at dead ends
            points=[center((0, 0))],
            point_mode=cv.PointMode.POLYGON,
            paint=stroke(SNAKE, corridor() * 0.62, 0.9),
        )
        head = marker((0, 0), SNAKE_HEAD, 1.1)
        top.shapes = [snake, *head, *marker((0, 0), GREEN)]
        top.update()
        show_phase("Carving", SNAKE)
        per_frame = math.ceil(len(steps) / (CARVE_SECONDS * FPS))
        async for frame in frames(math.ceil(len(steps) / per_frame), run):
            dug = []
            for step in steps[frame * per_frame : (frame + 1) * per_frame]:
                if step is None:  # a dead end: back up
                    snake.points.pop()
                    continue
                a, b = step
                passages[a].append(b)
                passages[b].append(a)
                dug.append(step)
                snake.points.append(center(b))
            if dug:
                state["dug"].extend(dug)
                add_shape(dug_new, dug_old, lines(dug, stroke(CORRIDOR, corridor())))
                dug_new.update()
            if snake.points:  # the head follows the end of the snake
                for dot in head:
                    dot.x, dot.y = snake.points[-1]
            top.update()
            show_count(carved_text, len(state["dug"]) + 1)
        if state["run"] != run:
            return
        state["passages"] = passages
        top.shapes = ends()
        top.update()
        show_phase("Ready", GREEN)

    async def solve():
        """Run A*, then replay what it explored and draw the shortest path in gold."""
        if not (passages := state["passages"]):
            return
        state["run"] += 1
        run = state["run"]
        started = time.perf_counter()
        order, path = astar(passages, state["start"], state["goal"])
        ms = (time.perf_counter() - started) * 1000
        trail_old.shapes, trail_new.shapes = [], []
        width, flash, color = corridor() * 0.72, None, TRAIL[0]
        frame_count = round(FPS * min(SEARCH_SECONDS, 1 + len(order) / SEARCH_SPEED))
        top.shapes = ends()
        trail_box.opacity = 1
        send_layers()
        show_count(path_text, None)
        show_phase("Searching", TRAIL[1])
        per_frame = len(order) / frame_count
        async for frame in frames(frame_count, run):
            batch = order[round(frame * per_frame) : round((frame + 1) * per_frame)]
            if flash:  # the cells of the last frame settle into their color
                flash.paint = stroke(color, width)
                flash = None
            if batch:  # new cells flash white
                flash = lines(
                    [(parent or cell, cell) for parent, cell in batch], stroke("#FFFFFF", width)
                )
                color = blend(TRAIL, frame / frame_count)
                add_shape(trail_new, trail_old, flash)
            trail_new.update()
            show_count(visited_text, round((frame + 1) * per_frame))
        if state["run"] != run:
            return
        if flash:  # the last cells settle too
            flash.paint = stroke(color, width)
            trail_new.update()
        gold = [
            cv.Points(points=[], point_mode=cv.PointMode.POLYGON, paint=paint)
            for paint in (
                stroke(GOLD_GLOW, corridor() * 0.95, 0.4),
                stroke(GOLD, corridor() * 0.45),
                stroke(GOLD_CORE, corridor() * 0.14),
            )
        ]
        top.shapes = [*gold, *ends()]
        show_phase("Tracing", GOLD)
        shown = 0
        async for frame in frames(round(PATH_SECONDS * FPS), run):
            upto = max(2, round(len(path) * (frame + 1) / (PATH_SECONDS * FPS)))
            points = [center(cell) for cell in path[shown:upto]]
            for layer in gold:
                layer.points.extend(points)
            shown = upto
            top.update()
            show_count(path_text, min(upto, len(path)))
        if state["run"] != run:
            return
        trail_box.opacity = 0.4  # the explored trail steps back, the path stays
        trail_box.update()
        show_phase(f"Solved in {ms:.1f} ms", GOLD)

    def clear_search():
        """Stop a search that's running, and show the maze without it."""
        state["run"] += 1
        draw_maze()
        show_phase("Ready", GREEN)

    def move(which: str, position: ft.Offset | None):
        """Put the start or the goal on the cell at `position`, and clear the last search."""
        if not state["passages"] or position is None:
            return  # still carving
        pitch = grid["pitch"]
        cell = (int((position.y - grid["top"]) // pitch), int((position.x - grid["left"]) // pitch))
        other = state["goal" if which == "start" else "start"]
        if not (0 <= cell[0] < state["rows"] and 0 <= cell[1] < state["cols"]) or cell == other:
            return
        state[which] = cell
        clear_search()

    def handle_resize(e: cv.CanvasResizeEvent):
        grid.update(width=e.width, height=e.height)
        fit_grid()
        if state["passages"]:
            clear_search()  # the finished maze, redrawn to the new size
        else:  # not carved yet, or carving at the old size: start over
            page.run_task(new_maze)

    def handle_tap_up(e: ft.TapEvent[ft.GestureDetector]):
        move("goal", e.local_position)

    def handle_long_press_start(e: ft.LongPressStartEvent[ft.GestureDetector]):
        move("start", e.local_position)

    async def handle_size_change(e: ft.Event[ft.SegmentedButton]):
        state["rows"], state["cols"] = SIZES[e.control.selected[0]]
        await new_maze()

    page.add(
        ft.SafeArea(
            expand=True,
            minimum_padding=ft.Padding.only(left=16, right=16, top=8, bottom=12),
            content=ft.Column(
                width=440,
                expand=True,
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    header(
                        phase_pill := ft.Container(
                            padding=ft.Padding.symmetric(horizontal=12, vertical=7),
                            border_radius=20,
                            bgcolor=PANEL,
                            border=ft.Border.all(1.5, "#26304F"),
                            animate=ft.Animation(250),
                            content=ft.Row(
                                spacing=7,
                                tight=True,
                                controls=[
                                    phase_dot := ft.Container(
                                        width=8, height=8, border_radius=4, bgcolor=MUTED
                                    ),
                                    phase_text := ft.Text(
                                        "Getting ready",
                                        size=14,
                                        weight=ft.FontWeight.W_700,
                                        color=INK,
                                    ),
                                ],
                            ),
                        )
                    ),
                    # Tap a cell to move the goal there, long-press it for the start.
                    ft.GestureDetector(
                        expand=True,
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap_up=handle_tap_up,
                        on_long_press_start=handle_long_press_start,
                        content=ft.Stack(
                            expand=True,
                            fit=ft.StackFit.EXPAND,
                            controls=[
                                # Corridors and trail: a small Canvas for the newest shapes
                                # (sent every frame) over a bigger one they move to in batches.
                                board := Layer(
                                    expand=True, on_resize=handle_resize, resize_interval=0
                                ),
                                dug_old := Layer(expand=True),
                                dug_new := Layer(expand=True),
                                trail_box := ft.Container(
                                    expand=True,
                                    animate_opacity=ft.Animation(700, ft.AnimationCurve.EASE_OUT),
                                    content=ft.Stack(
                                        expand=True,
                                        fit=ft.StackFit.EXPAND,
                                        controls=[
                                            trail_old := Layer(expand=True),
                                            trail_new := Layer(expand=True),
                                        ],
                                    ),
                                ),
                                top := Layer(expand=True),
                            ],
                        ),
                    ),
                    ft.Row(
                        [
                            stat("Carved", carved_text := value_text(), SNAKE),
                            stat("Visited", visited_text := value_text(), TRAIL[0]),
                            stat("Path", path_text := value_text(), GOLD),
                        ],
                        spacing=8,
                    ),
                    ft.SegmentedButton(
                        selected=[FIRST_SIZE],
                        show_selected_icon=False,
                        segments=[ft.Segment(value=name, label=name) for name in SIZES],
                        on_change=handle_size_change,
                    ),
                    ft.Row(
                        [
                            tile("New maze", ft.Icons.GRID_VIEW_ROUNDED, new_maze, SNAKE),
                            tile("Solve with A*", ft.Icons.ROUTE_ROUNDED, solve, GOLD, filled=True),
                        ],
                        spacing=10,
                    ),
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)

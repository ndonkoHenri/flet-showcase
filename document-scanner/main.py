import asyncio
import os
from dataclasses import dataclass
from pathlib import Path

import cv2
import flet as ft
import flet.canvas as cv
import numpy as np

OTSU = cv2.THRESH_BINARY + cv2.THRESH_OTSU
GAUSS = cv2.ADAPTIVE_THRESH_GAUSSIAN_C
BIN = cv2.THRESH_BINARY
MAX_SIDE = 1600  # bigger photos are shrunk first: quicker to scan and to show
LONG_SIDE = 1100  # the flat page's long side, in pixels
GRAB = 36  # how close to a corner (in points) a finger or mouse must land to drag it
STEPS = [  # (name, what the main button does next, its icon)
    ("Photo", "Find the page", ft.Icons.CROP_FREE),
    ("Outline", "Pull it flat", ft.Icons.CROP_PORTRAIT),
    ("Flat", "Clean it up", ft.Icons.CONTRAST),
    ("Clean", "Save the scan", ft.Icons.DOWNLOAD),
]
ACCENT, ACCENT_DARK, INK = "#10B981", "#047857", "#14181F"
MUTED, CARD, DARK = "#667085", "#F2F4F7", "#1D2027"
ACCENT_BGR, DARK_BGR = (129, 185, 16), (39, 32, 29)  # the same colors, as OpenCV wants them


def to_jpg(img: np.ndarray) -> bytes:
    """OpenCV pixels as JPEG bytes, which an ft.Image shows as they are."""
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def decode(data: bytes) -> tuple[np.ndarray, bytes] | None:
    """A photo's bytes as OpenCV pixels (BGR, at most MAX_SIDE) and as JPEG bytes to show."""
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return None
    scale = MAX_SIDE / max(img.shape[:2])
    if scale < 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return img, to_jpg(img)


# The sample photo, opened once for every session.
SAMPLE = decode((Path(__file__).parent / "assets" / "page-photo.jpg").read_bytes())


# --- the scan, step by step ---


def find_corners(page: np.ndarray) -> np.ndarray | None:
    """Corners of the biggest bright area (TL, TR, BR, BL), or None when there's no page."""
    page = cv2.morphologyEx(page, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))  # fill the text
    contours, _ = cv2.findContours(page, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    hull = cv2.convexHull(max(contours, key=cv2.contourArea))
    if cv2.contourArea(hull) < 0.1 * page.size:  # a speck of light, not a page
        return None
    pts = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True).reshape(-1, 2)
    if len(pts) != 4:  # a bent or torn page: take the box around it
        pts = cv2.boxPoints(cv2.minAreaRect(hull))
    pts = pts.astype(np.float32)
    s, d = pts.sum(axis=1), pts[:, 1] - pts[:, 0]
    return np.float32([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]])


def find_page(photo: np.ndarray) -> np.ndarray | None:
    """The page's 4 corners in the photo: bright paper on a darker background."""
    gray = cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY)
    _, page = cv2.threshold(gray, 0, 255, OTSU)
    return find_corners(page)


def guess_corners(photo: np.ndarray) -> np.ndarray:
    """Corners a little inside the photo's edges, for the user to drag onto the page."""
    h, w = photo.shape[:2]
    return np.float32(
        [[0.15 * w, 0.1 * h], [0.85 * w, 0.1 * h], [0.85 * w, 0.9 * h], [0.15 * w, 0.9 * h]]
    )


def sheet_size(corners: np.ndarray) -> tuple[int, int]:
    """Width and height of the flat page: its longest edges, scaled to LONG_SIDE."""
    tl, tr, br, bl = corners
    w = max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))
    h = max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))
    scale = LONG_SIDE / max(w, h)
    return round(w * scale), round(h * scale)


def flatten(photo: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """The page pulled flat and straight, like a scanner sees it."""
    w, h = sheet_size(corners)
    sheet = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(corners, sheet)
    return cv2.warpPerspective(photo, M, (w, h))


def clean(flat: np.ndarray) -> np.ndarray:
    """The flat page in crisp black and white, shadows evened out."""
    gray = cv2.cvtColor(flat, cv2.COLOR_BGR2GRAY)
    return cv2.adaptiveThreshold(gray, 255, GAUSS, BIN, 31, 15)


# --- pictures for the app ---


def to_png(img: np.ndarray) -> bytes:
    """OpenCV pixels as PNG bytes: sharp and small for a black-and-white page."""
    return cv2.imencode(".png", img)[1].tobytes()


def thumb(img: np.ndarray, corners: np.ndarray | None = None) -> bytes:
    """A small JPEG of a step for the strip; with corners, the page's outline drawn on it."""
    scale = 160 / img.shape[1]
    small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    if small.ndim == 2:  # the black-and-white scan
        small = cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)
    if corners is not None:
        points = (corners * scale).astype(np.int32)
        cv2.polylines(small, [points], True, ACCENT_BGR, 2, cv2.LINE_AA)
        for x, y in points:
            cv2.circle(small, (int(x), int(y)), 4, ACCENT_BGR, -1, cv2.LINE_AA)
    return to_jpg(small)


def placement(size: tuple[int, int], box: tuple[float, float]) -> tuple[float, float, float]:
    """Scale and top-left corner of a picture of `size` shown with BoxFit.CONTAIN in `box`."""
    scale = min(box[0] / size[0], box[1] / size[1])
    return scale, (box[0] - size[0] * scale) / 2, (box[1] - size[1] * scale) / 2


def on_screen(points: np.ndarray, size: tuple[int, int], box: tuple[float, float]) -> np.ndarray:
    """Points of a picture of `size` (in its pixels) where they show in `box` (in points)."""
    scale, left, top = placement(size, box)
    return points * scale + np.float32([left, top])


def pull_frames(
    photo: np.ndarray, corners: np.ndarray, box: tuple[float, float], n: int = 10
) -> list[tuple[bytes, np.ndarray]]:
    """Frames of the photo while the page's corners move out to the flat page's (ease-out).

    Each frame fills `box` (2 pixels per point, sharp on most screens) and comes with where the
    corners are in it, for the outline on top.
    """
    h, w = photo.shape[:2]
    start = on_screen(corners, (w, h), box)
    sw, sh = sheet_size(corners)
    end = on_screen(np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]]), (sw, sh), box)
    frames = []
    for k in range(1, n + 1):
        t = 1 - (1 - k / n) ** 3
        points = start + (end - start) * t
        M = cv2.getPerspectiveTransform(corners, points * 2)
        frame = cv2.warpPerspective(
            photo, M, (round(box[0] * 2), round(box[1] * 2)), borderValue=DARK_BGR
        )
        frames.append((to_jpg(frame), points))
    return frames


def outline_shapes(points: np.ndarray, box: tuple[float, float]) -> list[cv.Shape]:
    """The page's outline on the canvas: the table dimmed around it, 4 lines and 4 corner dots."""
    w, h = box
    corners = points.tolist()  # plain floats: Flet can't send NumPy numbers
    tl, tr, br, bl = corners
    # The page's corners go the other way around from the canvas's: under the default
    # nonzero fill rule, that cuts the page out of the dimmed rectangle.
    dim = cv.Path(
        [
            cv.Path.Rect(0, 0, w, h),
            cv.Path.MoveTo(*tl),
            cv.Path.LineTo(*bl),
            cv.Path.LineTo(*br),
            cv.Path.LineTo(*tr),
            cv.Path.Close(),
        ],
        paint=ft.Paint(color=ft.Colors.with_opacity(0.5, ft.Colors.BLACK)),
    )
    line = cv.Path(
        [cv.Path.MoveTo(*tl), cv.Path.LineTo(*tr), cv.Path.LineTo(*br), cv.Path.LineTo(*bl)]
        + [cv.Path.Close()],
        paint=ft.Paint(color=ACCENT, stroke_width=3, style=ft.PaintingStyle.STROKE),
    )
    dot_fill = ft.Paint(color=ft.Colors.WHITE)
    dot_ring = ft.Paint(color=ACCENT, stroke_width=4, style=ft.PaintingStyle.STROKE)
    dots = [cv.Circle(x, y, 11, paint=paint) for x, y in corners for paint in (dot_fill, dot_ring)]
    return [dim, line, *dots]


@dataclass
class Scan:
    """One photo through the steps; a step's results stay None until it's done."""

    name: str  # the start of the saved file's name
    photo: np.ndarray
    photo_jpg: bytes
    corners: np.ndarray | None = None
    found: bool = False  # whether OpenCV found the corners, or the user has to place them
    flat: np.ndarray | None = None
    flat_jpg: bytes | None = None
    scan_png: bytes | None = None

    def done(self) -> int:
        """The last step done: 0 (the photo) to 3 (the clean scan)."""
        if self.scan_png is not None:
            return 3
        if self.flat is not None:
            return 2
        return 0 if self.corners is None else 1

    def forget_from(self, step: int):
        """Drop the results of `step` and the steps after it: they're out of date."""
        if step <= 2:
            self.flat, self.flat_jpg = None, None
        self.scan_png = None

    def picture(self, step: int) -> bytes:
        """What the photo card shows at a step."""
        return [self.photo_jpg, self.photo_jpg, self.flat_jpg, self.scan_png][step]


def step_tile(i: int, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A tile in the step strip: the step's name over a small picture of it, once it's done."""
    return ft.Container(
        data=i,
        expand=True,
        height=84,
        border_radius=14,
        bgcolor=CARD,
        border=ft.Border.all(3, ft.Colors.TRANSPARENT),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        animate=ft.Animation(250),
        on_click=on_click,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.END,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Container(
                    bgcolor="#B3000000",  # dark enough to read on the white scan
                    padding=ft.Padding.symmetric(vertical=2),
                    content=ft.Text(
                        f"{i + 1}  {STEPS[i][0]}",
                        size=12,
                        weight=ft.FontWeight.W_700,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                        no_wrap=True,
                    ),
                )
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Scan a document"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    if page.web:  # a browser shows the app, OpenCV runs in the Python server
        runs_on = "on the server"
    elif page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
        runs_on = "on the phone"
    else:  # ft.PagePlatform.MACOS, WINDOWS or LINUX
        runs_on = "on this computer"

    # Flet drops a service once nothing refers to it: the click handlers keep this one.
    file_picker = ft.FilePicker()
    shown = {
        "scan": None,  # the photo on screen and its steps
        "step": 0,  # the step on screen
        "box": (360.0, 460.0),  # the photo card's size, until the canvas reports it
        "drag": None,  # (corner index, where it was grabbed from) while a corner is dragged
    }

    def show_status(icon: ft.IconData | None, title: str, text: str):
        """The status card: an icon (a spinner when None), a title and a line under it."""
        status_icon.visible, spinner.visible = icon is not None, icon is None
        if icon is not None:
            status_icon.icon = icon
        status.value, detail.value = title, text

    def lock(busy: bool):
        """Lock the buttons and the strip while OpenCV works, and redraw."""
        panel.disabled = busy
        page.update()

    def draw_outline(points: np.ndarray | None = None):
        """Draw the page's outline over the photo (at `points`, else at the found corners)."""
        scan, box = shown["scan"], shown["box"]
        if points is None:
            h, w = scan.photo.shape[:2]
            points = on_screen(scan.corners, (w, h), box)
        canvas.shapes = outline_shapes(points, box)

    def show_step(i: int):
        """Show step i in the card, the status, the strip and the main button."""
        scan = shown["scan"]
        shown["step"] = i
        photo_view.src = scan.picture(i)
        canvas.shapes = []
        if i == 0:
            show_status(ft.Icons.PHOTO_OUTLINED, "A photo of a page", "Find the page to start")
        elif i == 1:
            draw_outline()
            if scan.found:
                show_status(ft.Icons.CROP_FREE, "Page found", "4 corners · drag one to fix it")
            else:
                show_status(ft.Icons.TOUCH_APP, "No page found", "Drag the 4 corners onto the page")
        elif i == 2:
            h, w = scan.flat.shape[:2]
            show_status(
                ft.Icons.CROP_PORTRAIT, "Flat and straight", f"{w} × {h} px, like a scanner"
            )
        else:
            show_status(ft.Icons.CHECK_CIRCLE, "Scanned", "Crisp black and white, ready to save")
        counter.value = f"{i + 1} / 4"
        action_button.content, action_button.icon = STEPS[i][1], STEPS[i][2]
        for tile in strip.controls:
            tile.border = ft.Border.all(3, ACCENT if tile.data == i else ft.Colors.TRANSPARENT)
            tile.opacity = 1 if tile.data <= scan.done() else 0.45
        page.update()

    def set_thumb(i: int, picture: bytes):
        """Put a done step's picture in its tile, and clear the later ones (they're out of date)."""
        for tile in strip.controls[i:]:
            tile.image = None
        strip.controls[i].image = ft.DecorationImage(src=picture, fit=ft.BoxFit.COVER)

    def open_photo(scan: Scan):
        """Start over with a new photo."""
        shown["scan"] = scan
        set_thumb(0, thumb(scan.photo))
        show_step(0)

    async def find_step():
        """Step 1 -> 2: find the page's 4 corners."""
        scan = shown["scan"]
        show_status(None, "Finding the page...", "Bright paper on a darker background")
        lock(True)
        corners, _ = await asyncio.gather(  # at least 0.4 s, so the step can be read
            asyncio.to_thread(find_page, scan.photo), asyncio.sleep(0.4)
        )
        scan.forget_from(2)
        scan.found = corners is not None
        scan.corners = corners if scan.found else guess_corners(scan.photo)
        set_thumb(1, thumb(scan.photo, scan.corners))
        lock(False)
        show_step(1)

    async def flat_step():
        """Step 2 -> 3: pull the page flat, its corners moving out on screen."""
        scan = shown["scan"]
        show_status(None, "Pulling it straight...", "cv2.warpPerspective")
        lock(True)
        scan.forget_from(3)
        scan.flat, frames = await asyncio.gather(
            asyncio.to_thread(flatten, scan.photo, scan.corners),
            asyncio.to_thread(pull_frames, scan.photo, scan.corners, shown["box"]),
        )
        scan.flat_jpg = to_jpg(scan.flat)
        for frame, points in frames:
            photo_view.src = frame
            draw_outline(points)
            page.update()
            await asyncio.sleep(0.05)
        set_thumb(2, thumb(scan.flat))
        lock(False)
        show_step(2)

    async def clean_step():
        """Step 3 -> 4: clean the flat page to black and white."""
        scan = shown["scan"]
        show_status(None, "Cleaning up...", "cv2.adaptiveThreshold")
        lock(True)
        black_white, _ = await asyncio.gather(
            asyncio.to_thread(clean, scan.flat), asyncio.sleep(0.4)
        )
        scan.scan_png = to_png(black_white)
        set_thumb(3, thumb(black_white))
        lock(False)
        show_step(3)

    async def save_scan():
        """Save the clean scan as a PNG file."""
        scan = shown["scan"]
        saved = await file_picker.save_file(
            file_name=f"{scan.name}-scan.png",
            src_bytes=scan.scan_png,  # required on phones and the web, handy on desktop
        )
        if saved:  # None when canceled, and on the web, where the browser downloads it
            page.show_dialog(ft.SnackBar("Scan saved"))

    async def handle_action_click(e: ft.Event[ft.FilledButton]):
        if panel.disabled:  # a second quick click, sent before the buttons were locked
            return
        step = shown["step"]
        if step == 0:
            await find_step()
        elif step == 1:
            await flat_step()
        elif step == 2:
            await clean_step()
        else:
            await save_scan()

    async def handle_pick_click(e: ft.Event[ft.OutlinedButton]):
        files = await file_picker.pick_files(
            file_type=ft.FilePickerFileType.IMAGE,
            with_data=True,  # the bytes, on every platform (the web has no paths)
        )
        if not files:
            return
        photo = await asyncio.to_thread(decode, files[0].bytes)
        if photo is None:
            page.show_dialog(ft.SnackBar(f"Can't read {files[0].name}: try a JPEG or PNG photo"))
            return
        open_photo(Scan(os.path.splitext(files[0].name)[0], *photo))

    def handle_tile_click(e: ft.Event[ft.Container]):
        if e.control.data <= shown["scan"].done():  # a step that's done: look at it again
            show_step(e.control.data)

    def handle_canvas_resize(e: cv.CanvasResizeEvent):
        shown["box"] = (e.width, e.height)
        if shown["step"] == 1 and not panel.disabled:  # keep the outline on the page
            draw_outline()
            canvas.update()

    def handle_pan_down(e: ft.DragDownEvent[ft.GestureDetector]):
        scan = shown["scan"]
        shown["drag"] = None
        if shown["step"] != 1 or panel.disabled:
            return
        h, w = scan.photo.shape[:2]
        points = on_screen(scan.corners, (w, h), shown["box"])
        finger = np.float32([e.local_position.x, e.local_position.y])
        distances = np.linalg.norm(points - finger, axis=1)
        i = int(distances.argmin())
        if distances[i] < GRAB:  # keep the corner where it is under the finger: no jump
            shown["drag"] = (i, points[i] - finger)

    def move_corner(position: ft.Offset):
        """Move the dragged corner with the finger, kept inside the photo."""
        i, offset = shown["drag"]
        scan = shown["scan"]
        h, w = scan.photo.shape[:2]
        scale, left, top = placement((w, h), shown["box"])
        x = (position.x + offset[0] - left) / scale
        y = (position.y + offset[1] - top) / scale
        scan.corners[i] = (min(max(x, 0), w - 1), min(max(y, 0), h - 1))
        draw_outline()
        canvas.update()

    def handle_pan_update(e: ft.DragUpdateEvent[ft.GestureDetector]):
        if shown["drag"] is not None:
            move_corner(e.local_position)

    def handle_pan_end(e: ft.DragEndEvent[ft.GestureDetector]):
        if shown["drag"] is None:
            return
        move_corner(e.local_position)  # drag_interval skips moves: end where the finger lifted
        shown["drag"] = None
        scan = shown["scan"]
        scan.forget_from(2)
        set_thumb(1, thumb(scan.photo, scan.corners))
        show_step(1)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                width=460,  # phone-shaped, centered in a wide window
                padding=ft.Padding.only(left=18, right=18, top=8, bottom=10),
                content=ft.Column(
                    spacing=14,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    controls=[
                        ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    spacing=0,
                                    controls=[
                                        ft.Text(
                                            "Scan a document",
                                            size=28,
                                            weight=ft.FontWeight.W_900,
                                            color=INK,
                                        ),
                                        ft.Text(
                                            f"OpenCV + NumPy · {runs_on}", size=15, color=MUTED
                                        ),
                                    ],
                                ),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                                    border_radius=20,
                                    bgcolor=ft.Colors.with_opacity(0.12, ACCENT),
                                    content=(
                                        counter := ft.Text(
                                            "1 / 4",
                                            size=15,
                                            weight=ft.FontWeight.W_700,
                                            color=ACCENT_DARK,
                                        )
                                    ),
                                ),
                            ],
                        ),
                        ft.Container(
                            expand=True,
                            border_radius=24,
                            bgcolor=DARK,
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                            content=ft.Stack(
                                fit=ft.StackFit.EXPAND,  # the photo and the canvas fill the card
                                controls=[
                                    photo_view := ft.Image(
                                        src=SAMPLE[1],
                                        fit=ft.BoxFit.CONTAIN,
                                        gapless_playback=True,  # no flash between frames
                                    ),
                                    # Over the photo. The outline is placed with the size the
                                    # canvas reports, which changes with the window.
                                    canvas := cv.Canvas(
                                        on_resize=handle_canvas_resize,
                                        content=ft.GestureDetector(
                                            drag_interval=10,  # ms between corner updates
                                            on_pan_down=handle_pan_down,
                                            on_pan_update=handle_pan_update,
                                            on_pan_end=handle_pan_end,
                                            content=ft.Container(),
                                        ),
                                    ),
                                ],
                            ),
                        ),
                        ft.Container(
                            bgcolor=CARD,
                            border_radius=18,
                            padding=ft.Padding.symmetric(vertical=12, horizontal=14),
                            content=ft.Row(
                                spacing=14,
                                controls=[
                                    ft.Container(
                                        width=46,
                                        height=46,
                                        border_radius=23,
                                        alignment=ft.Alignment.CENTER,
                                        bgcolor=ft.Colors.with_opacity(0.12, ACCENT),
                                        content=ft.Stack(
                                            alignment=ft.Alignment.CENTER,
                                            controls=[
                                                status_icon := ft.Icon(
                                                    ft.Icons.PHOTO_OUTLINED,
                                                    size=26,
                                                    color=ACCENT_DARK,
                                                ),
                                                spinner := ft.ProgressRing(
                                                    width=24,
                                                    height=24,
                                                    stroke_width=3,
                                                    color=ACCENT,
                                                    visible=False,
                                                ),
                                            ],
                                        ),
                                    ),
                                    ft.Column(
                                        spacing=1,
                                        expand=True,
                                        controls=[
                                            status := ft.Text(
                                                size=19, weight=ft.FontWeight.W_800, color=INK
                                            ),
                                            detail := ft.Text(
                                                size=15,
                                                color=MUTED,
                                                no_wrap=True,
                                                overflow=ft.TextOverflow.ELLIPSIS,
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ),
                        panel := ft.Column(
                            spacing=14,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            controls=[
                                strip := ft.Row(
                                    spacing=8,
                                    controls=[
                                        step_tile(i, handle_tile_click) for i in range(len(STEPS))
                                    ],
                                ),
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.OutlinedButton(
                                            "Pick a photo",
                                            icon=ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED,
                                            expand=True,
                                            on_click=handle_pick_click,
                                        ),
                                        action_button := ft.FilledButton(
                                            STEPS[0][1],
                                            icon=STEPS[0][2],
                                            expand=True,
                                            on_click=handle_action_click,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ),
        )
    )
    open_photo(Scan("page-photo", *SAMPLE))


if __name__ == "__main__":
    ft.run(main)

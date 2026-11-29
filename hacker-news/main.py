import asyncio
import html
import http.client
import json
import re
import sys
import time
from urllib.request import urlopen

import flet as ft

if sys.platform == "emscripten":  # a static web build: Python runs in the browser (Pyodide)
    from pyodide.http import pyfetch

API = "https://hacker-news.firebaseio.com/v0"
TOP = 30  # stories on the list
COMMENTS, REPLIES = 8, 2  # a thread shows the first comments and the first replies to each
TIMEOUT = 8  # seconds for one request
DEADLINE = 15  # seconds for a whole load, however many requests it makes
# Offline, too slow, or an odd answer: what a load can fail with.
ERRORS = (OSError, ValueError, KeyError, TypeError, TimeoutError, http.client.HTTPException)

BG, CARD, LINE, SKELETON, SHINE = "#F6F5F0", "#FFFFFF", "#E8E4DC", "#E6E1D8", "#F8F6F2"
INK, MUTED, ORANGE, ORANGE_SOFT, ORANGE_LINE = "#1C1917", "#78716C", "#FF6600", "#FFF0E5", "#FFC9A3"
AVATARS = ["#F97316", "#0EA5E9", "#8B5CF6", "#10B981", "#EC4899", "#EAB308", "#6366F1", "#14B8A6"]


def get_json(path: str):
    """One blocking request to the Hacker News API: call it with asyncio.to_thread."""
    with urlopen(f"{API}/{path}.json", timeout=TIMEOUT) as r:
        return json.load(r)


async def fetch(path: str):
    """One API answer without freezing the app."""
    if sys.platform == "emscripten":  # no sockets or threads there: the browser's own fetch
        response = await asyncio.wait_for(pyfetch(f"{API}/{path}.json"), TIMEOUT)
        return await response.json()
    return await asyncio.to_thread(get_json, path)


async def fetch_many(paths: list[str]) -> list[dict]:
    """All the requests at once; failed, deleted and dead items are left out."""
    items = await asyncio.gather(*(fetch(p) for p in paths), return_exceptions=True)
    return [i for i in items if isinstance(i, dict) and not i.get("deleted") and not i.get("dead")]


async def top_stories() -> list[dict]:
    """The ids of the top stories, then the first TOP stories, side by side."""
    ids = await fetch("topstories")
    return await fetch_many([f"item/{i}" for i in ids[:TOP]])


async def thread_of(story: dict) -> list[tuple[dict, list[dict]]]:
    """The story's first comments, and the first replies to each: one gather per level."""
    comments = await fetch_many([f"item/{k}" for k in story.get("kids", [])[:COMMENTS]])
    replies = await fetch_many([f"item/{k}" for c in comments for k in c.get("kids", [])[:REPLIES]])
    by_parent: dict[int, list[dict]] = {}
    for r in replies:
        by_parent.setdefault(r["parent"], []).append(r)
    return [(c, by_parent.get(c["id"], [])) for c in comments]


def plain(text: str) -> str:
    """A comment's HTML as plain text: paragraphs kept, tags dropped, entities decoded."""
    text = re.sub(r"<p>", "\n", text)
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def ago(unix: float) -> str:
    """How long ago, as 5m, 3h or 2d."""
    seconds = max(0, time.time() - unix)
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h"
    return f"{int(seconds // 86400)}d"


def domain(url: str | None) -> str:
    """The site a story links to (Ask HN and the like stay on Hacker News)."""
    if not url or "//" not in url:
        return "news.ycombinator.com"
    return re.sub(r"^www\.", "", url.split("/")[2])


def link(story: dict) -> str:
    """The story's article, or its page on Hacker News when it has none."""
    return story.get("url") or f"https://news.ycombinator.com/item?id={story['id']}"


# ---- Page-free controls ----


def meta(icon: ft.IconData, value: str, color: str = MUTED) -> ft.Row:
    """A small icon and a number."""
    return ft.Row(
        spacing=3,
        tight=True,
        controls=[
            ft.Icon(icon, size=15, color=color),
            ft.Text(value, size=13, weight=ft.FontWeight.W_700, color=color),
        ],
    )


def story_meta(story: dict) -> ft.Row:
    """Points, comments and age."""
    return ft.Row(
        spacing=12,
        controls=[
            meta(ft.Icons.ARROW_UPWARD_ROUNDED, str(story.get("score", 0)), ORANGE),
            meta(ft.Icons.CHAT_BUBBLE_OUTLINE_ROUNDED, str(story.get("descendants", 0))),
            meta(ft.Icons.SCHEDULE_ROUNDED, ago(story.get("time", time.time()))),
        ],
    )


def small(text: str, size: float = 12, color: str = MUTED, **kwargs) -> ft.Text:
    """One line of text that ends in "…" when it doesn't fit."""
    return ft.Text(
        text, size=size, color=color, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, **kwargs
    )


def card(
    content: ft.Control, padding: ft.PaddingValue = 14, edge: str = LINE, **kwargs
) -> ft.Container:
    """A rounded card with a thin `edge`, white unless `kwargs` gives another bgcolor."""
    kwargs.setdefault("bgcolor", CARD)
    return ft.Container(
        content, padding=padding, border=ft.Border.all(1, edge), border_radius=18, **kwargs
    )


def bar(width: float | None = None, height: float = 12) -> ft.Container:
    """A gray stand-in for a line of text."""
    return ft.Container(width=width, height=height, border_radius=6, bgcolor=SKELETON)


def shimmer(content: ft.Control) -> ft.Shimmer:
    """A light that sweeps over gray stand-ins."""
    return ft.Shimmer(content, base_color=SKELETON, highlight_color=SHINE, period=1200)


def skeleton_card() -> ft.Container:
    """A shimmering stand-in for a story card while the stories load."""
    lines = [bar(110, 10), bar(None, 15), bar(170, 15), bar(150, 11)]
    column = ft.Column(lines, expand=True, spacing=9)
    return card(shimmer(ft.Row([bar(22, 18), column], spacing=12)))


def skeleton_comment() -> ft.Container:
    """A shimmering stand-in for a comment."""
    face = ft.Container(width=26, height=26, border_radius=13, bgcolor=SKELETON)
    lines = [ft.Row([face, bar(90)], spacing=8), bar(), bar(), bar(160)]
    return card(shimmer(ft.Column(lines, spacing=9)), padding=12)


def story_card(
    story: dict, rank: int, on_click: ft.ControlEventHandler[ft.Container]
) -> ft.Container:
    """A story on the list, hidden until it slides in."""
    return card(
        data=story,
        on_click=on_click,
        opacity=0,
        offset=ft.Offset(0, 0.25),
        animate_opacity=ft.Animation(280),
        animate_offset=ft.Animation(380, ft.AnimationCurve.EASE_OUT_CUBIC),
        animate=ft.Animation(200),  # the color, when it's tapped
        content=ft.Row(
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Text(str(rank), width=24, size=16, weight=ft.FontWeight.W_900, color=ORANGE),
                ft.Column(
                    expand=True,
                    spacing=5,
                    controls=[
                        small(domain(story.get("url")), weight=ft.FontWeight.W_600),
                        ft.Text(
                            story.get("title", ""),
                            size=16,
                            weight=ft.FontWeight.W_700,
                            color=INK,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        story_meta(story),
                    ],
                ),
            ],
        ),
    )


def avatar(name: str) -> ft.Container:
    """A colored circle with the author's initial."""
    return ft.Container(
        width=26,
        height=26,
        border_radius=13,
        alignment=ft.Alignment.CENTER,
        bgcolor=AVATARS[sum(map(ord, name)) % len(AVATARS)],
        content=ft.Text(
            name[:1].upper(), size=13, weight=ft.FontWeight.W_800, color=ft.Colors.WHITE
        ),
    )


def comment_box(item: dict, reply: bool = False) -> ft.Container:
    """A comment, or an indented reply with a line that ties it to its parent."""
    by = item.get("by", "?")
    box = card(
        bgcolor="#FBFAF7" if reply else CARD,
        padding=ft.Padding.only(left=12, right=12, top=10, bottom=12),
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Row(
                    spacing=8,
                    controls=[
                        avatar(by),
                        small(by, 14, color=INK, weight=ft.FontWeight.W_800, expand=True),
                        small(ago(item.get("time", time.time())), 13),
                    ],
                ),
                ft.Text(
                    plain(item.get("text", "")),
                    size=14.5,
                    color=INK,
                    max_lines=6,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        ),
    )
    if not reply:
        return box
    side = ft.Border(left=ft.BorderSide(2.5, ORANGE_LINE))
    return ft.Container(
        box, margin=ft.Margin.only(left=18), padding=ft.Padding.only(left=12), border=side
    )


def header(on_refresh: ft.ControlEventHandler[ft.IconButton]) -> ft.Container:
    """The list's title: the Y logo, the name and a refresh button."""
    logo = ft.Text("Y", size=24, weight=ft.FontWeight.W_900, color=ft.Colors.WHITE)
    refresh = ft.IconButton(
        ft.Icons.REFRESH_ROUNDED, icon_color=MUTED, tooltip="Refresh", on_click=on_refresh
    )
    return ft.Container(
        padding=ft.Padding.only(left=16, right=8, top=8),
        content=ft.Row(
            spacing=12,
            controls=[
                ft.Container(
                    logo,
                    width=42,
                    height=42,
                    border_radius=11,
                    bgcolor=ORANGE,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        ft.Text("Hacker News", size=26, weight=ft.FontWeight.W_900, color=INK),
                        small(f"Top {TOP} stories, fetched at once", 14),
                    ],
                ),
                refresh,
            ],
        ),
    )


def comments_bar(on_back: ft.ControlEventHandler[ft.IconButton]) -> ft.Container:
    """The thread's title, with a back button."""
    style = ft.ButtonStyle(bgcolor=CARD, side=ft.BorderSide(1, LINE))
    back = ft.IconButton(
        ft.Icons.ARROW_BACK_ROUNDED, icon_color=INK, tooltip="Back", on_click=on_back, style=style
    )
    title = ft.Text("Comments", size=22, weight=ft.FontWeight.W_900, color=INK)
    return ft.Container(
        ft.Row([back, title], spacing=8), padding=ft.Padding.only(left=12, right=16, top=8)
    )


def thread_header(story: dict, on_read: ft.ControlEventHandler[ft.TextButton]) -> ft.Container:
    """The open story above its comments, with a button to read it."""
    return card(
        edge=ORANGE_LINE,
        content=ft.Column(
            spacing=6,
            controls=[
                small(domain(story.get("url")), weight=ft.FontWeight.W_600),
                ft.Text(
                    story.get("title", ""),
                    size=18,
                    weight=ft.FontWeight.W_800,
                    color=INK,
                    max_lines=3,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Row(
                    spacing=12,
                    controls=[
                        story_meta(story),
                        small(f"by {story.get('by', '?')}", 13, expand=True),
                    ],
                ),
                ft.TextButton(
                    "Read the article" if story.get("url") else "Open on Hacker News",
                    icon=ft.Icons.OPEN_IN_NEW_ROUNDED,
                    on_click=on_read,
                    style=ft.ButtonStyle(color=ORANGE, padding=ft.Padding.symmetric(horizontal=8)),
                ),
            ],
        ),
    )


def error_card(error: Exception, on_retry: ft.ControlEventHandler[ft.FilledButton]) -> ft.Container:
    """What went wrong, and a button to try again."""
    if isinstance(error, TimeoutError):
        message = f"No answer within {DEADLINE} seconds"
    else:  # urllib's URLError keeps the cause in `reason`
        message = str(getattr(error, "reason", error)) or type(error).__name__
    return card(
        padding=20,
        content=ft.Column(
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.CLOUD_OFF_ROUNDED, size=44, color=MUTED),
                ft.Text(
                    "Couldn't reach Hacker News", size=18, weight=ft.FontWeight.W_800, color=INK
                ),
                ft.Text(message, size=14, color=MUTED, text_align=ft.TextAlign.CENTER, max_lines=3),
                ft.FilledButton(
                    "Try again",
                    icon=ft.Icons.REFRESH_ROUNDED,
                    on_click=on_retry,
                    style=ft.ButtonStyle(
                        bgcolor=ORANGE, color=ft.Colors.WHITE, icon_color=ft.Colors.WHITE
                    ),
                ),
            ],
        ),
    )


async def main(page: ft.Page):
    page.title = "Hacker News"
    page.padding = 0
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ORANGE)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    desktop = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)
    if page.platform in desktop and not page.web:
        page.window.width, page.window.height = 460, 880  # phone-shaped

    state = {"loading": False, "thread": None}  # thread: the story whose comments are open
    launcher = ft.UrlLauncher()  # keep a reference: Flet drops a service nothing refers to

    def show_status(text: str, icon: ft.IconData | None = ft.Icons.BOLT_ROUNDED):
        """How the last load went in the pill under the title, or a spinner (no icon) while loading."""
        if icon is None:
            pill_icon.content = ft.ProgressRing(width=14, height=14, stroke_width=2.2, color=ORANGE)
        else:
            pill_icon.content = ft.Icon(icon, size=17, color=ORANGE)
        pill_text.value = text

    # ---- The list ----
    async def slide_in(cards: list[ft.Container]):
        """The first cards slide in one after another, the rest (off screen) at once."""
        for i, c in enumerate(cards):
            c.opacity, c.offset = 1, ft.Offset(0, 0)
            if i < 8:
                page.update()
                await asyncio.sleep(0.05)
        page.update()

    async def load_stories():
        """Fetch the top stories, with stand-ins on the first load and an error card if it fails."""
        if state["loading"]:
            return
        state["loading"] = True
        if not stories_list.controls or not stories_list.controls[0].data:  # nothing to keep
            stories_list.controls = [skeleton_card() for _ in range(7)]
        show_status(f"Fetching {TOP} stories…", icon=None)
        page.update()
        start = time.perf_counter()
        try:
            stories = await asyncio.wait_for(top_stories(), DEADLINE)
            if not stories:
                raise ConnectionError("No stories came back")
        except ERRORS as error:
            show_status("Offline", ft.Icons.CLOUD_OFF_ROUNDED)
            stories_list.controls = [error_card(error, load_stories)]
            page.update()
            return
        finally:
            state["loading"] = False
        cards = [story_card(s, i + 1, handle_story_click) for i, s in enumerate(stories)]
        stories_list.controls = cards
        show_status(f"{len(stories)} stories in {time.perf_counter() - start:.1f} s")
        updated_text.value = f"Updated {time.strftime('%H:%M')}"
        await slide_in(cards)

    async def refresh():
        """The same spinner and on_refresh a pull runs: mouse drags don't pull."""
        await refresher.show()

    # ---- The thread: slides in over the list ----
    async def handle_story_click(e: ft.Event[ft.Container]):
        e.control.bgcolor = ORANGE_SOFT  # lights up as the thread slides over it
        await open_thread(e.control.data)

    async def open_thread(story: dict):
        """Slide the story's comments in, with stand-ins while they load."""
        state["thread"] = story
        thread_top.content = thread_header(story, read_article)
        thread_pill.value = "Fetching comments…"
        thread_list.controls = [skeleton_comment() for _ in range(4)]
        panel.offset = ft.Offset(0, 0)
        page.update()
        start = time.perf_counter()
        try:
            thread = await asyncio.wait_for(thread_of(story), DEADLINE)
        except ERRORS as error:
            thread = error
        if state["thread"] is not story:  # went back meanwhile
            return
        if isinstance(thread, Exception):
            thread_pill.value = "Couldn't load the comments"
            thread_list.controls = [error_card(thread, retry_thread)]
        else:
            count = sum(len(replies) for _, replies in thread)
            seconds = time.perf_counter() - start
            thread_pill.value = f"{len(thread)} comments + {count} replies in {seconds:.1f} s"
            thread_list.controls = []
            for comment, replies in thread:
                thread_list.controls.append(comment_box(comment))
                thread_list.controls += [comment_box(reply, reply=True) for reply in replies]
        page.update()

    async def retry_thread():
        """Try the open thread again from its error card."""
        await open_thread(state["thread"])

    def back():
        """Slide the thread out, back to the list."""
        state["thread"] = None
        panel.offset = ft.Offset(1.05, 0)
        for c in stories_list.controls:
            c.bgcolor = CARD
        page.update()

    async def read_article():
        """Open the story's link in the browser (a new tab on the web)."""
        await launcher.launch_url(link(state["thread"]))

    def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.key == "Escape" and state["thread"]:
            back()
        elif e.key == "R" and not (e.ctrl or e.alt or e.meta):  # leave Ctrl+R to the browser
            page.run_task(refresh)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Stack(
                width=560,  # phone-shaped on a phone, a reading column on wide windows
                expand=True,
                fit=ft.StackFit.EXPAND,
                clip_behavior=ft.ClipBehavior.HARD_EDGE,  # hides the thread off to the right
                controls=[
                    ft.Column(
                        spacing=10,
                        controls=[
                            header(refresh),
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=16),
                                content=ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Container(
                                            bgcolor=ORANGE_SOFT,
                                            border_radius=16,
                                            padding=ft.Padding.symmetric(horizontal=12, vertical=7),
                                            content=ft.Row(
                                                spacing=7,
                                                tight=True,
                                                controls=[
                                                    pill_icon := ft.Container(width=16, height=16),
                                                    pill_text := ft.Text(
                                                        size=14,
                                                        weight=ft.FontWeight.W_800,
                                                        color=ORANGE,
                                                    ),
                                                ],
                                            ),
                                        ),
                                        updated_text := small(
                                            "", 13, expand=True, text_align=ft.TextAlign.RIGHT
                                        ),
                                    ],
                                ),
                            ),
                            refresher := ft.RefreshIndicator(
                                expand=True,
                                color=ORANGE,
                                bgcolor=CARD,
                                on_refresh=load_stories,  # the spinner turns until it returns
                                content=(
                                    stories_list := ft.ListView(
                                        spacing=10,
                                        padding=ft.Padding.only(
                                            left=16, right=16, top=4, bottom=16
                                        ),
                                    )
                                ),
                            ),
                        ],
                    ),
                    panel := ft.Container(
                        bgcolor=BG,
                        offset=ft.Offset(1.05, 0),
                        animate_offset=ft.Animation(360, ft.AnimationCurve.EASE_OUT_CUBIC),
                        content=ft.Column(
                            spacing=10,
                            controls=[
                                comments_bar(back),
                                thread_top := ft.Container(
                                    margin=ft.Margin.symmetric(horizontal=16)
                                ),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=18),
                                    content=ft.Row(
                                        spacing=6,
                                        controls=[
                                            ft.Icon(ft.Icons.BOLT_ROUNDED, size=16, color=ORANGE),
                                            thread_pill := small(
                                                "", 13, color=ORANGE, weight=ft.FontWeight.W_800
                                            ),
                                        ],
                                    ),
                                ),
                                thread_list := ft.ListView(
                                    expand=True,
                                    spacing=10,
                                    padding=ft.Padding.only(left=16, right=16, top=4, bottom=20),
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )
    )
    page.on_keyboard_event = handle_keyboard_event
    await load_stories()


if __name__ == "__main__":
    ft.run(main)

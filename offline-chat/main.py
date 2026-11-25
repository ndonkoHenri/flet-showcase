import asyncio
import contextlib
import errno
import functools
import http.client
import os
import shutil
import tempfile
import time
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import flet as ft
from llama_cpp import Llama

# Qwen2.5-0.5B-Instruct (Apache-2.0), 4-bit GGUF: a small chat model llama.cpp runs on a phone.
MODEL_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/"
    "9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf"
)
MODEL_SIZE = 491400032  # bytes
# Downloaded once, into the app's data folder (a temp folder when there's none).
MODEL_PATH = os.path.join(
    os.environ.get("FLET_APP_STORAGE_DATA") or tempfile.gettempdir(),
    "models",
    "qwen2.5-0.5b-instruct-q4_k_m.gguf",
)
SYSTEM = "You are a helpful assistant. Keep answers short."
SUGGESTIONS = [
    "Give me three quick tips to sleep better.",
    "Write a haiku about the sea.",
    "Explain how a rainbow forms, simply.",
]
CONTEXT_SIZE = 2048  # tokens the model reads at once: the chat so far plus its answer
MAX_TOKENS = 400  # the longest answer
ACCENT, INK, MUTED, SOFT, LINE = "#E00050", "#14131A", "#6B6A78", "#F4F3F8", "#EEEDF2"

# One session downloads or loads the model at a time, and the model answers one message at a
# time: in a browser, every tab shares this Python process and its model.
model_lock = asyncio.Lock()
answer_lock = asyncio.Lock()


def size_text(size: int) -> str:
    """Bytes as megabytes: '120 MB'."""
    return f"{size / 1e6:.0f} MB"


def downloaded_size() -> int:
    """Bytes of a download that was paused or stopped."""
    part = MODEL_PATH + ".part"
    return os.path.getsize(part) if os.path.exists(part) else 0


def free_space() -> int:
    """Free bytes on the disk the model goes to."""
    return shutil.disk_usage(os.path.dirname(MODEL_PATH)).free


async def download_model(on_progress: Callable[[int], None]):
    """Download the model once, 1 MB at a time; a paused download resumes where it stopped."""
    async with model_lock:
        if os.path.exists(MODEL_PATH):  # another tab downloaded it meanwhile
            return
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        part = MODEL_PATH + ".part"  # renamed once complete: the app never opens half a file
        done = downloaded_size()
        if done < MODEL_SIZE:
            if MODEL_SIZE - done > free_space():
                raise OSError(errno.ENOSPC, "Not enough room for the model")
            headers = {
                "User-Agent": "FletOfflineChat/1.0 (https://flet.dev)",
                "Range": f"bytes={done}-",
            }
            request = urllib.request.Request(MODEL_URL, headers=headers)
            # Blocking calls run in a thread, so the UI stays live and shows the progress.
            response = await asyncio.to_thread(urllib.request.urlopen, request, timeout=60)
            if response.status != 206:  # the server sends the whole file instead of the rest
                done = 0
            file = await asyncio.to_thread(open, part, "ab" if done else "wb")
            with response, file:
                while chunk := await asyncio.to_thread(response.read, 1 << 20):
                    await asyncio.to_thread(file.write, chunk)
                    done += len(chunk)
                    on_progress(done)
            if done < MODEL_SIZE:
                raise ConnectionError("The connection closed before the end")
        os.replace(part, MODEL_PATH)


@functools.cache
def language_model() -> Llama:
    """Qwen2.5-0.5B-Instruct, loaded once for the whole app and warmed up."""
    # Four threads write the answer and four read the prompt. By default the prompt takes every
    # core, and one busy or slow core then holds up the rest: seconds instead of a fraction of one.
    llm = Llama(
        model_path=MODEL_PATH, n_ctx=CONTEXT_SIZE, n_threads=4, n_threads_batch=4, verbose=False
    )
    llm.create_completion("Hi", max_tokens=1)  # reads the weights into memory
    return llm


def fit_in_context(llm: Llama, messages: list[dict]):
    """Forget the oldest messages until the chat leaves room for a full answer."""

    def size() -> int:  # a few more tokens per message mark where it starts and ends
        return sum(len(llm.tokenize(m["content"].encode(), special=True)) + 5 for m in messages)

    while len(messages) > 2 and size() > CONTEXT_SIZE - MAX_TOKENS:
        del messages[1:3]  # the oldest question and its answer (the system message stays)


def answer_stream(llm: Llama, messages: list[dict]) -> Iterator[str]:
    """The model's reply to the chat, a token at a time, as it writes it."""
    for part in llm.create_chat_completion(
        messages, max_tokens=MAX_TOKENS, temperature=0.7, top_p=0.8, repeat_penalty=1.1, stream=True
    ):
        if words := part["choices"][0]["delta"].get("content"):
            yield words


def avatar(size: int) -> ft.Container:
    """The app's round logo."""
    return ft.Container(
        width=size,
        height=size,
        border_radius=size / 2,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(
            colors=[ACCENT, "#7C3AED"], begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT
        ),
        content=ft.Icon(ft.Icons.AUTO_AWESOME, size=size * 0.5, color=ft.Colors.WHITE),
    )


def chip(icon: ft.IconData, text: str) -> ft.Container:
    """A small rounded pill with an icon and a text."""
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=12, vertical=7),
        border_radius=999,
        bgcolor=SOFT,
        content=ft.Row(
            tight=True,
            spacing=6,
            controls=[
                ft.Icon(icon, size=16, color=MUTED),
                ft.Text(text, size=14, weight=ft.FontWeight.W_600, color=INK),
            ],
        ),
    )


def suggestion(text: str, on_click: ft.ControlEventHandler[ft.Container]) -> ft.Container:
    """A suggested message: a tap sends it."""
    return ft.Container(
        data=text,
        on_click=on_click,
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        border_radius=14,
        border=ft.Border.all(1, LINE),
        content=ft.Row(
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, size=18, color=ACCENT),
                ft.Text(text, size=15, color=INK, expand=True),
            ],
        ),
    )


def user_bubble(text: str) -> ft.Container:
    """The user's message, on the right."""
    return ft.Container(
        alignment=ft.Alignment.CENTER_RIGHT,  # a long message wraps, a short one stays small
        padding=ft.Padding.only(left=48),
        content=ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            bgcolor=INK,
            border_radius=ft.BorderRadius.only(
                top_left=20, top_right=20, bottom_left=20, bottom_right=6
            ),
            content=ft.Text(text, size=17, color=ft.Colors.WHITE, selectable=True),
        ),
    )


@dataclass
class Answer:
    """The model's reply: "Thinking…" until the first words, the words, then a line under it."""

    thinking: ft.Row
    text: ft.Text
    footer: ft.Text
    view: ft.Row

    def add(self, words: str):
        """Add the next streamed words."""
        self.thinking.visible = False
        self.text.value += words

    def finish(self, footer: str, text: str | None = None):
        """Hide "Thinking…" and write the line under the reply (and the reply, when given)."""
        self.thinking.visible = False
        self.footer.value = footer
        if text is not None:
            self.text.value = text


def make_answer() -> Answer:
    """An empty reply bubble, on the left, next to the app's logo."""
    view = ft.Row(
        vertical_alignment=ft.CrossAxisAlignment.START,
        spacing=10,
        controls=[
            avatar(34),
            ft.Column(
                expand=True,
                spacing=6,
                controls=[
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
                        bgcolor=SOFT,
                        border_radius=ft.BorderRadius.only(
                            top_left=6, top_right=20, bottom_left=20, bottom_right=20
                        ),
                        content=ft.Column(
                            spacing=0,
                            controls=[
                                thinking := ft.Row(
                                    spacing=6,
                                    controls=[
                                        ft.ProgressRing(
                                            width=16, height=16, stroke_width=2, color=ACCENT
                                        ),
                                        ft.Text("Thinking…", size=16, color=MUTED, italic=True),
                                    ],
                                ),
                                text := ft.Text("", size=17, color=INK, selectable=True),
                            ],
                        ),
                    ),
                    footer := ft.Text("", size=14, color=MUTED),
                ],
            ),
        ],
    )
    return Answer(thinking, text, footer, view)


async def main(page: ft.Page):
    page.title = "Pocket chat"
    page.padding = 0
    page.bgcolor = ft.Colors.WHITE
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ACCENT)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web and page.platform in (
        ft.PagePlatform.MACOS,
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.LINUX,
    ):
        page.window.width, page.window.height = 430, 860  # phone-shaped
    # Where Python, and so the model, runs.
    where = "on the server" if page.web else "on this device"
    about = (
        "I run on the server, next to the app.\nNo API key, no cloud."
        if page.web
        else "I run on this device.\nNo server, no API key, works offline."
    )

    messages = [{"role": "system", "content": SYSTEM}]  # the chat the model sees
    downloading: asyncio.Task | None = None
    try_again = asyncio.Event()
    busy = False  # the model is answering
    stop_requested = False

    def handle_disconnect(e: ft.Event[ft.Page]):
        nonlocal stop_requested
        # A closed web tab pauses its download (a new tab would write to the same file) and
        # stops its answer (other tabs wait for the model).
        stop_requested = True
        if downloading:
            downloading.cancel()

    def show_step(text: str, done: float | None = None, detail: str = ""):
        """Show a startup step: a line, the bar (moving when `done` is None) and a detail."""
        status.value, bar.value, status_detail.value = text, done, detail
        page.update()

    def show_progress(done: int):
        """Show how far the download is."""
        show_step(
            f"Downloading the model… {done / MODEL_SIZE:.0%}",
            done / MODEL_SIZE,
            f"{size_text(done)} of {size_text(MODEL_SIZE)}, only once",
        )

    # The first launch downloads the model (491 MB), with Cancel and Resume.
    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                width=300,
                expand=True,
                spacing=14,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    avatar(64),
                    ft.Text("Pocket Chat", size=28, weight=ft.FontWeight.W_800, color=INK),
                    status := ft.Text(
                        "Opening the model…",
                        size=17,
                        weight=ft.FontWeight.W_600,
                        color=INK,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    bar := ft.ProgressBar(
                        bar_height=6, border_radius=3, color=ACCENT, bgcolor=LINE
                    ),
                    status_detail := ft.Text(
                        "", size=15, color=MUTED, text_align=ft.TextAlign.CENTER
                    ),
                    cancel_button := ft.TextButton(
                        "Cancel", visible=False, on_click=lambda: downloading.cancel()
                    ),
                    try_again_button := ft.Button(
                        "Resume", icon=ft.Icons.DOWNLOAD, visible=False, on_click=try_again.set
                    ),
                ],
            ),
        )
    )
    page.on_disconnect = handle_disconnect
    while not os.path.exists(MODEL_PATH):
        cancel_button.visible = True
        show_step("Starting the download…", downloaded_size() / MODEL_SIZE, "Once, on first launch")
        downloading = asyncio.create_task(download_model(show_progress))
        await asyncio.wait([downloading])  # until it's done, fails or is canceled
        cancel_button.visible = False
        if os.path.exists(MODEL_PATH):
            break
        done = downloaded_size()
        so_far = f"{size_text(done)} of {size_text(MODEL_SIZE)}"
        try_again_button.content = "Resume" if downloading.cancelled() else "Try again"
        if downloading.cancelled():
            show_step("Download paused", done / MODEL_SIZE, so_far)
        elif isinstance(error := downloading.exception(), OSError) and error.errno == errno.ENOSPC:
            show_step(
                "Not enough room for the model",
                done / MODEL_SIZE,
                f"It needs {size_text(MODEL_SIZE - done)} more and this device has "
                f"{size_text(free_space())} free. Free up some space, then try again.",
            )
        elif isinstance(error, (OSError, http.client.HTTPException)):
            show_step(
                "The download didn't finish",
                done / MODEL_SIZE,
                f"{so_far}. Check the internet connection, then try again. ({error})",
            )
        else:
            raise error
        try_again_button.visible = True
        page.update()
        await try_again.wait()  # until "Resume" or "Try again" is clicked
        try_again.clear()
        try_again_button.visible = False

    show_step("Loading the model…", None, "Into memory, a few seconds")
    try:
        async with model_lock:
            llm = await asyncio.to_thread(language_model)
    except (ValueError, RuntimeError):  # llama.cpp says only that it failed
        show_step("The model didn't load", 0, "This device may be short on memory.")
        return
    page.controls.clear()

    def set_busy(answering: bool):
        """While the model answers, Send turns into Stop and New chat waits."""
        nonlocal busy
        busy = answering
        send_button.icon = ft.Icons.STOP_ROUNDED if busy else ft.Icons.ARROW_UPWARD_ROUNDED
        send_button.tooltip = "Stop" if busy else "Send"
        new_chat_button.disabled = busy
        page.update()

    def new_chat():
        """Forget the conversation and show the welcome screen."""
        del messages[1:]
        chat.controls.clear()
        chat.visible, welcome.visible = False, True
        page.update()

    async def send(text: str):
        """Send a message, then stream the model's answer into the chat."""
        nonlocal stop_requested
        text = text.strip()
        if not text or busy:
            return
        stop_requested = False
        field.value = ""
        welcome.visible, chat.visible = False, True
        answer = make_answer()
        chat.controls += [user_bubble(text), answer.view]
        messages.append({"role": "user", "content": text})
        set_busy(True)
        tokens = 0
        try:
            async with answer_lock:
                fit_in_context(llm, messages)
                start = time.perf_counter()
                with contextlib.closing(answer_stream(llm, messages)) as stream:
                    # One token at a time, in a thread: each shows up as soon as it's written.
                    while (
                        not stop_requested
                        and (words := await asyncio.to_thread(next, stream, None)) is not None
                    ):
                        answer.add(words)
                        tokens += 1
                        page.update()
            seconds = time.perf_counter() - start
        except ValueError as error:  # a message longer than the model can read at once
            messages.pop()
            answer.finish("No answer", f"That's too long for me. ({error})")
        else:
            messages.append({"role": "assistant", "content": answer.text.value})
            if stop_requested:
                answer.finish(
                    f"Stopped after {tokens} {'token' if tokens == 1 else 'tokens'}",
                    answer.text.value or "…",
                )
            else:
                answer.finish(f"{tokens} tokens in {seconds:.1f} s, generated {where}")
        finally:
            set_busy(False)

    async def handle_suggestion_click(e: ft.Event[ft.Container]):
        await send(e.control.data)

    async def handle_field_submit(e: ft.Event[ft.TextField]):
        await send(field.value)

    async def handle_send_click(e: ft.Event[ft.IconButton]):
        nonlocal stop_requested
        if busy:  # Send is Stop while the model answers
            stop_requested = True
        else:
            await send(field.value)

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Container(
                expand=True,
                max_width=480,  # fills a phone, stays phone-shaped on wide windows
                content=ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        ft.Container(
                            padding=ft.Padding.only(left=20, right=12, top=10, bottom=12),
                            content=ft.Column(
                                spacing=12,
                                controls=[
                                    ft.Row(
                                        spacing=12,
                                        controls=[
                                            avatar(44),
                                            ft.Column(
                                                spacing=0,
                                                expand=True,
                                                controls=[
                                                    ft.Text(
                                                        "Pocket Chat",
                                                        size=26,
                                                        weight=ft.FontWeight.W_800,
                                                        color=INK,
                                                    ),
                                                    ft.Text(
                                                        "Qwen2.5 0.5B Instruct",
                                                        size=15,
                                                        color=MUTED,
                                                    ),
                                                ],
                                            ),
                                            new_chat_button := ft.IconButton(
                                                ft.Icons.ADD_COMMENT_OUTLINED,
                                                icon_color=INK,
                                                tooltip="New chat",
                                                on_click=new_chat,
                                            ),
                                        ],
                                    ),
                                    ft.Row(
                                        spacing=8,
                                        scroll=ft.ScrollMode.HIDDEN,
                                        controls=[
                                            chip(ft.Icons.MEMORY_ROUNDED, "llama.cpp"),
                                            chip(ft.Icons.SD_STORAGE_OUTLINED, "491 MB"),
                                            chip(ft.Icons.DNS_ROUNDED, "On the server")
                                            if page.web
                                            else chip(ft.Icons.CLOUD_OFF_ROUNDED, "No server"),
                                        ],
                                    ),
                                ],
                            ),
                        ),
                        ft.Divider(height=1, color=LINE),
                        welcome := ft.Container(
                            expand=True,
                            padding=ft.Padding.symmetric(horizontal=16),
                            content=ft.Column(
                                expand=True,
                                scroll=ft.ScrollMode.AUTO,  # room for the phone's keyboard
                                alignment=ft.MainAxisAlignment.CENTER,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=10,
                                controls=[
                                    avatar(72),
                                    ft.Container(height=6),
                                    ft.Text(
                                        "Ask me anything",
                                        size=26,
                                        weight=ft.FontWeight.W_800,
                                        color=INK,
                                    ),
                                    ft.Text(
                                        about, size=16, color=MUTED, text_align=ft.TextAlign.CENTER
                                    ),
                                    ft.Container(height=6),
                                    *[suggestion(s, handle_suggestion_click) for s in SUGGESTIONS],
                                ],
                            ),
                        ),
                        chat := ft.ListView(
                            expand=True,
                            spacing=14,
                            padding=ft.Padding.symmetric(horizontal=16, vertical=16),
                            auto_scroll=True,
                            visible=False,
                        ),
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                            border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                            content=ft.Row(
                                spacing=10,
                                controls=[
                                    field := ft.TextField(
                                        hint_text="Message",
                                        expand=True,
                                        bgcolor=SOFT,
                                        border=ft.OutlineInputBorder(
                                            border_radius=26,
                                            side=ft.BorderSide(0, ft.Colors.TRANSPARENT),
                                        ),
                                        content_padding=ft.Padding.symmetric(
                                            horizontal=20, vertical=14
                                        ),
                                        text_size=17,
                                        on_submit=handle_field_submit,
                                    ),
                                    send_button := ft.IconButton(
                                        ft.Icons.ARROW_UPWARD_ROUNDED,
                                        icon_color=ft.Colors.WHITE,
                                        bgcolor=ACCENT,
                                        icon_size=24,
                                        width=52,
                                        height=52,
                                        tooltip="Send",
                                        on_click=handle_send_click,
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)

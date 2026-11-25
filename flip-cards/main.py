import asyncio
import math
import random
from collections.abc import Callable
from dataclasses import dataclass

import flet as ft


@dataclass
class Card:
    """One flashcard: a question on the front, its answer on the back."""

    question: str
    badge: str  # a short label in the colored circle
    topic: str
    answer: str
    note: str  # a line under the answer


@dataclass
class Deck:
    """A named set of cards that share the line above the question."""

    title: str
    prompt: str
    cards: list[Card]


DECKS = {
    "Capitals": Deck(
        "Capitals of the world",
        "What is the capital of",
        [
            Card("Australia", "AU", "Oceania", "Canberra", "Picked over Sydney and Melbourne."),
            Card("Canada", "CA", "North America", "Ottawa", "Picked by Queen Victoria in 1857."),
            Card("Brazil", "BR", "South America", "Brasília", "Built from scratch by 1960."),
            Card("Japan", "JP", "Asia", "Tokyo", "Called Edo until 1868."),
            Card("Kenya", "KE", "Africa", "Nairobi", "Began as a railway depot in 1899."),
            Card("Norway", "NO", "Europe", "Oslo", "Called Kristiania until 1925."),
            Card("Peru", "PE", "South America", "Lima", "Founded by Francisco Pizarro in 1535."),
            Card("Egypt", "EG", "Africa", "Cairo", "Sits on the Nile, just south of its delta."),
        ],
    ),
    "Spanish": Deck(
        "Spanish words",
        "What does this mean?",
        [  # the badge shows the article (la, el) or the kind of word
            Card("manzana", "la", "Food", "apple", "It also means a city block."),
            Card("perro", "el", "Animals", "dog", "A puppy is un cachorro."),
            Card("biblioteca", "la", "Places", "library", "A bookshop is una librería."),
            Card("embarazada", "adj", "False friends", "pregnant", "It doesn't mean embarrassed!"),
            Card("mariposa", "la", "Animals", "butterfly", "It's the swimming stroke too."),
            Card("mercado", "el", "Places", "market", "A supermarket is un supermercado."),
            Card("aprender", "verb", "Verbs", "to learn", "To teach is enseñar."),
            Card("sol", "el", "Weather", "sun", "Hace sol means it's sunny."),
        ],
    ),
}
PALETTES = [("#4F46E5", "#9333EA"), ("#0284C7", "#0D9488"), ("#E11D48", "#F97316")]
INK, MUTED, TRACK, SHADE = "#1E1B4B", "#6B7280", "#E0E7FF", "#0B0A1F"
SHADOW = ft.Colors.with_opacity(0.22, "#312E81")
LIGHT_SHADOW = ft.Colors.with_opacity(0.1, "#312E81")
GREEN, GREEN_SOFT, ORANGE, ORANGE_SOFT = "#16A34A", "#DCFCE7", "#C2410C", "#FFEDD5"
WHITE, SOFT_WHITE = ft.Colors.WHITE, ft.Colors.with_opacity(0.85, ft.Colors.WHITE)
PERSPECTIVE = 0.0009  # how strongly the near edge grows: Matrix4 entry (3, 2)
THRESHOLD = 90  # pixels: let go of a dragged card past this and it moves on
FLICK = 700  # pixels per second: a faster flick moves on before the threshold


def ease_in_out(t: float) -> float:
    """Slow, fast, slow: for the flip."""
    return 4 * t**3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t: float) -> float:
    """Fast, then slow: for a card that rises or slides back."""
    return 1 - (1 - t) ** 3


def ease_in(t: float) -> float:
    """Slow, then fast: for a card that is thrown off."""
    return t**3


def text(value: str, size: int, color: str, weight: ft.FontWeight = ft.FontWeight.W_800) -> ft.Text:
    """A bold text, centered when it wraps."""
    return ft.Text(value, size=size, color=color, weight=weight, text_align=ft.TextAlign.CENTER)


def pill(content: ft.Control, bgcolor: str) -> ft.Container:
    """A rounded label."""
    padding = ft.Padding.symmetric(horizontal=12, vertical=5)
    return ft.Container(content=content, bgcolor=bgcolor, border_radius=20, padding=padding)


def counter(icon: ft.IconData, value: ft.Text, color: str, bgcolor: str) -> ft.Container:
    """A score pill: an icon and a number."""
    return pill(
        ft.Row([ft.Icon(icon, size=17, color=color), value], tight=True, spacing=5), bgcolor
    )


def big_button(
    label: str,
    icon: ft.IconData,
    color: str,
    bgcolor: str,
    on_click: ft.ControlEventHandler[ft.Container],
) -> ft.Container:
    """A wide, rounded answer button."""
    return ft.Container(
        expand=True,
        height=60,
        border_radius=20,
        bgcolor=bgcolor,
        ink=True,
        on_click=on_click,
        content=ft.Row(
            [ft.Icon(icon, size=22, color=color), text(label, 18, color)],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
    )


def deck_card(inset: float, top: float, bottom: float, opacity: float) -> ft.Container:
    """One of the cards waiting underneath, peeking out at the bottom."""
    return ft.Container(
        left=inset,
        right=inset,
        top=top,
        bottom=bottom,
        border_radius=30,
        bgcolor=ft.Colors.with_opacity(opacity, WHITE),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.7, WHITE)),
        shadow=ft.BoxShadow(blur_radius=18, offset=ft.Offset(0, 8), color=LIGHT_SHADOW),
    )


def flash_card(front: ft.Container, back: ft.Container, shade: ft.Container) -> ft.Container:
    """The card on top: its two faces, and a shade that darkens it when edge-on."""
    return ft.Container(
        border_radius=30,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=ft.BoxShadow(blur_radius=34, offset=ft.Offset(0, 16), color=SHADOW),
        content=ft.Stack([front, back, shade], fit=ft.StackFit.EXPAND),
    )


def diagonal(colors: tuple[str, str]) -> ft.LinearGradient:
    """A gradient from the top-left corner to the bottom-right one."""
    begin, end = ft.Alignment.TOP_LEFT, ft.Alignment.BOTTOM_RIGHT
    return ft.LinearGradient(begin=begin, end=end, colors=list(colors))


def face(top: list[ft.Control], middle: list[ft.Control], bottom: ft.Control) -> ft.Column:
    """The layout of both faces: a top row, the middle, and a line at the bottom."""
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Row(top, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Column(
                middle,
                expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Row([bottom], alignment=ft.MainAxisAlignment.CENTER),
        ],
    )


def question_side(deck: Deck, index: int, hint: str) -> ft.Column:
    """The front of card `index`: its number, a colored badge and the question."""
    card, colors = deck.cards[index], PALETTES[index % len(PALETTES)]
    return face(
        top=[
            pill(text(f"QUESTION {index + 1}", 13, colors[0]), TRACK),
            text(card.topic, 14, MUTED, weight=ft.FontWeight.W_600),
        ],
        middle=[
            ft.Container(
                width=104,
                height=104,
                border_radius=52,
                gradient=diagonal(colors),
                alignment=ft.Alignment.CENTER,
                margin=ft.Margin.only(bottom=18),
                content=text(card.badge, 32, WHITE, weight=ft.FontWeight.W_900),
            ),
            text(deck.prompt, 18, MUTED, weight=ft.FontWeight.W_500),
            text(card.question, 40, INK, weight=ft.FontWeight.W_900),
        ],
        bottom=text(hint, 15, MUTED, weight=ft.FontWeight.W_600),
    )


def answer_side(card: Card) -> ft.Column:
    """The back of a card: the answer and a short note."""
    return face(
        top=[
            pill(text("ANSWER", 13, WHITE), ft.Colors.with_opacity(0.2, WHITE)),
            text(card.question, 14, SOFT_WHITE, weight=ft.FontWeight.W_600),
        ],
        middle=[
            ft.Container(
                width=84,
                height=84,
                border_radius=42,
                bgcolor=ft.Colors.with_opacity(0.18, WHITE),
                margin=ft.Margin.only(bottom=6),
                content=ft.Icon(ft.Icons.LIGHTBULB_ROUNDED, size=42, color=WHITE),
            ),
            text(card.answer, 44, WHITE, weight=ft.FontWeight.W_900),
            text(card.note, 17, SOFT_WHITE, weight=ft.FontWeight.NORMAL),
        ],
        bottom=text("Did you know it?", 15, SOFT_WHITE, weight=ft.FontWeight.W_600),
    )


async def main(page: ft.Page):
    page.title = "Flashcards"
    page.padding = ft.Padding.only(left=20, right=20, top=10, bottom=14)
    page.bgcolor = "#EEF2FF"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed="#4F46E5")
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    if page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
        hint = "Tap to flip, swipe to move on"
    else:  # ft.PagePlatform.MACOS, WINDOWS, LINUX, or a browser on a computer
        hint = "Click or press Space to flip"

    state = {"deck": DECKS["Capitals"], "order": [], "pos": 0, "angle": 0.0, "shift": 0.0}
    results: dict[int, bool] = {}  # card index -> True for "Know it", False for "Again"
    lock = asyncio.Lock()  # one card animation at a time

    def turn_card(angle: float, shift: float):
        """Turns the card `angle` radians (0 shows the front, pi the back), `shift` pixels aside."""
        back.visible = angle > math.pi / 2  # swap at 90°
        if back.visible:
            angle -= math.pi  # so the back isn't mirrored
        depth = ft.Matrix4.identity().set_entry(3, 2, PERSPECTIVE)
        card.transform = ft.Transform(
            depth.translate(shift, 0, 0).rotate_z(shift / 1400).rotate_y(angle),
            alignment=ft.Alignment.CENTER,
        )
        shade.opacity = 0.22 * abs(math.sin(angle))

    def raise_card(p: float):
        """The next card rises from the deck behind as `p` goes 0 to 1."""
        matrix = ft.Matrix4.identity().translate(0, 44 * (1 - p), 0).scale(0.9 + 0.1 * p)
        card.transform = ft.Transform(matrix, alignment=ft.Alignment.CENTER)
        card.opacity = p

    def show_score():
        """Updates the two counters and the progress bar."""
        known = sum(results.values())
        known_text.value, again_text.value = str(known), str(len(results) - known)
        progress.offset = ft.Offset(len(results) / len(state["order"]) - 1, 0)

    def show_card():
        """Puts the current card on top, front side up."""
        deck, order, pos = state["deck"], state["order"], state["pos"]
        index = order[pos]
        front.content = question_side(deck, index, hint)
        back.content = answer_side(deck.cards[index])
        back.gradient = diagonal(PALETTES[index % len(PALETTES)])
        title.value, count_text.value = deck.title, f"Card {pos + 1} of {len(order)}"
        previous_button.disabled, next_button.disabled = pos == 0, pos == len(order) - 1
        state["angle"], state["shift"] = 0.0, 0.0
        back.visible, shade.opacity = False, 0
        show_score()

    async def tween(seconds: float, frame: Callable[[float], None], ease: Callable[[float], float]):
        """Calls `frame` with an eased 0..1 about 60 times a second, then once with 1."""
        loop = asyncio.get_running_loop()
        start = loop.time()
        while True:
            t = min(1.0, (loop.time() - start) / seconds)
            frame(ease(t))
            page.update()
            if t >= 1:
                return
            await asyncio.sleep(1 / 60)

    async def flip():
        """Turns the card over, to its back or to its front again."""
        if lock.locked():
            return
        async with lock:
            start, shift = state["angle"], state["shift"]
            target = 0.0 if start > math.pi / 2 else math.pi

            def frame(p: float):
                state["angle"] = start + (target - start) * p
                turn_card(state["angle"], shift)

            await tween(0.6, frame, ease_in_out)

    async def go_to(pos: int, direction: int):
        """Throws the card off to the right (1) or left (-1), then raises the card at `pos`."""
        if lock.locked():
            return
        async with lock:
            angle, start = state["angle"], state["shift"]

            def frame(p: float):
                turn_card(angle, start + (direction * 460 - start) * p)
                card.opacity = 1 - 0.8 * p

            await tween(0.32, frame, ease_in)
            state["pos"] = pos
            show_card()
            await tween(0.36, raise_card, ease_out)

    async def slide_back():
        """Brings a dragged card back to the middle."""
        if lock.locked() or not state["shift"]:  # also when a tap cancels a drag
            return
        async with lock:
            start = state["shift"]

            def frame(p: float):
                state["shift"] = start * (1 - p)
                turn_card(state["angle"], state["shift"])

            await tween(0.25, frame, ease_out)

    async def move(step: int):
        """Moves `step` cards on (-1 goes back); at either end the card slides back instead."""
        pos = state["pos"] + step
        if 0 <= pos < len(state["order"]):
            await go_to(pos, -step)  # the next card leaves to the left, like a turned page
        else:
            await slide_back()

    async def answer(knew: bool):
        """Scores the card, then moves on to the next card without a score."""
        if lock.locked():
            return
        order, pos = state["order"], state["pos"]
        results[order[pos]] = knew
        show_score()
        page.update()
        left = [p for p, index in enumerate(order) if index not in results]
        if left:
            await go_to(next((p for p in left if p > pos), left[0]), 1 if knew else -1)
            return
        missed = [index for index in order if not results[index]]
        actions = [ft.TextButton("Start over", on_click=lambda: page.run_task(start_over))]
        if missed:
            again = f"Practice {len(missed)} again"
            actions.append(ft.FilledButton(again, on_click=lambda: page.run_task(start, missed)))
        summary = ft.Text(f"You knew {len(order) - len(missed)} of {len(order)} cards.")
        page.show_dialog(ft.AlertDialog(title="Deck done!", content=summary, actions=actions))

    async def start(order: list[int]):
        """Begins a round over `order` (card indexes): clears the score and raises the first card."""
        page.pop_dialog()  # the "Deck done!" one, if open
        async with lock:  # waits for a running animation
            state["order"], state["pos"] = order, 0
            results.clear()
            show_card()
            await tween(0.36, raise_card, ease_out)

    async def start_over(shuffled: bool = False):
        """Starts a round over the whole deck, in order or shuffled."""
        order = list(range(len(state["deck"].cards)))
        if shuffled:
            random.shuffle(order)
        await start(order)

    async def handle_deck_change(e: ft.Event[ft.SegmentedButton]):
        state["deck"] = DECKS[e.control.selected[0]]
        await start_over()

    def handle_drag_update(e: ft.DragUpdateEvent):
        if not lock.locked():
            state["shift"] += e.primary_delta or 0
            turn_card(state["angle"], state["shift"])
            page.update()

    async def handle_drag_end(e: ft.DragEndEvent | None = None):
        shift, flick = state["shift"], (e.primary_velocity or 0) if e else 0
        if abs(shift) > THRESHOLD or (abs(flick) > FLICK and flick * shift > 0):
            await move(1 if shift < 0 else -1)  # dragged to the left: the next card
        else:  # not far enough
            await slide_back()

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        if e.key in (" ", "Enter"):
            await flip()
        elif e.key == "Arrow Right":
            await move(1)
        elif e.key == "Arrow Left":
            await move(-1)

    page.on_keyboard_event = handle_keyboard_event

    page.add(
        ft.SafeArea(
            expand=True,
            content=ft.Column(
                width=400,
                expand=True,
                spacing=0,
                controls=[
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    text("FLASHCARDS", 13, "#6366F1"),
                                    title := text("", 26, INK, weight=ft.FontWeight.W_900),
                                ],
                                expand=True,
                                spacing=0,
                            ),
                            ft.IconButton(
                                ft.Icons.SHUFFLE_ROUNDED,
                                icon_color=INK,
                                tooltip="Shuffle and start over",
                                on_click=lambda: page.run_task(start_over, True),
                            ),
                        ]
                    ),
                    ft.SegmentedButton(
                        selected=["Capitals"],
                        show_selected_icon=False,
                        on_change=handle_deck_change,
                        margin=ft.Margin.symmetric(vertical=10),
                        segments=[
                            ft.Segment("Capitals", label="Capitals", icon=ft.Icons.PUBLIC_ROUNDED),
                            ft.Segment("Spanish", label="Spanish", icon=ft.Icons.TRANSLATE_ROUNDED),
                        ],
                    ),
                    ft.Row(
                        [
                            previous_button := ft.IconButton(
                                ft.Icons.CHEVRON_LEFT_ROUNDED,
                                on_click=lambda: page.run_task(move, -1),
                            ),
                            count_text := text("", 15, INK, weight=ft.FontWeight.W_700),
                            next_button := ft.IconButton(
                                ft.Icons.CHEVRON_RIGHT_ROUNDED,
                                on_click=lambda: page.run_task(move, 1),
                            ),
                            ft.Container(expand=True),
                            counter(
                                ft.Icons.CHECK_CIRCLE_ROUNDED,
                                known_text := text("0", 15, GREEN),
                                GREEN,
                                GREEN_SOFT,
                            ),
                            counter(
                                ft.Icons.REPLAY_CIRCLE_FILLED_ROUNDED,
                                again_text := text("0", 15, ORANGE),
                                ORANGE,
                                ORANGE_SOFT,
                            ),
                        ],
                        spacing=6,
                    ),
                    ft.Container(
                        height=10,
                        border_radius=6,
                        bgcolor=TRACK,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        margin=ft.Margin.only(top=6, bottom=22),
                        content=(
                            progress := ft.Container(
                                border_radius=6,
                                offset=ft.Offset(-1, 0),
                                animate_offset=ft.Animation(450, ft.AnimationCurve.EASE_OUT),
                                gradient=ft.LinearGradient(colors=["#6366F1", "#A855F7"]),
                            )
                        ),
                    ),
                    ft.Stack(
                        expand=True,
                        clip_behavior=ft.ClipBehavior.NONE,  # a thrown card leaves it
                        controls=[
                            deck_card(34, 40, 0, 0.55),
                            deck_card(18, 20, 16, 0.8),
                            ft.GestureDetector(
                                left=6,
                                right=6,
                                top=0,
                                bottom=34,
                                mouse_cursor=ft.MouseCursor.CLICK,
                                on_tap=flip,
                                on_horizontal_drag_update=handle_drag_update,
                                on_horizontal_drag_end=handle_drag_end,
                                on_horizontal_drag_cancel=lambda: page.run_task(handle_drag_end),
                                content=(
                                    card := flash_card(
                                        front := ft.Container(bgcolor=WHITE, padding=26),
                                        back := ft.Container(padding=26, visible=False),
                                        shade := ft.Container(bgcolor=SHADE, opacity=0),
                                    )
                                ),
                            ),
                        ],
                    ),
                    ft.Row(
                        [
                            big_button(
                                "Again",
                                ft.Icons.REPLAY_ROUNDED,
                                ORANGE,
                                ORANGE_SOFT,
                                lambda: page.run_task(answer, False),
                            ),
                            big_button(
                                "Know it",
                                ft.Icons.CHECK_ROUNDED,
                                WHITE,
                                GREEN,
                                lambda: page.run_task(answer, True),
                            ),
                        ],
                        spacing=12,
                        margin=ft.Margin.only(top=18),
                    ),
                ],
            ),
        )
    )
    await start_over()


if __name__ == "__main__":
    ft.run(main)

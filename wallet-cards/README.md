# Wallet cards

A phone wallet with five cards: three bank cards, a travel card and a coffee loyalty card. They lie in a stack with
their top edges peeking out; tap the stack and they fan out down the screen, tap one and it slides to the front while
the others tuck in behind it. There's no animation code: each card only gets new values, and Flet animates the
change.

- The cards are [`Container`](https://flet.dev/docs/controls/container)s in a
  [`Stack`](https://flet.dev/docs/controls/stack). Each one is placed with
  [`top`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.top), made smaller further back with
  [`scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.scale), and tilted a little when they fan
  out with [`rotate`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.rotate).
- Every card has
  [`animate_position`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_position),
  [`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale) and
  [`animate_rotation`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_rotation) set to an
  [`Animation`](https://flet.dev/docs/types/animation) with the
  [`EASE_OUT_BACK`](https://flet.dev/docs/types/animationcurve#flet.AnimationCurve.EASE_OUT_BACK) curve, which
  overshoots a little, so the cards land with a soft bounce. When they fan out, each card further down gets a
  slightly longer duration, so they cascade.
- **Tap the stack** to fan the cards out. **Tap a card** and it moves to the end of the Stack's
  [`controls`](https://flet.dev/docs/controls/stack#flet.Stack.controls), so it's drawn on top, while the others get
  the smaller spots behind it. A dark veil on the cards further back
  ([`foreground_decoration`](https://flet.dev/docs/controls/container#flet.Container.foreground_decoration)) fades
  with the container's [`animate`](https://flet.dev/docs/controls/container#flet.Container.animate).
- **Recent activity** under the stack switches to the chosen card: its balance (or its coffee stamps) and its last
  five payments. The panel slides up and fades in once the cards have settled
  ([`animate_offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset) and
  [`animate_opacity`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_opacity)).
- **The ✕ button** next to the avatar stacks the fanned cards again without changing the front card.
- With a mouse, the fanned card under the pointer lifts a little
  ([`on_hover`](https://flet.dev/docs/controls/container#flet.Container.on_hover)). On desktop and in a browser,
  **Enter** or **Space** fans the cards out, **Escape** stacks them again, and the **up and down arrows** bring the
  previous or next card to the front
  ([`on_keyboard_event`](https://flet.dev/docs/controls/page#flet.Page.on_keyboard_event)).
- The fanned cards spread over the room the stack gets
  ([`on_size_change`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.on_size_change)), so they fit
  a phone, a resized window or a browser.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/wallet-cards/android.gif" width="240" alt="Fanning the cards out and picking Atlas Travel, Coral Credit and Bean & Co. on Android"> | <img src="../.media/wallet-cards/ios.gif" width="240" alt="Fanning the cards out and picking Atlas Travel, Coral Credit and Bean & Co. on an iPhone"> | <img src="../.media/wallet-cards/web.gif" width="240" alt="Fanning the cards out, hovering and picking cards in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window, driven with the mouse and the keys.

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

- [Implicit animations](https://flet.dev/docs/cookbook/animations#implicit-animations)
- [Stack](https://flet.dev/docs/controls/stack)
- [Container](https://flet.dev/docs/controls/container)
- [Animation](https://flet.dev/docs/types/animation)
- [AnimationCurve](https://flet.dev/docs/types/animationcurve)
- [Rotate](https://flet.dev/docs/types/rotate)
- [BoxDecoration](https://flet.dev/docs/types/boxdecoration)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)

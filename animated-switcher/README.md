# Animated switcher

A box that animates whenever it gets new content: the old card fades, shrinks or spins away while the new one comes
in. Pick a kind of card (a photo, the weather in a city, a profile or a big number), then swap cards and play with
the transition, its durations and its curves.

- The cards live in an [`AnimatedSwitcher`](https://flet.dev/docs/controls/animatedswitcher). Each swap builds a
  fresh card, puts it in [`content`](https://flet.dev/docs/controls/animatedswitcher#flet.AnimatedSwitcher.content)
  and calls `page.update()`; the switcher animates the old card out and the new one in. Each card is a
  [`Container`](https://flet.dev/docs/controls/container) with an
  [`alignment`](https://flet.dev/docs/controls/container#flet.Container.alignment), so it fills the switcher, and an
  [`image`](https://flet.dev/docs/controls/container#flet.Container.image) or a
  [`gradient`](https://flet.dev/docs/controls/container#flet.Container.gradient) behind it.
- **Places, Weather, Profile, Number** is a [`SegmentedButton`](https://flet.dev/docs/controls/segmentedbutton):
  picking a kind ([`on_change`](https://flet.dev/docs/controls/segmentedbutton#flet.SegmentedButton.on_change)) swaps
  in its card. **Next** and **Previous** step through the cards of that kind, and count the big number up and down.
- **transition=** has one chip per
  [`AnimatedSwitcherTransition`](https://flet.dev/docs/types/animatedswitchertransition):
  [`FADE`](https://flet.dev/docs/types/animatedswitchertransition#flet.AnimatedSwitcherTransition.FADE),
  [`SCALE`](https://flet.dev/docs/types/animatedswitchertransition#flet.AnimatedSwitcherTransition.SCALE) or
  [`ROTATION`](https://flet.dev/docs/types/animatedswitchertransition#flet.AnimatedSwitcherTransition.ROTATION).
  Tapping one sets [`transition`](https://flet.dev/docs/controls/animatedswitcher#flet.AnimatedSwitcher.transition)
  and swaps to the next card with it.
- Two [`Slider`](https://flet.dev/docs/controls/slider)s set
  [`duration`](https://flet.dev/docs/controls/animatedswitcher#flet.AnimatedSwitcher.duration) (the new card coming
  in) and [`reverse_duration`](https://flet.dev/docs/controls/animatedswitcher#flet.AnimatedSwitcher.reverse_duration)
  (the old card going out), from 100 to 2000 milliseconds.
- Two [`Dropdown`](https://flet.dev/docs/controls/dropdown)s pick an
  [`AnimationCurve`](https://flet.dev/docs/types/animationcurve) for
  [`switch_in_curve`](https://flet.dev/docs/controls/animatedswitcher#flet.AnimatedSwitcher.switch_in_curve) and
  [`switch_out_curve`](https://flet.dev/docs/controls/animatedswitcher#flet.AnimatedSwitcher.switch_out_curve):
  [`ELASTIC_OUT`](https://flet.dev/docs/types/animationcurve#flet.AnimationCurve.ELASTIC_OUT) makes a scaled-in
  number wobble. The settings go in with the next swap, together with the new card.
- The swap count at the top has a small switcher of its own: each new count pops in with a scale and an
  [`EASE_OUT_BACK`](https://flet.dev/docs/types/animationcurve#flet.AnimationCurve.EASE_OUT_BACK) curve.

|                                                                   Android                                                                    |                                                                     iOS                                                                     |                                                                       Web                                                                        |
|:--------------------------------------------------------------------------------------------------------------------------------------------:|:-------------------------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/animated-switcher/android.gif" width="240" alt="Swapping photo, weather, profile and number cards with each transition on Android"> | <img src="../.media/animated-switcher/ios.gif" width="240" alt="Swapping photo, weather, profile and number cards with each transition on an iPhone"> | <img src="../.media/animated-switcher/web.gif" width="240" alt="Swapping photo, weather, profile and number cards with each transition in a browser"> |

The same code runs on macOS, Windows and Linux too, with a click instead of a tap. The three photos ship with the app
in `assets/`, from Wikimedia Commons, CC0 (originally on Unsplash): *Road along the fjord* by Danny Froese, *NaPali
Coast* by Josh Austin, *Mossy rock mountain and waterfall* by Jacek Smoter.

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

- [AnimatedSwitcher docs](https://flet.dev/docs/controls/animatedswitcher)
- [Animations cookbook](https://flet.dev/docs/cookbook/animations)
- [AnimatedSwitcherTransition](https://flet.dev/docs/types/animatedswitchertransition)
- [AnimationCurve](https://flet.dev/docs/types/animationcurve)
- [Container](https://flet.dev/docs/controls/container)
- [SegmentedButton](https://flet.dev/docs/controls/segmentedbutton)
- [Slider](https://flet.dev/docs/controls/slider)
- [Dropdown](https://flet.dev/docs/controls/dropdown)

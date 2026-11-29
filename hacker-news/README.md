# Hacker News

A Hacker News reader that loads the top 30 stories all at once from Hacker News' free public API. Each story and
comment has its own address, so the app asks for all of them side by side instead of one after another, and shows
how long that took. Tap a story to read its comments, and pull the list down to load it again.

- One request gets the ids of the top stories, then `asyncio.gather` sends the 30 story requests together, each
  `urllib` request in its own thread (`asyncio.to_thread`), so the app never freezes while it waits.
- A [`Shimmer`](https://flet.dev/docs/controls/shimmer) stands in while they load, then the cards slide in one after
  another ([`animate_offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset)) with
  the site, title, points, comments and age.
- **Tap a story**: it lights up and its comment thread slides in over the list, with the first comments and the first
  replies to each one (one `gather` per level), the HTML stripped and the replies indented. **Back** (or **Esc** on a
  computer) slides it out.
- **Read the article** opens the story's link in the browser (a new tab on the web) with
  [`UrlLauncher.launch_url()`](https://flet.dev/docs/services/urllauncher#flet.UrlLauncher.launch_url). Ask HN and
  other posts without a link open their page on Hacker News.
- **Pull the list down** on a phone: a [`RefreshIndicator`](https://flet.dev/docs/controls/refreshindicator) spins
  while its [`on_refresh`](https://flet.dev/docs/controls/refreshindicator#flet.RefreshIndicator.on_refresh) loads
  the stories again. Mouse drags don't pull, so the **refresh button** (or **R** on a computer) calls
  [`show()`](https://flet.dev/docs/controls/refreshindicator#flet.RefreshIndicator.show), which runs the same
  spinner and handler.
- Every request has an 8-second timeout and every load a 15-second deadline, so a slow or offline network ends in an
  error card with **Try again**, never a frozen screen.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/hacker-news/android.gif" width="240" alt="Loading the top stories, opening a comment thread, going back and pulling to refresh on Android"> | <img src="../.media/hacker-news/ios.gif" width="240" alt="Loading the top stories, opening a comment thread, going back and pulling to refresh on an iPhone"> | <img src="../.media/hacker-news/web.gif" width="240" alt="Loading the top stories, opening a comment thread, going back and refreshing in a browser"> |

The same code runs on macOS, Windows and Linux too. A static website (`flet build web`) runs Python in the browser
through [Pyodide](https://flet.dev/docs/cookbook/async-apps#platform-differences), which has no sockets or threads
([`page.pyodide`](https://flet.dev/docs/controls/page#flet.Page.pyodide)): there the app asks with the browser's own
`fetch` (Pyodide's `pyfetch`) instead, which works because Hacker News' API allows requests from any website.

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

- [RefreshIndicator docs](https://flet.dev/docs/controls/refreshindicator)
- [Async apps cookbook](https://flet.dev/docs/cookbook/async-apps)
- [UrlLauncher](https://flet.dev/docs/services/urllauncher)
- [Shimmer](https://flet.dev/docs/controls/shimmer)
- [ListView](https://flet.dev/docs/controls/listview)
- [KeyboardEvent](https://flet.dev/docs/types/keyboardevent)
- [Hacker News API](https://github.com/HackerNews/API)

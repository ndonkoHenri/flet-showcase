# Offline AI chat

Chat with a small AI language model that runs inside the app. On a phone that's the phone itself: no server, no API
key, and no network once the model is downloaded, so it answers in airplane mode too. The answer types in word by word,
as the model writes it.

- The first launch downloads [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), a
  491 MB GGUF file, into the app's data folder
  ([`FLET_APP_STORAGE_DATA`](https://flet.dev/docs/reference/environment-variables#flet_app_storage_data)). A
  [`ProgressBar`](https://flet.dev/docs/controls/progressbar) shows how far it is. **Cancel** pauses it and **Resume**
  goes on where it stopped (the app asks the server for the rest of the file). Without a network it says the download
  didn't finish and offers **Try again**. Before it starts, the app checks the free space: when there's not enough
  room for the model (or the disk fills up on the way), it says how much it needs and how much is free.
- [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) loads the model and
  `create_chat_completion(messages, stream=True)` writes the answer a token at a time. The app reads the stream in a
  thread (`asyncio.to_thread`), adds each piece to a [`Text`](https://flet.dev/docs/controls/text) and updates the
  page, so the reply appears as it's written. The line under it says how many tokens it took and how long.
- **Tap a suggestion** to send it, or type a message and press Enter
  ([`on_submit`](https://flet.dev/docs/controls/textfield#flet.TextField.on_submit)) or the arrow. Ask a follow-up and
  the model sees the whole conversation; when it grows longer than the model can read at once (2048 tokens), the
  oldest messages are left out.
- **Send turns into Stop** while the model writes: the answer stops where it is and keeps its words. **New chat** (top
  right) forgets the conversation. Answers are
  [`selectable`](https://flet.dev/docs/controls/text#flet.Text.selectable), so you can copy them.
- The chat is a [`ListView`](https://flet.dev/docs/controls/listview) with
  [`auto_scroll`](https://flet.dev/docs/controls/scrollablecontrol#flet.ScrollableControl.auto_scroll), so it follows
  the newest words.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/offline-chat/android.gif" width="240" alt="Asking for sleep tips, then a follow-up, on Android"> | <img src="../.media/offline-chat/ios.gif" width="240" alt="Asking for sleep tips, then a follow-up, on an iPhone"> | <img src="../.media/offline-chat/web.gif" width="240" alt="Asking for sleep tips, then a follow-up, in a browser"> |

The same code runs on macOS, Windows and Linux too, in a phone-shaped window. In a browser the model runs on the
server, next to the Python code, and every open tab shares it: they take turns to answer.

Qwen2.5-0.5B-Instruct is by the Qwen team at Alibaba Cloud, under the Apache-2.0 license.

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
```

On Android and iOS, `flet build` takes llama-cpp-python from [pypi.flet.dev](https://pypi.flet.dev), which has it
built for phones (see [binary packages](https://flet.dev/docs/reference/binary-packages-android-ios)). On a computer,
PyPI has no ready-made llama-cpp-python, so the first `uv run` compiles it, which needs CMake and a C/C++ compiler and
takes a few minutes. There's no static web build (`flet build web`): it runs Python inside the browser, where
llama.cpp isn't available. In a browser, serve it with `uv run flet run --web` (or deploy it as a server app).

## Learn more

- [TextField docs](https://flet.dev/docs/controls/textfield)
- [ListView](https://flet.dev/docs/controls/listview)
- [Text](https://flet.dev/docs/controls/text)
- [ProgressBar](https://flet.dev/docs/controls/progressbar)
- [Environment variables](https://flet.dev/docs/reference/environment-variables)
- [Binary packages for Android and iOS](https://flet.dev/docs/reference/binary-packages-android-ios)
- [llama-cpp-python](https://github.com/abetlen/llama-cpp-python)

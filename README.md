# Flet showcase

Small, complete apps that each show one thing [Flet](https://flet.dev) can do, from notification buttons to
on-device AI. Flet lets you build web, desktop and mobile apps in Python, with no frontend experience needed.

Every folder is one app you can read in a few minutes and run with a single command. Its README shows the app
running and links to the docs for everything it uses.

|                                                                      | App                                                 | What it shows                                                           |
|----------------------------------------------------------------------|-----------------------------------------------------|-------------------------------------------------------------------------|
| <img src=".media/canvas-3d/thumb.png" width="120" alt="">            | [3D on a 2D Canvas](canvas-3d)                      | A shaded 3D torus, cube or sphere on a 2D Canvas, NumPy math            |
| <img src=".media/admob-ads/thumb.png" width="120" alt="">            | [AdMob ads](admob-ads)                              | A coin game with an AdMob banner and a full-screen ad between levels    |
| <img src=".media/animated-line-chart/thumb.png" width="120" alt="">  | [Animated line chart](animated-line-chart)          | A line chart that grows month by month, with a dashed comparison line   |
| <img src=".media/animated-switcher/thumb.png" width="120" alt="">    | [Animated switcher](animated-switcher)              | Swap cards with a fade, scale or rotation, and tune each curve          |
| <img src=".media/app-version/thumb.png" width="120" alt="">          | [App version](app-version)                          | An About screen that reads its own version, build and device info       |
| <img src=".media/autocomplete/thumb.png" width="120" alt="">         | [AutoComplete](autocomplete)                        | A trip form whose AutoComplete fields suggest airports as you type      |
| <img src=".media/bar-and-pie-charts/thumb.png" width="120" alt="">   | [Bar and pie charts](bar-and-pie-charts)            | Bar and pie charts that glide to new data; tap a bar or a slice         |
| <img src=".media/barcode-scanner/thumb.png" width="120" alt="">      | [Barcode scanner](barcode-scanner)                  | pyzbar reads barcodes and QR codes in a photo; copy or open each one    |
| <img src=".media/boids-flock/thumb.png" width="120" alt="">          | [Boids flock](boids-flock)                          | 150 birds flock from three NumPy rules; tap the sky to scare them       |
| <img src=".media/calculator/thumb.png" width="120" alt="">           | [Calculator](calculator)                            | A keypad built from a list, Decimal math, history and keyboard          |
| <img src=".media/csv-to-chart/thumb.png" width="120" alt="">         | [CSV to chart](csv-to-chart)                        | Read a CSV with pandas; the bar chart animates to each groupby          |
| <img src=".media/cut-out-background/thumb.png" width="120" alt="">   | [Cut out the background](cut-out-background)        | On-device AI cuts the subject out of a photo onto a new color           |
| <img src=".media/desktop-menus/thumb.png" width="120" alt="">        | [Desktop menus](desktop-menus)                      | File, Edit and View menus, shortcuts and a right-click menu on a note   |
| <img src=".media/digit-recognizer/thumb.png" width="120" alt="">     | [Digit recognizer](digit-recognizer)                | Draw a digit; scikit-learn trains on the device and guesses it          |
| <img src=".media/dodge-game/thumb.png" width="120" alt="">           | [Dodge game](dodge-game)                            | An arcade game: drag to dodge falling blocks, with a 30 fps game loop   |
| <img src=".media/double-pendulum/thumb.png" width="120" alt="">      | [Double pendulum](double-pendulum)                  | Two pendulums a hair apart swing as one, then split: chaos with NumPy   |
| <img src=".media/drawing-canvas/thumb.png" width="120" alt="">       | [Drawing canvas](drawing-canvas)                    | Draw with a finger or mouse: colors, brush sizes, undo and recolor      |
| <img src=".media/drum-pad/thumb.png" width="120" alt="">             | [Drum pad](drum-pad)                                | Eight drum sounds made with NumPy, a beat on a loop and a tempo control |
| <img src=".media/earthquakes-today/thumb.png" width="120" alt="">    | [Earthquakes today](earthquakes-today)              | The USGS live quake feed on a map: filter, tap a quake for details      |
| <img src=".media/face-detection/thumb.png" width="120" alt="">       | [Face detection](face-detection)                    | OpenCV's YuNet boxes every face in a photo, then blurs them, on device  |
| <img src=".media/falling-sand/thumb.png" width="120" alt="">         | [Falling sand](falling-sand)                        | Pour rainbow sand that piles up, every grain moved at once by NumPy     |
| <img src=".media/flip-cards/thumb.png" width="120" alt="">           | [Flip cards](flip-cards)                            | Flashcards that flip in 3D with a Matrix4 perspective transform         |
| <img src=".media/fractal-tree/thumb.png" width="120" alt="">         | [Fractal tree](fractal-tree)                        | A fractal tree grown by recursion, with wind, seasons and new trees     |
| <img src=".media/game-of-life/thumb.png" width="120" alt="">         | [Game of Life](game-of-life)                        | Conway's Game of Life in NumPy, drawn with Canvas Points; tap and Play  |
| <img src=".media/hacker-news/thumb.png" width="120" alt="">          | [Hacker News](hacker-news)                          | Top 30 stories at once with asyncio, threads and pull to refresh        |
| <img src=".media/harmonograph/thumb.png" width="120" alt="">         | [Harmonograph](harmonograph)                        | Two damped pendulums draw a figure with NumPy on a live Canvas          |
| <img src=".media/hero-animation/thumb.png" width="120" alt="">       | [Hero animation](hero-animation)                    | A photo flies from a grid into its own page and back                    |
| <img src=".media/implicit-animations/thumb.png" width="120" alt="">  | [Implicit animations](implicit-animations)          | Size, color, fade, spin, slide and zoom that animate with your curve    |
| <img src=".media/iss-tracker/thumb.png" width="120" alt="">          | [ISS tracker](iss-tracker)                          | The space station live on a map, every second, with its trail           |
| <img src=".media/lottie-onboarding/thumb.png" width="120" alt="">    | [Lottie onboarding](lottie-onboarding)              | Onboarding with four Lottie animations from URLs, swipes and page dots  |
| <img src=".media/qr-code-maker/thumb.png" width="120" alt="">        | [Make a QR code](qr-code-maker)                     | A QR code for a link, Wi-Fi or contact, redrawn as you type, with segno |
| <img src=".media/mandelbrot-dive/thumb.png" width="120" alt="">      | [Mandelbrot dive](mandelbrot-dive)                  | Tap to dive into the Mandelbrot set, with each view drawn by NumPy      |
| <img src=".media/map-tour/thumb.png" width="120" alt="">             | [Map tour](map-tour)                                | Pins, a growing route and flights between stops on an OpenStreetMap     |
| <img src=".media/matplotlib-charts/thumb.png" width="120" alt="">    | [Matplotlib charts](matplotlib-charts)              | A live matplotlib figure that redraws as you drag sliders, with zoom    |
| <img src=".media/maze-solver/thumb.png" width="120" alt="">          | [Maze solver](maze-solver)                          | A DFS carves a maze on a Canvas, A* finds the shortest path             |
| <img src=".media/meme-maker/thumb.png" width="120" alt="">           | [Meme maker](meme-maker)                            | Pillow draws outlined meme text that shrinks to fit as you type         |
| <img src=".media/metronome/thumb.png" width="120" alt="">            | [Metronome](metronome)                              | NumPy clicks and a Canvas pendulum swinging in time with flet-audio     |
| <img src=".media/morse-code/thumb.png" width="120" alt="">           | [Morse code](morse-code)                            | Type text to see and hear Morse code, or key your own and decode it     |
| <img src=".media/native-apis/thumb.png" width="120" alt="">          | [Native device info](native-apis)                   | Read the phone's model, OS and battery from Java and Objective-C        |
| <img src=".media/new-year-countdown/thumb.png" width="120" alt="">   | [New Year countdown](new-year-countdown)            | Flip-clock countdown to 2027 with 3D flaps and a confetti quick timer   |
| <img src=".media/notification-actions/thumb.png" width="120" alt=""> | [Notification action buttons](notification-actions) | Buttons in a notification that call your Python code                    |
| <img src=".media/offline-chat/thumb.png" width="120" alt="">         | [Offline AI chat](offline-chat)                     | Chat with an LLM that runs on the phone, offline after one download     |
| <img src=".media/open-links/thumb.png" width="120" alt="">           | [Open links](open-links)                            | Open links in-app or in the browser, and check which ones can open      |
| <img src=".media/password-generator/thumb.png" width="120" alt="">   | [Password generator](password-generator)            | Strong passwords and passphrases with secrets, and a crack-time meter   |
| <img src=".media/phone-sensors/thumb.png" width="120" alt="">        | [Phone sensors](phone-sensors)                      | Every Android sensor via pyjnius, plus a live level and compass         |
| <img src=".media/photo-filters/thumb.png" width="120" alt="">        | [Photo filters](photo-filters)                      | Pencil, cartoon, neon and vintage filters with OpenCV, on the phone     |
| <img src=".media/photo-labels/thumb.png" width="120" alt="">         | [Photo labels](photo-labels)                        | MobileNetV2 names what's in a photo, on device, top 3 as growing bars   |
| <img src=".media/photo-palette/thumb.png" width="120" alt="">        | [Photo palette](photo-palette)                      | A photo's main colors by NumPy k-means; tap one to copy its hex         |
| <img src=".media/planes-overhead/thumb.png" width="120" alt="">      | [Planes overhead](planes-overhead)                  | Every plane near a city, live from adsb.lol, gliding on a flet-map      |
| <img src=".media/pose-estimation/thumb.png" width="120" alt="">      | [Pose estimation](pose-estimation)                  | An on-device AI model draws a skeleton on people in photos              |
| <img src=".media/pull-to-refresh/thumb.png" width="120" alt="">      | [Pull to refresh](pull-to-refresh)                  | Pull a list down to load new items; a Refresh button on desktop and web |
| <img src=".media/read-text-from-photo/thumb.png" width="120" alt=""> | [Read text from a photo](read-text-from-photo)      | Find and read every line of text in a photo with PP-OCR, on device      |
| <img src=".media/right-to-left/thumb.png" width="120" alt="">        | [Right to left](right-to-left)                      | A settings screen that mirrors for Arabic and Hebrew with page.rtl      |
| <img src=".media/save-and-open-files/thumb.png" width="120" alt="">  | [Save and open files](save-and-open-files)          | Write, list, open and delete files in the app's folder; import, export  |
| <img src=".media/document-scanner/thumb.png" width="120" alt="">     | [Scan a document](document-scanner)                 | Find a page in a photo, pull it flat and clean it with OpenCV           |
| <img src=".media/search-bar/thumb.png" width="120" alt="">           | [Search bar](search-bar)                            | A SearchBar whose suggestions filter as you type, with recent searches  |
| <img src=".media/share-sheet/thumb.png" width="120" alt="">          | [Share sheet](share-sheet)                          | Open the native share sheet with text, a link or a generated file       |
| <img src=".media/shimmer-loading/thumb.png" width="120" alt="">      | [Shimmer loading](shimmer-loading)                  | Shimmering placeholders while a feed loads, then the real cards fade in |
| <img src=".media/signature-pad/thumb.png" width="120" alt="">        | [Signature pad](signature-pad)                      | Speed-sensitive ink on a Canvas, saved as a trimmed transparent PNG     |
| <img src=".media/sliding-puzzle/thumb.png" width="120" alt="">       | [Sliding puzzle](sliding-puzzle)                    | A 15 puzzle with gliding tiles and an IDA* solver in plain Python       |
| <img src=".media/solar-system/thumb.png" width="120" alt="">         | [Solar system](solar-system)                        | Eight planets at their real orbital periods, scrubbed 1900 to 2200      |
| <img src=".media/speed-dial/thumb.png" width="120" alt="">           | [Speed dial](speed-dial)                            | A + button that fans out into labeled actions, with a staggered motion  |
| <img src=".media/spin-the-wheel/thumb.png" width="120" alt="">       | [Spin the wheel](spin-the-wheel)                    | An animated wheel of names, with ticks made in Python with NumPy        |
| <img src=".media/spirograph/thumb.png" width="120" alt="">           | [Spirograph](spirograph)                            | A glowing spirograph drawn with NumPy; sliders, colors and stacking     |
| <img src=".media/sql-on-your-phone/thumb.png" width="120" alt="">    | [SQL on your phone](sql-on-your-phone)              | Run SQL over a million rows or your own CSV with polars                 |
| <img src=".media/sticker-gestures/thumb.png" width="120" alt="">     | [Sticker gestures](sticker-gestures)                | Drag, pinch and twist stickers with one scale handler                   |
| <img src=".media/stopwatch/thumb.png" width="120" alt="">            | [Stopwatch](stopwatch)                              | A stopwatch with laps, its fastest and slowest lap in color             |
| <img src=".media/swipe-to-dismiss/thumb.png" width="120" alt="">     | [Swipe to dismiss](swipe-to-dismiss)                | Swipe emails away to archive or delete them, with undo                  |
| <img src=".media/text-to-speech/thumb.png" width="120" alt="">       | [Text to speech](text-to-speech)                    | Make the phone talk from Python with pyjnius and pyobjus                |
| <img src=".media/tilt-game/thumb.png" width="120" alt="">            | [Tilt game](tilt-game)                              | Tilt the phone to roll a ball over the stars; arrow keys on desktop     |
| <img src=".media/tonights-sky/thumb.png" width="120" alt="">         | [Tonight's sky](tonights-sky)                       | Tonight's sunset, Moon phase and planets where you are, with astropy    |
| <img src=".media/typo-proof-search/thumb.png" width="120" alt="">    | [Typo-proof search](typo-proof-search)              | Fuzzy search with rapidfuzz: "jhon smiht" still finds John Smith        |
| <img src=".media/unit-converter/thumb.png" width="120" alt="">       | [Unit converter](unit-converter)                    | Convert units as you type, swap them, tap common conversions            |
| <img src=".media/video-playlist/thumb.png" width="120" alt="">       | [Video playlist](video-playlist)                    | A video player whose playlist follows what's playing; skip intros       |
| <img src=".media/wallet-cards/thumb.png" width="120" alt="">         | [Wallet cards](wallet-cards)                        | A stack of cards that fans out and slides into place, animated by Flet  |
| <img src=".media/wallpaper-maker/thumb.png" width="120" alt="">      | [Wallpaper maker](wallpaper-maker)                  | Python paints generative wallpapers and sets one on Android             |
| <img src=".media/wheel-time-picker/thumb.png" width="120" alt="">    | [Wheel time picker](wheel-time-picker)              | Set an alarm with iOS-style wheels, then switch, change or delete it    |
| <img src=".media/world-clocks/thumb.png" width="120" alt="">         | [World clocks](world-clocks)                        | Live analog clocks for any city, with a time-travel slider              |

## Run an app

Install [uv](https://docs.astral.sh/uv/), then:

```bash
git clone https://github.com/ndonkoHenri/flet-showcase
cd flet-showcase/pull-to-refresh   # choose and open an example
uv run flet run
```

Each folder's README says which platforms the app runs on and how to try it.

## New to Flet?

- [Get started](https://flet.dev/docs/getting-started/installation)
- [Try Flet Studio](https://studio.flet.dev), our web IDE, made with Flet itself
- [awesome-flet](https://github.com/flet-dev/awesome-flet), a community list of Flet apps, extensions, tutorials and more

## License

Everything is under the [MIT license](LICENSE), so... feel free!

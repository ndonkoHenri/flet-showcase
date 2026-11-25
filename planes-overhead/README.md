# Planes overhead

Every plane in the air near a big airport, live on a [flet-map](https://flet.dev/docs/controls/map) map. The app asks
[adsb.lol](https://www.adsb.lol) (open flight data, no API key needed) for every plane within 40 nautical miles, and
the planes glide along their tracks between answers:

- Each plane is a [`Marker`](https://flet.dev/docs/controls/map/marker) holding an airplane icon, turned the way it
  flies ([`rotate`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.rotate)) and colored by its
  altitude, with a short [`PolylineMarker`](https://flet.dev/docs/controls/map/polylinemarker) to where it will be
  in a minute. Planes on the ground are left out; new ones pop in
  ([`animate_scale`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_scale)).
- **They glide.** A new answer comes every 10 seconds; in between, four times a second, each plane moves along its
  track at its own ground speed (its marker's
  [`coordinates`](https://flet.dev/docs/controls/map/marker#flet_map.Marker.coordinates)), so they don't jump.
- **Count the planes in view.** The map's
  [`on_position_change`](https://flet.dev/docs/controls/map/mapcontrol#flet_map.Map.on_position_change) gives its
  [`camera`](https://flet.dev/docs/controls/map/types/mappositionchangeevent#flet_map.MapPositionChangeEvent.camera)
  (center and zoom), and the header counts the planes inside the screen as you drag and zoom, next to how many fly
  within 40 nm. A faint circle ([`use_radius_in_meter`](https://flet.dev/docs/controls/map/circlemarker#flet_map.CircleMarker.use_radius_in_meter))
  shows that 40 nm area.
- **Pick a city** (London, New York, Los Angeles or Tokyo): the map zooms out, flies there and zooms back in with
  [`zoom_to()`](https://flet.dev/docs/controls/map/mapcontrol#flet_map.Map.zoom_to) and
  [`move_to()`](https://flet.dev/docs/controls/map/mapcontrol#flet_map.Map.move_to), while the app asks for that
  city's planes. Tap the city again to zoom back out to the whole area.
- **Planes near me.** The location button asks for permission and the device's position with
  [flet-geolocator](https://flet.dev/docs/services/geolocator)
  ([`get_current_position()`](https://flet.dev/docs/services/geolocator#flet_geolocator.Geolocator.get_current_position)),
  then flies to the planes around you. If location is off, not allowed or not available, a
  [`SnackBar`](https://flet.dev/docs/controls/snackbar) says why.
- **Tap a plane** ([`on_click`](https://flet.dev/docs/controls/container#flet.Container.on_click)): it grows inside a
  ring, the others dim, the map eases in on it, and a card slides up
  ([`animate_offset`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_offset)) with its
  callsign, aircraft type, registration, altitude (climbing, level or descending), ground speed and heading, updated
  with every answer. The ✕ or a tap on the map
  ([`on_tap`](https://flet.dev/docs/controls/map/mapcontrol#flet_map.Map.on_tap)) closes it.

The request runs in a thread (`asyncio.to_thread`), so the app never freezes while it waits. adsb.lol allows 500
requests a day per internet address, so the app asks only while someone is looking: it pauses while the app is in
the background ([`app_visible`](https://flet.dev/docs/controls/page#flet.Page.app_visible)) and while a browser tab
is closed ([`on_disconnect`](https://flet.dev/docs/controls/page#flet.Page.on_disconnect)). If adsb.lol doesn't
answer, the header says so and the app tries again.

| Android | iOS | Web |
| :---: | :---: | :---: |
| <img src="../.media/planes-overhead/android.gif" width="240" alt="Flying from London to Los Angeles and tapping a Southwest jet climbing through 34,800 ft on Android"> | <img src="../.media/planes-overhead/ios.gif" width="240" alt="Flying to Los Angeles, tapping an Alaska jet at 32,000 ft, then the planes around Atlanta on an iPhone"> | <img src="../.media/planes-overhead/web.gif" width="240" alt="Flying from London to New York and tapping a Delta jet at 30,850 ft in a browser"> |

The same code runs on macOS, Windows and Linux too, where you click the planes and zoom with the mouse wheel. On
wide windows the map fills the window and the panels stay phone-sized in the middle
([`max_width`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.max_width)). Planes near me needs a
location service: the browser's, or the system's on a desktop (Linux needs GeoClue). Flight data from
[adsb.lol](https://www.adsb.lol) ([ODbL](https://opendatacommons.org/licenses/odbl/1-0/)), map tiles © Esri, HERE,
Garmin, © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; the app credits both on screen.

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

There's no static web build (`flet build web`): it runs Python inside the browser, where `urllib` can't open
its own HTTPS connection to adsb.lol. In a browser, serve it with `uv run flet run --web` (or deploy it as a server
app).

## Learn more

- [Map docs](https://flet.dev/docs/controls/map)
- [Marker](https://flet.dev/docs/controls/map/marker)
- [PolylineMarker](https://flet.dev/docs/controls/map/polylinemarker)
- [CircleMarker](https://flet.dev/docs/controls/map/circlemarker)
- [MapPositionChangeEvent](https://flet.dev/docs/controls/map/types/mappositionchangeevent)
- [Geolocator docs](https://flet.dev/docs/services/geolocator)
- [adsb.lol API](https://www.adsb.lol/docs/open-data/api/)

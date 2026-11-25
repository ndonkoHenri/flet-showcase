# AdMob ads

A tiny coin-catching game that earns its keep with Google AdMob ads, from
[flet-ads](https://flet.dev/docs/controls/ads): a banner sits at the bottom of the screen, and a full-screen ad plays
between two levels. A small card at the top shows what each ad is doing: loading, showing, ready or failed.

- **Catch the coin**: tap it ([`on_tap_down`](https://flet.dev/docs/controls/container#flet.Container.on_tap_down))
  and it jumps somewhere else on the board
  ([`animate_position`](https://flet.dev/docs/controls/layoutcontrol#flet.LayoutControl.animate_position)). Ten coins
  clear a level and add 5 bonus coins; the coin gets smaller with each level. The round arrow starts over.
- **The banner** is a [`BannerAd`](https://flet.dev/docs/controls/ads/bannerad) of 320 × 50, placed in the layout like
  any other control. Its [`on_load`](https://flet.dev/docs/controls/ads/basead#flet_ads.base_ad.BaseAd.on_load) turns
  its dot green, and [`on_error`](https://flet.dev/docs/controls/ads/basead#flet_ads.base_ad.BaseAd.on_error) turns it
  red with AdMob's reason (for example "No fill." when Google has no ad to show).
- **The full-screen ad** is an [`InterstitialAd`](https://flet.dev/docs/controls/ads/interstitialad). It starts
  loading in the background as soon as it is created, and `on_load` marks it ready. When you press **Next level**,
  [`show()`](https://flet.dev/docs/controls/ads/interstitialad#flet_ads.interstitial_ad.InterstitialAd.show) covers
  the screen with it, and the next level starts in
  [`on_close`](https://flet.dev/docs/controls/ads/basead#flet_ads.base_ad.BaseAd.on_close), once you close the ad. If
  no ad is ready, or it fails, the game simply goes on without one.
- An interstitial can be shown only once, so the app requests a new one on the next level's first catch.

The app uses **Google's official test ids**: the
[`unit_id`](https://flet.dev/docs/controls/ads/basead#flet_ads.base_ad.BaseAd.unit_id)s at the top of `main.py`
and the AdMob app id in `pyproject.toml` (`[tool.flet.android.meta_data]` and `[tool.flet.ios.info]`, see the
[requirements](https://flet.dev/docs/controls/ads#requirements)). They always serve test ads, so you can tap
them safely. **Before you publish, replace them with your own ids from [AdMob](https://admob.google.com)**, and
never tap your own live ads: AdMob can suspend accounts for invalid clicks.

|                                                          Android                                                           |                                                        iOS                                                         |                                                                 Web                                                                  |
|:--------------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------:|:------------------------------------------------------------------------------------------------------------------------------------:|
| <img src="../.media/admob-ads/android.gif" width="240" alt="Catching coins above a test banner, then a full-screen test ad between levels on Android"> | <img src="../.media/admob-ads/ios.gif" width="240" alt="Catching coins above a test banner, then a full-screen test ad between levels on an iPhone simulator"> | <img src="../.media/admob-ads/web.gif" width="240" alt="Playing the coin game in a browser, where the ad spaces say ads show on Android and iOS"> |

AdMob ads show only in the Android and iOS apps. The same code runs on macOS, Windows, Linux and in a browser too,
where the game plays without ads and the ad spaces say so
([`page.web`](https://flet.dev/docs/controls/page#flet.Page.web) and
[`page.platform`](https://flet.dev/docs/controls/page#flet.Page.platform) tell them apart).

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

- [Ads docs](https://flet.dev/docs/controls/ads)
- [BannerAd](https://flet.dev/docs/controls/ads/bannerad)
- [InterstitialAd](https://flet.dev/docs/controls/ads/interstitialad)
- [BaseAd](https://flet.dev/docs/controls/ads/basead)
- [PagePlatform](https://flet.dev/docs/types/pageplatform)

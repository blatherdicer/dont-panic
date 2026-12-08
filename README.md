# Don't Panic

An interactive, Hitchhiker's-Guide-flavoured sci-fi control panel, built as a home-screen web app for iPhone.

- **Live app:** https://blatherdicer.github.io/dont-panic/ (GitHub Pages, from `main`)
- Also published as a private Claude artifact (same `index.html`).

To install on iPhone: open the Pages link in Safari → Share → **Add to Home Screen**. After changing the icon, remove the app and add it again (iOS caches icons). After other changes, fully close and reopen the app.

## Interactions

Every interaction ends the same way: the screen fades to black and **DON'T PANIC** comes back with a pulse, expand and settle.

| Touch | What happens |
|---|---|
| **PUSH** | Latches on with a red glow. In 10 s: DON'T PANIC glitches out, klaxon, alien-glyph screen, every widget activates (gauges, porthole plasma, bolt LEDs, knob spins…), rings of glyphs, siren, shaking — climax **PANIC NOW!!!** flashing until PUSH is tapped again (abort). |
| **Porthole** | "PLEASE DO NOT PRESS THAT BUTTON!!" in green. A third press within 8 s gets red **YOU ARE NOT LISTENING!** then **BUTTON DISABLED** with a loud error tone; taps while disabled only click. |
| **Socket** (right of the label strip, below the screen) | **SCAN INITIATED…** → scrolling command log (Vogons, towels, tea dependency) with a cyan beam sweeping the panel → **Mostly Harmless**, which glows twice. |
| **42=? plate** | **CALCULATING ULTIMATE QUESTION** → log → **ERROR / EARTH DESTROYED** → debug mode concludes **ASK THE MICE!** → the screen slides up to show a mouse on a wheel inside the device; it gets grumpy, walks up, grabs the hatch and slams it shut. |
| **Left-hand gauge** (row above 42=?) | Electronic Thumb: **SUB-ETHA SENS-O-MATIC** → broadcasting a hitch request → Vogons ignore it, the Heart of Gold answers → **RIDE ACCEPTED!** → Infinite Improbability Drive (colours cycle, odds count down to 1 : 1, "Oh no, not again.") → **STAND BY FOR PICKUP** / *Have your towel ready*. |
| **The screen** | A Guide entry, picked at random from four (Earth, Infinite, Alcohol, The Guide), typed line by line with a blinking block cursor that pauses at the end of each line. Entries are original text written in the Guide's spirit. |
| **Right-hand gauge** (row above 42=?) | Nutri-Matic drinks synthesizer: analyses your taste buds, brews (cup filling, bubbles, gurgling, steam from the sockets, pressure needle in the red), *ding* — ALMOST, BUT NOT QUITE, ENTIRELY UNLIKE TEA — then a hot-tea icon above a pulsing **Share and Enjoy!** with a cheery jingle. |
| **3 × 3 plug array** | Static discharge: random lightning arcs to screws, gauges, sockets, the screen and PUSH bezel, with sparks, flashes, crackle and a final fizzle and wisp of smoke. |

Rules shared by all buttons: ignored while the PUSH alarm runs; PUSH or another button cancels the current one; leaving the app stops everything and releases audio (no lock-screen play control); the PUSH alarm pauses and offers "tap to resume".

## Files

- `index.html` – the app: one self-contained page. Images and the Share Tech Mono font are inlined as data URIs; all graphics beyond the device photo are drawn on canvas; all sound is synthesised with Web Audio.
- `src.html` + `assets/` – the editable source. Run `python3 tools/build.py` to regenerate `index.html`.
- `manifest.webmanifest`, `icon-180/192/512.png` – home-screen web-app bits.
- `Dont_Panic_wallpaper.png` – the device artwork as a 1290 × 2796 lock-screen wallpaper, matching the app.
- `tools/art/` – scripts and the original image used to generate the device artwork (`assets/device.jpg`, PUSH cap images). See `tools/art/README.md`.
- `assets/share-tech-mono-OFL.txt` – licence for the embedded font (SIL Open Font License 1.1).

## iPhone notes

- Audio starts on finger **lift** (iOS only unlocks Web Audio on touchend/click), and a silent looping clip keeps sound working with the silent switch on.
- iOS can't lock a web app to portrait; on a phone held sideways the device is counter-rotated so it stays upright.
- In home-screen mode the device is sized from the screen width to sidestep iOS viewport-height quirks.
- No service worker: needs a connection to load.

## Local previews (for testing)

`index.html?t=12` (PUSH sequence at 12 s), `?q=9` (42=?), `?th=8` (Electronic Thumb), `?zap=1.5` (plug array), `?guide=2:5` (Guide entry 2 at 5 s), `?tea=6` (Nutri-Matic).

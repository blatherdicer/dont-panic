# Don't Panic

Interactive sci-fi control panel, published as a home-screen web app (Claude artifact).

- `index.html` – the app: one self-contained page (images inlined as data URIs, sounds synthesised with Web Audio).
- `src.html` + `assets/` – editable source; run `python3 tools/build.py` to regenerate `index.html`.
- `manifest.webmanifest`, `icon-*.png` – home-screen web-app bits.

Interactions: tap PUSH to start the activation sequence (tap again to abort); tap the porthole for a warning.

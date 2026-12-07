# The Magic

A scroll-driven 3D page: camera, code, sport and bat scenes. Models are modelled in Blender and rendered with Three.js (loaded from a CDN, no build step).

- `index.html`, `magic.js`, `magic.css` — the page.
- `assets/models/` — baked Blender output (`.json` manifest with PBR materials + `.bin` mesh data).
- `tools/build_models.py` — regenerates the models:

```
/Applications/Blender.app/Contents/MacOS/Blender -b -P tools/build_models.py -- camera laptop football cricket bat
```

Run `python3 -m http.server` and open `http://localhost:8000/` (add `#magic` to skip the splash, `#magic-0.6` to jump to 60% of the journey).

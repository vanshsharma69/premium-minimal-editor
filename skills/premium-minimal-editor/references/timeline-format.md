# timeline.json (schema pse-timeline/1)

Times are seconds, sizes are pixels of the output (1080x1920 or 1920x1080). Colours: a hex value or a theme name (`accent accent2 ink paper text danger`).

```json
{"schema": "pse-timeline/1",
 "project": {"id": "my-reel", "fps": 30, "width": 1080, "height": 1920, "duration": 32.4},
 "theme": {"accent": "#FFC928", "ink": "#14233F", "fontMain": "Inter Tight", "fontKey": "Inter Tight", "weightMain": 700, "weightKey": 800, "tracking": -0.045},
 "plate": {"type": "dots", "color": "ink"},
 "sources": {"main": {"file": "C:/…/raw.mp4", "words": "words.json", "face": [0.36, 0.22, 0.38, 0.30], "colour": {"correction": {}, "look": "neutral", "adjust": {}, "sharpen": 0.3, "bloom": 0.07}}},
 "assets": [{"file": "photo.jpg", "as": "photo.jpg", "licence": "own"}],
 "video": [], "layers": [], "captions": {"style": {}, "chunks": []}, "transitions": [], "audio": {}, "finish": {"vignette": 0.2, "grain": 0.04}, "export": {"crf": 15}}
```

**video** clips in order, no gaps: `{id, source, in, out, at, speed, camera, push, layout, treat, mirror, mute, still}`
- `camera` keys `{t, scale, fx, fy, dx, dy, rot, ease}`; t counts from the clip start; the ease belongs to the key you travel to. `push` = slow zoom in % per second.
- `layout` keys `{x, y, w, h, r, border, o, rot}` turn the footage into a card on the plate.
- `treat` keys `{blur, dim, bw, subjectBw, cutout}` 0-1: only the background is changed; mattes are made automatically.
- eases: linear in out inOut expoOut expoIn sine back softBack hold.

**layers** all have `{id, type, at, dur, purpose, from}`; optional `z` (`back` = behind the person, `front`, `top`), `follow` (moves with the camera), `enter` / `exit` `{type, frames, dx, dy, blur, overshoot, ease}` with type blur-slide focus pop rise fade scale-blur drop wipe none. Word times inside a layer count from the layer start. For counter, range, timer and strip, `from` is the start value or position (a number), so name the source in `purpose` there.

| type | main fields |
|---|---|
| cluster | x y align, `lines [{role lead/key, size, dx, dy, font, skew, upper, words [{t, at, color}]}]`, sweep, glow, rotate |
| arc | x y text radius size spin (letters on a curve) |
| typed | x y w text size cps color cursor |
| marker | shape circle/underline/highlight, x y w h color |
| icons | x y size gap dir look solid/glass/dark, `items [{icon or text or img, label, at, tilt, bg}]` |
| pills | x y size dir align, `items [{t, icon, at, bg, color}]` |
| steptab, lowerthird | number label / name role |
| counter, range | from to prefix suffix label count / w ticks |
| panel | side top/bottom, h, edge wavy/torn/straight, img or bg |
| image | x y w h img or icon, tag, rotate |
| chapter | bg color number lines, cut |
| connector | points [[x, y]], draw, curve |
| window | x y w title look size `rows [{t, icon, at, hi, right}]` or img |
| waveform | x y w h levels (real voice levels) |
| disc, shade, rect | r / side h opacity / keys |
| endcard | icon or logo, lines, action, clear, bg2 |
| **stage** | full-screen scene with its own camera: look paper/chalk/cloth/sky/plain or `img` (painting, photo: + pan, zoom, focus, dark), theme, `camera [{t, x, y, s, rot, ease}]` (world point in the middle of the screen), or `follow_path {id, lag, ky}`, blur (motion blur), `items [any layer; at counts from the scene start]` |
| path | pts [[x, y]] or d, w, color, draw [start, end], ease, tip dot/ball, gaps [[a, b]] (0-1, words interrupt the line), glow |
| ink | x (middle) y (bottom) w img halo reveal; make the picture with `scripts/pse/ink.py` |
| photo | x y w h img edge torn/straight, tape, tone old/bw, rotate, border |
| halo, spiral, dot | r labels [{t, at}] side dots / r turns draw / r |
| quote | x y w h size (marks around a cluster) |
| graph, bars | points [[x, y, at]] 0-1, marks [{i, t}], ball, grid, xlabel, curve / items [{label, value 0-1, text, at, hi}] |
| lowblur, surface | soft dark blurred caption zone h blur dark / paper texture and dark edges on b-roll |

Icons: code book globe mic people heart leaf search chat play star check arrow cross database archive phone mail chart house bolt calendar clock money spark lock pin headphones camera.

**captions** style `{mode, size, y, x, maxWidth, dim, keyScale, lead, keyColor, font}`, modes line single stack pill plain box serif mix (`mix` = sans with the key words bigger in italic serif, the two-font look). Chunks `{at, end, y, mode, words [{w, at, end, key}]}`. Build them with `captions.chunk()`.

**transitions** `{id, type, at, dur, purpose, from}`: flash invert leak whip(dir) zoomblur defocus tilt wipe(dir, colors) flythrough(source, t) bars shake. `at` is the cut. `pre` = part of the length before the cut; also `amount`, `ease`, `curve` (flash), `blur` (zoomblur), `bounce` (leak). Take the measured settings from `components/presets/recipes.json`: they were fitted frame by frame to real reference moments.

**audio**
- `voice {lufs, denoise 0-1, room 0-1, eq, hiss}`; `hiss` = how loud s-sounds may be against the voice body in dB (default -11; references: median -16.7, sharpest -9.0)
- `voice.fx [{from, to, type reverb/phone, amount, tail}]`: one heavy line with space, or a quoted voice
- `sfx [{id, kind, at, gain, seed, params, on}]` `kit:<name>` = a real recorded-style sound from the installed pack (its sync point lands on `at`; its level is set by itself, `gain` replaces the pack's own number; avoid sounds the pack marks "on top of speech"; search with `scripts/pse/kit.py whoosh`), or our own kinds: whoosh swish whoosh_low pop click tick thud impact boom riser shimmer ding typing subdrop reverse paper shutter glitch. `at` is the moment on screen; the peak is lined up with it.
- `music {mood or file, bpm, seed, under, duck, anchors, sections [[time, energy 0-3]], automation [{t, db}], fade_out}`; `under` = dB below the voice without ducking, `duck` = extra dB while someone speaks.
- `master {lufs -14, tp -1.5}`

Text sizes can be tested before rendering: `textfit.width(text, size, font, weight)` and `textfit.fit(text, max_width, size)`. The check stops text that leaves 36 px margins, goes below 80 % of a vertical frame, or covers the face.

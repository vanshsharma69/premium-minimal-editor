# Components: what exists and where

One renderer draws everything, so the parts live together:

| Topic | Where |
|---|---|
| Captions (word by word, line, box, pill), word clusters, curved text, typed text, hand-drawn marks | `components/remotion/src/text.tsx` |
| Title, name, tag, chapter, window, icon, picture, counter, scale-bar, waveform, line and end cards | `components/remotion/src/cards.tsx` |
| Full-screen scenes with their own camera and the small interface pieces (the engine is the same in our other editor skills; this skill only uses what its lookbook shows) | `components/remotion/src/stage.tsx` |
| Paper, chalk, cloth and canvas textures | `components/textures` (made by `scripts/pse/textures.py`) |
| Ink figure from a photo or a frame | `scripts/pse/ink.py` |
| Raw cut: pauses, repeated takes, fillers | `scripts/pse/cuts.py` |
| Scene plan page | `scripts/pse/plan.py` |
| Sound cue sheet, real sound pack | `scripts/pse/cues.py`, `kit.py` |
| Picture of every scene, when to use it, its settings | `components/lookbook`, `knowledge/guides/scene_library.json` |
| Footage layout, punch-in and slow camera moves, person cut-out, background blur, transitions, film finish | `components/remotion/src/scene.tsx` |
| Movement curves, colours, fonts | `components/remotion/src/core.tsx` |
| Colour correction and 8 looks | `scripts/pse/colour.py` |
| 18 kinds of sound effects (made by code) | `scripts/pse/sfx.py` |
| Music (made by code) | `scripts/pse/music.py` |
| Voice cleaning, mixing, music lowered under speech | `scripts/pse/mix.py` |
| Pauses and mistakes in speech | `scripts/pse/pauses.py` |
| Caption timing, SRT | `scripts/pse/captions.py` |
| Text size and safe-area check | `scripts/pse/textfit.py`, `validate.py` |
| Quality check of the finished file | `scripts/pse/qc.py` |
| Starting values | `components/presets/presets.json` |
| Transition and text-entry settings, fitted frame by frame to professional reels | `components/presets/recipes.json` |
| Fonts, music, logos, pictures | `02_Assets` of the main workspace |

Transitions: flash, invert, light leak, whip, zoom blur, defocus, tilt, wipe, fly-through, bars, shake, and the plain cut.
Colour looks: natural, neutral, clean-bright, warm-contrast, moody, colour-pop, warm-soft, film-warm.
Sounds: whoosh, swish, whoosh_low, pop, click, tick, thud, impact, boom, riser, shimmer, ding, typing, subdrop, reverse, paper, shutter, glitch.

One edit = one `timeline.json` (all fields: the skill's `references/timeline-format.md`).

## Tests (run in the studio folder with `.venv\Scripts\python`)

| Test | What it proves |
|---|---|
| `Pro-Shoot-Editor/validation/engine_test.py` | Raw cut, scene plan, cue sheet, sound pack, scene checks (a few seconds) |
| `Pro-Shoot-Editor/validation/rules_test.py` | The five-direction and approval rules cannot be skipped |
| `Pro-Shoot-Editor/validation/detector_test.py` | A hanging text/face detector is stopped and started again |
| `Pro-Shoot-Editor/validation/component_lab.py` | Draws every component once (`book` = redraws the lookbook) |

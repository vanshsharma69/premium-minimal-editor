# Learning from new references and from feedback

The user can add reels they like. They go in `02_Assets\References\Shoot editing References` of the studio. They are read-only and for analysis only. Run from `HOME\scripts\analysis` with `.venv` Python; each step skips references that are already done:

1. `inventory.py` finds new files (by content, so renamed copies are not counted twice) and gives new REF ids.
2. `measure_frames.py`, `sample_vision.py`, `events.py`, `audio_events.py`, `side_sfx.py`, `av_sync.py`, and `..\transcription\transcribe_batch.py refs`, then `summarise.py`.
3. `sheets.py`, `effect_strips.py`: look at the pictures yourself and add your notes for the new id to `HOME\knowledge\creative-decisions\visual_notes.py`. Numbers alone are not understanding: say which frames you really looked at.
4. `write_reports.py REF-0NN` writes the 13-file report. Add its best moments (time and what is seen) to `HOME\knowledge\reference-inventory\moments.md`, and its id to the `evidence` of the closest style in `HOME\components\presets\presets.json`. If it fits none, add a new style there and describe it in `HOME\knowledge\guides\styles.md`.
5. A technique the components cannot do yet: add it to `HOME\components\remotion\src`, test it with `HOME\validation\component_lab.py`. Keep a copy: an update of the plugin writes the original engine files again.

Feedback: `project_notes.json` is for one video, `preferences.json` is lasting. Only the user's own words create a lasting preference. If a new wish goes against an old one, the new one wins and the old entry gets `"replaced": true`.

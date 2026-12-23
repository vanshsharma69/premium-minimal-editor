# How it works

## The idea

An edit is one text file, `timeline.json`: every cut, camera move, word, graphic and sound with its time. Claude writes this file. The engine turns it into a video. That is why a change takes one line and why the same file gives the same video again.

## The stages

| Stage | What happens | Where |
|---|---|---|
| Inspect | Speech to text, face, light, sound level, pauses | `scripts/pse/pse.py inspect` |
| Raw cut | Finds long pauses, repeated takes and fillers | `cuts.py`, `pauses.py` |
| Five directions | Claude reads the style files, looks at reference frames, suggests five. The engine refuses fewer, look-alike or unapproved ones | `references/five-directions.md` |
| Scene plan | A page with a picture for every sentence | `plan.py` |
| Timeline | Cuts, camera, words, scenes. A check stops text that leaves the frame or covers the face | `validate.py`, `textfit.py` |
| Picture | The person is cut out of the background; colour is corrected; every frame is drawn in a browser | `media.py`, `colour.py`, `components/remotion` |
| Sound | Voice cleaning, effects placed on the exact frame, music that goes down under speech, -14 LUFS | `mix.py`, `cues.py`, `music.py` |
| Check | Black frames, loudness, sync, text, sharpness | `qc.py` |

## The files

```
skills/premium-minimal-editor/
  SKILL.md                      what Claude reads first
  references/                   details, read only when needed
  scripts/setup_studio.py       makes the studio folder
  studio/
    02_Assets/                  fonts, example reel
    motion/remotion/            fixed package versions
    Pro-Shoot-Editor/           the engine (same folder name in all our editor skills)
      knowledge/                the style, its scenes, the rules
      components/lookbook/      a picture of every scene
      demonstrations/           the example, complete and editable
      validation/               the tests
```

## Choices

- **Local.** Footage never leaves the computer.
- **You decide.** Without your choice of a direction the engine does not render.
- **Text reads first.** Few words, big, on the spoken moment, never over the face.
- **One engine, separate knowledge.** This skill only contains its one style. Our other editor skills have their own repository and their own studio folder.

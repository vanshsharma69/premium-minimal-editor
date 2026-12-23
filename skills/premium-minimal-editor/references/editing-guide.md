# Editing guide

Work in this order. Story first, effects last.

1. **Story.** Mark hook, promise, points, proof, ending. The hook may be a strong line from later in the video (never change its meaning). Use `scripts/pse/pauses.py <video> <words.json>` for exact pause positions; whisper times are only good to about 0.2 s. Cut pauses above ~0.35 s to 0.1-0.2 s, keep pauses that carry feeling or a joke.
2. **Framing.** Two or three sizes (see `camera` in the preset). Change size on a cut or on a key word, never at random. Zoom above 1.3x only with sharp footage.
3. **Two text levels.** Graphics carry the key words, quiet captions carry the rest. Where the picture already shows the words, give `captions.chunk(..., skip=[(from, to)])` that range.
4. **One signature idea** per video plus at most one strong transition per 6-10 seconds. Everything else is a clean cut.
5. **Every layer has `purpose` and `from`** (reference id and time). If you cannot write the purpose, delete the layer.
6. **Colour.** `colour_suggestion` from the inspection is the correction; the look comes from the style. Compare looks on three frames before choosing. Skin must stay natural.
7. **Sound.** Sounds belong to things that move on screen. Vary them: whoosh for movement, pop for small items, thud or impact for big words, riser before a change. The mixer lines up the peak with `at`. About one sound per 1.5-3 s in busy styles, far fewer in calm ones; no sound on most plain cuts. Music parts start on cuts with `anchors`; energy 0 gives a moment of quiet before something important.
8. **Ending.** One action. Ask the user for the handle or keyword if it is unknown; never invent one.

## Start from the example

Copy the structure of `HOME\demonstrations\Premium-Minimal\build_timeline.py`: cuts first, then `say("word")` gives the exact output time of every word, so layers, sounds and captions follow when a cut changes. Do not copy its look: take the approved style's preset.

## Commands

```
PSE check <project>                      finds text off screen, text on the face, overlaps, misspelt captions, crowded sound
PSE stills <project> 0.1,1.5,4.2         look before rendering (first run prepares frames and mattes)
PSE audio <project>                      sound mix and its measurements
PSE render <project> --from 0 --to 6     only a part
PSE render <project> [--draft]           whole video, half size with --draft
PSE qc <project>                         technical report on the newest render
```

`HOME\scripts\pse\pse.py -h` lists all. Revisions: change `build_timeline.py` or `timeline.json`, check, stills of the changed moments, render. Old renders and their timelines stay in `renders/`.

## Captions

English, Hindi and Hinglish work (Hindi letters use Noto Sans Devanagari). Keep Hinglish in Roman letters exactly as people write it (kya, nahi, matlab), never translate unless asked. The speech model often writes Hindi letters for Hinglish: rewrite them in Roman and keep the times. Fix names, brands and numbers by hand.

## Full-screen scenes (stage)

Learned from the tutorial and from building the example:

- One world per idea. Put all words of a sentence into ONE stage and move its camera; do not cut between several stages. The line runs ahead of the camera, the word appears as the camera arrives (camera key about 0.14 s after the word, ease `out`).
- Never an empty screen: when the camera travels longer than 0.4 s, something must be on the way (a small word, the line, a dot).
- One big word in italic serif (Instrument Serif, colour accent), the rest in Inter Tight. Big 200-360 px, small 70-150 px. At most 5 words on screen.
- Ink figure: `y` is the bottom edge. Leave 60 px between the hair and the text; never put words on the head.
- Labels of a halo need about 270 px beside the circle: move the figure to the other side.
- Colours: one accent only. White paper, black chalk and blue cloth may alternate, not more than three worlds in 30 s.
- Face parts between the scenes: caption mode `mix` on a `lowblur` zone, one punch-in on the key word, a name behind the head. When you move the framing, look at all four corners: lamps, fans and edges come into view.
- Copy settings from `HOME\components\lookbook\lookbook.json`, then adapt them.

## Rules for taste

No zoom without a reason. No whoosh on every cut. No text on the face. No emoji unless the style needs one. No unrelated stock. Not every word bounces. Nothing important in the lowest 20 % or at the right edge of a vertical video. No spelling mistakes. Leave quiet moments.

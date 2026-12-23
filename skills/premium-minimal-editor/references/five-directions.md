# Five directions

Goal: five edits this footage could really become. Not five colour variants of one edit.

1. Read `analysis.json`, `transcript.txt`, `sheet.jpg`, and `HOME\feedback\preferences.json`.
2. Read the style in `HOME\knowledge\guides\styles.md` and check that the clip fits it. If it does not (see "Not for"), say so first (content, speaker, audience, platform, duration, tone, brand, footage quality, assets, viewer action). Drop families whose needs are missing (for example no clean cut-out possible, no b-roll).
3. The five directions are five really different Premium Minimal edits of this clip, for example: **line-led** (one line leads through a paper world), **chalk-led** (black board, graph or bars), **figure-led** (ink figure with circle or spiral), **quote-led** (blue cloth, big quotes), **photo-led** (paintings and printed photos, calmest). Write that word into `family`. Each has its own hook, caption look, colour and rhythm: the check refuses five entries that look alike.
4. Look: `PSE look <project> REF-0NN@seconds ...` with one or two moments per direction (times are in `HOME\knowledge\reference-inventory\moments.md`). Open every picture. Note size, position, colours, how many frames a move takes, and how busy the frame is. Also open the strips of the scenes you want to use in `HOME\components\lookbook`. REF-001 is the example reel of this style; reels the user added come after it. Describe what you SAW, for this video. If a picture does not show what the notes say, trust the picture and choose another moment.
5. Fill every field with things from THIS video: the real hook sentence, real key words, real moments ("at 0:14, on 'pachaas hazaar'"). A direction that would fit any video is not ready.

## styles.json

```json
{"recommendation": "2, because ...", "check_names": "every name you heard", "styles": [ {
 "name": "", "family": "line-led", "explanation": "",
 "references": "REF-001 0:03.9, REF-001 0:12.2",
 "hook": "", "first_3_seconds": "", "cutting": "", "caption_look": "", "fonts": "", "caption_palette": "",
 "caption_animation": "", "grade": "", "camera": "", "transitions": "", "broll": "", "motion_graphics": "",
 "sfx": "", "music": "", "emotion": "", "best_use": "", "complexity": "",
 "viewer_sees": "", "viewer_hears": "" } ] }
```

- `references`: REF id **with a timestamp** that shows the technique. Look the times up in `moments.md`; do not guess.
- `fonts`: only fonts in `02_Assets/Fonts`, described as "similar to" when copying a look.
- `music`: own composition (moods tech, warm, drive, calm, dark) or a file in `02_Assets/Music`.
- **Language:** write every field in the language of the user's request. A Hinglish request ("Is video ko edit karo") gets Roman Hinglish fields: "Bade yellow words head ke peeche aate hain". An English request gets simple English. Style names, font names and the last question stay English.
- Every field: one or two short sentences, at most 200 letters. Simple words.
- `check_names`: every person, brand and place name in the speech that the user has not written themselves. The speech model mishears names. Never put an unchecked name on screen without asking.
- Write "the speaker", not "he", "she" or "her". Only if the user has said it: add `"pronouns_from_user": "she"`. In Hinglish the verb shows it too: write "speaker batate hain", never "bata rahi hain" or "bata raha hai". This also counts for your own opening lines.
- Promise only what the engine can draw: see the component list in `timeline-format.md` and `HOME\known_limitations.md`. If an idea needs a new drawing, say so in `complexity` and call it high.
- `complexity`: easy, medium or high, with the reason. Give no render times you have not measured.

## In chat

Write in the user's language (simple English or Roman Hinglish). Start with two or three lines: what the clip is about, and what you will repair in every version. Then give **the whole `chat.md`** that `PSE styles` wrote: every line of all five directions, the table, the recommendation, the names to check, and the exact question as the last line. Do not shorten it and do not point to a file instead: the user decides from the chat. Stop there. Do not start frames, timeline or render "to save time".

## The answer

- "2" → approve 2. "Style 2 captions with style 5 sound" → `--choice 2 --mix captions=2,sound=5`; check that the parts do not fight for attention and tell the user in one line if two parts fight.
- "Something else" → make five new ones with what they said. Unclear answer → ask one short question.

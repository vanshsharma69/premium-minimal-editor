# Scene plan: decide before building

Why: the plan is what makes an edit good, not the effects. Changing a line in a plan takes seconds, changing a finished scene takes minutes.

1. Split the final script into beats: one idea each, 1-5 seconds. Give each a role: hook, announce, describe, problem, proof, list, cta.
2. **Rhythm rule:** when a new point is *announced*, stay on the speaker. When it is *described*, show it. A problem line: closer, grey world or a little reverb.
3. For each beat choose 2-4 scenes from `HOME\knowledge\guides\scene_library.json` (`when` and `avoid` decide). Open the picture strips in `HOME\components\lookbook\` of the ones you pick. Options must be really different: one calm, one stronger.
4. **Hook = three things at once:** the speaker with the eyes on the upper-third line, a text that gives the reason to watch, and one picture that supports it.
5. Balance: 35-55 % full scenes; less for emotional stories. No scene type more than twice. No plain speaker longer than 5 s.
6. Every option says what the viewer SEES for this very sentence, and why. Numbers and names only if they are spoken.
7. `assets`: every picture or sound you would have to fetch: what, source, licence, size, cost. Downloading needs the user's yes; the plan page is the right place to ask for all of it at once.
8. `PSE plan <project> plan.json`, open the page once yourself, send it to the user (SendUserFile), and stop.
9. Build exactly what was chosen. Notes win over your pick. If a wish cannot be drawn, say so before building.

```json
{"title": "", "look": "Style: Premium Minimal.", "note": "", "beats": [
 {"from": 0, "to": 1.2, "src": 41.5, "role": "hook", "text": "spoken words", "pick": 1, "options": [
  {"scene": "cluster behind head", "name": "Project name behind the head", "what": "", "why": ""}, {"scene": "face", "name": "Speaker only", "what": "", "why": ""}]}],
 "assets": [{"what": "", "source": "", "licence": "", "size": "", "cost": "free"}]}
```
`src` = second in the raw video for the small picture. Worked example: `HOME\demonstrations\Premium-Minimal\plan.json`.

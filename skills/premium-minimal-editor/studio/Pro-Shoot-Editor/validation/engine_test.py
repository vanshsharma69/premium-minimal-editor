"""Tests of the engine: raw cut, scene plan, cue sheet, sound-pack connector, stage checks. No rendering, a few seconds. python validation/engine_test.py"""
import json, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "scripts/pse"))
import numpy as np, soundfile as sf
D2 = H / "demonstrations/Premium-Minimal"  # the worked example
from lib import *
import cues, cuts, kit, plan, validate
R = []
def ok(n, c, info=""): R.append(bool(c)); print("PASS" if c else "FAIL", n, info)
def W(s):
    t = 0.; o = []
    for w in s.split():
        if w[0] == "|": t += float(w[1:]); continue
        o.append(dict(w=w, s=round(t, 2), e=round(t + .25, 2))); t += .28
    return o
def cut(s): w = W(s); r, x = cuts.propose(w, [], w[-1]["e"] + 1); return " ".join(q["text"] for q in r), [q["why"] for q in x], r
a, x, r = cut("Today I will show you how |.8 today I will show you how to cut fast. |.6 um |.4 Then we export."); ok("the broken first take goes, the last one stays", a == "today I will show you how to cut fast. Then we export.", a); ok("filler sounds are found", "filler sound" in x)
a, x, _ = cut("First we want to |.15 we want to import the clip."); ok("a restart inside a sentence is found", a == "First we want to import the clip.", a)
a, x, _ = cut("The funds will be used to build a school. |.6 The funds will also pay for books."); ok("two different sentences with the same start both stay", not x, x)
a, x, _ = cut("It is very very good and we like it."); ok("meant repetition stays", not x, x)
a, x, r = cut("मैं आपको बताता हूँ कि |.8 मैं आपको बताता हूँ कि कैसे करना है"); ok("works in Hindi letters", len(x) == 1 and a.endswith("कैसे करना है"))
ok("clips follow each other without gap", all(abs(p["at"] + p["out"] - p["in"] - q["at"]) < .003 for p, q in zip(r, r[1:])))
L = load(H / "components/lookbook/lookbook.json"); S = plan.LIB; miss = [k for k in S if not k.startswith("_") and (k not in L or not (H / "components/lookbook" / (plan.slug(k) + ".still.jpg")).exists())]; ok("every scene of the library has a picture and settings", not miss, miss)
kn = {f"REF-{i:03d}" for i in range(1, 2)}; bad = [k for k, v in S.items() if not k.startswith("_") and any(q not in kn for q in re.findall(r"REF-\d+", v["from"]))]; ok("every named reference exists", not bad, bad)
p = load(D2 / "plan.json"); ok("the example plan is accepted", not plan.check(p)[0])
q = json.loads(json.dumps(p)); q["beats"][0]["options"] = q["beats"][0]["options"][:1]; ok("a beat with one option is refused", any("2 to 4" in e for e in plan.check(q)[0]))
q = json.loads(json.dumps(p)); q["beats"][2]["role"] = "announce"; q["beats"][2]["options"][0]["scene"] = "stage cloth: quote"; ok("announcing a point with a full scene gives a warning", any("announced" in w for w in plan.check(q)[1]))
h = (D2 / "scene-plan.html").read_text("utf-8"); ok("the plan page needs no internet", "http" not in re.sub(r"data:image[^\"]+", "", h)); ok("the page has one card per option", h.count('class="o"') == sum(len(b["options"]) for b in p["beats"]))
T = load(D2 / "timeline.json"); C = cues.propose(T); ok("cue sheet: no two sounds closer than 0.16 s", all(b["at"] - a["at"] >= .159 for a, b in zip(C, C[1:])), len(C)); ok("cue sheet: never three equal sounds in a row", not any(a["kit"] == b["kit"] == c["kit"] and c["priority"] < 3 for a, b, c in zip(C, C[1:], C[2:])))
e, w = validate.check(D2, T); ok("the example timeline has no errors", not e, e[:2])
t = json.loads(json.dumps(T)); t["layers"].append(dict(id="zz", type="stage", at=0, dur=1, look="paper", items=[dict(type="nonsense")])); ok("an unknown scene part is refused", any("unknown stage item" in x for x in validate.check(D2, t)[0]))
t = json.loads(json.dumps(T)); t["audio"]["sfx"].append(dict(id="x", kind="kit:not-there", at=1)); ok("a missing pack sound is refused", any("sound" in x and "x:" in x for x in validate.check(D2, t)[0]))
with tempfile.TemporaryDirectory() as d:  # a tiny stand-in pack with the same data format
    d = Path(d); y = np.zeros((4800, 1), np.float32); y[960] = .5; sf.write(d / "a.wav", y, 48000, subtype="PCM_24"); (d / "sounds.json").write_text(json.dumps(dict(sounds=[dict(id="a", file="a.wav", sync=dict(at=.02), under_voiceover_db=-4)])), "utf-8"); old = kit.HOME; kit.HOME = d; kit.index.cache_clear(); kit.sound.cache_clear()
    import mix
    rep = {}; z = mix.place(48000, dict(audio=dict(sfx=[dict(id="k", kind="kit:a", at=.5)])), rep); lv = 20 * np.log10(np.abs(z).max() * mix.db(-13) / .5); ok("a pack sound keeps the level the pack was made for", abs(lv + 4) < .1, round(lv, 2)); ok("a pack sound hits its moment exactly", np.abs(z[:, 0]).argmax() == 24000, int(np.abs(z[:, 0]).argmax())); kit.HOME = old; kit.index.cache_clear(); kit.sound.cache_clear()
import mix
y = np.zeros((96000, 2), np.float32); y[24000:36000] = .1 * np.sin(np.arange(12000) * 2 * np.pi * 800 / 48000)[:, None]; z = mix.space(y, dict(audio=dict(voice=dict(fx=[{"from": .5, "to": .75, "type": "reverb"}])))); ok("reverb rings after the line and leaves the rest alone", np.abs(z[37000:50000]).max() > .001 and np.abs(z[:23000]).max() < 1e-5, (float(np.abs(z[37000:50000]).max()), float(np.abs(z[:23000]).max())))
import captions
k = captions.chunk([dict(w="in", at=2.02, end=2.2, clip=0), dict(w="service", at=2.22, end=2.6, clip=0)], skip=[(1, 2)]); ok("no caption starts while a full scene is still up", k[0]["at"] >= 2, k[0]["at"])
import os, pse
os.chdir(H); k0 = pse.picture_key(D2, T); t = json.loads(json.dumps(T)); t["audio"]["sfx"] = []; t3 = json.loads(json.dumps(T)); t3["layers"][0]["x"] = 1
ok("a sound change keeps the picture, a picture change does not", pse.picture_key(D2.relative_to(H), t) == k0 != pse.picture_key(D2, t3))
if kit.have(): ok("every pack sound the cue sheet can choose exists", not (m := [i for i in re.findall(r'"([a-z]+(?:-[a-z0-9]+)+)", "[a-z]+"', (H / "scripts/pse/cues.py").read_text("utf-8")) if kit.why(i)]), m)
j = load(H / "components/presets/presets.json"); ok("starting values: exactly the one style of this skill", [k for k in j if k[0] != "_"] == ["premium-minimal"])
print(f"{sum(R)}/{len(R)}"); sys.exit(not all(R))

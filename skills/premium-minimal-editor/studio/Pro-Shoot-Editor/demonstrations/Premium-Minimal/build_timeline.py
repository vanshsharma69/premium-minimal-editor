"""Worked example "Premium Minimal": the same talk, calm and expensive. Words behind the head, then paper, chalk and one blue line that leads to the words.
Run in the studio folder:  .venv\\Scripts\\python Pro-Shoot-Editor\\demonstrations\\Premium-Minimal\\build_timeline.py
then                       .venv\\Scripts\\python Pro-Shoot-Editor\\scripts\\pse\\pse.py render Pro-Shoot-Editor/demonstrations/Premium-Minimal"""
import sys
from pathlib import Path
P = Path(__file__).resolve().parent; sys.path.insert(0, str(P.parents[1] / "scripts" / "pse"))
from lib import *
import numpy as np
import captions as CP, cues, ink
import cv2
A = load(P / "analysis.json"); f = A["face"]; W = load(P / "words.json")["words"]; Q = load(PSE / "components/presets/presets.json")["premium-minimal"]; SENT = [[]]
if not (P / "img/ink.png").exists(): (P / "img").mkdir(exist_ok=True); run(["ffmpeg", "-v", "error", "-y", "-ss", "24.9", "-i", P / "raw.mp4", "-frames:v", "1", P / "img/_f.png"]); fr = cv2.imread(str(P / "img/_f.png")); m = np.clip(ink.subject(fr) * 5, 0, 1); cv2.imwrite(str(P / "img/ink.png"), ink.ink(fr, m, "101216", dots=True)); (P / "img/_f.png").unlink()
for w in W:
    SENT[-1].append(w)
    if re.search(r"[.!?]$", w["w"]): SENT.append([])
FR = dict(wide=dict(scale=1.0, fx=.5, fy=.5), mid=dict(scale=1.14, fx=.5, fy=.4), close=dict(scale=1.3, fx=.5, fy=.36)); IT = dict(font="Instrument Serif", italic=True, weight=400)
V, t = [], 0.
for i, (s, fr) in enumerate(zip(SENT, ("wide", "mid", "wide", "mid", "wide", "mid", "wide", "mid"))):
    a, b = round(s[0]["s"] - .1, 3), round(s[-1]["e"] + (1.0 if i == 7 else .14), 3); V.append(dict(id=f"s{i}", source="main", **{"in": a}, out=b, at=round(t, 3), camera=[dict(t=0, **FR[fr])], push=1.0)); t += b - a
v = {x["id"]: x for x in V}; S = {k: x["at"] for k, x in v.items()}; DUR = round(t, 2)
TL = dict(schema="pse-timeline/1", demo=True, project=dict(id="example-premium-minimal", title="Premium Minimal example", fps=30, width=1080, height=1920, duration=DUR, style="premium-minimal"), theme=Q["theme"], plate=dict(type="dots", color="ink"),
          sources=dict(main=dict(file="raw.mp4", words="words.json", licence="own drawing and synthetic voice, MIT", credit="Original presenter drawn for this project", background_blur=20, face=[f["x"], f["y"], f["w"], f["h"]], colour=dict(correction=A["colour_suggestion"], look=Q["look"], adjust={}, sharpen=.1, bloom=.05))),
          assets=[dict(file="img/ink.png", licence="own (made from a frame of the raw clip)", **{"as": "img/ink.png"})], video=V, layers=[], transitions=[], allowed_words=[], finish=Q["finish"], export=dict(crf=16))
say = CP.Say(CP.words_out(P, TL)); E = lambda w, n=1, a=0.: round(say(w, n, a) - .07, 3); C = lambda x, y, *lines, **k: dict(type="cluster", x=x, y=y, align="center", lines=list(lines), **k)
def lay(id, type, at, end, purpose, ref, **k): TL["layers"].append(dict(id=id, type=type, at=round(max(0, at), 3), dur=round(end - max(0, at), 3), purpose=purpose, **{"from": ref}, **k))
def ws(text, at, base): return [dict(t=w, at=round(max(0, a - base), 3)) for w, a in zip(text.split(), at)]
def one(t, **k): return [dict(t=t, at=0, **k)]
def behind(id, a, b, purpose, *lines): lay(id, "cluster", a, b, purpose, "engine: cluster behind head", z="back", x=540, y=235, align="center", shadow=.3, lines=list(lines))
# 1 hook: the claim behind the head
pf, cl = E("perfect"), E("clear"); behind("perfect", 0, S["s1"], "The wrong goal, already on screen in the first frame", dict(size=92, words=[dict(t="Nobody", at=0), dict(t="stops", at=0)], enter=dict(type="none")), dict(role="key", size=270, color="text", words=ws("perfect", [pf], 0), **IT)); v["s0"]["treat"] = [dict(t=0, dim=.3)]
behind("clear", E("stop"), S["s2"], "The right goal, same place", dict(size=92, words=ws("They stop", [E("They"), E("stop")], E("stop"))), dict(role="key", size=330, color="accent2", words=ws("clear", [cl], E("stop")), **IT)); v["s1"]["treat"] = [dict(t=0, dim=.3)]
# 2 three seconds: one line with stops, the camera travels to the question
a, z = S["s2"], S["s3"]; fi, th, vi, ask, on, tg = [round(E(*q) - a, 3) for q in (("first",), ("three",), ("viewer",), ("asks",), ("one", 2), ("thing",))]
lay("three", "stage", a, z, "Three seconds are a line with three stops, then the camera arrives at the one question", "GUIDE-B 4+5", look="chalk", theme=dict(accent="#3D6BFF"), blur=.2, camera=[dict(t=0, x=540, y=960, s=1.05), dict(t=round(vi - .22, 3), x=560, y=960, s=1, ease="linear"), dict(t=round(vi + .16, 3), x=1700, y=960, ease="out"), dict(t=round(on - .18, 3), x=1730, y=960, ease="linear"), dict(t=round(on + .16, 3), x=2850, y=960, ease="out"), dict(t=round(z - a, 3), x=2870, y=960, s=1.03, ease="linear")],
    items=[C(540, 640, dict(size=110, words=[dict(t="the", at=0), dict(t="first", at=fi)]), dict(role="key", size=250, color="text", words=[dict(t="3 seconds", at=th)], **IT)), dict(type="path", pts=[[150, 1080], [930, 1080]], w=22, color="accent", draw=[round(th - .05, 3), round(vi - .15, 3)], ease="linear", tip="dot"), *[dict(type="dot", x=x, y=1080, r=20, at=round(th + i * .28, 3)) for i, x in enumerate((230, 540, 850))],
           dict(type="path", pts=[[930, 1080], [1700, 1080], [2500, 1080]], w=22, color="accent", draw=[round(vi - .2, 3), round(on + .05, 3)], ease="inOut"), C(1700, 870, dict(size=110, words=[dict(t="your", at=round(vi - .1, 3)), dict(t="viewer", at=vi)]), dict(role="key", size=230, color="text", words=[dict(t="asks", at=ask)], **IT)), C(2850, 940, dict(role="key", size=300, color="accent", words=[dict(t="one", at=0)], **IT), dict(size=130, words=[dict(t="thing", at=round(tg - on, 3))]), at=on)])
# 3 the question and the answer: calm, on the face
i = E("Is"); behind("me", i, S["s4"], "The question, as big as it feels", dict(size=92, words=ws("Is this", [i, E("this")], i)), dict(role="key", size=310, color="text", words=ws("for me?", [E("for", 1, i), E("me?")], i), **IT)); v["s3"]["treat"] = [dict(t=0, dim=.3)]
q = v["s4"]["camera"]; fs = E("first", 2) - S["s4"]; q += [dict(t=round(fs, 3), **FR["wide"]), dict(t=round(fs + .3, 3), ease="expoOut", **FR["mid"])]
# 4 three jobs in one world: a line leads from one to the next, the quiet one is small on purpose
a, z = S["s5"] + .02, S["s6"]; cu, pa, pu, bg, wd, le, qu, mt = [round(E(*q) - a, 3) for q in (("cut",), ("pauses",), ("put",), ("big",), ("word",), ("leave",), ("quiet",), ("moment",))]; Y = (960, 2500, 4000)
lay("jobs", "stage", a, z, "Three jobs on one way: cut, enlarge, leave empty", "GUIDE-B 4", look="paper", blur=.2, camera=[dict(t=0, x=540, y=900, s=1.06), dict(t=round(pu - .2, 3), x=540, y=Y[0], s=1, ease="out"), dict(t=round(pu + .16, 3), x=540, y=Y[1], ease="out"), dict(t=round(le - .1, 3), x=540, y=Y[1] + 30, ease="linear"), dict(t=round(le + .3, 3), x=540, y=Y[2], ease="out"), dict(t=round(z - a, 3), x=540, y=Y[2], s=1.02, ease="linear")],
    items=[C(540, 760, dict(size=120, words=[dict(t="cut", at=cu), dict(t="the", at=round(cu + .16, 3))])), C(540, 960, dict(role="key", size=290, color="accent", words=[dict(t="pauses", at=0)], **IT), at=pa), dict(type="path", pts=[[540, 1190], [540, 2130]], w=24, draw=[round(pu - .3, 3), round(pu + .12, 3)], ease="inOut"),
           C(540, 2270, dict(size=120, words=[dict(t="put the", at=0)]), at=pu), C(540, 2510, dict(role="key", size=500, color="text", words=[dict(t="big", at=0)]), at=bg), C(400, 2790, dict(size=150, words=[dict(t="word", at=0)], **IT), at=wd), dict(type="path", pts=[[540, 2950], [540, 3800]], w=24, draw=[round(le - .28, 3), round(le + .2, 3)], ease="inOut"), C(540, 4000, dict(size=86, words=[dict(t="one quiet moment", at=0)], **IT), at=round(qu - .25, 3))])
# 5 turn on the face, answer on paper with an ink figure
gd = E("Good"); behind("good", gd, S["s7"], "What good editing is not", dict(size=100, words=ws("Good editing", [gd, E("editing")], gd)), dict(role="key", size=250, color="text", words=ws("isn’t more", [E("isn't"), E("more")], gd), **IT)); v["s6"]["treat"] = [dict(t=0, dim=.3)]
a = S["s7"]; ls, ns = round(E("less") - a, 3), round(E("noise") - a, 3)
lay("less", "stage", a, DUR, "The answer: one figure, one line, two words", "GUIDE-B 7", look="paper", blur=.2, camera=[dict(t=0, x=540, y=900, s=1.1), dict(t=.45, x=540, y=960, s=1, ease="expoOut"), dict(t=round(DUR - a, 3), x=540, y=960, s=1.04, ease="linear")], items=[dict(type="path", pts=[[540, -200], [540, 170]], w=24, draw=[0, .25], ease="out"), dict(type="ink", x=540, y=1960, w=900, img="img/ink.png", halo="accent"), C(540, 380, dict(size=110, words=[dict(t="it’s", at=0)]), dict(role="key", size=300, color="accent", words=[dict(t="less", at=ls), dict(t="noise", at=ns)], **IT))])
# 6 quiet captions where no scene shows the words
skip = [(0, S["s4"]), (S["s5"], S["s6"]), (S["s7"], DUR)]; TL["captions"] = dict(style=dict(mode="mix", size=82, y=1430, maxWidth=880), chunks=[c for c in CP.chunk(say.W, 5, 23, skip=skip, keys=["first.", "effects."]) if c["at"] < S["s5"] or c["at"] >= E("effects") - .2])
for i, (x, y) in enumerate(((S["s4"], S["s5"]), (S["s6"], S["s7"]))): lay(f"low{i}", "lowblur", x, y, "Soft dark zone keeps the captions readable", "engine", h=860, blur=10, dark=.7)
# 7 sound last
TL["audio"] = dict(voice=dict(lufs=-16, denoise=.6, room=0), sfx=[], music=dict(mood=Q["music"]["mood"], bpm=84, seed=7, under=Q["music"]["under"], duck=Q["music"]["duck"], anchors=[S["s1"], S["s2"], S["s3"], S["s5"], S["s6"], S["s7"]], sections=[[0, 2], [S["s3"], 1], [S["s5"], 3], [S["s5"] + le, 0], [S["s6"], 1], [S["s7"], 2]], fade_out=1.), master=dict(lufs=-14, tp=-1.5)); TL["audio"]["sfx"] = cues.as_sfx(cues.propose(TL))
dump(P / "timeline.json", TL); CP.write(P, TL); fs = sum(l["dur"] for l in TL["layers"] if l["type"] == "stage"); print(f"{DUR} s, full scenes {fs / DUR:.0%}, {len(TL['layers'])} layers, {len(TL['audio']['sfx'])} sounds", {k: round(x, 2) for k, x in S.items()})

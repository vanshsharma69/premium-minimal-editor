"""Check a timeline before rendering. errors stop the render, warnings are printed.

Rules come from the project's quality list: text inside safe zones, words on time, effects with a purpose, no crowded sound, only approved styles.
"""
import re
from lib import *
import kit
import sfx as FX
import textfit as TF
TYPES = {"cluster", "arc", "typed", "marker", "icons", "pills", "steptab", "lowerthird", "counter", "range", "panel", "image", "chapter", "connector", "window", "waveform", "endcard", "disc", "shade", "rect",
         "stage", "path", "dot", "spiral", "halo", "ink", "photo", "quote", "graph", "bars", "chips", "notify", "timer", "compare", "strip", "orbit", "words", "lowblur", "surface"}
TRANS = {"flash", "invert", "leak", "whip", "zoomblur", "defocus", "tilt", "wipe", "flythrough", "bars", "shake"}
norm = lambda s: re.sub(r"[^\w]+", "", s.lower())


def key_at(K, t, d):
    """Same rule as the renderer: values travel to the next key (easing ignored, close enough for a check)."""
    v = dict(d); F = []
    for k in K or []: v = {**v, **k}; F.append(v)
    if not F: return dict(d)
    if t <= F[0].get("t", 0): return F[0]
    for a, b in zip(F, F[1:]):
        if t < b["t"]: u = (t - a["t"]) / max(1e-6, b["t"] - a["t"]); return {n: a[n] + (b[n] - a[n]) * u if isinstance(a.get(n), (int, float)) and isinstance(b[n], (int, float)) else a.get(n) for n in b}
    return F[-1]


def face_at(P, tl, t):
    """Face box on the output frame at a moment, from the measured face and the camera keys."""
    c = next((c for c in reversed(tl["video"]) if c["at"] - 1e-6 <= t < c["at"] + clip_len(c)), None)
    if not c: return None
    s = tl["sources"][c["source"]]; f = s.get("face")
    if not f: return None
    W, H = tl["project"]["width"], tl["project"]["height"]; p = t - c["at"]; k = key_at(c.get("camera"), p, dict(t=0, scale=1, fx=.5, fy=.42, dx=0, dy=0)); L = key_at(c.get("layout"), p, dict(t=0, x=0, y=0, w=W, h=H)); z = k["scale"] * (1 + c.get("push", 0) / 100 * p); iw, ih = s.get("width", W), s.get("height", H); q = max(L["w"] / iw, L["h"] / ih); cw, chh = iw * q, ih * q
    ox = min(0, max(L["w"] - cw * z, (L["w"] - cw) * k["fx"] + k["fx"] * cw * (1 - z) + k["dx"])); oy = min(0, max(L["h"] - chh * z, (L["h"] - chh) * k["fy"] + k["fy"] * chh * (1 - z) + k["dy"])); return L["x"] + ox + f[0] * cw * z, L["y"] + oy + f[1] * chh * z, L["x"] + ox + (f[0] + f[2]) * cw * z, L["y"] + oy + (f[1] + f[3]) * chh * z


def check(P, tl):
    E, W = [], []; pr = tl["project"]; D, H, Wd = pr["duration"], pr["height"], pr["width"]; vert = H > Wd; lay = [l for l in tl["layers"] if not l.get("off")]
    ch0, st0 = (tl.get("captions") or {}).get("chunks", []), (tl.get("captions") or {}).get("style", {})
    if tl.get("schema") != "pse-timeline/1": E.append("schema must be pse-timeline/1")
    end = 0
    for c in sorted(tl["video"], key=lambda c: c["at"]):
        if c["out"] <= c["in"]: E.append(f"clip {c['id']}: out <= in")
        if c["source"] not in tl["sources"]: E.append(f"clip {c['id']}: unknown source")
        if c["at"] - end > .02: E.append(f"gap in the picture {end:.2f}-{c['at']:.2f} before {c['id']}")
        end = max(end, c["at"] + (c["out"] - c["in"] if c.get("still") else clip_len(c))); s = max([k.get("scale", 1) for k in c.get("camera", [])] + [1])
        if s > 1.6: W.append(f"clip {c['id']}: zoom {s:.2f}x may look soft")
    if end < D - .04: E.append(f"picture ends at {end:.2f}, project is {D:.2f}")
    ids = [x["id"] for x in tl["video"] + tl["layers"] + tl["transitions"]]
    if len(ids) != len(set(ids)): E.append("duplicate ids: " + ", ".join({i for i in ids if ids.count(i) > 1}))
    for l in lay:
        if l["type"] not in TYPES: E.append(f"{l['id']}: unknown layer type {l['type']}")
        if l["at"] < 0 or l["at"] + l["dur"] > D + .05: E.append(f"{l['id']}: outside the video")
        if not l.get("purpose"): W.append(f"{l['id']}: no purpose written")
        if not l.get("from"): W.append(f"{l['id']}: no reference named")
        if vert and l["type"] in ("cluster", "pills", "arc", "lowerthird", "counter") and l.get("y") is not None and not l.get("allow_outside"):
            if l["y"] > .8 * H: E.append(f"{l['id']}: text at {l['y']/H:.0%} is under the app buttons (limit 80 %)")
            if l["y"] < .07 * H: W.append(f"{l['id']}: text very close to the top")
        for q in l.get("lines", []):
            for w in q.get("words", []):
                if w.get("at", 0) > l["dur"]: E.append(f"{l['id']}: word '{w['t']}' starts after the layer ends")
    for l in lay:
        if l["type"] != "stage": continue
        cam = l.get("camera") or l.get("follow_path")
        for q in l.get("items", []):
            if q["type"] not in TYPES or q["type"] == "stage": E.append(f"{l['id']}: unknown stage item {q['type']}"); continue
            if q.get("at", 0) >= l["dur"]: E.append(f"{l['id']}: item {q.get('id', q['type'])} starts after the scene ends")
            for k in q.get("lines", []) if q["type"] == "cluster" else []:
                for w in k["words"]:
                    if q.get("at", 0) + w.get("at", 0) > l["dur"] - .25: E.append(f"{l['id']}: '{w['t']}' is on screen for less than 0.25 s")
            if q["type"] == "cluster" and not cam:
                x0, y0, x1, y1, R = TF.cluster_box(q, {**(tl.get("theme") or {}), **(l.get("theme") or {})})
                if x0 < 36 or x1 > Wd - 36: E.append(f"{l['id']}: text runs from x {x0:.0f} to {x1:.0f}, keep it inside 36-{Wd-36}: {max(R, key=lambda r: r[1])}")
                if vert and y1 > .8 * H: E.append(f"{l['id']}: text ends at {y1/H:.0%} of the height, limit 80 %")
    for l in lay:
        if l["type"] != "cluster": continue
        x0, y0, x1, y1, R = TF.cluster_box(l, tl.get("theme")); m = 36
        if (x0 < m or x1 > Wd - m) and not l.get("allow_outside"): E.append(f"{l['id']}: text runs from x {x0:.0f} to {x1:.0f}, keep it inside {m}-{Wd-m}: {max(R, key=lambda r: r[1])}")
        if vert and y1 > .8 * H and not l.get("allow_outside"): E.append(f"{l['id']}: text ends at {y1/H:.0%} of the height, limit 80 %")
        if l.get("z") != "back" and not l.get("over_face"):
            for f in (.3, .7):
                b = face_at(P, tl, l["at"] + l["dur"] * f)
                if b and min(x1, b[2]) > max(x0, b[0]) and min(y1, b[3]) - max(y0, b[1]) > .06 * (b[3] - b[1]): E.append(f"{l['id']}: text covers the face"); break
    for l in lay:
        if l["type"] == "pills":
            for q in l["items"]:
                s = q.get("size", l.get("size", 56)); w = TF.width(q["t"], s, (tl.get("theme") or {}).get("fontMain", "Inter Tight"), 800) + s * (1.1 + (1.2 if q.get("icon") else 0)); x0 = l["x"] - (w / 2 if l.get("align") == "center" else 0)
                if x0 < 36 or x0 + w > Wd - 60: E.append(f"{l['id']}: pill '{q['t']}' runs from {x0:.0f} to {x0 + w:.0f}, keep it inside 36-{Wd-60}")
    for c in ch0:
        y, st = c.get("y") or st0.get("y", 1330), st0; b = face_at(P, tl, (c["at"] + c["end"]) / 2)
        if b and b[1] < y - st.get("size", 62) * .8 < b[3] - .06 * (b[3] - b[1]): E.append(f"caption at {c['at']:.2f} covers the face")
    for t in tl["transitions"]:
        if t["type"] not in TRANS: E.append(f"{t['id']}: unknown transition {t['type']}")
    sp = [t for t in tl["transitions"] if t["type"] in ("whip", "zoomblur", "flythrough", "tilt", "wipe")]
    if len(sp) > max(3, D / 6): W.append(f"{len(sp)} strong transitions in {D:.0f} s: too many")
    ch = (tl.get("captions") or {}).get("chunks", [])
    for a, b in zip(ch, ch[1:]):
        if a["end"] > b["at"] + 1e-3: E.append(f"captions overlap at {b['at']:.2f}")
    for c in ch:
        n = sum(len(w["w"]) + 1 for w in c["words"]); d = c["end"] - c["at"]
        if d > 0 and n / d > 26: W.append(f"caption '{' '.join(w['w'] for w in c['words'])}' is fast to read ({n/d:.0f} characters/s)")
        if vert and (c.get("y") or tl["captions"].get("style", {}).get("y", 0)) > .8 * H: E.append(f"caption at {c['at']:.2f} is under the app buttons")
    says = " ".join(norm(w["w"]) for s in tl["sources"].values() if s.get("words") for w in load(Path(P) / s["words"])["words"]); known = set(says.split()) | {norm(x) for x in tl.get("allowed_words", [])}
    if known:
        bad = sorted({w["w"] for c in ch for w in c["words"] if norm(w["w"]) and norm(w["w"]) not in known and norm(w["w"]) not in says})
        if bad: E.append("caption words that are never spoken: " + ", ".join(bad))
    fx = [e for e in tl.get("audio", {}).get("sfx", []) if not e.get("off")]
    for e in fx:
        if e["kind"].startswith("kit:"):
            if kit.why(e["kind"][4:]): E.append(f"{e.get('id')}: {kit.why(e['kind'][4:])}")
        elif e["kind"] not in FX.KINDS: E.append(f"unknown sound {e['kind']}")
    for i in range(len(fx)):
        if sum(abs(q["at"] - fx[i]["at"]) < .5 for q in fx) > 5: W.append(f"crowded sound around {fx[i]['at']:.1f} s"); break
    wh = sum(bool(re.search("whoosh|swish", e["kind"])) for e in fx)
    if wh > .5 * max(1, len(fx)) and wh > 5: W.append("more than half of the sounds are whooshes")
    if not (Path(P) / "approval.json").exists() and not is_demo(P, tl): E.append("No approved style for this project. Show five directions and wait for the user's choice.")
    return E, W


if __name__ == "__main__":
    import sys
    P = project(sys.argv[1]); e, w = check(P, load(P / "timeline.json")); print("\n".join(["ERROR " + x for x in e] + ["warn  " + x for x in w]) or "timeline OK"); sys.exit(bool(e))

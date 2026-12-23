"""Writes the hand-over papers of a finished project from its timeline: breakdown, reference mapping, asset list, quality report."""
from lib import *
TYPE = dict(shade="soft gradient", cluster="word cluster", window="screen window", typed="typed text", lowerthird="name title", pills="tags", steptab="chapter tag", chapter="title card", icons="icon cards", waveform="voice waveform", disc="colour disc", endcard="end card", marker="drawn mark", panel="panel", arc="curved text", counter="number counter", range="scale bar", image="picture card", connector="line", rect="shape")
clock = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
def said(P, tl, a, b):
    import captions as CP
    return " ".join(w["w"].strip() for w in CP.words_out(P, tl) if a - .02 <= (w["at"] + w["end"]) / 2 < b)
def text_of(l):
    if l.get("text"): return l["text"]
    if l.get("name"): return f"{l['name']}, {l.get('role', '')}"
    if l.get("number"): return f"{l['number']} {l.get('label', '')}"
    L = [" ".join(w["t"] for w in q.get("words", [])) if isinstance(q, dict) and "words" in q else q.get("t", "") for q in l.get("lines", [])] + [q.get("t") or q.get("label") or "" for q in l.get("items", []) + l.get("rows", [])]
    return " / ".join(x for x in [l.get("title", "")] + L if x)


def breakdown(P, tl):
    V, X, LY, FX = tl["video"], tl["transitions"], tl["layers"], tl["audio"].get("sfx", []); D = tl["project"]["duration"]; cuts = [clip_len(c) for c in V]
    o = [f"# Editing breakdown: {tl['project'].get('title', tl['project']['id'])}", "", f"Style: **{tl['project'].get('style', '')}**. Length {D:.1f} s, {len(V)} shots (median {sorted(cuts)[len(cuts) // 2]:.1f} s), {len(LY)} graphics, {len(X)} transitions, {len(FX)} sound effects, {len((tl.get('captions') or {}).get('chunks', []))} caption phrases.", "", "All numbers come from `timeline.json`. Times are minutes:seconds in the finished video.", "", "## Shot by shot", "", "| Time | Raw clip | Spoken words | Framing | What appears |", "|---|---|---|---|---|"]
    for c in V:
        a, b = c["at"], c["at"] + clip_len(c); cam = c.get("camera") or [{}]; z = [k.get("scale", 1) for k in cam]; fr = f"{z[0]:.2f}x" + (f" to {z[-1]:.2f}x" if len(z) > 1 and z[-1] != z[0] else "") + (f", slow push {c['push']} %/s" if c.get("push") else "") + (", in a card" if c.get("layout") else "")
        o.append(f"| {clock(a)}-{clock(b)} | {c['in']:.2f}-{c['out']:.2f} s{' (still)' if c.get('still') else ''} | {said(P, tl, a, b) or '(no speech)'} | {fr} | {'; '.join(TYPE.get(l['type'], l['type']) + (f' “{text_of(l)}”' if text_of(l) else '') for l in LY if a <= l['at'] + .05 < b and l['type'] != 'shade') or 'captions only'} |")
    o += ["", "## Graphics and why they are there", "", "| Time | Graphic | Text | Reason |", "|---|---|---|---|"] + [f"| {clock(l['at'])}, {l['dur']:.1f} s | {TYPE.get(l['type'], l['type'])}{' behind the person' if l.get('z') == 'back' else ''} | {text_of(l) or '-'} | {l.get('purpose', '')} |" for l in sorted(LY, key=lambda q: q["at"])]
    o += ["", "## Transitions", "", "| Time | Kind | Length | Reason |", "|---|---|---|---|"] + [f"| {clock(x['at'])} | {x['type']} | {x['dur']:.2f} s | {x.get('purpose', '')} |" for x in X] + ["", f"All other {max(0, len(V) - 1 - sum(any(abs(x['at'] - c['at']) < .05 for x in X) for c in V[1:]))} cuts are plain cuts at a pause, hidden by a change of framing.", "", "## Sound", "", "| Time | Sound | Belongs to |", "|---|---|---|"] + [f"| {clock(s['at'])} | {s['kind']} | {s.get('on', '')} |" for s in sorted(FX, key=lambda q: q["at"])]
    m, v = tl["audio"].get("music") or {}, tl["audio"].get("voice") or {}; o += ["", f"Music: {m.get('file') or 'generated for this video, mood ' + str(m.get('mood'))}, {m.get('bpm', '')} beats per minute; energy changes at " + ", ".join(f"{clock(t)} (level {e})" for t, e in m.get("sections", [])) + ".", f"Voice: noise reduction {v.get('denoise', .8)}, room reduction {v.get('room', .5)}, s-sounds held at {v.get('hiss', -11)} dB."]
    c = next(iter(tl["sources"].values())).get("colour") or {}; o += ["", "## Colour", "", f"Correction first (from measurements of the raw clip), then the look “{c.get('look')}”, sharpening {c.get('sharpen')}, soft glow {c.get('bloom')}, edge darkening {tl.get('finish', {}).get('vignette', 0)}, film grain {tl.get('finish', {}).get('grain', 0)}."]
    return "\n".join(o) + "\n"


def mapping(P, tl):
    inv = {r["id"]: r for r in load(PSE / "knowledge/reference-inventory/reference_inventory.json")["references"]}; R = {}
    for l in tl["layers"] + tl["transitions"]:
        m = re.match(r"(REF-\d+) (.+)", l.get("from", "")); m and R.setdefault(m[1], []).append((m[2], l))
    o = ["# Reference mapping", "", "Which idea came from which reference. Only the *principle* was taken (timing, layout, movement). No picture, sound, music, logo or text of a reference is in this video.", "", f"References used: {len(R)}.", "", "| Reference | Seen there at | Used here at | As | What it does here |", "|---|---|---|---|---|"]
    for k in sorted(R): o += [f"| {k} | {t} | {clock(l['at'])} | {TYPE.get(l['type'], l['type'])} | {l.get('purpose', '')} |" for t, l in sorted(R[k], key=lambda q: q[1]["at"])]
    return "\n".join(o + ["", "Full reports: `Pro-Shoot-Editor/knowledge/reference-analysis/<reference>/`.", ""]) + "\nReference files: " + ", ".join(f"{k} = {inv[k]['filename']}" for k in sorted(R)) + "\n"


def assets(P, tl):
    A = [dict(asset=k, file=s["file"], kind="footage", licence=s.get("licence", "the user's own footage"), credit=s.get("credit", "")) for k, s in tl["sources"].items()] + [dict(asset=a["as"], file=a["file"], kind="picture or logo", licence=a.get("licence", "NOT STATED"), credit=a.get("credit", "")) for a in tl.get("assets", [])]
    m = tl["audio"].get("music") or {}; A.append(dict(asset="music", file=m["file"], kind="music", licence=m.get("licence", "NOT STATED"), credit=m.get("credit", "")) if m.get("file") else dict(asset="music", file="scripts/pse/music.py", kind="music", licence="original, generated by this project's own code", credit=""))
    S = tl["audio"].get("sfx", []); nk = sum(e["kind"].startswith("kit:") for e in S); A += ([dict(asset=f"{nk} sound effects", file="02_Assets/Sound_Effects/sfx-kit", kind="sound", licence="CC0 1.0 (SFX Kit by Wyzowl)", credit="")] if nk else []) + ([dict(asset=f"{len(S) - nk} sound effects", file="scripts/pse/sfx.py", kind="sound", licence="original, generated by this project's own code", credit="")] if len(S) > nk else []); fonts = sorted({v for k, v in tl["theme"].items() if k.startswith("font") and isinstance(v, str)} | {q.get("font") for l in tl["layers"] for q in l.get("lines", []) if isinstance(q, dict) and q.get("font")})
    return A + [dict(asset=f"font {f}", file="components/remotion (fonts)", kind="font", licence="SIL Open Font License 1.1", credit="") for f in fonts] + [dict(asset="icons", file="components/remotion/src/cards.tsx", kind="icons", licence="drawn for this project", credit="")]


def quality(P, tl, J, extra=""):
    return "\n".join([f"# Quality report: {tl['project']['id']}", "", f"File checked: `{Path(J['video']).name}` (the finished, rendered video).", "", f"Automatic checks: **{J['passed']} passed, {J['failed']} failed**.", "", "| Check | Result | Measured |", "|---|---|---|"] + [f"| {c['check']} | {c['result']} | {c['measured'] if not isinstance(c['measured'], list) else ', '.join(map(str, c['measured']))} |" for c in J["checks"]] + (["", "Notes: " + "; ".join(J["warnings"]) + "."] if J["warnings"] else [])) + "\n" + extra


def deliver(P, tl, video, D):
    D = Path(D); D.mkdir(parents=True, exist_ok=True); Q = P / "QC.json"; J = load(Q) if Q.exists() else None
    (D / "Editing_Breakdown.md").write_text(breakdown(P, tl), "utf-8"); (D / "Reference_Mapping.md").write_text(mapping(P, tl), "utf-8"); dump(D / "asset_manifest.json", assets(P, tl))
    if J: (D / "Quality_Report.md").write_text(quality(P, tl, J), "utf-8")
    (D / "Render_Command.txt").write_text(f".venv\\Scripts\\python Pro-Shoot-Editor\\scripts\\pse\\pse.py render \"{P}\"\n", "utf-8"); return D

"""Write the full report folder of each reference from cached measurements + visual_notes.py.

Usage: python write_reports.py [REF ...]    (4 references at a time; safe to repeat)
Evidence labels used everywhere: measured | seen | inferred | approximate | unknown
"""
import sys, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from common import CACHE, PROG, PSE, cache_dir, dump, load, mark, ref_dir, refs
sys.path.insert(0, str(PSE / "knowledge" / "creative-decisions"))
from visual_notes import N

NOTE = dict(measured="computed from the decoded file", seen="seen in the pictures by Claude", inferred="reasoned from evidence", approximate="estimate, no exact measure possible", unknown="could not be determined")
KEEP = dict(
    cuts="Automatic detection. In-camera whips and hidden wipes may be missing; full-screen graphic changes may be counted as cuts.",
    cap="Word boxes come from Windows OCR at 5 fps, refined per frame. Outlined, curved or stylised words are often missed, so the entry list is a sample, not every caption.",
    sfx="Sounds are detected from the mixed audio. The category is a guess from shape and frequency. Commercial sound names cannot be identified. Nobody listened to the audio.")


def tc(t): return f"{int(t // 60):02d}:{t % 60:05.2f}"


def crop_note(rid):
    return {}.get(rid)  # notes about single references, for example {"REF-012": "The 16:9 picture sits inside a 9:16 canvas."}


def keyframes(r, n, d):
    for old in (d / "keyframes").glob("*.jpg"): old.unlink()
    want = {}
    for t, name, _ in n["fx"]: want.setdefault(int(round(t * r["fps"])), ("fx", name))
    for a, b, role, _ in n["st"]: want.setdefault(int(round(min(a + .6 * min(b - a, 2), r["duration"] - .2) * r["fps"])), ("part", role))
    cap = cv2.VideoCapture(r["path"]); out = []
    for f in sorted(want):
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(f, r["frame_count"] - 1)); ok, im = cap.read()
        if not ok: continue
        k, nm = want[f]; slug = "".join(c if c.isalnum() else "-" for c in nm.lower())[:34].strip("-"); p = f"{f:05d}_{k}_{slug}.jpg"
        cv2.imwrite(str(d / "keyframes" / p), im, [cv2.IMWRITE_JPEG_QUALITY, 80]); out.append(dict(file="keyframes/" + p, frame=f, t=round(f / r["fps"], 3), what=nm))
    return out


def near(evs, t, w, key="t"):
    c = [e for e in evs if abs(e[key] - t) <= w]
    return min(c, key=lambda e: abs(e[key] - t)) if c else None


def work(a):
    r, S = a; rid = r["id"]; n = N[rid]; d = ref_dir(rid); c = cache_dir(rid)
    ev, cap, au, wd = (load(c / f"{k}.json") for k in ("events", "captions", "audio", "words"))
    seen = load(PROG.parent / "semantic_frames.json").get(rid, {}); w = wd["words"]
    kf = keyframes(r, n, d); se = au.get("side_events", [])
    M = lambda **k: dict(reference=rid, evidence_labels=NOTE, **k)
    looked = len({round(x["t"] if isinstance(x, dict) else x, 2) for v in (seen.values() if isinstance(seen, dict) else [seen]) for x in (v if isinstance(v, list) else [])})
    dump(d / "metadata.json", M(**{k: r[k] for k in ("filename", "path", "sha256", "bytes", "duration", "width", "height", "aspect", "fps", "frame_count", "variable_frame_rate", "video_codec", "pix_fmt", "colour", "video_kbps", "audio_codec", "audio_channels", "audio_rate", "duplicates")}, language=wd.get("language"), title=n["title"], kind=n["kind"], speaker=n["speaker"], style_family=n["family"],
        coverage=dict(frames_decoded_and_measured=r["frame_count"], frames_looked_at=looked, statement="Every frame was decoded and measured by code. Only the sampled frames listed in progress/semantic_frames.json were looked at."), measuring_note=crop_note(rid)))
    # timeline: story parts with everything that happens in them
    parts = []
    for t0, t1, role, desc in n["st"]:
        t1 = min(t1, r["duration"]); L = max(t1 - t0, .1); q = lambda xs, k="t": [x for x in xs if t0 <= x[k] < t1]
        parts.append(dict(start=t0, end=round(t1, 2), role=role, evidence="seen", what=desc, spoken=" ".join(x["w"].strip() for x in w if t0 <= x["s"] < t1), cuts=len(q(ev["cuts"])), cuts_per_minute=round(len(q(ev["cuts"])) / L * 60, 1), text_entries=len(q(cap["entries"], "shown")), sound_events=len(q(se, "peak")), words_per_minute=round(len(q(w, "s")) / L * 60),
                          effects=[dict(t=t, name=nm, how=how) for t, nm, how in n["fx"] if t0 <= t < t1]))
    dump(d / "timeline.json", M(duration=r["duration"], parts=parts, measured_shots=ev["shots"], keyframes=kf))
    dump(d / "cuts.json", M(evidence="measured", caution=KEEP["cuts"], pace=ev["pace"], cuts=ev["cuts"], speech_alignment=dict(cuts_near_word_start=sum(abs(x["nearest_word_start"] or 9) < .12 for x in ev["cuts"]), cuts_inside_a_word=sum(bool(x["mid_word"]) for x in ev["cuts"]), cuts_on_detected_beat=S["audio"]["cuts_on_beat"], chance_level=S["audio"]["chance_on_beat"])))
    dump(d / "motion.json", M(evidence="measured (global picture motion by feature tracking); person and camera motion cannot be separated in every shot", zooms_and_moves=ev["zooms"], slow_push_median_pct_per_second=S["slow_push_pct_per_s"], move_median=S["zoom_move"], seen_moves=[dict(t=t, name=nm, how=how) for t, nm, how in n["fx"] if any(k in (nm + how).lower() for k in ("zoom", "push", "punch", "camera", "whip", "pan", "ramp", "tilt", "orbit", "shrink"))]))
    dump(d / "captions.json", M(caution=KEEP["cap"], style=dict(evidence="seen", text=n["cap"], animation=n["anim"]), measured=S["caption"], entries=cap["entries"], samples=[x for x in cap["samples"] if x["words"]]))
    dump(d / "typography.json", M(statement="Fonts are look-alikes available on this PC. None of the original fonts was confirmed.", fonts=[dict(observed=o, closest_available=f, confidence=q) for o, f, q in n["fonts"]], palette=dict(evidence="approximate (read from pictures)", colours=n["pal"]), measured_text_colours=dict(families=S["caption"]["colours"], coarse_hex=S["caption"]["hexes"]), measured_word_height_pct=dict(zip(("p10", "median", "p90", "p98"), S["caption"]["height_pct"]))))
    grade = load(d / "raw_vs_graded.json") if (d / "raw_vs_graded.json").exists() else None
    dump(d / "colour-profile.json", M(evidence="measured on every frame, medians over the whole video incl. graphics", profile=S["look"], reading=n["col"], palette=n["pal"], raw_to_final="see raw_vs_graded.json" if grade else "unknown: no ungraded source"))
    dump(d / "transitions.json", M(evidence="measured blur / motion around changes + seen names", measured=ev["transitions"], flashes=ev["flashes"], freezes=ev["freezes"], black=ev["black"], white=ev["white"], seen=[dict(t=t, name=nm, how=how, measured=near([dict(x, t=x["t0"]) for x in ev["transitions"]], t, .35), sound=near([dict(x, t=x["peak"]) for x in se], t, .3)) for t, nm, how in n["fx"]]))
    st = [e for e in au["events"] if e["strength"] > 1.7]
    dump(d / "audio-events.json", M(caution=KEEP["sfx"], mix={k: au[k] for k in ("integrated_lufs", "loudness_range", "true_peak_dbtp", "median_level_during_speech_db", "median_level_outside_speech_db", "low_level_bed_db", "stereo_width", "clipping_samples")}, speech=au["speech"], silences=au["silences"], effects_from_side_channel=se, strong_events_full_mix=st))
    dump(d / "music-analysis.json", M(evidence="measured; tempo is " + ("reliable" if au["pulse_clarity"] >= .3 else "uncertain (weak pulse)" if au["pulse_clarity"] >= .15 else "not reliable (very weak pulse)"), tempo_bpm=au["tempo_bpm"], pulse_clarity=au["pulse_clarity"], strongest_pitch_class=au["strongest_pitch_class"], pitch_note="most energetic pitch class, not a confirmed key", beat_times=au["beat_times"], bed_level_vs_speech_db=round((au["low_level_bed_db"] or 0) - (au["median_level_during_speech_db"] or 0), 1), level_per_second=au["level_per_second"], cuts_on_beat=S["audio"]["cuts_on_beat"], chance_level=S["audio"]["chance_on_beat"], identity="unknown (not identified; do not reuse)"))
    # ---- readable files
    p, k, A, L = ev["pace"], S["caption"], S["audio"], S["look"]
    li = lambda xs: "\n".join(f"- {x}" for x in xs)
    fx = "\n".join(f"| {tc(t)} | {nm} | {how} |" for t, nm, how in n["fx"])
    q3 = [x["cuts_per_minute"] for x in parts]; hot = max(parts, key=lambda x: x["cuts_per_minute"]); calm = min(parts, key=lambda x: x["cuts_per_minute"])
    bed = round((au["low_level_bed_db"] or 0) - (au["median_level_during_speech_db"] or 0), 1)
    capm = f"Measured word height: median {k['height_pct'][1]} % of frame height, largest {k['height_pct'][3]} %. Median {k['words_visible'][0]:g} words visible at once." if k["height_pct"][0] else "Automatic word measuring failed here (stylised or outlined letters); description is by eye."
    if k["entries"] >= 8: capm += f" Text appears a median {k['lead_ms'][1]} ms before the word is heard (middle half {k['lead_ms'][0]} to {k['lead_ms'][2]} ms) and settles in {k['entry_frames'][1]:g} frames ({k['entries']} measured entries)."
    sc = Counter(e["category"] for e in se)
    (d / "overview.md").write_text(f"""# {rid}: {n['title']}

`{r['filename']}` | {r['duration']:.1f} s | {r['width']}x{r['height']} | {r['fps']} fps | {r['frame_count']} frames | {n['kind']}
Style family: **{n['family']}** | Speaker: {n['speaker']}

Labels: **[M]** measured, **[S]** seen in the pictures, **[I]** inferred, **[A]** approximate, **[U]** unknown.

![overview](contact-sheets/overview_1.0s.jpg)

## 1. What is distinctive [S]
{n['dist']}

## 2. What makes it look professional [S][I]
{n['pro']}

## 3. How the hook works [S]
{n['hook']}

## 4. How the pacing changes [M]
{p['cuts']} detected cuts, {p['cuts_per_minute']} per minute, median shot {p['shot_median']} s, {p['visual_events_per_minute']} visual events per minute. Fastest part: "{hot['role']}" ({hot['cuts_per_minute']} cuts/min). Calmest part: "{calm['role']}" ({calm['cuts_per_minute']} cuts/min).

| from | to | part | what happens [S] | cuts/min [M] | words/min [M] |
|---|---|---|---|---|---|
""" + "\n".join(f"| {tc(x['start'])} | {tc(x['end'])} | {x['role']} | {x['what']} | {x['cuts_per_minute']} | {x['words_per_minute']} |" for x in parts) + f"""

## 5. Most important effects [S]
| time | effect | how it works |
|---|---|---|
{fx}

![effects](contact-sheets/effects.jpg)

## 6. Subtle but valuable [S]
{li(n['sub'])}

## 7. Captions
[S] {n['cap']} Animation: {n['anim']}.
[M] {capm}
Fonts: {'; '.join(f"{o} (use {f}, {q})" for o, f, q in n['fonts'])}. Original fonts are [U].

## 8. Colour
[S] {n['col']} Palette [A]: {', '.join(n['pal'])}
[M] black point {L['black_p1']} %, middle {L['mid']} %, white point {L['white_p99']} %, contrast (std) {L['contrast_std']}, colour strength {L['saturation']} (whole video incl. graphics).

## 9. Voice, music and effects
[M] {au['integrated_lufs']} LUFS, true peak {au['true_peak_dbtp']} dBTP, loudness range {au['loudness_range']} LU. Quietest bed is {abs(bed)} dB below speech. Speech speed {A['wpm']} words/min. Tempo {au['tempo_bpm']} bpm ({'clear' if au['pulse_clarity'] >= .3 else 'weak pulse, uncertain'}).
[M] {len(se)} effects found in the stereo side signal ({', '.join(f'{v} {q}' for q, v in sc.most_common(5)) or 'mono mix, none separable'}); {A['per_min']} sound accents per minute fall on a visual event.
[I] {n['snd']}

## 10. Reusable
{li(n['re'])}

## 11. Specific to this video
{li(n['only'])}

## 12. Do not overuse
{li(n['no'])}

## 13. How to recreate
See [reconstruction-recipe.md](reconstruction-recipe.md).

## 14. What is uncertain
{li(n['unk'] + [KEEP['cuts'], KEEP['cap'], KEEP['sfx']] + ([crop_note(rid)] if crop_note(rid) else []))}
""", "utf-8")
    (d / "creative-decisions.md").write_text(f"# {rid} creative decisions\n\nThe reason column is [I] inferred: the editor's real intention is not known.\n\n| time | decision [S] | likely reason [I] |\n|---|---|---|\n" + "\n".join(f"| {tc(x['start'])} | {x['what']} | {why(x, p)} |" for x in parts) + f"\n\n**Use this approach when:** {n['kind']}; {n['speaker']}.\n\n**Take from it:** {', '.join(n['re'])}.\n\n**Leave out:** {'; '.join(n['no'])}.\n", "utf-8")
    (d / "reconstruction-recipe.md").write_text(f"""# {rid} reconstruction recipe

**Idea:** {n['how']}

1. **Cut:** aim for a median shot of about {p['shot_median']} s and {p['cuts_per_minute']} cuts/min; keep the fast part in "{hot['role']}" and the calm part in "{calm['role']}".
2. **Colour:** black point about {L['black_p1']} %, white point about {L['white_p99']} %. {n['col']}
3. **Captions:** {n['cap']} Animation: {n['anim']}. Fonts: {', '.join(f for _, f, _ in n['fonts'])}. Colours: {', '.join(n['pal'])}.
4. **Effects (time in the original, method):**
""" + "\n".join(f"   - {tc(t)} {nm}: {how}. Component: `{comp(nm, how)}`" for t, nm, how in n["fx"]) + f"""
5. **Sound:** {n['snd']} Keep the bed about {min(abs(bed), 20):.0f} dB under speech and master to -14 LUFS (original {au['integrated_lufs']}).
6. **Check:** compare one frame per effect with `keyframes/`, then the timing with `transitions.json`.

Never reuse the original footage, music, logo or text. Rebuild only the technique.
""", "utf-8")
    return rid, len(kf), looked


def why(x, p):
    r = x["role"].lower()
    if x is None: return ""
    if "hook" in r or "claim" in r or "call-out" in r or "warning" in r or "setup" in r: return "give the topic and a reason to stay before the first pause"
    if "cta" in r or "close" in r or "ending" in r or "logo" in r: return "one clear next step while the picture calms down" if x["cuts_per_minute"] <= p["cuts_per_minute"] else "keep energy up until the request is made"
    if any(q in r for q in ("turn", "surprise", "phone", "solution", "new belief")): return "mark the change of direction with a change of picture"
    if any(q in r for q in ("proof", "scale", "authority", "expert", "story", "example")): return "show evidence so the claim is believable"
    if r[:1].isdigit() or "part" in r or "month" in r or "agents" in r or "steps" in r or "members" in r: return "repeat a fixed pattern so viewers can follow the list"
    return "faster pictures for an idea that needs energy" if x["cuts_per_minute"] > p["cuts_per_minute"] * 1.2 else "give the explanation time to be understood"


def comp(nm, how):
    s = (nm + " " + how).lower()
    for keys, c in ((("counter", "views"), "Counter"), (("inverted", "negative"), "FrameFlash(invert)"), (("flash", "exposure", "burn", "leak"), "LightTransition"), (("fly-through",), "FlyThrough"), (("whip", "vertical blur"), "WhipTransition"), (("zoom blur", "defocus", "mirror", "stretch trans"), "BlurTransition"), (("silhouette",), "SilhouetteReveal"), (("shrink", "frame into", "phone"), "FrameToCard"), (("wavy", "strip", "b-roll", "split"), "BrollPanel"), (("arc", "curved", "spiral", "rings"), "ArcText"), (("behind the head", "behind him", "behind the speaker", "behind subject", "behind the hair"), "KineticCluster(behind)"), (("card", "sticker", "tag", "grid", "icon", "photo", "dock"), "StickerCard / IconCards"), (("pill", "tab", "label", "lower third"), "Pill / StepTab / LowerThird"), (("line", "network", "connector"), "ConnectorLine"), (("typ", "typed", "cursor"), "TypedText"), (("poster", "chapter", "number", "numeral"), "ChapterCard"), (("disc", "circle", "iris"), "DiscReveal"), (("highlight", "circled", "ring"), "Marker"), (("push", "punch", "camera", "ramp"), "Camera"), (("logo", "end"), "EndCard"), (("word", "text", "letter", "title", "write-on", "type"), "KineticCluster")):
        if any(k in s for k in keys): return c
    return "custom scene"


if __name__ == "__main__":
    t0 = time.time(); SS = {s["id"]: s for s in load(CACHE / "summary.json")}
    with ProcessPoolExecutor(4) as ex:
        for rid, k, lk in ex.map(work, [(r, SS[r["id"]]) for r in refs(sys.argv[1:])]): mark(rid, "report", keyframes=k); print(rid, "keyframes", k, "looked at", lk)
    print(f"{time.time()-t0:.0f}s")

"""Combine all measurements into one row per reference, and match sound events to visual events.

Usage: python summarise.py   -> <cache>/summary.json (+ prints compact tables)
"""
import numpy as np
from collections import Counter
from common import CACHE, cache_dir, dump, load, refs


def pct(a, q): return round(float(np.percentile(a, q)), 3) if len(a) else None


def fam(h):
    r, g, b = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 34: return "white" if mx > 190 else "grey" if mx > 90 else "black"
    import colorsys
    hh = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0] * 360
    return "red" if hh < 14 or hh > 340 else "orange" if hh < 44 else "yellow" if hh < 68 else "lime/green" if hh < 165 else "cyan/blue" if hh < 255 else "purple/pink"


def visual_marks(ev, cap):
    v = [(c["t"], "cut:" + c["kind"]) for c in ev["cuts"]] + [(t["t0"], "transition") for t in ev["transitions"]] + [(z["t0"], "zoom") for z in ev["zooms"] if z["kind"] in ("snap zoom", "zoom move")] + [(f["t"], "flash") for f in ev["flashes"]] + [(e["shown"], "text entry") for e in cap["entries"]]
    return sorted(v)


def one(r):
    d = cache_dir(r["id"]); ev, cap, au = load(d / "events.json"), load(d / "captions.json"), load(d / "audio.json")
    z = np.load(d / "frames.npz"); a = z["data"].astype(float); c = {k: i for i, k in enumerate(z["cols"])}; m = lambda k: a[:, c[k]]
    en = cap["entries"]
    ok = [e for e in en if -0.6 < e["lead"] < 0.8]
    boxes = [(s, [w for w in s["words"] if w["spoken"]]) for s in cap["samples"]]
    nvis = [len(w) for _, w in boxes if w]
    hs = [w["box"][3] for _, ws in boxes for w in ws]
    ys = [w["box"][1] + w["box"][3] / 2 for _, ws in boxes for w in ws]
    xs = [w["box"][0] + w["box"][2] / 2 for _, ws in boxes for w in ws]
    ov = tot = 0
    rel = []
    for s, ws in boxes:
        if s["face"] and ws:
            fx, fy, fw, fh = s["face"]
            for w in ws:
                x, y, bw, bh = w["box"]; tot += 1
                ix = max(0, min(x + bw, fx + fw * .85) - max(x, fx + fw * .15)); iy = max(0, min(y + bh, fy + fh * .9) - max(y, fy + fh * .1))
                ov += ix * iy > .25 * bw * bh
                rel.append((y + bh / 2 - (fy + fh / 2)) / fh)
    col = Counter(fam(w["colour"]) for _, ws in boxes for w in ws if w.get("colour")); hexes = Counter(w["colour"][:2] + w["colour"][3] + w["colour"][5] for _, ws in boxes for w in ws if w.get("colour"))
    faces = [s["face"] for s in cap["samples"] if s["face"]]
    # sound <-> picture
    vm = visual_marks(ev, cap); vt = np.array([t for t, _ in vm]) if vm else np.array([-9.0])
    strong = [e for e in au["events"] if e["strength"] > 1.7]
    mt = []
    for e in strong:
        k = int(np.abs(vt - e["t"]).argmin()); off = round(float(e["t"] - vt[k]), 3); offp = round(float(e["peak"] - vt[k]), 3)
        if abs(off) <= .2 or abs(offp) <= .12: e["visual"] = vm[k][1]; e["visual_t"] = float(vt[k]); e["offset_start"] = off; e["offset_peak"] = offp; mt.append(e)
    dump(d / "audio.json", au)
    beats = np.array(au["beat_times"]); cuts = [q["t"] for q in ev["cuts"]]
    onbeat = float(np.mean([np.abs(beats - t).min() < .07 for t in cuts])) if len(cuts) > 3 and len(beats) > 4 else None
    iv = float(np.median(np.diff(beats))) if len(beats) > 4 else 1
    q = [np.median(m(k)) for k in ("p1", "p50", "p99")]
    return dict(id=r["id"], file=r["filename"], seconds=r["duration"], fps=r["fps"], pace=ev["pace"], transitions=len(ev["transitions"]), blur_transitions=sum(t["blur_dip"] < .5 for t in ev["transitions"]), flashes=len(ev["flashes"]), freezes=len(ev["freezes"]),
                zooms=Counter(z["kind"] for z in ev["zooms"]), slow_push_pct_per_s=pct([z["pct_per_second"] for z in ev["zooms"] if z["kind"] == "slow push"], 50),
                zoom_move=dict(frames=pct([z["frames"] for z in ev["zooms"] if z["kind"] in ("zoom move", "snap zoom")], 50), scale=pct([max(z["scale_change"], 1 / z["scale_change"]) for z in ev["zooms"] if z["kind"] in ("zoom move", "snap zoom")], 50)),
                caption=dict(entries=len(ok), lead_ms=[None if v is None else round(v * 1000) for v in (pct([e["lead"] for e in ok], 25), pct([e["lead"] for e in ok], 50), pct([e["lead"] for e in ok], 75))], entry_frames=[pct([e["entry_frames"] for e in ok], v) for v in (25, 50, 75)],
                             words_visible=[pct(nvis, 50), pct(nvis, 90)], height_pct=[None if not hs else round(100 * float(np.percentile(hs, v)), 2) for v in (10, 50, 90, 98)], y=[pct(ys, v) for v in (10, 50, 90)], x=[pct(xs, v) for v in (10, 50, 90)],
                             face_overlap=round(ov / tot, 3) if tot else None, y_from_face_heights=[pct(rel, v) for v in (10, 50, 90)], colours=dict(col.most_common(6)), hexes=[k[:2] + k[2:] for k, _ in hexes.most_common(8)]),
                face=dict(share_of_samples=round(len(faces) / len(cap["samples"]), 2), centre_y=pct([f[1] + f[3] / 2 for f in faces], 50), height=pct([f[3] for f in faces], 50)),
                look=dict(luma=round(float(np.median(m("luma"))), 1), black_p1=round(float(q[0]), 1), mid=round(float(q[1]), 1), white_p99=round(float(q[2]), 1), contrast_std=round(float(np.median(m("luma_std"))), 1), saturation=round(float(np.median(m("sat"))), 1), sat95=round(float(np.median(m("sat95"))), 1),
                          shadow_ab=[round(float(np.median(m("a_sh"))), 1), round(float(np.median(m("b_sh"))), 1)], mid_ab=[round(float(np.median(m("a_mid"))), 1), round(float(np.median(m("b_mid"))), 1)], high_ab=[round(float(np.median(m("a_hi"))), 1), round(float(np.median(m("b_hi"))), 1)],
                          vignette=round(float(np.median(m("edge_luma") / (m("centre_luma") + 1))), 2), clip_hi=round(float(np.median(m("clip_hi"))), 3), clip_lo=round(float(np.median(m("clip_lo"))), 3), sharp=round(float(np.median(m("sharp"))))),
                audio=dict(lufs=au["integrated_lufs"], lra=au["loudness_range"], tp=au["true_peak_dbtp"], bpm=au["tempo_bpm"], pulse=au["pulse_clarity"], speech_db=au["median_level_during_speech_db"], gap_db=au["median_level_outside_speech_db"], bed_db=au["low_level_bed_db"], width=au["stereo_width"], wpm=au["speech"]["wpm_overall"], gap300=au["speech"]["gaps_over_300ms"], longest_gap=au["speech"]["longest_gap"],
                           strong_events=len(strong), matched=len(mt), per_min=round(len(mt) / r["duration"] * 60, 1), offset_start_ms=pct([e["offset_start"] * 1000 for e in mt], 50), offset_peak_ms=pct([e["offset_peak"] * 1000 for e in mt], 50), categories=dict(Counter(e["category"] for e in mt).most_common(8)), triggers=dict(Counter(e["visual"].split(":")[0] for e in mt)),
                           cuts_on_beat=onbeat, chance_on_beat=round(.14 / iv, 2)))


if __name__ == "__main__":
    S = [one(r) for r in refs()]
    dump(CACHE / "summary.json", S)
    for s in S:
        p, k, l, a = s["pace"], s["caption"], s["look"], s["audio"]
        print(s["id"], f"cpm {p['cuts_per_minute']} med {p['shot_median']} vis/min {p['visual_events_per_minute']} trans {s['transitions']}/{s['blur_transitions']} fl {s['flashes']} zoom {dict(s['zooms'])} push%/s {s['slow_push_pct_per_s']} zm {s['zoom_move']}")
        print("   CAP n", k["entries"], "lead", k["lead_ms"], "frames", k["entry_frames"], "vis", k["words_visible"], "h%", k["height_pct"], "y", k["y"], "ovl", k["face_overlap"], "rel", k["y_from_face_heights"], k["colours"], k["hexes"][:5])
        print("   LOOK", l["luma"], l["black_p1"], l["mid"], l["white_p99"], "std", l["contrast_std"], "sat", l["saturation"], "sh", l["shadow_ab"], "mid", l["mid_ab"], "hi", l["high_ab"], "vig", l["vignette"], "| face", s["face"])
        print("   AUD", a["lufs"], "bpm", a["bpm"], a["pulse"], "sp/gap/bed", round(a["speech_db"] or 0, 1), round(a["gap_db"] or 0, 1), a["bed_db"], "sfx/min", a["per_min"], "off", a["offset_start_ms"], a["offset_peak_ms"], a["categories"], a["triggers"], "beat", a["cuts_on_beat"], a["chance_on_beat"])

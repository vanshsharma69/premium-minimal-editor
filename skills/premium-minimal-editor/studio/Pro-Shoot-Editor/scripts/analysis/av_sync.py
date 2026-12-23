"""Average sound energy locked to visual events: shows how early effects start and when they peak, per frequency band.

Usage: python av_sync.py  -> knowledge/editing-principles/av_sync.json
Speech is random relative to these events, so it averages out; what remains is deliberate sound design.
"""
import numpy as np
from common import PSE, cache_dir, dump, load, refs
PRE, POST = 60, 80  # 10 ms steps
out, allv = {}, {}
rng = np.random.default_rng(1)
for r in refs():
    d = cache_dir(r["id"]); z = np.load(d / "audio_curves.npz"); ev, cap = load(d / "events.json"), load(d / "captions.json")
    kinds = dict(blur_transition=[(t["t0"], t["t1"]) for t in ev["transitions"] if t["blur_dip"] < .5 and t["frames"] <= 24], hard_cut=[(c["t"], c["t"]) for c in ev["cuts"]], text_entry=[(e["shown"], e["settled"]) for e in cap["entries"] if e["height"] > .035], small_text=[(e["shown"], e["settled"]) for e in cap["entries"] if e["height"] <= .035], flash=[(f["t"], f["t"]) for f in ev["flashes"]], zoom_move=[(q["t0"], q["t1"]) for q in ev["zooms"] if q["kind"] == "snap zoom"])
    T = len(z["rms"]); kinds["random_control"] = [(float(t), 0) for t in rng.uniform(1, T / 100 - 1, 60)]
    for k, ts in kinds.items():
        for t, _ in ts:
            i = int(round(t * 100))
            if i - PRE < 0 or i + POST >= T: continue
            seg = np.stack([z[b][i - PRE:i + POST] for b in ("lo", "mid", "hi")])
            seg = seg - np.median(seg[:, :25], axis=1, keepdims=True)
            allv.setdefault(k, []).append(seg)
for k, v in allv.items():
    v = np.stack(v); m = v.mean(0)
    row = dict(n=len(v))
    for b, name in enumerate(("low_20_150", "mid_150_4k", "high_4k_18k")):
        c = np.convolve(m[b], np.ones(5) / 5, "same"); pk = int(c[PRE - 30:PRE + 50].argmax()) + PRE - 30; base = np.median(c[:25]); h = base + (c[pk] - base) / 2
        a = pk
        while a > 0 and c[a - 1] > h: a -= 1
        q = pk
        while q < len(c) - 1 and c[q + 1] > h: q += 1
        row[name] = dict(peak_db=round(float(c[pk]), 1), peak_ms=(pk - PRE) * 10, half_rise_ms=(a - PRE) * 10, half_fall_ms=(q - PRE) * 10)
    out[k] = row
    print(k, row)
dump(PSE / "knowledge" / "editing-principles" / "av_sync.json", dict(method="mean band level relative to 600-350 ms before the event, all 19 references pooled; directly measured", events=out))

"""Sound effects from the SIDE channel (L-R). Speech is centred, so most of what remains is effects, music width and reverb.

Usage: python side_sfx.py [REF ...]   adds "side_events" to <cache>/<REF>/audio.json and writes the catalogue sfx_catalogue.json
Each event: rise/fall time, centre frequency, direction of the pan, offset to the nearest visual event. Category = shape-based guess.
"""
import sys, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common import PSE, cache_dir, dump, load, mark, refs
from audio_events import SR, dec
from summarise import visual_marks
HOP = 441


def cat(e):
    rise, fall, f, lo = e["rise_ms"], e["fall_ms"], e["centroid_hz"], e["low_share"]
    tot = rise + fall
    if lo > .6: return ("bass impact" if tot > 250 else "thud"), .7
    if rise >= 350 and rise > 1.3 * fall: return "riser", .65
    if rise >= 60 and tot >= 160: return ("whoosh (airy)" if f > 3500 else "whoosh (low/mid)"), .7
    if tot <= 110: return ("click / tick" if f > 3500 else "pop"), .6
    if rise < 60 and fall > 250: return ("shimmer / bell tail" if f > 3000 else "hit with tail"), .5
    return ("snap / swish-short" if f > 2500 else "knock / short hit"), .45


def work(r):
    import librosa
    from scipy.ndimage import median_filter, uniform_filter1d
    x = dec(r["path"]); L, R = x[:, 0], x[:, 1]; s, m = (L - R) / 2, (L + R) / 2
    au = load(cache_dir(r["id"]) / "audio.json"); width = float(np.sqrt((s ** 2).mean() / (m ** 2).mean()))
    if width < .02: return r["id"], width, []
    P = np.abs(librosa.stft(s, n_fft=1024, hop_length=HOP)) ** 2; f = librosa.fft_frequencies(sr=SR, n_fft=1024)
    e = uniform_filter1d(10 * np.log10(P.sum(0) / 1024 ** 2 * 8 + 1e-9), 3); bed = median_filter(e, 301)
    PL, PR = (np.abs(librosa.stft(c, n_fft=1024, hop_length=HOP)) ** 2 for c in (L, R)); hi = f > 1500
    pan = (PR[hi].sum(0) - PL[hi].sum(0)) / (PR[hi].sum(0) + PL[hi].sum(0) + 1e-9)
    pk = librosa.util.peak_pick(e, pre_max=10, post_max=10, pre_avg=60, post_avg=60, delta=4, wait=12)
    ev, cap = load(cache_dir(r["id"]) / "events.json"), load(cache_dir(r["id"]) / "captions.json"); vm = visual_marks(ev, cap); vt = np.array([t for t, _ in vm])
    out = []
    for p in pk:
        if e[p] - bed[p] < 6 or e[p] < -62: continue
        th = max(e[p] - 10, bed[p] + 1.5); a = b = p
        while a > 0 and e[a - 1] > th and p - a < 200: a -= 1
        while b < len(e) - 1 and e[b + 1] > th and b - p < 250: b += 1
        S = P[:, a:b + 1].sum(1); c = float((f * S).sum() / S.sum()); k = int(np.abs(vt - p / 100).argmin()) if len(vt) else None
        q = dict(peak=round(p / 100, 2), start=round(a / 100, 2), end=round(b / 100, 2), rise_ms=(p - a) * 10, fall_ms=(b - p) * 10, level_db=round(float(e[p]), 1), above_bed_db=round(float(e[p] - bed[p]), 1), centroid_hz=int(c), low_share=round(float(S[f < 180].sum() / S.sum()), 2), pan_start=round(float(pan[a]), 2), pan_end=round(float(pan[b]), 2), mid_level_db=None)
        q["category"], q["confidence"] = cat(q)
        if k is not None and abs(vt[k] - p / 100) < .35: q["visual"] = vm[k][1]; q["visual_t"] = float(vt[k]); q["start_vs_visual_ms"] = int(round((a / 100 - vt[k]) * 1000)); q["peak_vs_visual_ms"] = int(round((p / 100 - vt[k]) * 1000))
        out.append(q)
    return r["id"], width, out


if __name__ == "__main__":
    t0 = time.time(); allv = []; rs = refs(sys.argv[1:])
    with ProcessPoolExecutor(4) as ex:
        for rid, w, evs in ex.map(work, rs):
            a = load(cache_dir(rid) / "audio.json"); a["side_events"] = evs; a["side_width"] = round(w, 3); dump(cache_dir(rid) / "audio.json", a); mark(rid, "side_sfx", events=len(evs))
            allv += [dict(ref=rid, **e) for e in evs]
            print(rid, "width", round(w, 3), len(evs), dict(Counter(e["category"] for e in evs)))
    g = {}
    for e in allv:
        if "visual" in e: g.setdefault((e["visual"].split(":")[0], e["category"]), []).append(e)
    for k, v in sorted(g.items(), key=lambda q: -len(q[1]))[:26]:
        print(k, len(v), "start", int(np.median([e["start_vs_visual_ms"] for e in v])), "peak", int(np.median([e["peak_vs_visual_ms"] for e in v])), "rise", int(np.median([e["rise_ms"] for e in v])), "fall", int(np.median([e["fall_ms"] for e in v])), "Hz", int(np.median([e["centroid_hz"] for e in v])), "lvl", np.median([e["level_db"] for e in v]))
    dump(PSE / "knowledge" / "editing-principles" / "sfx_catalogue.json", dict(note="Side-channel events in all references. Times and levels directly measured; categories are shape-based guesses (see confidence). Exact commercial sounds cannot be identified.", events=allv))
    print(len(allv), f"{time.time()-t0:.0f}s")

"""Turn per-frame measurements + OCR + speech into editing events: cuts (typed), transitions, digital zooms, flashes, freezes, caption words.

Usage: python events.py [REF ...] [--force]    Writes <cache>/<REF>/events.json and <cache>/<REF>/captions.json
Second full decode of each file (360x640) for feature matching at cuts and frame-exact word entry timing.
"""
import argparse, re, subprocess, time
from collections import deque
from concurrent.futures import ProcessPoolExecutor, as_completed
from difflib import SequenceMatcher
import cv2
import numpy as np
from common import cache_dir, done, dump, load, mark, refs
W, H = 360, 640
norm = lambda s: re.sub(r"[^a-z0-9$%]", "", s.lower())


def runs(mask, gap=0):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1:j + 2 + gap].any(): j += 1
            out.append((i, j)); i = j + 1
        else: i += 1
    return out


def find_cuts(d, c, fps):
    diff, hist, sharp = d[:, c["diff"]], d[:, c["hist"]], d[:, c["sharp"]]
    n = len(d); cuts = []
    for i in range(1, n):
        a, b = max(1, i - 6), min(n, i + 7)
        nb = np.r_[diff[a:i], diff[i + 1:b]]
        if diff[i] > 9 and diff[i] > 2.2 * np.median(nb) + 3 and diff[i] >= diff[max(1, i - 2):i + 3].max() and (hist[i] > .13 or diff[i] > 22):
            cuts.append(i)
    return cuts


def ease_name(p):
    n = len(p)
    if n < 5: return "snap"
    t = np.linspace(0, 1, n)
    cand = {"linear": t, "ease-out cubic": 1 - (1 - t) ** 3, "ease-in cubic": t ** 3, "ease-in-out cubic": np.where(t < .5, 4 * t ** 3, 1 - (-2 * t + 2) ** 3 / 2), "ease-out expo": np.where(t >= 1, 1, 1 - 2 ** (-10 * t)), "ease-in-out sine": -(np.cos(np.pi * t) - 1) / 2}
    e = {k: float(np.sqrt(((p - v) ** 2).mean())) for k, v in cand.items()}
    k = min(e, key=e.get)
    return f"{k} (rms {e[k]:.2f})"


def zooms(d, c, cuts, fps):
    """Integrate tracked scale inside each shot and split it into moves."""
    out = []
    sc = np.log(np.clip(d[:, c["scale"]], .5, 2)); ok = (d[:, c["inlier"]] > .45) & (d[:, c["npts"]] > 18)
    dx, dy, rot = d[:, c["dx"]], d[:, c["dy"]], d[:, c["rot"]]
    sc = np.where(ok, sc, 0)
    b = [0] + cuts + [len(d)]
    for s0, s1 in zip(b, b[1:]):
        if s1 - s0 < 4: continue
        v = np.convolve(sc[s0 + 1:s1], np.ones(3) / 3, "same")
        for sign in (1, -1):
            for i, j in runs(v * sign > .0006, 2):
                tot = float(sc[s0 + 1:s1][i:j + 1].sum())
                if abs(tot) < .02 or j - i < 2: continue
                cs = np.cumsum(sc[s0 + 1:s1][i:j + 1]); p = np.r_[0, cs] / cs[-1]
                a = s0 + i
                out.append(dict(t0=round(a / fps, 3), t1=round((a + j - i + 1) / fps, 3), frames=int(j - i + 1), scale_change=round(float(np.exp(tot)), 3), pct_per_second=round(float((np.exp(tot) - 1) * 100 / ((j - i + 1) / fps)), 1),
                                dx=round(float(dx[a + 1:a + j - i + 2].sum()), 3), dy=round(float(dy[a + 1:a + j - i + 2].sum()), 3), rotation=round(float(rot[a + 1:a + j - i + 2].sum()), 2), easing=ease_name(p),
                                kind="snap zoom" if (j - i + 1) / fps < .45 and abs(tot) > .06 else "zoom move" if (j - i + 1) / fps < 1.2 else "slow push" if tot > 0 else "slow pull"))
    return sorted(out, key=lambda z: z["t0"])


def word_colour(img, box):
    h, w = img.shape[:2]
    x, y, bw, bh = box
    x0, y0, x1, y1 = [int(v) for v in (x * w, y * h, (x + bw) * w, (y + bh) * h)]
    p = img[max(0, y0):y1, max(0, x0):x1]
    if p.size < 300: return None
    q = max(3, (y1 - y0) // 4)
    ring = np.concatenate([img[max(0, y0 - q):max(1, y0 - 1), max(0, x0):x1].reshape(-1, 3), img[y1 + 1:y1 + q, max(0, x0):x1].reshape(-1, 3)])
    if len(ring) < 10: return None
    px = p.reshape(-1, 3).astype(np.float32)
    if len(px) > 4000: px = px[:: len(px) // 4000]
    _, lb, ce = cv2.kmeans(px, 3, None, (3, 10, 1), 2, cv2.KMEANS_PP_CENTERS)
    lab = cv2.cvtColor(np.r_[ce, [np.median(ring, 0)]].astype(np.uint8)[None], cv2.COLOR_BGR2LAB)[0].astype(float)
    cnt = np.bincount(lb.ravel(), minlength=3) / len(lb)
    sc = np.linalg.norm(lab[:3] - lab[3], axis=1) * np.sqrt(cnt)
    k = int(sc.argmax()); b, g, r = ce[k]
    return "#%02X%02X%02X" % (int(r), int(g), int(b)), round(float(cnt[k]), 2)


def work(r):
    cv2.setNumThreads(1)
    rid, fps = r["id"], r["fps"]
    cd = cache_dir(rid)
    z = np.load(cd / "frames.npz"); d = z["data"].astype(float); c = {k: i for i, k in enumerate(z["cols"])}
    cuts = find_cuts(d, c, fps); cs = set(cuts)
    vis = load(cd / "vision.json"); sp = load(cd / "words.json")["words"]
    n = len(d)
    # words newly visible in each OCR sample that also exist in the transcript nearby
    prev, new = set(), {}
    caps = []
    for v in vis:
        cur = []
        for ln in v["lines"]:
            for t, x, y, w, h in ln:
                k = norm(t)
                if len(k) < 2 or h < .009: continue
                m = [q for q in sp if abs(q["s"] - v["t"]) < 2.2 and (norm(q["w"]) == k or (len(k) > 4 and SequenceMatcher(None, norm(q["w"]), k).ratio() > .78))]
                cur.append(dict(text=t, key=k, box=[x, y, w, h], spoken=min(m, key=lambda q: abs(q["s"] - v["t"])) if m else None))
        keys = {q["key"] for q in cur}
        face = max(v["faces"], key=lambda f: f[2] * f[3]) if v["faces"] else None
        for q in cur:
            if q["spoken"] and q["key"] not in prev:
                new.setdefault(min(n - 1, int(round(v["t"] * fps))), []).append(q)
        caps.append(dict(t=v["t"], face=face, words=[dict(text=q["text"], box=q["box"], spoken=bool(q["spoken"])) for q in cur]))
        prev = keys
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "1", "-i", r["path"], "-fps_mode", "passthrough", "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=W * H * 12)
    orb = cv2.ORB_create(700); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    ring = deque(maxlen=16); typed, entries = [], []
    for i in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if i in cs and ring:
            ga, gb = (cv2.cvtColor(q, cv2.COLOR_BGR2GRAY) for q in (ring[-1], f))
            ka, da = orb.detectAndCompute(ga, None); kb, db = orb.detectAndCompute(gb, None)
            e = dict(t=round(i / fps, 3), frame=i, diff=round(d[i, c["diff"]], 1), kind="new shot", scale=None)
            if da is not None and db is not None and len(ka) > 20 and len(kb) > 20:
                mt = [q for q in bf.match(da, db) if q.distance < 48]
                if len(mt) >= 12:
                    M, inl = cv2.estimateAffinePartial2D(np.float32([ka[q.queryIdx].pt for q in mt]), np.float32([kb[q.trainIdx].pt for q in mt]), ransacReprojThreshold=4)
                    if M is not None and inl.sum() >= 12 and inl.mean() > .3:
                        s = float(np.hypot(M[0, 0], M[1, 0]))
                        e.update(scale=round(s, 3), kind="punch in" if s > 1.04 else "punch out" if s < .96 else "same framing (jump cut or graphic change)")
            typed.append(e)
        ring.append(f)
        for q in new.get(i, []):
            x, y, w, h = q["box"]
            sl = np.s_[max(0, int(y * H) - 2):int((y + h) * H) + 2, max(0, int(x * W) - 2):int((x + w) * W) + 2]
            tgt = f[sl].astype(np.float32)
            if tgt.size < 90: continue
            er = np.array([np.abs(g[sl].astype(np.float32) - tgt).mean() for g in ring])[:-1]
            if len(er) < 6 or er.max() < 6: continue
            pr = 1 - er / er.max(); lo = np.where(pr < .15)[0]; hi = np.where(pr > .85)[0]
            a = lo[-1] if len(lo) else 0; zed = hi[hi > a]
            if len(zed):
                t_in, t_full = (i - len(er) + a + 1) / fps, (i - len(er) + zed[0]) / fps
                entries.append(dict(word=q["text"], shown=round(t_in, 3), settled=round(t_full, 3), entry_frames=int(zed[0] - a), spoken=q["spoken"]["s"], lead=round(q["spoken"]["s"] - t_in, 3), height=round(h, 4), width=round(w, 4), x=round(x + w / 2, 3), y=round(y + h / 2, 3)))
    p.stdout.close(); p.wait()
    # colours from the 720p sample
    files = sorted((cd / "s").glob("*.jpg")); col = {}
    for k, v in enumerate(caps):
        ws = [q for q in v["words"] if q["spoken"] and q["box"][3] > .014]
        if not ws or k % 2: continue
        im = cv2.imread(str(files[k]))
        for q in ws:
            cc = word_colour(im, q["box"])
            if cc: q["colour"] = cc[0]; col.setdefault(cc[0], 0)
    # transitions: runs of fast change that are not a single hard cut
    sharp, diff, luma = d[:, c["sharp"]], d[:, c["diff"]], d[:, c["luma"]]
    med = np.array([np.median(sharp[max(0, i - 15):i + 16]) for i in range(n)])
    trans = []
    for i, j in runs(diff > max(7, np.percentile(diff, 80)), 1):
        if j - i + 1 < 3: continue
        dip = float((sharp[i:j + 1] / (med[i:j + 1] + 1)).min())
        mv = d[i:j + 1]
        trans.append(dict(t0=round(i / fps, 3), t1=round((j + 1) / fps, 3), frames=int(j - i + 1), blur_dip=round(dip, 2), dx=round(float(mv[:, c["dx"]].sum()), 2), dy=round(float(mv[:, c["dy"]].sum()), 2), rotation=round(float(mv[:, c["rot"]].sum()), 1), has_cut=any(i <= q <= j for q in cuts), peak_diff=round(float(diff[i:j + 1].max()), 1)))
    flashes = []
    for i in range(2, n - 2):
        nb = np.median(np.r_[luma[max(0, i - 8):max(1, i - 2)], luma[i + 3:i + 9]])
        if luma[i] - nb > 16 and luma[i] >= luma[max(0, i - 4):i + 5].max() and (not flashes or i / fps - flashes[-1]["t"] > .25):
            flashes.append(dict(t=round(i / fps, 3), rise=round(float(luma[i] - nb), 1)))
    fr = [dict(t0=round(i / fps, 3), t1=round((j + 1) / fps, 3)) for i, j in runs(diff[1:] < .12) if j - i + 1 >= max(4, fps * .2)]
    bl = [dict(t0=round(i / fps, 3), t1=round((j + 1) / fps, 3)) for i, j in runs(luma < 1.5)]
    wh = [dict(t0=round(i / fps, 3), t1=round((j + 1) / fps, 3)) for i, j in runs(luma > 96)]
    b = [0] + cuts + [n]; shots = [dict(t0=round(p0 / fps, 3), t1=round(p1 / fps, 3), seconds=round((p1 - p0) / fps, 3)) for p0, p1 in zip(b, b[1:])]
    L = np.array([s["seconds"] for s in shots]); D = n / fps
    ch = diff > 6
    pace = dict(cuts=len(cuts), cuts_per_minute=round(len(cuts) / D * 60, 1), shot_mean=round(L.mean(), 2), shot_median=round(float(np.median(L)), 2), shot_min=round(L.min(), 2), shot_max=round(L.max(), 2), shot_quartiles=[round(float(q), 2) for q in np.percentile(L, [25, 75])],
                cuts_per_10s=[sum(k * 10 <= q / fps < k * 10 + 10 for q in cuts) for k in range(int(D // 10) + 1)], visual_events_per_minute=round((len(runs(ch, 2))) / D * 60, 1),
                kinds={k: sum(e["kind"] == k for e in typed) for k in sorted({e["kind"] for e in typed})})
    # cuts against words
    ws = np.array([q["s"] for q in sp]) if sp else np.array([0.0])
    we = np.array([q["e"] for q in sp]) if sp else np.array([0.0])
    for e in typed:
        k = int(np.abs(ws - e["t"]).argmin()); e["nearest_word_start"] = round(float(ws[k] - e["t"]), 3); e["word"] = sp[k]["w"] if sp else None; e["mid_word"] = bool(((ws + .06 < e["t"]) & (we - .06 > e["t"])).any())
    dump(cd / "events.json", dict(pace=pace, cuts=typed, shots=shots, zooms=zooms(d, c, cuts, fps), transitions=trans, flashes=flashes, freezes=fr, black=bl, white=wh))
    dump(cd / "captions.json", dict(entries=entries, samples=caps))
    return rid, pace, len(entries), i + 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="*"); ap.add_argument("--force", action="store_true"); ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(); t0 = time.time()
    todo = [r for r in refs(a.ids) if a.force or not done(r["id"], "events")]
    with ProcessPoolExecutor(a.workers) as ex:
        for fu in as_completed([ex.submit(work, r) for r in sorted(todo, key=lambda r: -r["frame_count"])]):
            rid, pc, ne, nf = fu.result(); mark(rid, "events", cuts=pc["cuts"], word_entries=ne, frames=nf)
            print(rid, "cuts", pc["cuts"], "cpm", pc["cuts_per_minute"], "median", pc["shot_median"], pc["kinds"], "word entries", ne, flush=True)
    print(f"{time.time()-t0:.0f}s")

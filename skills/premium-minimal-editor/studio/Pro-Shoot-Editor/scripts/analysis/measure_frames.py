"""Decode EVERY frame of every reference and measure it (computational coverage, not semantic understanding).

Usage: python measure_frames.py [REF-001 ...] [--force] [--workers 3]
Per frame: true PTS, luma/colour statistics, sharpness, difference to the previous frame, histogram distance, global motion
(scale, rotation, dx, dy from tracked points), duplicate / black / white flags. Output: <cache>/<REF>/frames.npz
"""
import argparse, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import cv2
import numpy as np
from common import cache_dir, done, mark, refs

W, H = 288, 512
LK = dict(winSize=(13, 13), maxLevel=3, criteria=(3, 10, 0.03))
QI = (np.array([1, 5, 25, 50, 75, 95, 99]) / 100 * (W // 4 * (H // 4) - 1)).astype(int)
COLS = ["pts", "luma", "luma_std", "p1", "p5", "p25", "p50", "p75", "p95", "p99", "b", "g", "r", "sat", "sat95", "a_mid", "b_mid", "a_sh", "b_sh", "a_hi", "b_hi",
        "sharp", "diff", "diff_max_block", "hist", "scale", "rot", "dx", "dy", "inlier", "npts", "clip_hi", "clip_lo", "centre_luma", "edge_luma", "r_hf"]


def work(r):
    cv2.setNumThreads(1)
    t0 = time.time()
    pts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", r["path"]], capture_output=True, text=True).stdout.split()
    pts = sorted(float(x.strip(",")) for x in pts)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "1", "-i", r["path"], "-map", "0:v:0", "-fps_mode", "passthrough", "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    rows, thumbs = [], []
    pg = ph = pf = None
    yy, xx = np.mgrid[0:H // 4, 0:W // 4]
    rad = np.hypot((xx - W / 8) / (W / 8), (yy - H / 8) / (H / 8))
    centre, edge = rad < 0.6, rad > 1.15
    i = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        f = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        s = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)  # 72x128
        thumbs.append(cv2.resize(f, (45, 80), interpolation=cv2.INTER_AREA))
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        gs = cv2.resize(g, (180, 320), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB).astype(np.float32, copy=False)
        L = lab[..., 0]
        srt = np.sort(L, axis=None); q = srt[QI] / 2.55
        sh, hi = L < max(q[2] * 2.55, 40), L > q[4] * 2.55
        mid = ~sh & ~hi
        def ab(m):
            return (lab[..., 1][m].mean() - 128, lab[..., 2][m].mean() - 128) if m.sum() > 20 else (0, 0)
        am, asv, ah = ab(mid), ab(sh), ab(hi)
        hst = cv2.calcHist([hsv], [0, 1, 2], None, [12, 4, 6], [0, 180, 0, 256, 0, 256])
        cv2.normalize(hst, hst, 1, 0, cv2.NORM_L1)
        lap = cv2.meanStdDev(cv2.Laplacian(g, cv2.CV_16S))[1][0, 0] ** 2
        hf = cv2.mean(cv2.absdiff(g, cv2.GaussianBlur(g, (5, 5), 1.0)))[0]
        diff = dmax = hd = 0.0
        mot = (1.0, 0.0, 0.0, 0.0, 0.0, 0)
        if pg is not None:
            d = cv2.absdiff(f, pf)
            bl = cv2.resize(d, (9, 16), interpolation=cv2.INTER_AREA)
            diff, dmax = float(np.mean(cv2.mean(d)[:3])), float(bl.max())
            hd = float(cv2.compareHist(ph, hst, cv2.HISTCMP_BHATTACHARYYA))
            if diff > 0.25:
                k = cv2.goodFeaturesToTrack(pg, 120, 0.01, 8)
                if k is not None and len(k) > 12:
                    n, st, _ = cv2.calcOpticalFlowPyrLK(pg, gs, k, None, **LK)
                    ok = st.ravel() == 1
                    if ok.sum() > 10:
                        c = np.array([90, 160], np.float32)
                        M, inl = cv2.estimateAffinePartial2D(k[ok] - c, n[ok] - c, method=cv2.RANSAC, ransacReprojThreshold=1.0)
                        if M is not None:
                            a, bb = M[0, 0], M[1, 0]
                            mot = (float(np.hypot(a, bb)), float(np.degrees(np.arctan2(bb, a))), M[0, 2] / 180, M[1, 2] / 320, float(inl.mean()), int(ok.sum()))
        gl = cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        m = cv2.mean(f)[:3]
        rows.append([pts[i] if i < len(pts) else np.nan, L.mean() / 2.55, L.std() / 2.55, *q, *m, hsv[..., 1].mean() / 2.55, np.sort(hsv[..., 1], axis=None)[int(hsv[..., 1].size * .95)] / 2.55,
                     *am, *asv, *ah, float(lap), diff, dmax, hd, *mot, float((L > 250).mean()), float((L < 5).mean()), gl[centre].mean() / 2.55, gl[edge].mean() / 2.55, hf])
        pg, ph, pf = gs, hst, f
        i += 1
    p.wait()
    a = np.array(rows, np.float32)
    np.savez_compressed(cache_dir(r["id"]) / "frames.npz", data=a, cols=np.array(COLS), thumbs=np.array(thumbs, np.uint8))
    return r["id"], i, r["frame_count"], p.returncode, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*"); ap.add_argument("--force", action="store_true"); ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    todo = [r for r in refs(a.ids) if a.force or not done(r["id"], "frames")]
    todo.sort(key=lambda r: -r["frame_count"])
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        for fu in as_completed([ex.submit(work, r) for r in todo]):
            rid, n, exp, rc, dt = fu.result()
            print(f"{rid}: {n}/{exp} frames rc={rc} {dt:.1f}s", flush=True)
            mark(rid, "frames", decoded=n, expected=exp, coverage=round(n / exp, 4), ffmpeg_rc=rc)
    print(f"total {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()

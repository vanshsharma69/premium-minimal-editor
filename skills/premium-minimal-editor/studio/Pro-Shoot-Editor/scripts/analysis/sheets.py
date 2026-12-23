"""Contact sheets and frame strips for looking at references.

python sheets.py overview REF-001 [...] [--step 1.5] [--cols 10]      timestamped overview from the 5 fps sample
python sheets.py strip REF-001 12.40 13.20 [--n 24] [--name x]        exact consecutive frames of one effect
"""
import argparse, subprocess
import cv2
import numpy as np
from common import cache_dir, load, dump, ref_dir, refs, PSE


def label(im, txt):
    cv2.rectangle(im, (0, 0), (9 * len(txt) + 6, 18), (0, 0, 0), -1)
    cv2.putText(im, txt, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
    return im


def grid(ims, cols):
    h, w = ims[0].shape[:2]
    while len(ims) % cols:
        ims.append(np.zeros((h, w, 3), np.uint8))
    return np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)])


def seen(rid, times, kind):
    """Log which frames were put in front of Claude (semantic coverage)."""
    p = PSE / "progress" / "semantic_frames.json"
    j = load(p) if p.exists() else {}
    j.setdefault(rid, {}).setdefault(kind, [])
    j[rid][kind] = sorted(set(j[rid][kind]) | {round(float(t), 3) for t in times})
    dump(p, j)


def overview(rid, step, cols, w=190, t0=0, t1=1e9):
    fs = sorted((cache_dir(rid) / "s").glob("*.jpg"))
    k = [i for i in range(0, len(fs), max(1, round(step * 5))) if t0 <= i / 5 <= t1]
    ims = [label(cv2.resize(cv2.imread(str(fs[i])), (w, round(w * 16 / 9)), interpolation=cv2.INTER_AREA), f"{i/5:.1f}") for i in k]
    out = ref_dir(rid) / "contact-sheets" / f"overview_{step}s{'' if t0 == 0 and t1 > 1e8 else f'_{t0:.0f}-{t1:.0f}'}.jpg"
    cv2.imwrite(str(out), grid(ims, cols), [cv2.IMWRITE_JPEG_QUALITY, 80])
    seen(rid, [i / 5 for i in k], "overview")
    print(out)


def strip(rid, a, b, n, name, w=190, cols=12):
    r = refs([rid])[0]
    fps = r["fps"]
    cnt = int(round((b - a) * fps)) + 1
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, a - 1e-3):.4f}", "-i", r["path"], "-frames:v", str(cnt), "-vf", f"scale={w}:{round(w*16/9)}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    h = round(w * 16 / 9)
    f = np.frombuffer(raw, np.uint8)[: len(raw) // (w * h * 3) * w * h * 3].reshape(-1, h, w, 3)
    k = np.unique(np.linspace(0, len(f) - 1, min(n, len(f))).round().astype(int))
    ims = [label(f[i].copy(), f"{a + i / fps:.2f}") for i in k]
    out = ref_dir(rid) / "contact-sheets" / f"strip_{name or f'{a:.2f}-{b:.2f}'}.jpg"
    cv2.imwrite(str(out), grid(ims, cols), [cv2.IMWRITE_JPEG_QUALITY, 82])
    seen(rid, [a + i / fps for i in k], "strip")
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode"); ap.add_argument("args", nargs="+"); ap.add_argument("--step", type=float, default=1.5); ap.add_argument("--cols", type=int, default=10); ap.add_argument("--n", type=int, default=24); ap.add_argument("--name"); ap.add_argument("--w", type=int, default=190)
    ap.add_argument("--t0", type=float, default=0); ap.add_argument("--t1", type=float, default=1e9)
    a = ap.parse_args()
    if a.mode == "overview":
        for rid in a.args:
            overview(rid, a.step, a.cols, a.w, a.t0, a.t1)
    else:
        strip(a.args[0], float(a.args[1]), float(a.args[2]), a.n, a.name, a.w, a.cols if a.cols != 10 else 12)

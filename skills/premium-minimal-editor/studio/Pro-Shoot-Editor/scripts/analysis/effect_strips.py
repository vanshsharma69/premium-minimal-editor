"""Dense frame strips of the signature effects, one composite per reference (rows = effects, columns = consecutive moments).

Usage: python effect_strips.py plan.json [REF ...]     plan: {"REF-001": [[t0, t1, "name"], ...]}
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from common import ref_dir, refs
from sheets import label, seen
W, H, N = 150, 266, 12


def row(r, a, b, name, crop=None):
    n = int(round((b - a) * r["fps"])) + 1
    vf = (f"crop={crop}," if crop else "") + f"scale={W}:{H}:flags=area"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, a - .001):.4f}", "-i", r["path"], "-frames:v", str(n), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8)[: len(raw) // (W * H * 3) * W * H * 3].reshape(-1, H, W, 3)
    k = np.linspace(0, len(f) - 1, N).round().astype(int)
    return np.hstack([label(f[i].copy(), f"{a + i / r['fps']:.2f}") for i in k]), [a + i / r["fps"] for i in k]


def main():
    plan = json.load(open(sys.argv[1], encoding="utf-8")); only = sys.argv[2:]
    def one(rid):
        r = refs([rid])[0]; rows, ts = [], []
        for s in plan[rid]:
            im, t = row(r, *s); rows.append(im); ts += t
        out = ref_dir(rid) / "contact-sheets" / "effects.jpg"
        cv2.imwrite(str(out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 84])
        return rid, ts
    with ThreadPoolExecutor(4) as ex:
        for rid, ts in ex.map(one, [k for k in plan if not only or k in only]):
            seen(rid, ts, "strip")


if __name__ == "__main__":
    main()

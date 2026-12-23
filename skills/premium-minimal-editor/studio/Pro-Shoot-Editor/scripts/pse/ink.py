"""Ink figure: turns a photo, a free painting or one frame of the shoot into a one-colour ink picture on a clear background, with rough paint edges. For the paper, chalk and blue scenes.
python ink.py <image> <out.png> [--mask mask.png] [--color 1238E6] [--box x0,y0,x1,y1] [--dots]     (no --mask: the subject is found automatically on this PC)
python ink.py --frame <project> <seconds in source> <out.png> [...]                                   (a frame of the project's own footage)
Only tone and colour change; the face itself is never altered."""
import argparse, sys
import cv2, numpy as np
from lib import *


def subject(im):
    """Subject mask with the background remover that is already installed (local)."""
    import isnet_gpu as G
    return np.clip((G.Matter()([im])[0] - .08) / .84, 0, 1).astype(np.float32)


def ink(im, mask, color="1238E6", box=None, dots=False, size=1100, seed=3):
    if box is None: ys, xs = np.where(mask > .5); p = 30; box = (max(0, xs.min() - p), max(0, ys.min() - p), min(im.shape[1], xs.max() + p), min(im.shape[0], ys.max() + p))
    x0, y0, x1, y1 = map(int, box); im, mask = im[y0:y1, x0:x1], mask[y0:y1, x0:x1]; k = size / im.shape[1]; H = int(im.shape[0] * k); im = cv2.resize(im, (size, H), interpolation=cv2.INTER_CUBIC); mask = cv2.resize(mask, (size, H)); g = np.random.default_rng(seed)
    y = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; s = y[mask > .5]; a, b = np.percentile(s, [2, 98]); y = np.clip((y - a) / max(b - a, .05), 0, 1); y = cv2.createCLAHE(2.2, (6, 6)).apply((y * 255).astype(np.uint8)).astype(np.float32) / 255; y = np.clip(y + .5 * (y - cv2.GaussianBlur(y, (0, 0), 3)), 0, 1)
    def cloud(sc): n = cv2.resize(g.standard_normal((max(2, int(H / sc)), max(2, int(size / sc)))).astype(np.float32), (size, H), interpolation=cv2.INTER_CUBIC); return n / (n.std() + 1e-6)
    d = cv2.distanceTransform((mask > .5).astype(np.uint8), cv2.DIST_L2, 5); fr = np.clip(np.minimum(H - np.arange(H)[:, None], np.minimum(np.arange(size)[None], size - np.arange(size)[None]) * 2.) / (size * .16), 0, 1)  # paint fades out where the picture ends; the middle (the face) stays clean
    rough = cloud(60) * .16 + cloud(14) * .10 + cloud(3) * .06; edge = np.clip((d / 7 + rough * 1.2), 0, 1); fade = np.clip(fr * 2.2 - .25 + rough * 1.7 * (1 - fr), 0, 1); al = mask * np.clip(edge, 0, 1) * fade
    dark = np.clip(1 - y, 0, 1) ** .85; t = np.clip(dark + rough * .07, 0, 1)
    if dots: p = 7; q = (np.sin(np.arange(size)[None] * np.pi / p) * np.sin(np.arange(H)[:, None] * np.pi / p) + 1) / 2; t = np.where((t > .12) & (t < .8), np.clip((t - q * .75) * 5 + .5, 0, 1), t)
    c = np.array([int(color[i:i + 2], 16) for i in (4, 2, 0)], np.float32); hi = np.array([250, 249, 247], np.float32); lo = c * .30; T = t[..., None]; rgb = np.where(T < .62, hi + (c - hi) * (T / .62), c + (lo - c) * ((T - .62) / .38)); return np.dstack([np.clip(rgb, 0, 255), np.clip(al, 0, 1) * 255]).astype(np.uint8)


if __name__ == "__main__":
    A = argparse.ArgumentParser(); A.add_argument("args", nargs="+"); A.add_argument("--frame", action="store_true"); A.add_argument("--mask"); A.add_argument("--color", default="1238E6"); A.add_argument("--box"); A.add_argument("--dots", action="store_true"); A.add_argument("--size", type=int, default=1100); q = A.parse_args()
    if q.frame:
        P = Path(q.args[0]); src = load(P / "project.json")["source"]; src = src if Path(src).is_absolute() else P / src; tmp = Path(q.args[2]).with_suffix(".frame.png"); tmp.parent.mkdir(parents=True, exist_ok=True); run(["ffmpeg", "-v", "error", "-y", "-ss", q.args[1], "-i", src, "-frames:v", 1, tmp]); im = cv2.imread(str(tmp)); tmp.unlink(); out = q.args[2]
    else: im = cv2.imdecode(np.fromfile(q.args[0], np.uint8), 1); out = q.args[1]
    m = cv2.imread(q.mask, 0).astype(np.float32) / 255 if q.mask else subject(im); m = cv2.resize(m, im.shape[1::-1]); r = ink(im, m, q.color, tuple(int(v) for v in q.box.split(",")) if q.box else None, q.dots, q.size); Path(out).parent.mkdir(parents=True, exist_ok=True); cv2.imencode(".png", r)[1].tofile(out); print(out, r.shape[1], "x", r.shape[0])

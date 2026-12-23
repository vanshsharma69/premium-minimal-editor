"""Prepare what Remotion needs: graded frames, subject mattes and clean blurred backgrounds. Heavy files stay in the C: cache.

prepare(project_dir, timeline) -> (render timeline, media dir). Only missing or changed parts are computed again.
"""
import hashlib, json, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image
from lib import *
import colour


def ranges(tl, src):
    """(all needed source ranges, ranges that need a subject matte)."""
    A, M = [], []
    for c in tl["video"]:
        if c["source"] != src: continue
        L, sp = clip_len(c), (0 if c.get("still") else c.get("speed", 1)); A.append((c["in"], c["in"] + L * sp if sp else c["in"] + .05)); hit = []
        for l in tl["layers"]:
            if l.get("z") == "back" and not l.get("off"): hit.append((l["at"], l["at"] + l["dur"]))
        tr = c.get("treat") or []
        for i, k in enumerate(tr):
            nxt = tr[i + 1]["t"] if i + 1 < len(tr) else L; act = lambda q: any(q.get(n, 0) > 0 for n in ("blur", "bw", "dim", "cutout"))
            if act(k) or (i + 1 < len(tr) and act(tr[i + 1])): hit.append((c["at"] + k["t"], c["at"] + nxt))
        for a, b in hit:
            a, b = max(a, c["at"]), min(b, c["at"] + L)
            if b > a: M.append((c["in"] + (a - c["at"]) * sp, c["in"] + (b - c["at"]) * sp + (0 if sp else .05)))
    for t in tl["transitions"]:
        if t["type"] == "flythrough" and t["source"] == src: M.append((t["t"], t["t"] + .04))
    def merge(R):
        R = sorted(R); o = []
        for a, b in R:
            if o and a <= o[-1][1] + .1: o[-1][1] = max(o[-1][1], b)
            else: o.append([a, b])
        return [[round(a, 3), round(b, 3)] for a, b in o]
    return merge(A), merge(M)


box = lambda x, r: cv2.blur(x, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT)
def guided(I, p, r, eps):
    mI, mp = box(I, r), box(p, r); a = (box(I * p, r) - mI * mp) / (box(I * I, r) - mI * mI + eps); b = mp - a * mI; return box(a, r) * I + box(b, r)


def refine(a, im):
    """Harden semi-transparent hair and body, snap the edge to the picture, remove stray islands."""
    k = np.clip((a - .1) / .42, 0, 1); k = k * k * (3 - 2 * k); n, lab, st, _ = cv2.connectedComponentsWithStats((k > .5).astype(np.uint8), connectivity=4)
    if n > 1:
        keep = np.isin(lab, [i for i in range(1, n) if st[i, 4] > .04 * st[1:, 4].max()]).astype(np.uint8); s = cv2.dilate(cv2.resize(keep, None, fx=.25, fy=.25, interpolation=cv2.INTER_NEAREST), np.ones((13, 13), np.uint8)); k = k * cv2.GaussianBlur(cv2.resize(s, (a.shape[1], a.shape[0])).astype(np.float32), (0, 0), 6)
        hole = 1 - (k > .5).astype(np.uint8); m, l2, s2, _ = cv2.connectedComponentsWithStats(hole, connectivity=4); H, W = a.shape
        for i in range(1, m):
            x, y, w, h, ar = s2[i]
            if ar < .004 * H * W and x > 0 and y > 0 and x + w < W and y + h < H: k[l2 == i] = 1
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; q = np.clip(guided(g, k.astype(np.float32), 5, 2e-4), 0, 1); return np.clip((q - .06) / .88, 0, 1)


def mattes(d, frames, masks, sigma=20):
    """masks = folder with the finished cut-out masks of this source. A new colour look reuses them, so the slow GPU part runs once."""
    masks.mkdir(parents=True, exist_ok=True); (d / "m").mkdir(exist_ok=True); (d / "b").mkdir(exist_ok=True); ex = ThreadPoolExecutor(3); jobs = []; t = time.time(); mk = lambda n: masks / f"{n:05d}.png"; have = [n for n in frames if mk(n).exists()]; frames = [n for n in frames if not mk(n).exists()]
    def save(n, im, a):
        c = (a > .96).astype(np.float32); w0 = cv2.GaussianBlur(c, (0, 0), 7); fg = cv2.GaussianBlur(im.astype(np.float32) * c[..., None], (0, 0), 7) / (w0[..., None] + 1e-3); e = (np.clip((1 - cv2.erode(a, np.ones((5, 5)))) * 1.3, 0, 1) * (w0 > .02))[..., None]; raw = im; im = np.clip(im * (1 - e) + fg * e, 0, 255).astype(np.uint8)  # edge pixels take the subject's own colour, not the wall's
        Image.fromarray(cv2.cvtColor(np.dstack([im, (a * 255).astype(np.uint8)]), cv2.COLOR_BGRA2RGBA)).save(d / "m" / f"{n:05d}.part", "WEBP", quality=88, method=0, alpha_quality=95); (d / "m" / f"{n:05d}.part").replace(d / "m" / f"{n:05d}.webp"); im = raw; s = cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA).astype(np.float32); w = 1 - cv2.dilate(cv2.resize(a, (s.shape[1], s.shape[0]), interpolation=cv2.INTER_AREA), np.ones((9, 9))); w = np.clip(w, 0, 1)[..., None] ** 2 + 1e-4; f = lambda x, z: cv2.GaussianBlur(x, (0, 0), z)
        near = f(s * w, sigma / 4) / f(w, sigma / 4)[..., None]; far = f(s * w, 34) / f(w, 34)[..., None]; c = np.clip(f(w, sigma / 4) * 6, 0, 1)[..., None]; p = near * c + far * (1 - c); cv2.imwrite(str(d / "b" / f"{n:05d}.jpg"), cv2.resize(np.clip(p, 0, 255).astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 90])
    def finish(n, im, fa, fb, fc):  # median of three neighbouring frames removes flicker
        q = [x.result() for x in (fa, fb, fc) if x is not None]; a = (np.median(np.stack(q), 0) if len(q) == 3 else fb.result()).astype(np.float32); cv2.imwrite(str(mk(n)), (a * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1]); save(n, im, a)
    list(ex.map(lambda n: save(n, cv2.imread(str(d / "f" / f"{n:05d}.jpg")), cv2.imread(str(mk(n)), 0).astype(np.float32) / 255), have))
    if have: print(f"  {len(have)} stored masks reused in {time.time()-t:.0f}s", flush=True)
    if not frames: return
    from isnet_gpu import Matter
    A, B = Matter(size=1024), Matter(size=640); pool = ThreadPoolExecutor(2); hist = []
    def push(last=False):
        i = len(hist) - (1 if last else 2)
        if i < 0: return
        n, im, fb = hist[i]; near = lambda j: hist[j][2] if 0 <= j < len(hist) and abs(hist[j][0] - n) == 1 else None; jobs.append(ex.submit(finish, n, im, near(i - 1), fb, near(i + 1)))
        while len(jobs) > 7: jobs.pop(0).result()
    for i in range(0, len(frames), 2):
        ns = frames[i:i + 2]; ims = [cv2.imread(str(d / "f" / f"{n:05d}.jpg")) for n in ns]; hi, lo = A(ims), B(ims)
        for n, im, h, l in zip(ns, ims, hi, lo): hist.append((n, im, pool.submit(refine, np.maximum(h, l * .9), im))); push(); hist[:] = hist[-3:]
        if i and i % 60 == 0: print(f"  mattes {i}/{len(frames)} {time.time()-t:.0f}s", flush=True)
    push(True); [j.result() for j in jobs]; print(f"  mattes {len(frames)} in {time.time()-t:.0f}s", flush=True)


def frames(v, d, fps, vf, h, need):
    """Decode only the parts the timeline uses (plus half a second on each side), with colour, sharpening and a soft bloom. Parts that are already there are kept."""
    done = (d / "f.done").read_text() if (d / "f.done").exists() else ""; full = d / "f"; N = int(probe(v)["duration"] * fps); C = 2 * fps  # one block = 2 seconds
    if done == h: return len(list(full.glob("*.jpg")))  # whole source decoded before
    have = set(json.loads(done.split("|")[1])) if done.startswith(h + "|") else set()
    if not have:
        for s in ("f", "m", "b"): shutil.rmtree(d / s, ignore_errors=True)
    full.mkdir(parents=True, exist_ok=True); t = time.time(); want = sorted({c for a, b in need for c in range(int(max(0, a - .5) * fps) // C, int(min(N - 1, (b + .5) * fps)) // C + 1)} - have); parts = []
    for c in want:
        if parts and parts[-1][-1] == c - 1 and len(parts[-1]) < 6: parts[-1].append(c)
        else: parts.append([c])
    def part(q): i = q[0] * C; run(["ffmpeg", "-v", "error", "-y"] + (["-ss", f"{i / fps:.6f}"] if i else []) + ["-i", v, "-filter_complex", vf, "-map", "[v]", "-frames:v", len(q) * C, "-q:v", "2", "-start_number", i + 1, full / "%05d.jpg"])
    with ThreadPoolExecutor(3) as ex: list(ex.map(part, parts))
    (d / "f.done").write_text(h + "|" + json.dumps(sorted(have | set(want)))); n = max(int(f.stem) for f in full.glob("*.jpg"))
    if want: print(f"  {len(want) * 2} s of source prepared in {time.time()-t:.0f}s")
    return n if N // C in have | set(want) else N - 2


def prepare(P, tl, only=None):
    W = work(tl["project"]["id"]); M = W / "media"; M.mkdir(exist_ok=True); R = json.loads(json.dumps(tl)); fps = tl["project"]["fps"]
    for name, s in tl["sources"].items():
        if s.get("kind") == "image": continue
        v = Path(s["file"]); v = v if v.is_absolute() else P / v; pr = probe(v); d = M / name; d.mkdir(exist_ok=True); g = s.get("colour") or {}; lut = d / "look.cube"; k = colour.cube(lut, g["correction"], g["look"], **g.get("adjust", {})) if g.get("correction") else None
        sh, bl = g.get("sharpen", .35), g.get("bloom", .1); Hh = min(pr["height"], s.get("max_height", 2160 if pr["width"] > pr["height"] else 1920)); Ww = int(round(pr["width"] * Hh / pr["height"] / 2) * 2); lp = str(lut).replace("\\", "/").replace(":", "\\:")
        hdr = sdr(pr)
        vf = f"[0:v]{hdr}fps={fps},scale={Ww}:{Hh}:flags=lanczos,format=gbrp" + (f",lut3d='{lp}':interp=tetrahedral" if k else "") + (f",cas={sh}" if sh else "") + (f",split[a][b];[b]curves=all='0/0 0.55/0 1/0.9',gblur=sigma=26[c];[a][c]blend=all_mode=screen:all_opacity={bl}" if bl else "") + ",format=yuvj444p[v]"
        need, mr = ranges(tl, name); n = frames(v, d, fps, vf, hashlib.sha1((vf + lut.read_text() if k else vf).encode() + str(v.stat().st_mtime).encode()).hexdigest(), need); miss = sorted({f for a, b in mr for f in range(max(1, int(a * fps) ), min(n, int(b * fps) + 3)) if not (d / "m" / f"{f:05d}.webp").exists()})
        if miss: mattes(d, miss, CACHE / "masks" / hashlib.sha1(f"{v.name}{v.stat().st_size}{v.stat().st_mtime}{Hh}{fps}".encode()).hexdigest()[:14], sigma=s.get("background_blur", 20))
        R["sources"][name] = {**s, "fps": fps, "frames": n, "width": Ww, "height": Hh, "mattes": mr}
    for a in tl.get("assets", []):
        q = Path(a["file"]); q = q if q.is_absolute() else P / q; t = M / a["as"]; t.parent.mkdir(parents=True, exist_ok=True)
        if not t.exists() or t.stat().st_mtime < q.stat().st_mtime: shutil.copyfile(q, t)
    base = re.sub(r"[^\w-]", "_", tl["project"]["id"])
    def fix(o):
        if isinstance(o, dict): return {k: (f"{base}/{v}" if k in ("img", "logo") and isinstance(v, str) and not v.startswith(base) else fix(v)) for k, v in o.items()}
        return [fix(x) for x in o] if isinstance(o, list) else o
    R["layers"] = fix(R["layers"]); dump(W / "timeline.render.json", R); return W / "timeline.render.json", M

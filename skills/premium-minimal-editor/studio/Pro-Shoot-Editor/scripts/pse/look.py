"""Shows real moving moments from the user's reference videos as frame strips (read only), and our own edit under them for comparison."""
import re, subprocess
import cv2, numpy as np
from lib import *
STEPS = (-.3, 0, .3, .7, 1.2, 2.0); INV = PSE / "knowledge" / "reference-inventory" / "reference_inventory.json"
sec = lambda x: sum(float(v) * 60 ** i for i, v in enumerate(reversed(str(x).split(":"))))
cites = lambda t: [(r, sec(x)) for r, x in re.findall(r"(REF-\d{3})\s*[@ ,]\s*(\d+:\d\d(?:\.\d+)?|\d+(?:\.\d+)?)", str(t))]


def frame(v, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", str(v), "-frames:v", "1", "-vf", "scale=216:384:force_original_aspect_ratio=decrease,pad=216:384:-1:-1", "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(r, np.uint8), 1) if r else np.zeros((384, 216, 3), np.uint8)


def sheets(P, pid, refs, mine=()):
    R = {r["id"]: r for r in load(INV)["references"]}; out, rows = work(pid) / "look", []; out.mkdir(exist_ok=True); [f.unlink() for f in out.glob("*.jpg")]
    if bad := [r for r, _ in refs if r not in R]: raise SystemExit(f"Unknown reference {bad}")
    own = sorted((P / "renders").glob("*.mp4"), key=lambda f: f.stat().st_mtime)[-1:] if mine else []
    if mine and not own: raise SystemExit("No render yet: use --mine after PSE render (a part with --from/--to is enough).")
    for name, v, t, dur in [(r, R[r]["path"], t, R[r]["duration"]) for r, t in refs] + [("OURS", own[0], t, 1e9) for t in mine]:
        if t > dur: raise SystemExit(f"{name} is only {dur:.1f} s long")
        im = np.hstack([frame(v, min(t + s, dur - .1)) for s in STEPS]); bar = np.zeros((30, im.shape[1], 3), np.uint8); cv2.putText(bar, f"{name}  {t:.1f} s   (frames at " + ", ".join(f"{s:+g}" for s in STEPS) + " s)", (8, 21), 0, .55, (80, 220, 255) if name == "OURS" else (255, 255, 255), 1, cv2.LINE_AA); rows.append(np.vstack([bar, im]))
    files = []
    for i in range(0, len(rows), 4): f = out / f"look_{i // 4 + 1}.jpg"; cv2.imwrite(str(f), np.vstack(rows[i:i + 4]), [1, 88]); files.append(f)
    L = load(P / "looked.json") if (P / "looked.json").exists() else {}
    for r, t in refs: L[r] = sorted({*L.get(r, []), round(t, 2)})
    dump(P / "looked.json", L); return files

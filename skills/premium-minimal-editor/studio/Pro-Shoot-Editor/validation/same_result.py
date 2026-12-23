"""Does this computer make the same picture? Renders frames of the example reels and compares them with the frames in validation/frames, which were rendered by the original engine.
.venv/Scripts/python Pro-Shoot-Editor/validation/same_result.py [example name ...]"""
import json, shutil, subprocess, sys
from pathlib import Path
import cv2, numpy as np
H = Path(__file__).resolve().parents[1]; F = H / "validation/frames"; OUT = H / "validation/same_result"; LIMIT = 3.0  # mean difference on a scale of 0 to 255; a changed word or a shifted scene gives 8 or more
want = json.loads((F / "frames.json").read_text("utf-8")); bad = 0; n = 0; shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
for name, q in want.items():
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    r = subprocess.run([sys.executable, str(H / "scripts/pse/pse.py"), "stills", str(H / q["project"]), ",".join(map(str, q["times"])), "--scale", str(q["scale"])], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: print("FAIL", name, "could not be rendered\n", (r.stdout + r.stderr)[-1500:]); bad += 1; continue
    made = Path(r.stdout.strip().splitlines()[-1])
    for t in q["times"]:
        a, b = cv2.imread(str(F / f"{name}_{t:06.2f}.jpg")), cv2.imread(str(made / f"{t:06.2f}.jpeg")); n += 1
        if b is None or a.shape != b.shape: print("FAIL", name, t, "no frame or another size"); bad += 1; continue
        d = np.abs(a.astype(np.float32) - b.astype(np.float32)); ok = d.mean() <= LIMIT; bad += not ok; cv2.imwrite(str(OUT / f"{name}_{t:06.2f}.jpg"), np.hstack([a, b])); print("same" if ok else "DIFFERENT", name, f"{t:.2f} s  mean difference {d.mean():.2f} of 255", flush=True)
print(f"{n - bad} of {n} frames are the same" + ("" if bad else ": this computer makes the same reel")); sys.exit(bool(bad) or not n)

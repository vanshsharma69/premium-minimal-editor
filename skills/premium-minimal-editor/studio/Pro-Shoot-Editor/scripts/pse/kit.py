"""Real sound effects from an installed pack (SFX Kit by Wyzowl, CC0: free for any use, no credit needed). Folder: 02_Assets/Sound_Effects/sfx-kit with sounds.json.
In a timeline: {"kind": "kit:whoosh-fast-soft", "at": 3.2}. The pack's own sync point lands exactly on `at`. Without the pack every cue falls back to our own generated sounds (sfx.py).
python kit.py            -> is it there, how many sounds
python kit.py whoosh     -> search by word"""
import functools, sys
import numpy as np, soundfile as sf
from lib import *
HOME = ROOT / "02_Assets" / "Sound_Effects" / "sfx-kit"
have = lambda: (HOME / "sounds.json").exists()


@functools.lru_cache(1)
def index(): return {s["id"]: s for s in json.loads((HOME / "sounds.json").read_text("utf-8"))["sounds"]} if have() else {}


def level(i, at=None, act=None):
    """How far to turn it down (dB): the pack's own number while its body overlaps speech, 0 when nobody speaks. `act` = speech yes/no per sample."""
    s = index()[i]; d = float(s.get("under_voiceover_db", -6))
    if act is None or "timing" not in s: return d
    o = at - s["sync"]["at"]; a, b = (int(max(0, o + s["timing"][k]) * 48000) for k in ("onset", "body_end")); return d if act[a:max(b, a + 1)].any() else 0.


def covers_voice(i): return any(x.lower().startswith("on top of speech") for x in index()[i].get("avoid_for", []))


@functools.lru_cache(64)
def sound(i, rate=1.):
    s = index()[i]; x, sr = sf.read(HOME / s["file"], dtype="float32", always_2d=True); x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]
    if sr != 48000 or abs(rate - 1) > 1e-3: from scipy.signal import resample; x = resample(x, int(len(x) * 48000 / sr / rate)).astype(np.float32)
    return x, int(s["sync"]["at"] / rate * 48000)


def why(i):
    if not have(): return "the sound pack is not installed"
    return None if i in index() else f"'{i}' is not in the sound pack"


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]).lower(); print("pack installed:", have(), len(index()), "sounds")
    for i, s in index().items():
        if q and q in (i + " " + " ".join(s["tags"] + s["use_for"])).lower(): print(f"{i:32s} {s['duration']:.2f}s sync {s['sync']['at']:.2f}  {s['description'][:90]}")

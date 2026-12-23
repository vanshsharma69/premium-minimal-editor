"""Paths and small helpers for project editing."""
import json, os, re, subprocess
from pathlib import Path
PSE = Path(__file__).resolve().parents[2]
ROOT = PSE.parent
CACHE = Path(os.environ.get("PSE_CACHE", Path.home() / ".cache" / "pro-shoot-editor"))
GENDER = (re.compile(r"\b(he|she|him|his|her|hers)\b", re.I), re.compile(r"\bspeaker\b[^.\n|]{0,200}?\b((?:bata|bol|keh|kah|samjha|padha|suna|de|kar|chah)(?:ti|ta)|dikhti|(?:bata|bol|keh|kah|samjha|padha|suna|de|kar|dikh)\s+(?:rahi|raha))\s+(?:hai|hain)\b", re.I))
def gender_guess(t):
    """The word that guesses the speaker's gender, in English or Hinglish, or None."""
    for r in GENDER:
        m = r.search(str(t or ""))
        if m: return m[m.lastindex or 0]
load = lambda p: json.loads(Path(p).read_text("utf-8"))
def dump(p, o): Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(o, indent=1, ensure_ascii=False, default=float), "utf-8")
def run(a, **k): return subprocess.run([str(x) for x in a], check=True, **k)
def out(a): return subprocess.run([str(x) for x in a], capture_output=True, text=True, encoding="utf-8", errors="replace")
def work(pid): d = CACHE / "projects" / re.sub(r"[^\w-]", "_", pid); d.mkdir(parents=True, exist_ok=True); return d
def project(p):
    p = Path(p); p = p if p.is_absolute() or p.exists() else PSE / "projects" / p
    if not (p / "project.json").exists(): raise SystemExit(f"No project.json in {p}")
    return p
def is_demo(P, tl): return bool(tl.get("demo")) and (PSE / "demonstrations") in Path(P).resolve().parents  # only our own demonstrations may skip the user's choice
def probe(v):
    j = json.loads(out(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v]).stdout); V = next(s for s in j["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")); A = next((s for s in j["streams"] if s["codec_type"] == "audio"), None); a, b = map(float, V["avg_frame_rate"].split("/")); rot = next((abs(int(x["rotation"])) for x in V.get("side_data_list", []) if "rotation" in x), 0); w, h = V["width"], V["height"]
    if rot in (90, 270): w, h = h, w
    return dict(width=w, height=h, fps=round(a / b, 3) if b else 30, duration=float(j["format"]["duration"]), video_codec=V["codec_name"], pix_fmt=V.get("pix_fmt"), transfer=V.get("color_transfer"), primaries=V.get("color_primaries"), bit_rate=int(j["format"].get("bit_rate", 0)), rotation=rot, audio=None if not A else dict(codec=A["codec_name"], rate=int(A["sample_rate"]), channels=A["channels"]))
def clip_len(c): return (c["out"] - c["in"]) / (1 if c.get("still") else c.get("speed", 1))
def at_source(tl, src, t):
    """Timeline time of a source time (first clip that contains it), else None."""
    for c in tl["video"]:
        if c["source"] == src and not c.get("still") and c["in"] - 1e-6 <= t < c["out"] + 1e-6: return c["at"] + (t - c["in"]) / c.get("speed", 1)
def sdr(pr):
    """Filter that turns HDR phone footage (HLG / PQ) into normal video. Empty for normal footage. Without it HDR looks grey and greenish."""
    t = pr.get("transfer")
    if t not in ("arib-std-b67", "smpte2084"): return ""
    return f"zscale=tin={t}:pin=bt2020:min=bt2020nc:rin=tv:t=linear:npl={300 if t == 'arib-std-b67' else 203},format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.5:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv444p,"

"""Discover references, fingerprint them, find duplicates, assign stable REF ids (incremental: old ids never change).

Usage: .venv\\Scripts\\python Pro-Shoot-Editor\\scripts\\analysis\\inventory.py
Writes knowledge/reference-inventory/reference_inventory.json and progress/analysis_progress.json. Read-only on references.
A test run can use other places: inventory.py <reference folder> <folder for the two result files>.
"""
import hashlib, json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PSE = Path(__file__).resolve().parents[2]
ROOT = PSE.parent
REFS = ROOT / "02_Assets" / "References" / "Shoot editing References"
INV = PSE / "knowledge" / "reference-inventory" / "reference_inventory.json"
PROG = PSE / "progress" / "analysis_progress.json"
if len(sys.argv) == 3: REFS, INV, PROG = Path(sys.argv[1]), Path(sys.argv[2]) / "reference_inventory.json", Path(sys.argv[2]) / "analysis_progress.json"
EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)], capture_output=True, text=True, encoding="utf-8")
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    pts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.split()
    t = sorted(float(x.strip(",")) for x in pts if x.strip(",") not in ("", "N/A"))
    d = [b - a_ for a_, b in zip(t, t[1:])]
    n, m = v["avg_frame_rate"].split("/")
    return dict(duration=round(float(j["format"]["duration"]), 3), width=v["width"], height=v["height"], aspect=f"{v['width']/v['height']:.4f}",
                fps=round(int(n) / int(m), 4), frame_count=len(t), first_pts=t[0], last_pts=t[-1],
                variable_frame_rate=bool(d and (max(d) - min(d)) > 0.004), video_codec=v["codec_name"], pix_fmt=v.get("pix_fmt"),
                colour=dict(space=v.get("color_space"), transfer=v.get("color_transfer"), primaries=v.get("color_primaries"), range=v.get("color_range"),
                            hdr=v.get("color_transfer") in ("smpte2084", "arib-std-b67")),
                video_kbps=round(int(v.get("bit_rate", 0)) / 1000), audio_codec=a and a["codec_name"], audio_channels=a and a["channels"], audio_rate=a and int(a["sample_rate"]))


def main():
    files = sorted(p for p in REFS.rglob("*") if p.suffix.lower() in EXT)
    inv = json.loads(INV.read_text("utf-8")) if INV.exists() else {"references": []}
    known = {r["sha256"]: r for r in inv["references"]}
    with ThreadPoolExecutor(6) as ex:
        hashes = list(ex.map(sha, files))
    new = [(p, h) for p, h in zip(files, hashes) if h not in known]
    todo, seen = [], set()
    for p, h in new:
        if h not in seen:
            todo.append((p, h)); seen.add(h)
    with ThreadPoolExecutor(6) as ex:
        info = list(ex.map(lambda x: probe(x[0]), todo))
    n = max([int(r["id"][4:]) for r in inv["references"]] + [0])
    for (p, h), i in zip(todo, info):
        n += 1
        inv["references"].append(dict(id=f"REF-{n:03d}", filename=p.name, path=str(p), sha256=h, bytes=p.stat().st_size, **i, duplicates=[], status="discovered"))
    by = {r["sha256"]: r for r in inv["references"]}
    for r in inv["references"]:
        r["duplicates"] = [str(p) for p, h in zip(files, hashes) if h == r["sha256"] and str(p) != r["path"]]
        r["present"] = r["sha256"] in hashes
    refs = inv["references"]
    inv["summary"] = dict(files=len(files), unique=len(by), duplicates=len(files) - len(set(hashes)), total_seconds=round(sum(r["duration"] for r in refs), 2), total_frames=sum(r["frame_count"] for r in refs))
    INV.write_text(json.dumps(inv, indent=1, ensure_ascii=False), "utf-8")
    prog = json.loads(PROG.read_text("utf-8")) if PROG.exists() else {}
    for r in refs:
        prog.setdefault(r["id"], {"stages": {}, "errors": [], "last_checkpoint": None})
    PROG.write_text(json.dumps(prog, indent=1), "utf-8")
    for r in refs:
        print(r["id"], r["filename"], r["duration"], r["fps"], r["frame_count"], "VFR" if r["variable_frame_rate"] else "CFR", "NEW" if any(h == r["sha256"] for _, h in todo) else "")
    print(inv["summary"])


if __name__ == "__main__":
    main()

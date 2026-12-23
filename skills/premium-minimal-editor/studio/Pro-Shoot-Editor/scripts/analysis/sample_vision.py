"""Extract a 5 fps full-resolution sample (JPEG, on C:) and run local OCR + face detection on every sample.

Usage: python sample_vision.py [REF ...] [--force] [--fps 5]
Output: <cache>/<REF>/s/NNNNN.jpg (t = (N-1)/fps) and <cache>/<REF>/vision.json
"""
import argparse, json, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import cache_dir, done, dump, mark, refs

import vision as detector


def extract(r, fps):
    d = cache_dir(r["id"]) / "s"
    d.mkdir(exist_ok=True)
    for f in d.glob("*.jpg"):
        f.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-i", r["path"], "-vf", f"fps={fps}:round=near", "-q:v", "4", str(d / "%05d.jpg")], check=True)
    return r["id"], sorted(d.glob("*.jpg"))


def vision(job):
    k, files = job
    lst, out = cache_dir("_jobs") / f"{k}.txt", cache_dir("_jobs") / f"{k}.jsonl"
    lst.write_text("\n".join(str(f) for f in files), "utf-8")
    detector.read(lst, out)
    return [dict(json.loads(l), p=str(f)) for l, f in zip(out.read_text("utf-8").splitlines(), files)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*"); ap.add_argument("--force", action="store_true"); ap.add_argument("--fps", type=float, default=5); ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    todo = [r for r in refs(a.ids) if a.force or not done(r["id"], "vision")]
    t0 = time.time()
    with ThreadPoolExecutor(3) as ex:
        ext = list(ex.map(lambda r: extract(r, a.fps), todo))
    print(f"extracted {sum(len(f) for _, f in ext)} frames {time.time()-t0:.0f}s", flush=True)
    jobs = [(f"{rid}_{i//120:03d}", fs[i:i + 120]) for rid, fs in ext for i in range(0, len(fs), 120)]
    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(vision, jobs))
    for rid, fs in ext:
        rows = []
        for (k, _), rr in zip(jobs, res):
            if k.startswith(rid + "_"):
                rows += [dict(t=round((int(x["f"][:5]) - 1) / a.fps, 3), faces=x.get("faces", []), lines=x.get("lines", [])) for x in rr]
        dump(cache_dir(rid) / "vision.json", rows)
        mark(rid, "vision", samples=len(rows), fps=a.fps, with_face=sum(bool(x["faces"]) for x in rows), with_text=sum(bool(x["lines"]) for x in rows))
    print(f"total {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()

"""Shared paths and helpers for the Pro-Shoot-Editor analysis scripts."""
import json, os, time
from pathlib import Path

PSE = Path(__file__).resolve().parents[2]
ROOT = PSE.parent
INV = PSE / "knowledge" / "reference-inventory" / "reference_inventory.json"
PROG = PSE / "progress" / "analysis_progress.json"
ANA = PSE / "knowledge" / "reference-analysis"
# Heavy, re-creatable data lives on C: because E: is almost full.
CACHE = Path(os.environ.get("PSE_CACHE", Path.home() / ".cache" / "pro-shoot-editor"))


def refs(ids=None):
    r = json.loads(INV.read_text("utf-8"))["references"]
    return [x for x in r if not ids or x["id"] in ids]


def ref_dir(rid):
    d = ANA / rid
    (d / "keyframes").mkdir(parents=True, exist_ok=True)
    (d / "contact-sheets").mkdir(parents=True, exist_ok=True)
    return d


def cache_dir(rid):
    d = CACHE / rid
    d.mkdir(parents=True, exist_ok=True)
    return d


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float), "utf-8")


def load(path):
    return json.loads(Path(path).read_text("utf-8"))


def mark(rid, stage, **info):
    """Checkpoint a finished stage (called from the parent process only)."""
    p = load(PROG)
    p.setdefault(rid, {"stages": {}, "errors": [], "last_checkpoint": None})
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    p[rid]["stages"][stage] = dict(done=now, **info)
    p[rid]["last_checkpoint"] = f"{stage} @ {now}"
    dump(PROG, p)


def done(rid, stage):
    return stage in load(PROG).get(rid, {}).get("stages", {})

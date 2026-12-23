"""Word timings on the edited timeline, caption chunks, and caption files (srt, ass)."""
import re
from lib import *
norm = lambda s: re.sub(r"[^\w\u0900-\u097f]+", "", s.lower())


def words_out(P, tl):
    """All spoken words with their time on the finished video."""
    R = []
    for i, c in enumerate(tl["video"]):
        s = tl["sources"][c["source"]]
        if c.get("still") or c.get("mute") or not s.get("words"): continue
        k = c.get("speed", 1)
        for w in load(Path(P) / s["words"])["words"]:
            m = (w["s"] + w["e"]) / 2
            if c["in"] <= m < c["out"]: R.append(dict(w=w["w"].strip(), at=round(c["at"] + max(0, w["s"] - c["in"]) / k, 3), end=round(c["at"] + (min(w["e"], c["out"]) - c["in"]) / k, 3), clip=c["id"]))
    return R


class Say:
    """at("podcast") -> moment the word is spoken; at("video", 2) -> second time; after=seconds limits the search."""
    def __init__(s, W): s.W = W
    def __call__(s, word, n=1, after=0., end=False):
        q = [w for w in s.W if norm(w["w"]) == norm(word) and w["at"] >= after - 1e-6]
        if len(q) < n: raise KeyError(f"'{word}' (number {n}, after {after}) is not spoken")
        return q[n - 1]["end" if end else "at"]


def chunk(W, max_words=4, max_chars=22, skip=(), keys=(), hold=.35, lead=.06):
    """Short, readable chunks. They break at pauses, punctuation and cuts; words inside `skip` ranges are left to the graphics."""
    keys = {norm(k) for k in keys}; C = []; cur = []
    def flush():
        if cur: C.append([dict(x) for x in cur]); cur.clear()
    for w in W:
        if any(a <= (w["at"] + w["end"]) / 2 < b for a, b in skip): flush(); continue
        if cur and (len(cur) >= max_words or len(" ".join(x["w"] for x in cur + [w])) > max_chars or w["at"] - cur[-1]["end"] > .3 or re.search(r"[.!?।]$" if len(cur) < 2 else r"[.,!?।]$", cur[-1]["w"]) or w["clip"] != cur[-1]["clip"] and w["at"] - cur[-1]["end"] > .12): flush()
        cur.append(w)
    flush()
    for i in range(len(C) - 1, 0, -1):  # no lonely little word at the end of a phrase
        a, b = C[i - 1], C[i]
        if len(b) == 1 and (len(norm(b[0]["w"])) <= 3 or len(" ".join(x["w"] for x in a + b)) <= 25) and b[0]["at"] - a[-1]["end"] < .2 and not re.search(r"[.,!?।]$", a[-1]["w"]): a += b; C.pop(i)
        elif len(b) == 1 and len(a) >= 3 and b[0]["at"] - a[-1]["end"] < .2 and not re.search(r"[.,!?।]$", a[-1]["w"]) and len(a[-1]["w"] + b[0]["w"]) < max_chars: b.insert(0, a.pop())
    O = []
    for i, c in enumerate(C):
        nx = C[i + 1][0]["at"] - lead if i + 1 < len(C) else 1e9; lim = min([a for a, b in skip if a >= c[0]["at"]] + [1e9]); O.append(dict(at=round(max([0, c[0]["at"] - lead] + [b for a, b in skip if a <= c[0]["at"] - lead < b]), 3), end=round(min(c[-1]["end"] + hold, nx, lim), 3), words=[dict(w=re.sub(r"[,.;।]+$", "", x["w"]), at=round(max(0, x["at"] - lead), 3), end=x["end"], **({"key": True} if norm(x["w"]) in keys else {})) for x in c]))
    return O


def tc(t, sep=","): ms = int(round(t * 1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d}{sep}{ms%1000:03d}"


def write(P, tl, stem="captions"):
    """Full subtitles of every spoken word (also where the picture shows the words as graphics)."""
    C = chunk(words_out(P, tl), 7, 36, hold=.5); (Path(P) / f"{stem}.srt").write_text("\n".join(f"{i}\n{tc(c['at'])} --> {tc(c['end'])}\n{' '.join(w['w'] for w in c['words'])}\n" for i, c in enumerate(C, 1)), "utf-8"); return len(C)

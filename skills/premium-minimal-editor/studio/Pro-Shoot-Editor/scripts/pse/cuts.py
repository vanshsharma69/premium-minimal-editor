"""Raw cut: finds pauses, repeated or broken takes and filler sounds, and proposes the clip list. Nothing is thrown away silently: every removed part is listed with its words and the reason.
Rules: 30 ms of air on both sides of each cut, the LAST version of a repeated sentence stays, a short breath (0.16 s) may stay inside a sentence."""
import difflib
from lib import *
from captions import norm
FILL = {"um", "uh", "umm", "uhh", "uhm", "hmm", "hm", "er", "erm", "ah", "aah", "mmm", "उम", "अम"}


def phrases(W, gap=.42):
    R = [[0]]
    for i in range(1, len(W)):
        if W[i]["s"] - W[i - 1]["e"] > gap or re.search(r"[.?!।]$", W[i - 1]["w"].strip()): R.append([])
        R[-1].append(i)
    return R


def bad_takes(W):
    """{word index: reason}"""
    N = [norm(w["w"]) for w in W]; D = {i: "filler sound" for i, n in enumerate(N) if n in FILL}; F = [[i for i in f if i not in D] for f in phrases(W)]; F = [f for f in F if f]
    for a in range(len(F)):
        A = [N[i] for i in F[a]]
        for b in range(a + 1, min(a + 4, len(F))):
            B = [N[i] for i in F[b]]; k = min(len(A), len(B), 5)
            if W[F[b][0]]["s"] - W[F[a][-1]]["e"] > 20 or k < 3: continue
            if difflib.SequenceMatcher(None, A[:k], B[:k]).ratio() >= .79 and difflib.SequenceMatcher(None, A, B[:len(A) + 1]).ratio() >= .62:
                for i in (i for f in F[a:b] for i in f): D.setdefault(i, "said again: " + " ".join(W[j]["w"].strip() for j in F[b][:6]))
                break
    K = [i for i in range(len(W)) if i not in D]; p = 0
    while p < len(K):  # a restart inside a sentence: "we want to, we want to build"
        for n in range(6, 0, -1):
            x, y = K[p:p + n], K[p + n:p + 2 * n]
            if len(y) == n and [N[i] for i in x] == [N[i] for i in y] and (n > 1 or W[y[0]]["s"] - W[x[0]]["e"] > .12):
                for i in x: D[i] = "repeated words"
                p += n - 1; break
        p += 1
    return D


def propose(W, gaps, duration, max_pause=.34, pad=.03, breath=.16):
    """gaps = exact pauses [(start, end, ..)] from pauses.py. -> (clips, removed)"""
    D = bad_takes(W); keep = [i for i in range(len(W)) if i not in D]; C = []; cut = []
    def edge(i, right):  # exact end/start of the sound next to word i
        w = W[i]; q = [g for g in gaps if (abs(g[0] - w["e"]) < .30 if right else abs(g[1] - w["s"]) < .30)]
        if right: return min(duration, (min(q, key=lambda g: abs(g[0] - w["e"]))[0] if q else w["e"]) + pad + .05)
        return max(0, (min(q, key=lambda g: abs(g[1] - w["s"]))[1] if q else w["s"]) - pad)
    for i in keep:
        if C and C[-1][1] == i - 1 and W[i]["s"] - W[i - 1]["e"] <= max_pause: C[-1][1] = i
        else: C.append([i, i])
    R = [dict(a=a, b=b, **{"in": round(edge(a, False), 3), "out": round(edge(b, True), 3)}) for a, b in C]
    for x, y in zip(R, R[1:]):
        if y["in"] < x["out"] + .02: m = (W[x["b"]]["e"] + W[y["a"]]["s"]) / 2; x["out"] = round(min(x["out"], max(m, W[x["b"]]["e"])), 3); y["in"] = round(max(y["in"], x["out"]), 3)
    at = 0.
    for r in R: r["text"] = " ".join(W[i]["w"].strip() for i in range(r["a"], r["b"] + 1)); r["at"] = round(at, 3); at += r["out"] - r["in"]
    for i in sorted(D):
        if cut and cut[-1]["b"] == i - 1 and cut[-1]["why"] == D[i]: cut[-1]["b"] = i; cut[-1]["text"] += " " + W[i]["w"].strip(); cut[-1]["to"] = round(W[i]["e"], 2)
        else: cut.append(dict(a=i, b=i, text=W[i]["w"].strip(), why=D[i], **{"from": round(W[i]["s"], 2), "to": round(W[i]["e"], 2)}))
    return R, cut


def report(P, R, cut, duration):
    T = sum(r["out"] - r["in"] for r in R); md = f"# Raw cut: {duration:.1f} s -> {T:.1f} s\n\n## Removed (read every line: is anything here that is NOT said again?)\n\n" + ("\n".join(f"- {c['from']:.1f}-{c['to']:.1f} s: \"{c['text']}\" ({c['why']})" for c in cut) or "- no repeated takes or fillers") + "\n\n## Kept\n\n| # | source | at | words |\n|---|---|---|---|\n" + "\n".join(f"| {i+1} | {r['in']:.2f}-{r['out']:.2f} | {r['at']:.2f} | {r['text']} |" for i, r in enumerate(R)) + "\n"
    (P / "cuts.md").write_text(md, "utf-8"); dump(P / "cuts.json", dict(duration=round(T, 2), clips=[{k: r[k] for k in ("in", "out", "at", "text")} for r in R], removed=cut)); return md

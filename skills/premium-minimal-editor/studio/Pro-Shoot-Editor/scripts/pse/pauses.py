"""Exact pauses for clean cut points: python pauses.py <video> <words.json>. Works on cleaned speech, so room noise does not hide them. pauses(...) -> [(start, end, word before, word after)]"""
import sys
import numpy as np
from lib import *
import mix


def pauses(video, words, need=.10, drop=22):
    W = load(words)["words"]; y, r = mix.clean(mix.decode(video), dict(denoise=.95, room=.0), [(w["s"], w["e"]) for w in W]); h = 480; e = 20 * np.log10(np.sqrt((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-9); e = np.convolve(e, np.ones(3) / 3, "same"); q = e < np.percentile(e, 90) - drop; R = []; i = 0
    while i < len(q):
        j = i
        while j < len(q) and q[j]: j += 1
        if (j - i) / 100 >= need: m = (i + j) / 200; b = [w for w in W if (w["s"] + w["e"]) / 2 < m]; a = [w for w in W if (w["s"] + w["e"]) / 2 >= m]; R.append((i / 100, j / 100, " ".join(w["w"].strip() for w in b[-2:]), " ".join(w["w"].strip() for w in a[:2])))
        i = max(j, i + 1)
    return R


if __name__ == "__main__":
    for a, b, p, n in pauses(sys.argv[1], sys.argv[2]): print(f"{a:7.2f} - {b:7.2f}  {b-a:.2f} s   {p} | {n}")

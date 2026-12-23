"""Original music beds (own composition, no samples). compose(seconds, mood, bpm, sections=[[time, energy 0-3], ...]) -> stereo float array at 48 kHz.

Moods: tech (bright plucks), warm (electric piano, lo-fi beat), drive (steady kick and bass), calm (pads and piano), dark (low pulse).
"""
import numpy as np
from sfx import SR, T, bp, hp, lp, make, _space
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
MOOD = dict(tech=dict(bpm=112, root=57, prog=[[0, 7, 16, 19], [-4, 3, 12, 19], [3, 10, 19, 22], [-2, 5, 14, 17]], arp=1, swing=.0), warm=dict(bpm=92, root=53, prog=[[0, 7, 11, 16], [-3, 4, 7, 12], [2, 9, 12, 17], [-5, 5, 9, 14]], arp=.45, swing=.12), drive=dict(bpm=120, root=52, prog=[[0, 7, 12, 15], [-4, 3, 8, 12], [3, 10, 15, 19], [-2, 5, 10, 14]], arp=.8, swing=.0), calm=dict(bpm=80, root=55, prog=[[0, 7, 11, 14], [-3, 4, 9, 12], [-5, 2, 7, 11], [-7, 0, 5, 9]], arp=.3, swing=.0), dark=dict(bpm=100, root=45, prog=[[0, 7, 12, 15], [0, 8, 12, 15], [-2, 5, 10, 14], [-4, 3, 8, 12]], arp=.4, swing=.0))


def ep(m, d, r):  # electric piano: soft FM
    t = T(d); f = hz(m); return np.sin(2 * np.pi * f * t + (1.1 * np.exp(-t / .28) + .18) * np.sin(2 * np.pi * f * t) + .25 * np.exp(-t / .05) * np.sin(2 * np.pi * 7 * f * t)) * np.exp(-t / (d * .42)) * np.minimum(1, t / .004) * np.minimum(1, (d - t) / .03)
def pluck(m, d=.34):
    t = T(d); f = hz(m); return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (9 + 7 * k)) / k for k in range(1, 8)) * np.minimum(1, t / .002)
def pad(ms, d, r, hi=1500):
    t = T(d); x = np.zeros((len(t), 2))
    for m in ms:
        for c in (0, 1):
            for det in (-.07, .06): f = hz(m + det); x[:, c] += sum(np.sin(2 * np.pi * f * k * t + r.uniform(0, 6)) / k for k in range(1, 6))
    return np.stack([lp(x[:, c], hi) for c in (0, 1)], 1) * (np.minimum(1, t / .35) * np.minimum(1, (d - t) / .35))[:, None] / len(ms) / 3
def sub(m, d):
    t = T(d); f = hz(m); return np.tanh(1.5 * (np.sin(2 * np.pi * f * t) + .28 * np.sin(4 * np.pi * f * t))) * np.minimum(1, t / .006) * np.exp(-t / (d * .8)) * np.minimum(1, (d - t) / .02)
def kick():
    t = T(.3); return np.tanh(1.6 * np.sin(2 * np.pi * (46 * t + 4.6 * (1 - np.exp(-t * 34)))) * np.exp(-t * 12))
def clap(r):
    n = T(.2); x = bp(r.standard_normal(len(n)), 900, 5200); return x * (np.exp(-n / .05) + .7 * (n > .011) * np.exp(-np.maximum(0, n - .011) / .02))
def hat(r, d=.045): t = T(d * 3); return hp(r.standard_normal(len(t)), 7500) * np.exp(-t / d)


def compose(seconds, mood="tech", bpm=None, sections=None, seed=1, key=0, anchors=None):
    """anchors: moments where the bar grid starts again, so that a new part lands exactly on a cut."""
    M = MOOD[mood]; bpm = bpm or M["bpm"]; b = 60 / bpm; r = np.random.default_rng(seed); n = int((seconds + 2) * SR); S = {k: np.zeros((n, 2)) for k in ("pad", "keys", "arp", "bass", "drum")}; sec = sorted(sections or [[0, 1], [seconds * .2, 2]])
    en = lambda t: [e for a, e in sec if a <= t + 1e-6][-1] if sec[0][0] <= t + 1e-6 else sec[0][1]
    lim = [seconds]
    def put(s, x, t, g=1, p=0.):
        if s != "pad" and t >= lim[0] - .02: return  # a new part cuts the old one off
        a = int(t * SR); x = x if x.ndim == 2 else np.stack([x * np.sqrt((1 - p) / 2), x * np.sqrt((1 + p) / 2)], 1) * 1.414; m = min(len(x), n - a)
        if m > 0 and a >= 0: S[s][a:a + m] += g * x[:m]
    K, H = kick(), [hat(r), hat(r, .03), hat(r, .11)]; C = clap(r); root = M["root"] + key; bars = int(np.ceil(seconds / (4 * b))) + 1
    A = sorted(set([0.] + [float(x) for x in anchors or []])) + [seconds]; grid = [(i, x + k * 4 * b, y) for x, y in zip(A, A[1:]) for i, k in enumerate(range(int(np.ceil((y - x) / (4 * b) - .02))))]
    for bar, t0, stop in grid:
        e = en(t0); ch = [root + c for c in M["prog"][bar % 4]]
        if e <= 0: continue
        lim[0] = stop
        put("pad", pad(ch, 4 * b + .35, r, 900 + 450 * e), t0, .5)
        if e >= 1:
            for k, bt in enumerate((0, 1.5, 2.5) if mood in ("warm", "calm") else (0, 1.75, 2.5)):
                for i, m in enumerate(ch[1:]): put("keys", ep(m + 12, b * 1.7, r), t0 + bt * b + i * .008, .2 * (1 if k == 0 else .7), (-.25, 0, .25)[i % 3])
        if e >= 1 and M["arp"]:
            for s in range(16):
                if r.random() < M["arp"] * (.45 + .22 * e): put("arp", pluck(ch[(s * 3 + bar) % 4] + 24), t0 + (s + (M["swing"] if s % 2 else 0)) * b / 4, .11 * v_(s, r), .55 * np.sin(s * 1.3))
        if e >= 2:
            for bt, d in ((0, 1.4), (1.5, .45), (2, 1.2), (3.5, .45)): put("bass", sub(ch[0] - 12 if ch[0] > 47 else ch[0], d * b), t0 + bt * b, .42)
            for bt in ((0, 1, 2, 3) if mood == "drive" else (0, 1.75, 2) if mood == "warm" else (0, 2, 2.75)): put("drum", K, t0 + bt * b, .62)
            for bt in (1, 3): put("drum", C, t0 + bt * b, .17)
            for s in range(8 if e < 3 else 16): st = b / 2 if e < 3 else b / 4; put("drum", H[int(r.integers(2))], t0 + s * st + (M["swing"] * b / 4 if s % 2 else 0), .07 * v_(s, r), .3)
        elif e == 1 and mood != "calm":
            for s in range(4): put("drum", H[1], t0 + (s + .5) * b, .045, .3)
    for a, e in sec[1:]:  # small lift into a stronger section
        if e >= 2: y, p = make("reverse", seed); put("drum", y * .1, a - p / SR)
    env = np.ones(n); kt = np.abs(S["drum"]).max(1); g = 1 - .35 * np.minimum(1, lp(kt, 14) * 4); mix = _space(S["pad"], .9, .22) [:n] * .8 + _space(S["keys"], .8, .2)[:n] + _space(S["arp"], .7, .28)[:n]
    mix = mix * g[:, None] + S["bass"] * g[:, None] * .9 + S["drum"]; mix = np.stack([hp(mix[:, c], 32) for c in (0, 1)], 1); mix = np.tanh(mix / (np.percentile(np.abs(mix), 99.8) + 1e-9) * .8)
    return mix[:int(seconds * SR)].astype(np.float32) * env[:int(seconds * SR), None].astype(np.float32), b


def v_(s, r): return (1 if s % 4 == 0 else .72) * r.uniform(.85, 1.1)


if __name__ == "__main__":
    import sys, soundfile as sf
    for m in MOOD:
        y, b = compose(14, m, sections=[[0, 1], [4, 2], [10, 3]]); sf.write(f"{sys.argv[1]}/music_{m}.wav", y * .5, SR); P = np.abs(np.fft.rfft(y[:, 0])) ** 2; f = np.fft.rfftfreq(len(y), 1 / SR); q = lambda a, z: round(10 * np.log10(P[(f >= a) & (f < z)].sum() / P.sum()), 1); print(m, "beat", round(b, 3), "low/mid/high dB", q(20, 200), q(200, 2500), q(2500, 20000), "peak", round(float(np.abs(y).max()), 2))

"""Original sound effects, synthesised (no samples, no licences). make(kind, seed, **params) -> (stereo float32 at 48 kHz, index of the peak).

Shapes follow what was measured in the references: movement sounds rise 60-200 ms and peak on the event, clicks and pops start on it, impacts have a 160-250 ms body.
Listen: python sfx.py out_dir     writes one wav per kind.
"""
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt
SR = 48000
T = lambda d: np.arange(int(d * SR)) / SR
bp = lambda x, lo, hi, o=2: sosfiltfilt(butter(o, [lo, min(hi, 23000)], "band", fs=SR, output="sos"), x)
lp = lambda x, f, o=2: sosfilt(butter(o, f, fs=SR, output="sos"), x)
hp = lambda x, f, o=2: sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
sweep = lambda f0, f1, t, tau: np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / tau)) / SR)


def _air(d, f, w, env, r):
    """Noise whose band centre follows f(t) (Hz) with width w (octaves)."""
    t = T(d); n = r.standard_normal(len(t)); out = np.zeros(len(t)); c = np.log2(f(t))
    for b in np.arange(6.5, 14.1, .5): out += bp(n, 2 ** (b - .3), 2 ** (b + .3), 1) * np.exp(-.5 * ((b - c) / w) ** 2)
    return out * env(t)


def _space(x, d=.32, wet=.16, r=None):
    n = int(d * SR); t = np.arange(n) / SR; ir = np.stack([(r or np.random.default_rng(3)).standard_normal(n) * np.exp(-t / (d / 5)) for _ in range(2)], 1); ir[:int(.006 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum(0)); x = x if x.ndim == 2 else np.stack([x, x], 1); y = np.zeros((len(x) + n - 1, 2)); y[:len(x)] = x
    for c in (0, 1): y[:, c] += wet * hp(fftconvolve(x[:, c], ir[:, c]), 180)
    return y


def _pan(x, a, b):
    p = np.linspace(a, b, len(x)); return np.stack([x * np.sqrt((1 - p) / 2), x * np.sqrt((1 + p) / 2)], 1) * 1.414


def make(kind, seed=0, **q):
    r = np.random.default_rng(seed * 7919 + 11); v = lambda a, b: float(r.uniform(a, b)); g = q.get
    if kind in ("whoosh", "swish", "whoosh_low"):
        d, lo, hi = dict(whoosh=(.5, 380, 4200), swish=(.24, 1500, 8500), whoosh_low=(.62, 150, 1500))[kind]; d = g("dur", d); pk = g("peak", .58) * d; k = v(.92, 1.08)
        env = lambda t: np.where(t < pk, (t / pk) ** 2.2, np.exp(-(t - pk) / (d * .12))) * np.minimum(1, (d - t) / .02)
        x = _air(d, lambda t: k * lo * (hi / lo) ** np.exp(-((t - pk) / (d * .33)) ** 2), .85, env, r); s = 1 if g("dir", "right") == "right" else -1; y = _space(_pan(x, -.65 * s, .65 * s), .28, .12, r)
        return y, int(pk * SR)
    if kind == "pop":
        t = T(.13); f = 520 * v(.85, 1.2) * g("pitch", 1); x = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * (1 - np.exp(-t / .016)))) / SR) * np.exp(-t / .021) * np.minimum(1, t / .0015); return _space(x + .12 * bp(r.standard_normal(len(t)), 1500, 6000) * np.exp(-t / .004), .16, .1, r), int(.006 * SR)
    if kind in ("click", "tick"):
        t = T(.06); a = 1 if kind == "click" else .6; x = bp(r.standard_normal(len(t)), 2200, 9000) * np.exp(-t / (.0035 * a + .001)) + .5 * np.sin(2 * np.pi * v(2300, 2900) * t) * np.exp(-t / (.006 * a)) + (.35 * np.sin(2 * np.pi * 420 * t) * np.exp(-t / .01) if kind == "click" else 0); return _space(x, .1, .07, r), int(.001 * SR)
    if kind == "thud":
        t = T(.32); x = sweep(150 * v(.9, 1.1), 58, t, .03) * np.exp(-t / .075) * np.minimum(1, t / .003) + .25 * lp(r.standard_normal(len(t)), 700) * np.exp(-t / .018); return _space(np.tanh(1.3 * x), .2, .06, r), int(.018 * SR)
    if kind in ("impact", "boom"):
        L = 1.5 if kind == "impact" else 2.2; t = T(L); x = sweep(120, 41 if kind == "impact" else 34, t, .06) * np.exp(-t / (L * .2)) * np.minimum(1, t / .004) + .5 * lp(r.standard_normal(len(t)), 420) * np.exp(-t / .07) + .22 * bp(r.standard_normal(len(t)), 900, 5200) * np.exp(-t / .02); return _space(np.tanh(1.7 * x), .9, .2, r), int(.03 * SR)
    if kind == "riser":
        d = g("dur", 1.0); e = lambda t: (t / d) ** 2.4 * np.minimum(1, (d - t) / .012); x = _air(d, lambda t: 350 * (9000 / 350) ** (t / d), .7, e, r); t = T(d); x = x / (np.abs(x).max() + 1e-9) + .18 * np.sin(2 * np.pi * np.cumsum(170 * 4 ** (t / d)) / SR) * e(t); return _space(_pan(x, -.2, .2), .2, .1, r), int((d - .012) * SR)
    if kind == "shimmer":
        d = g("dur", 1.1); t = T(d); y = np.zeros((len(t), 2)); root = g("root", 1318.5)
        for i in range(11): a = int(v(0, .16) * SR); f = root * r.choice([1, 1.25, 1.5, 2, 2.5, 3]) * v(.998, 1.002); u = t[:len(t) - a]; w = np.sin(2 * np.pi * f * u) * np.exp(-u / v(.16, .4)) * np.minimum(1, u / .004) / (1 + i * .25); p = v(-.8, .8); y[a:, 0] += w * np.sqrt((1 - p) / 2); y[a:, 1] += w * np.sqrt((1 + p) / 2)
        return _space(y, .7, .25, r), int(.1 * SR)
    if kind == "ding":
        t = T(1.1); f = g("freq", 1174.7); x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / dd) for m, a, dd in ((1, 1, .34), (2.01, .35, .18), (3.03, .16, .08))) * np.minimum(1, t / .002); return _space(x, .5, .16, r), int(.006 * SR)
    if kind == "typing":
        n = g("n", 10); cps = g("cps", 18); y = np.zeros((int((n / cps + .2) * SR), 2))
        for i in range(n): c, _ = make("tick" if r.random() < .7 else "click", int(r.integers(1e6))); a = int((i / cps + v(0, .012)) * SR); y[a:a + len(c)] += (c * v(.5, 1))[:len(y) - a]
        return y, 0
    if kind == "subdrop":
        t = T(1.3); return _space(np.tanh(1.4 * sweep(95, 30, t, .35)) * np.exp(-t / .45) * np.minimum(1, t / .01), .2, .03, r), int(.05 * SR)
    if kind == "reverse": y, _ = make("impact", seed); y = (hp(y[:int(.9 * SR), 0], 140)[::-1] * np.linspace(0, 1, int(.9 * SR)) ** 1.5); return _space(y, .2, .1, r), len(y) - 1
    if kind == "paper":
        t = T(.34); m = np.interp(t, np.linspace(0, .34, 24), r.uniform(.15, 1, 24)); return _space(bp(r.standard_normal(len(t)), 1700, 9500) * m * np.sin(np.pi * t / .34) ** .7, .14, .08, r), int(.12 * SR)
    if kind == "shutter":
        y = np.zeros((int(.22 * SR), 2)); [y.__setitem__(slice(a, a + len(c)), y[a:a + len(c)] + c[:len(y) - a] * w) for (c, _), a, w in ((make("click", seed), 0, 1), (make("click", seed + 1), int(.07 * SR), .7))]; return y, 60
    if kind == "glitch":
        t = T(.14); x = np.sign(np.sin(2 * np.pi * np.repeat(r.uniform(300, 3800, 9), len(t) // 9 + 1)[:len(t)] * t)) * .5 + r.standard_normal(len(t)) * .3; return _space(hp(x, 300) * np.exp(-t / .07) * np.minimum(1, t / .001), .12, .1, r), int(.003 * SR)
    raise ValueError(f"unknown sound '{kind}', available: {KINDS}")


KINDS = "whoosh swish whoosh_low pop click tick thud impact boom riser shimmer ding typing subdrop reverse paper shutter glitch".split()
# Level of the loudest 60 ms relative to the speech level (dB). Chosen so that effects stay under the voice; adjust per event with "gain".
LEVEL = dict(whoosh=-9, swish=-13, whoosh_low=-7, pop=-11, click=-15, tick=-19, thud=-5, impact=-1, boom=1, riser=-12, shimmer=-16, ding=-14, typing=-19, subdrop=-3, reverse=-10, paper=-15, shutter=-13, glitch=-15)
LAG = {"whoosh": .028, "whoosh_low": .028, "swish": .02}  # in the references a whoosh peaks 10-43 ms after the picture event, not on it
ALIGN_START = {"pop", "click", "tick", "typing", "paper", "shutter", "ding", "shimmer", "glitch", "subdrop"}


def level(kind, y):
    n = int(.06 * SR); e = np.convolve((y ** 2).mean(1), np.ones(n) / n, "same").max(); return y * 10 ** ((LEVEL[kind] - 10 * np.log10(e + 1e-12)) / 20)


if __name__ == "__main__":
    import sys, os, soundfile as sf
    os.makedirs(sys.argv[1], exist_ok=True)
    for k in KINDS: y, p = make(k, 1); y = level(k, y) * 10 ** (-20 / 20); sf.write(f"{sys.argv[1]}/{k}.wav", y, SR); e = (y ** 2).mean(1); s = np.abs(np.fft.rfft(y[:, 0])); f = np.fft.rfftfreq(len(y), 1 / SR); print(f"{k:11s} {len(y)/SR:.2f}s peak@{p/SR*1000:.0f}ms measured {np.convolve(e, np.ones(240)/240,'same').argmax()/SR*1000:.0f}ms centre {int((s*s*f).sum()/(s*s).sum())}Hz peak {20*np.log10(np.abs(y).max()):.1f} dB")

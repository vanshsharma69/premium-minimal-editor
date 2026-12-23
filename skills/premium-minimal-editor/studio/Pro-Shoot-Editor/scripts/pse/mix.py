"""Sound: clean and assemble the voice, place effects on visual events, add music with ducking, master to -14 LUFS.

build(project_dir, timeline) -> final wav in the cache + audio_report.json (stems are kept as wav for editing).
Timeline audio: {voice:{lufs, denoise, room, eq}, sfx:[{id, kind, at, gain, seed, params, on}], music:{mood|file, bpm, seed, sections, under, duck, automation, offset}, master:{lufs, tp}}
"""
import hashlib
import subprocess
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, sosfiltfilt, resample_poly
from lib import *
import kit
import music as MU
import sfx as FX
SR = 48000
db = lambda x: 10 ** (x / 20)
LU = pyln.Meter(SR)


def decode(p, ss=None, t=None):
    a = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", str(p)] + (["-t", str(t)] if t else []) + ["-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]; return np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def lufs(x):
    if len(x) < SR: x = np.pad(x, ((0, SR - len(x)), (0, 0)))
    return LU.integrated_loudness(x.astype(np.float64))


def ff(x, chain):
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-af", chain, "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-"], input=x.astype(np.float32).tobytes(), capture_output=True); 
    if p.returncode: raise RuntimeError(p.stderr.decode()[-600:])
    return np.frombuffer(p.stdout, np.float32).reshape(-1, x.shape[1]).copy()


def clean(x, v, speech):
    """Voice chain: rumble filter, noise reduction learned from pauses, room tail reduction, tone, de-ess, compression."""
    key = hashlib.sha1(x.tobytes() + json.dumps(v, sort_keys=True).encode() + b"4").hexdigest()[:16]; C = CACHE / "voice"; C.mkdir(parents=True, exist_ok=True)
    if (C / f"{key}.npy").exists(): return np.load(C / f"{key}.npy"), load(C / f"{key}.json")  # same sound and settings: reuse
    y, r = _clean(x, v); np.save(C / f"{key}.npy", y); dump(C / f"{key}.json", r); return y, r


def hiss(y):
    """Energy of the s-sounds (5-10 kHz) against the body of the voice (200-3000 Hz), dB. The 19 references: median -16.7, highest -9.0."""
    y = y.mean(1) if y.ndim > 1 else y; X = np.abs(np.fft.rfft(y[:len(y) // 4800 * 4800].reshape(-1, 4800) * np.hanning(4800), axis=1)) ** 2; q = np.fft.rfftfreq(4800, 1 / SR); return float(10 * np.log10((X[:, (q >= 5000) & (q < 10000)].sum() + 1e-12) / (X[:, (q >= 200) & (q < 3000)].sum() + 1e-12)))


def deess(y, target):
    """Turns down only the loud s-sounds, just as far as needed to reach `target`; the rest of the voice stays as it is."""
    h0 = h = hiss(y); b = sosfiltfilt(butter(4, [4800, 11500], "band", fs=SR, output="sos"), y).astype(np.float32); e = np.sqrt(uniform_filter1d(b ** 2, int(.008 * SR)) + 1e-12); r = np.percentile(e, 99); L = 0; z = y
    while h > target and L < 20: L += 1; g = np.minimum(1, r * db(-L) / e) ** .85; z = y - b * (1 - uniform_filter1d(g, int(.004 * SR))).astype(np.float32); h = hiss(z)
    return z, h0, h


def clicks(x):
    """Real clicks: one or two samples that jump far more than the sound around them. Loud s-sounds have many big steps in a row and do not count."""
    d = np.abs(np.diff(x)); c = np.concatenate([[0], np.cumsum(d)]); n = 64; i = np.where(d > .08)[0]; i = i[(i > n + 4) & (i < len(d) - n - 5)]; A = (c[i - 3] - c[i - 3 - n]) / n; B = (c[i + 4 + n] - c[i + 4]) / n; return [round(int(k) / SR, 3) for k in i[d[i] > 9 * np.maximum(A, B)]]


def _clean(x, v):
    import noisereduce as nr
    m = x.mean(1).astype(np.float32); m = sosfiltfilt(butter(3, v.get("hpf", 85), "high", fs=SR, output="sos"), m).astype(np.float32)
    h = int(.05 * SR); lv = np.sqrt((m[:len(m) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-9; quiet = np.argsort(lv[2:-2])[:max(12, len(lv) // 16)] + 2  # the quietest 6 % is real room noise; word times are too rough for this
    noise = np.concatenate([m[i * h:(i + 1) * h] for i in np.sort(quiet)]); FL = lambda x: 20 * np.log10(np.percentile(np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-9, [6, 85])); f0 = FL(m); k = v.get("denoise", .8)
    if k: m = nr.reduce_noise(y=m, sr=SR, y_noise=noise, stationary=True, prop_decrease=k, n_fft=2048, freq_mask_smooth_hz=400, time_mask_smooth_ms=60, n_std_thresh_stationary=1.3).astype(np.float32)
    if v.get("room", .5):  # downward expander: pulls the tail between words down, never cuts words
        e = np.sqrt(uniform_filter1d(m ** 2, int(.02 * SR)) + 1e-12); e = maximum_filter1d(e, int(.05 * SR)); r = np.percentile(e, 80); g = np.clip((e / (r * .22)), 0, 1) ** (v.get("room", .5)); m = m * uniform_filter1d(g, int(.03 * SR)).astype(np.float32)
    eq = v.get("eq") or "equalizer=f=220:t=q:w=1:g=-2.5,equalizer=f=430:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1:g=2"
    y = ff(m[:, None] * db(-20 - lufs(np.stack([m, m], 1))), f"{eq},acompressor=threshold=-23dB:ratio=2.6:attack=8:release=140:makeup=1.5:knee=5,acompressor=threshold=-14dB:ratio=4:attack=2:release=70:knee=3")[:, 0]
    y, h0, h1 = deess(y[:len(m)], v.get("hiss", -11.)); f1 = FL(y); return y[:len(m)], dict(speech_above_noise_before_db=round(float(f0[1] - f0[0]), 1), speech_above_noise_after_db=round(float(f1[1] - f1[0]), 1), hiss_before_db=round(h0, 1), hiss_after_db=round(h1, 1))


def voice(P, tl, rep):
    v = tl["audio"].get("voice", {}); N = int(tl["project"]["duration"] * SR); y = np.zeros(N, np.float32); act = np.zeros(N, bool); cache = {}
    for c in tl["video"]:
        s = tl["sources"][c["source"]]
        if c.get("mute") or c.get("still") or s.get("kind") == "image" or s.get("mute"): continue
        if c["source"] not in cache:
            f = Path(s["file"]); f = f if f.is_absolute() else P / f; w = load(P / s["words"])["words"] if s.get("words") else []; cache[c["source"]] = (clean(decode(f), v, [(q["s"], q["e"]) for q in w]), w)
        (x, r), w = cache[c["source"]]; rep["voice_cleaning"] = r; a0, a1, at = c["in"], c["out"], c["at"]; pre = min(.02, a0); seg = x[int((a0 - pre) * SR):int((a1 + .03) * SR)].copy(); sp = c.get("speed", 1)
        if abs(sp - 1) > 1e-3: seg = ff(seg[:, None], f"atempo={sp}")[:, 0]
        n = int(.012 * SR); seg[:n] *= np.linspace(0, 1, n); seg[-n:] *= np.linspace(1, 0, n); i = int((at - pre) * SR); j = max(0, -i); seg = seg[j:]; i = max(i, 0); m = min(len(seg), N - i); y[i:i + m] += seg[:m]
        for q in w:
            if a0 - .01 <= q["s"] < a1: act[int(max(0, at + (q["s"] - a0) / sp) * SR):int((at + (min(q["e"], a1) - a0) / sp) * SR)] = True
    return np.stack([y, y], 1), act


def space(y, tl):
    """audio.voice.fx: [{from, to, type: reverb|phone, amount}] on the edited timeline. Used for one heavy line (reverb) or a quoted voice (phone)."""
    for e in tl["audio"].get("voice", {}).get("fx", []):
        a, b = int(e["from"] * SR), min(int(e["to"] * SR), len(y)); x = np.zeros(len(y), np.float32); f = int(.03 * SR); g = np.ones(b - a, np.float32); g[:f] = np.linspace(0, 1, f); g[-f:] = np.linspace(1, 0, f); x[a:b] = y[a:b, 0] * g; k = e.get("amount", .5)
        if e.get("type", "reverb") == "phone": w = sosfiltfilt(butter(2, [420, 3200], "band", fs=SR, output="sos"), x).astype(np.float32); y = y + (np.tanh(w * 3) / 2.2 - x)[:, None] * k; continue
        r = np.random.default_rng(5); n = int(e.get("tail", 1.6) * SR); t = np.arange(n) / SR; ir = r.standard_normal((n, 2)).astype(np.float32) * np.exp(-t * 6.9 / e.get("tail", 1.6))[:, None]; ir[:int(.018 * SR)] = 0; ir = sosfiltfilt(butter(2, [260, 5200], "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)).max()
        y = y + np.stack([fftconvolve(x, ir[:, c])[:len(y)] for c in (0, 1)], 1).astype(np.float32) * k * .9
    return y


def place(N, tl, rep, act=None):
    y = np.zeros((N, 2), np.float32); rows = []
    for i, e in enumerate(tl["audio"].get("sfx", [])):
        if e.get("off"): continue
        if e["kind"].startswith("kit:"): x, pk = kit.sound(e["kind"][4:], e.get("rate", 1.)); x = x * db(e.get("gain", kit.level(e["kind"][4:], e["at"], act)) + 13)  # +13 undoes the -16+3 that build() gives our own sounds: the pack is already made for a voice at -16 LUFS
        else: x, pk = FX.make(e["kind"], e.get("seed", i + 1), **e.get("params", {})); x = FX.level(e["kind"], x) * db(e.get("gain", 0))
        al = e.get("align") or ("start" if e["kind"] in FX.ALIGN_START else "peak"); a = int((e["at"] + (FX.LAG.get(e["kind"], 0) if al == "peak" else 0)) * SR) - (pk if al == "peak" else 0); lead = int(.0 * SR); a -= lead; o = max(0, -a); x = x[o:]; a = max(0, a); m = min(len(x), N - a)
        if m > 0: y[a:a + m] += x[:m]; rows.append(dict(id=e.get("id", f"sfx{i}"), kind=e["kind"], event=e["at"], starts=round(a / SR, 3), peaks=round(min(e["at"], a / SR + pk / SR), 3)))
    rep["sfx"] = rows; return y


def env_follow(act, look=.12, rel=.45):
    """1 while speech is (about to be) heard, smooth fall afterwards."""
    s = act[::480].astype(np.float32); s = maximum_filter1d(np.concatenate([s[int(look * 100):], np.zeros(int(look * 100), np.float32)]), 25); o = np.zeros_like(s); g = 0.
    for i, x in enumerate(s): g += (x - g) * (.22 if x > g else 1 - np.exp(-1 / (rel * 100 / 2.2))); o[i] = g
    return np.interp(np.arange(len(act)), np.arange(len(o)) * 480, o)


def build(P, tl, tag="final"):
    P = Path(P); A = tl["audio"]; N = int(tl["project"]["duration"] * SR); W = work(tl["project"]["id"]) / "audio"; W.mkdir(exist_ok=True); rep = {}; V, act = voice(P, tl, rep); V = space(V, tl); base = A.get("voice", {}).get("lufs", -16.); has = act.any()
    if has: V *= db(base - lufs(V))
    F = place(N, tl, rep, act) * db(base) * db(3); m = A.get("music") or {}; M = np.zeros((N, 2), np.float32)
    if m.get("mood") or m.get("file"):
        if m.get("file"):
            f = Path(m["file"]); f = f if f.is_absolute() else ROOT / f; x = decode(f, m.get("offset", 0), tl["project"]["duration"] + 1); b = None
        else: x, b = MU.compose(tl["project"]["duration"] + .5, m["mood"], m.get("bpm"), m.get("sections"), m.get("seed", 1), m.get("key", 0), m.get("anchors")); rep["beat_seconds"] = b
        k = min(N, len(x)); M[:k] = x[:k]; under, duck = m.get("under", 9), m.get("duck", 8); M *= db(base - under - lufs(M)); g = env_follow(act) if has else np.zeros(N); G = -duck * g
        au = m.get("automation") or []; G += np.interp(np.arange(N) / SR, [q["t"] for q in au], [q["db"] for q in au]) if au else 0; M *= db(G)[:, None].astype(np.float32); fi, fo = int(m.get("fade_in", .02) * SR), int(m.get("fade_out", .8) * SR); M[:fi] *= np.linspace(0, 1, fi)[:, None]; M[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
        s = butter(1, [900, 4200], "band", fs=SR, output="sos"); M -= (.3 * g[:, None] * sosfiltfilt(s, M, axis=0)).astype(np.float32)  # small window for speech
    X = V + F + M
    for n, q in (("voice", V), ("sfx", F), ("music", M)): sf.write(W / f"{n}.wav", np.clip(q, -1, 1), SR, subtype="PCM_24")
    t = A.get("master", {}); L, tp = t.get("lufs", -14.), t.get("tp", -1.5); X *= db(L - lufs(X)); Y = ff(X, f"alimiter=limit={db(tp - .3):.4f}:attack=3:release=60:level=false:asc=1"); Y = Y[:N] * db(np.clip(L - lufs(Y[:N]), -2, 2)); Y = ff(Y, f"aresample=192000,alimiter=limit={db(tp):.4f}:attack=1:release=40:level=false,aresample=48000")[:N]; Y = np.pad(Y, ((0, N - len(Y)), (0, 0)))
    n = int(.01 * SR); Y[-n:] *= np.linspace(1, 0, n)[:, None]; o = W / f"{tag}.wav"; sf.write(o, Y, SR, subtype="PCM_24"); up = resample_poly(Y, 4, 1, axis=0); r = lambda x: round(float(x), 1); sp = act if has else np.ones(N, bool); lv = lambda x, k: r(20 * np.log10(np.sqrt((x[k] ** 2).mean()) + 1e-9))
    rep.update(lufs=r(lufs(Y)), true_peak_db=r(20 * np.log10(np.abs(up).max() + 1e-9)), clipped_samples=int((np.abs(Y) >= .999).sum()), voice_level_db=lv(V, sp), music_under_voice_db=r(lv(V, sp) - lv(M, sp)) if M.any() else None, sfx_events=len(rep["sfx"]), speech_share=r(100 * act.mean())); dump(W / f"{tag}_report.json", rep); return o, rep

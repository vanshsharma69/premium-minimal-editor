"""Full-length audio analysis of each reference: loudness, music, tempo, dialogue balance and sound-event candidates.

Usage: python audio_events.py [REF ...] [--force]
Writes <cache>/<REF>/audio.json. Sound categories are guesses from measured shape (attack, decay, spectrum, pitch slope), never file names.
"""
import argparse, subprocess, time, warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from common import cache_dir, done, dump, load, mark, refs
warnings.filterwarnings("ignore")
SR = 44100
HOP = 441  # 10 ms


def dec(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def ebur(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    t = e[e.rfind("Summary:"):]
    g = lambda k: float(t.split(k)[1].split()[0])
    return dict(integrated_lufs=g("I:"), loudness_range=g("LRA:"), true_peak_dbtp=g("Peak:"))


def classify(f):
    """Rules on: band energy shares, attack, decay, centroid slope, tonality, duration."""
    lo, mid, hi, d, atk, sl, ton = f["low_share"], f["mid_share"], f["high_share"], f["duration"], f["attack"], f["centroid_slope"], f["tonality"]
    if lo > .55 and atk < .06:
        return ("sub impact / bass hit" if d > .35 else "thud / low hit"), .6
    if d > .5 and atk > .3 and sl > 0:
        return "riser / build-up", .55
    if d > .5 and sl < -.4 and atk < .15:
        return "downlifter / long tail", .45
    if .12 <= d <= .9 and atk >= .05 and ton < .35 and hi > .2:
        return "whoosh / swish", .6
    if d < .09 and hi > .45:
        return "click / tick", .6
    if ton > .5 and d >= .25:
        return "ding / bell / notification", .5
    if d < .2 and ton > .35:
        return "pop / blip", .55
    if d < .2:
        return "snap / shutter / paper", .4
    return "texture / mixed", .3


def work(r):
    import librosa
    from scipy.ndimage import median_filter, uniform_filter1d
    x = dec(r["path"])
    m = x.mean(1)
    n_fft = 2048
    S = np.abs(librosa.stft(m, n_fft=n_fft, hop_length=HOP))
    f = librosa.fft_frequencies(sr=SR, n_fft=n_fft)
    T = S.shape[1]
    P = S ** 2
    band = lambda a, b: P[(f >= a) & (f < b)].sum(0) + 1e-9
    b_lo, b_mid, b_hi, b_air = band(20, 150), band(150, 4000), band(4000, 10000), band(10000, 18000)
    tot = b_lo + b_mid + b_hi + b_air
    rms = 10 * np.log10(tot / (n_fft ** 2 / 8) + 1e-10)
    w = load(cache_dir(r["id"]) / "words.json")["words"] if (cache_dir(r["id"]) / "words.json").exists() else []
    speech = np.zeros(T, bool)
    for q in w:
        speech[int(q["s"] * 100):int(q["e"] * 100) + 1] = True
    # local median per band = steady speech/music bed; events stand out above it
    logb = np.log(np.stack([band(20, 90), band(90, 200), band(200, 800), band(800, 2500), band(2500, 5000), band(5000, 9000), band(9000, 16000)]))
    base = np.stack([median_filter(l, 121) for l in logb])
    exc = np.clip(logb - base, 0, None)
    # speech lives in 200-5000 Hz, so weight the outer bands during speech
    wsp = np.array([1.2, .8, .2, .15, .25, .8, 1.2])[:, None]
    wno = np.array([1, 1, .8, .8, 1, 1, 1])[:, None]
    nov = np.where(speech, (exc * wsp).sum(0), (exc * wno).sum(0) * .7)
    nov = uniform_filter1d(nov, 3)
    pk = librosa.util.peak_pick(nov, pre_max=9, post_max=9, pre_avg=40, post_avg=40, delta=1.1, wait=11)
    cent = (f[:, None] * P).sum(0) / P.sum(0)
    ev = []
    for p in pk:
        h = nov[p] * .35
        a = p
        while a > 0 and nov[a - 1] > h and p - a < 120: a -= 1
        b = p
        while b < T - 1 and nov[b + 1] > h and b - p < 150: b += 1
        if b - a < 3: continue
        seg = P[:, a:b + 1]
        bg = np.exp(base[:, p])
        s = seg.sum(1)
        sh = lambda lo_, hi_: float(s[(f >= lo_) & (f < hi_)].sum() / s.sum())
        gm = np.exp(np.log(s[4:] + 1e-9).mean()) / (s[4:].mean() + 1e-9)
        c = cent[a:b + 1]
        sl = float((np.log2(c[-1]) - np.log2(c[0])) / max(.05, (b - a) / 100))
        i0, i1 = a * HOP, min(len(x), (b + 1) * HOP)
        L, R = np.sqrt((x[i0:i1] ** 2).mean(0) + 1e-12)
        side, md = np.sqrt((((x[i0:i1, 0] - x[i0:i1, 1]) / 2) ** 2).mean()), np.sqrt((m[i0:i1] ** 2).mean() + 1e-12)
        e = dict(t=round(a / 100, 2), peak=round(p / 100, 2), end=round(b / 100, 2), duration=round((b - a) / 100, 2), attack=round((p - a) / 100, 2), decay=round((b - p) / 100, 2),
                 strength=round(float(nov[p]), 2), level_db=round(float(rms[a:b + 1].max()), 1), low_share=round(sh(20, 150), 2), mid_share=round(sh(150, 4000), 2), high_share=round(sh(4000, 18000), 2),
                 centroid_hz=int(c.mean()), centroid_slope=round(sl, 2), tonality=round(float(1 - gm ** .25), 2), pan=round(float((R - L) / (R + L)), 2), stereo_width=round(float(side / md), 2), over_speech=bool(speech[a:b + 1].mean() > .5))
        e["category"], e["confidence"] = classify(e)
        if e["over_speech"]: e["confidence"] = round(e["confidence"] - .15, 2)
        ev.append(e)
    # music bed
    y = librosa.resample(m, orig_sr=SR, target_sr=22050)
    on = librosa.onset.onset_strength(y=y, sr=22050, hop_length=512)
    tempo, beats = librosa.beat.beat_track(onset_envelope=on, sr=22050, hop_length=512)
    bt = librosa.frames_to_time(beats, sr=22050, hop_length=512)
    ac = librosa.autocorrelate(on - on.mean()); ac = ac / ac[0]
    ntg = [float(np.percentile(rms[speech], 50)) if speech.any() else None, float(np.percentile(rms[~speech], 50)) if (~speech).any() else None]
    sil = rms < -50
    runs, i = [], 0
    while i < T:
        if sil[i]:
            j = i
            while j < T and sil[j]: j += 1
            if j - i >= 12: runs.append([round(i / 100, 2), round(j / 100, 2)])
            i = j
        else: i += 1
    chroma = librosa.feature.chroma_cens(y=librosa.effects.harmonic(y), sr=22050)
    keyp = chroma.mean(1)
    sec = [round(float(v), 1) for v in [rms[k * 100:(k + 1) * 100].mean() for k in range(T // 100)]]
    gaps = [round(b["s"] - a["e"], 2) for a, b in zip(w, w[1:])]
    sp = float(sum(q["e"] - q["s"] for q in w))
    spec = lambda mk: [round(float(10 * np.log10(P[(f >= a) & (f < b)][:, mk].mean() + 1e-9)), 1) for a, b in [(80, 200), (200, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 14000)]] if mk.any() else None
    out = dict(**ebur(r["path"]), seconds=round(len(m) / SR, 2), tempo_bpm=round(float(np.atleast_1d(tempo)[0]), 1), beat_times=[round(float(b), 2) for b in bt], pulse_clarity=round(float(np.max(ac[20:120])), 2),
               median_level_during_speech_db=ntg[0], median_level_outside_speech_db=ntg[1], low_level_bed_db=round(float(np.percentile(rms, 5)), 1), silences=runs, level_per_second=sec,
               strongest_pitch_class="C C# D D# E F F# G G# A A# B".split()[int(keyp.argmax())],
               speech=dict(words=len(w), speech_seconds=round(sp, 2), wpm_overall=round(len(w) / (len(m) / SR) * 60) if w else 0, wpm_while_talking=round(len(w) / max(sp, .1) * 60) if w else 0,
                           gap_median=float(np.median(gaps)) if gaps else None, gaps_over_300ms=sum(g > .3 for g in gaps), longest_gap=max(gaps) if gaps else None, spectrum_db=spec(speech)),
               bed_spectrum_db=spec(~speech & (rms > -60)), stereo_width=round(float(np.sqrt((((x[:, 0] - x[:, 1]) / 2) ** 2).mean()) / np.sqrt((m ** 2).mean())), 2),
               clipping_samples=int((np.abs(x) > .999).sum()), events=ev)
    dump(cache_dir(r["id"]) / "audio.json", out)
    np.savez_compressed(cache_dir(r["id"]) / "audio_curves.npz", rms=rms.astype(np.float32), nov=nov.astype(np.float32), lo=10 * np.log10(b_lo), mid=10 * np.log10(b_mid), hi=10 * np.log10(b_hi + b_air), speech=speech)
    return r["id"], out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="*"); ap.add_argument("--force", action="store_true"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); t0 = time.time()
    todo = [r for r in refs(a.ids) if a.force or not done(r["id"], "audio")]
    with ProcessPoolExecutor(a.workers) as ex:
        for fu in as_completed([ex.submit(work, r) for r in sorted(todo, key=lambda r: -r["duration"])]):
            rid, o = fu.result()
            mark(rid, "audio", seconds=o["seconds"], events=len(o["events"]))
            print(rid, o["integrated_lufs"], "LUFS", o["true_peak_dbtp"], "dBTP LRA", o["loudness_range"], "bpm", o["tempo_bpm"], "pulse", o["pulse_clarity"], "ev", len(o["events"]), "wpm", o["speech"]["wpm_overall"], flush=True)
    print(f"{time.time()-t0:.0f}s")

"""Technical quality check of a finished video. Writes QC.json and contact sheets next to the project."""
import difflib
import sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from scipy.signal import resample_poly
from lib import *
import captions as CP
import mix


def run_qc(P, tl, video):
    P, video = Path(P), Path(video); W = work(tl["project"]["id"]) / "qc"; W.mkdir(exist_ok=True); pr, R = tl["project"], []
    def add(name, ok, val): R.append(dict(check=name, result="PASS" if ok else "FAIL", measured=val))
    def loud(): r = out(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr; q = lambda k: float(re.findall(k + r":\s+(-?[\d.]+)", r)[-1]); return q("I"), q("Peak"), q("LRA")
    def pic(): return out(["ffmpeg", "-hide_banner", "-nostats", "-hwaccel", "auto", "-i", video, "-vf", "scale=270:-2,blackdetect=d=0.06:pix_th=0.06,freezedetect=n=0.0005:d=0.8", "-an", "-f", "null", "-"]).stderr
    def hear(): j = W / "heard.json"; j.unlink(missing_ok=True); r = out([sys.executable, PSE / "scripts" / "transcription" / "transcribe_batch.py", video, j]); return load(j)["words"] if j.exists() else r.stderr[-300:]
    with ThreadPoolExecutor(3) as ex: a, b, c = ex.submit(loud), ex.submit(pic), ex.submit(hear); (I, TP, LRA), vis, heard = a.result(), b.result(), c.result()
    p = probe(video); st = json.loads(out(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets,pix_fmt,color_space,profile", "-of", "json", video]).stdout)["streams"][0]
    add("size", (p["width"], p["height"]) == (pr["width"], pr["height"]), f"{p['width']}x{p['height']}"); add("frames per second", abs(p["fps"] - pr["fps"]) < .01, p["fps"]); add("frame count", abs(int(st["nb_read_packets"]) - pr["duration"] * pr["fps"]) <= 2, f"{st['nb_read_packets']} of {round(pr['duration'] * pr['fps'])}")
    add("codec for Instagram and YouTube", p["video_codec"] == "h264" and st["pix_fmt"] == "yuv420p" and p["audio"]["codec"] == "aac", f"{p['video_codec']} {st['pix_fmt']} {st.get('color_space')} + {p['audio']['codec']} {p['audio']['rate']}"); add("loudness -14 +-1 LUFS", abs(I + 14) <= 1, I); add("true peak at most -1 dB", TP <= -1, TP)
    x = mix.decode(video); add("no clipped samples", int((np.abs(x) >= .999).sum()) == 0, int((np.abs(x) >= .999).sum())); sil = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", vis); add("no black frames", not sil, sil or "none"); fz = re.findall(r"freeze_start: ([\d.]+)", vis); add("no frozen picture", not fz, fz or "none")
    h = 4800; e = 10 * np.log10((x[:len(x) // h * h].reshape(-1, h, 2) ** 2).mean((1, 2)) + 1e-10); q = e < -55; run_ = m_ = 0
    for z in q[:-3]: run_ = run_ + 1 if z else 0; m_ = max(m_, run_)
    add("no silent hole over 0.5 s", m_ < 5, f"longest {m_ / 10:.1f} s"); ck = mix.clicks(x[:, 0]) + mix.clicks(x[:, 1]); add("no clicks", not ck, ck[:8] or "none"); vf = work(tl["project"]["id"]) / "audio" / "voice.wav"; hs = mix.hiss(mix.decode(vf)) if vf.exists() else None; add("s-sounds not sharper than the sharpest reference (-9 dB)", hs is None or hs <= -9, hs and round(hs, 1))
    want = CP.words_out(P, tl)
    if want and isinstance(heard, list):
        n = lambda L: [CP.norm(w["w"]) for w in L if CP.norm(w["w"])]; A, B = n(want), n(heard); s = difflib.SequenceMatcher(None, " ".join(A), " ".join(B), autojunk=False); ra = s.ratio(); miss = [w for w in A if w not in B]; add("speech understandable (letters matched by speech model)", ra > .9, f"{ra:.3f}; not heard the same: {', '.join(miss[:12]) or 'none'}")
        T = {}; [T.setdefault(CP.norm(w["w"]), []).append(w["s"]) for w in heard]; of = [min((t - w["at"] for t in T[CP.norm(w["w"])]), key=abs) for w in want if CP.norm(w["w"]) in T and len(CP.norm(w["w"])) > 4]; of = [o for o in of if abs(o) < 1]; add("words where the timeline says", bool(of) and abs(np.median(of)) < .12, f"median {np.median(of) * 1000:.0f} ms, 90 % within {np.percentile(np.abs(of), 90) * 1000:.0f} ms (speech model error about 100-200 ms)")
    import validate
    er, wa = validate.check(P, tl); add("timeline rules (safe area, face, spelling, overlaps)", not er, er or "ok"); rep = work(tl["project"]["id"]) / "audio" / "final_report.json"; au = load(rep) if rep.exists() else {}
    cap = cv2.VideoCapture(str(video)); T = np.arange(.25, pr["duration"], max(.5, pr["duration"] / 60)); ims = []; i = 0; N = {round(t * pr["fps"]): t for t in T}
    while True:
        ok = cap.grab()
        if not ok: break
        if i in N: im = cap.retrieve()[1]; im = cv2.resize(im, (216, 384) if pr["height"] > pr["width"] else (384, 216), interpolation=cv2.INTER_AREA); cv2.rectangle(im, (0, 0), (58, 20), (0, 0, 0), -1); cv2.putText(im, f"{N[i]:.1f}", (4, 15), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); ims.append(im)
        i += 1
    k = 10 if pr["height"] > pr["width"] else 5; S = []
    for a in range(0, len(ims), k * 2): g = ims[a:a + k * 2]; g += [np.zeros_like(g[0])] * (-len(g) % k); f = P / f"qc_sheet_{a // (k * 2) + 1}.jpg"; cv2.imwrite(str(f), np.vstack([np.hstack(g[z:z + k]) for z in range(0, len(g), k)]), [cv2.IMWRITE_JPEG_QUALITY, 84]); S.append(f.name)
    J = dict(video=str(video), passed=sum(r["result"] == "PASS" for r in R), failed=sum(r["result"] == "FAIL" for r in R), checks=R, warnings=wa, loudness_range=LRA, sound={k: v for k, v in au.items() if k != "sfx"}, sheets=S); dump(P / "QC.json", J)
    for r in R: print(r["result"], "|", r["check"], "|", r["measured"])
    for w in wa: print("warn |", w)
    print("sheets:", S); return J


if __name__ == "__main__": P = project(sys.argv[1]); run_qc(P, load(P / "timeline.json"), sys.argv[2])

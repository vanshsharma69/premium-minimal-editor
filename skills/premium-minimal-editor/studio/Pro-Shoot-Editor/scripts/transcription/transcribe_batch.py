"""Transcribe many files with word timestamps on the GPU (batched faster-whisper; one model load).

Usage: python transcribe_batch.py refs [--model medium]         every reference -> <cache>/<REF>/words.json
       python transcribe_batch.py <video> <out.json> [--model medium] [--lang en]
"""
import argparse, subprocess, sys, time
from pathlib import Path
import numpy as np
import torch  # noqa: F401  loads the CUDA DLLs ctranslate2 needs
from faster_whisper import BatchedInferencePipeline, WhisperModel
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
from common import cache_dir, done, dump, mark, refs


def audio(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def run(pipe, p, lang=None, prompt=None):
    seg, info = pipe.transcribe(audio(p), language=lang, word_timestamps=True, batch_size=4, beam_size=5, initial_prompt=prompt)
    seg = list(seg)
    return dict(language=info.language, language_probability=round(info.language_probability, 3),
                segments=[dict(start=round(s.start, 3), end=round(s.end, 3), text=s.text.strip()) for s in seg],
                words=[dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3), p=round(w.probability, 3)) for s in seg for w in (s.words or [])])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out", nargs="?"); ap.add_argument("--model", default="medium"); ap.add_argument("--lang"); ap.add_argument("--prompt"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cuda = torch.cuda.is_available()
    m = WhisperModel(a.model, device="cuda" if cuda else "cpu", compute_type="int8_float16" if cuda else "int8")
    pipe = BatchedInferencePipeline(m)
    if a.src != "refs":
        dump(a.out, run(pipe, a.src, a.lang, a.prompt)); return
    for r in refs():
        if done(r["id"], "speech") and not a.force:
            continue
        t = time.time()
        x = run(pipe, r["path"], a.lang, a.prompt)
        dump(cache_dir(r["id"]) / "words.json", x)
        mark(r["id"], "speech", model=a.model, language=x["language"], words=len(x["words"]))
        print(r["id"], x["language"], x["language_probability"], len(x["words"]), f"{time.time()-t:.0f}s", " ".join(s["text"] for s in x["segments"])[:300], flush=True)


if __name__ == "__main__":
    main()

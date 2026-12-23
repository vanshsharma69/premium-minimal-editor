"""Pro-Shoot-Editor command line. Run with: .venv\\Scripts\\python Pro-Shoot-Editor\\scripts\\pse\\pse.py <command>

new <video> [--name X]                 make a project (the video is only read)
inspect <project>                      transcript, faces, colour, sound, framing -> analysis.json, transcript.txt, sheet.jpg
look <project> [REF-002@0.8 REF-004@4.0 ...] [--mine 1.0,4.2]   real frames of the references (default: those of the chosen style), and our render under them
cut <project> [--pause .34]             raw cut: pauses, repeated takes, fillers -> cuts.md, cuts.json (nothing is removed silently)
styles <project> <styles.json>         check and save exactly five directions -> styles.json, styles.md
approve <project> --choice 2 --words "user's own words" [--mix captions=2,sound=5]
plan <project> <plan.json>             scene plan as one clickable page -> scene-plan.html
cues <project>                         sound cue sheet from the finished timeline -> cue-sheet.md, cues.json
status <project>                       what is done and what is next
check <project>                        validate timeline.json
prepare <project>                      frames and mattes only (the slow part, done once)
stills <project> 1.0,2.5 [--scale .5]  look at frames before rendering
audio <project>                        build the sound mix
render <project> [--from 0 --to 5] [--draft]   full or partial video with sound
qc <project> [video]                   technical checks on the finished file
feedback <project|global> "text" --kind liked|disliked|captions|colour|fonts|sound|intensity|rejected|approved-combination|recurring-mistake|correction
                                      remember a wish (this project only, or as a lasting preference)
"""
import argparse, hashlib, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
from lib import *
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FIELDS = ["name", "explanation", "references", "hook", "first_3_seconds", "cutting", "caption_look", "fonts", "caption_palette", "caption_animation", "grade", "camera", "transitions", "broll", "motion_graphics", "sfx", "music", "emotion", "best_use", "complexity", "viewer_sees", "viewer_hears"]
RENDER = PSE / "scripts" / "rendering" / "render.mjs"
now = lambda: time.strftime("%Y-%m-%d %H:%M")
sha = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()


def new(a):
    v = Path(a.video).resolve(); assert v.exists(), f"Not found: {v}"; pid = re.sub(r"[^\w]+", "-", (a.name or v.stem)).strip("-").lower(); P = PSE / "projects" / pid; n = 2
    while (P / "project.json").exists(): P = PSE / "projects" / f"{pid}-{n}"; n += 1
    P.mkdir(parents=True); dump(P / "project.json", dict(id=P.name, source=str(v), sha256=sha(v), created=now(), status="new", probe=probe(v))); print(P)


def inspect(a):
    import cv2, numpy as np, colour; sys.path.insert(0, str(PSE / "scripts/analysis")); import vision
    P = project(a.project); J = load(P / "project.json"); v = J["source"]; pr = probe(v); W = work(J["id"]); s = W / "inspect"; shutil.rmtree(s, ignore_errors=True); s.mkdir(); F = 3
    def faces(): run(["ffmpeg", "-v", "error", "-y", "-i", v, "-vf", f"fps={F},{sdr(pr)}scale=-2:960", "-q:v", "3", s / "%05d.jpg"]); fs = sorted(s.glob("*.jpg")); (s / "list.txt").write_text("\n".join(map(str, fs)), "utf-8"); vision.read(s / "list.txt", s / "out.jsonl"); return fs, [json.loads(x) for x in (s / "out.jsonl").read_text("utf-8").splitlines()]
    def words(): r = out([sys.executable, PSE / "scripts" / "transcription" / "transcribe_batch.py", v, P / "words.json"] + (["--lang", a.lang] if a.lang else [])); assert (P / "words.json").exists(), r.stderr[-400:]
    def loud(): r = out(["ffmpeg", "-hide_banner", "-nostats", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr; q = lambda k: float(re.findall(k + r":\s+(-?[\d.]+)", r)[-1]); return dict(lufs=q("I"), loudness_range=q("LRA"), true_peak_db=q("Peak"))
    with ThreadPoolExecutor(3) as ex: f1 = ex.submit(faces); f2 = ex.submit(words) if pr["audio"] else None; f3 = ex.submit(loud) if pr["audio"] else None; fs, vis = f1.result(); f2 and f2.result(); au = f3.result() if f3 else None
    face = [max(q["faces"], key=lambda b: b[2] * b[3]) if q.get("faces") else None for q in vis]; fr = [cv2.imread(str(f)) for f in fs]; pick = list(range(0, len(fr), max(1, len(fr) // 24))); m = colour.measure([fr[i] for i in pick], [face[i] for i in pick]); g = [cv2.cvtColor(cv2.resize(x, (180, 320) if pr["height"] > pr["width"] else (320, 180)), cv2.COLOR_BGR2GRAY) for x in fr]; mv = [float(np.hypot(*cv2.phaseCorrelate(np.float32(g[i]), np.float32(g[i + 1]))[0])) for i in range(len(g) - 1)]; df = [float(cv2.absdiff(g[i], g[i + 1]).mean()) for i in range(len(g) - 1)]
    w = load(P / "words.json") if pr["audio"] else dict(words=[], language=None); W_ = w["words"]; gaps = [(round(x["e"], 2), round(y["s"] - x["e"], 2)) for x, y in zip(W_, W_[1:]) if y["s"] - x["e"] > .35]; ok = [b for b in face if b]; md = lambda i: round(float(np.median([b[i] for b in ok])), 3) if ok else None; txt = sorted({t["text"] for q in vis for t in q.get("words", []) if len(t.get("text", "")) > 3}, key=str.lower)
    mask = np.ones(g[0].shape, bool)
    if ok: x, y, bw, bh = [md(i) for i in range(4)]; h, ww = mask.shape; mask[int(max(0, y - .3 * bh) * h):, int(max(0, x - .6 * bw) * ww):int((x + 1.6 * bw) * ww)] = False
    clutter = float(np.mean([cv2.Laplacian(q, cv2.CV_32F)[mask].std() for q in g[::6]])); d = pr["duration"]
    A = dict(probe=pr, orientation="vertical" if pr["height"] > pr["width"] else "horizontal", language=w["language"], words=len(W_), words_per_minute=round(len(W_) / d * 60) if d else 0, speech_share=round(sum(q["e"] - q["s"] for q in W_) / d, 2), pauses_over_350ms=gaps, sound=au, colour=m, colour_suggestion=colour.correction(m), face=dict(share=round(len(ok) / max(1, len(face)), 2), x=md(0), y=md(1), w=md(2), h=md(3), head_room=round((md(1) or 0) - .35 * (md(3) or 0), 3) if ok else None), movement=dict(camera_px_per_step=round(float(np.median(mv)), 2) if mv else None, big_changes=[round((i + 1) / F, 1) for i, x in enumerate(df) if x > 26]), background_detail=round(clutter, 1), text_seen_in_picture=txt[:40])
    dump(P / "analysis.json", A); (P / "transcript.txt").write_text(" ".join((f"\n[{q['s']:.1f}] " if i % 12 == 0 else "") + q["w"].strip() for i, q in enumerate(W_)), "utf-8"); idx = np.linspace(0, len(fr) - 1, 12).astype(int); r = [cv2.resize(fr[i], (270, 480) if pr["height"] > pr["width"] else (480, 270)) for i in idx]; k = 6 if pr["height"] > pr["width"] else 4
    cv2.imwrite(str(P / "sheet.jpg"), np.vstack([np.hstack(r[i:i + k]) for i in range(0, 12, k)]), [cv2.IMWRITE_JPEG_QUALITY, 82]); J["status"] = "inspected"; dump(P / "project.json", J); print(json.dumps({k: v for k, v in A.items() if k not in ("pauses_over_350ms",)}, indent=1, ensure_ascii=False)); print("pauses", len(gaps), gaps[:12])


def look(a):
    import look as K
    P = project(a.project); J = load(P / "project.json"); q = [c for x in a.refs for c in K.cites(x)]
    if not q and (P / "styles.json").exists():
        S = load(P / "styles.json")["styles"]; A = load(P / "approval.json") if (P / "approval.json").exists() else None; n = dict.fromkeys([A["main"], *A["also"], *A["mix"].values()] if A else range(1, 6)); q = list(dict.fromkeys(c for i in n for c in K.cites(S[i - 1]["references"])))
    if not q: raise SystemExit("Name the references: PSE look <project> REF-002@0.8 REF-004@4.0")
    print("Open and look at every one of these pictures:", *K.sheets(P, J["id"], q, [float(x) for x in a.mine.split(",")] if a.mine else []), sep="\n")


def cut(a):
    import cuts as C, pauses as Q
    P = project(a.project); J = load(P / "project.json"); W = load(P / "words.json")["words"]; d = probe(J["source"])["duration"]; R, X = C.propose(W, Q.pauses(J["source"], P / "words.json"), d, a.pause); print(C.report(P, R, X, d)); print("Read the removed lines. If one is not said again elsewhere, put it back by hand.")


def plan(a):
    import plan as L
    P = project(a.project); p = load(a.file); e, w = L.check(p); [print("warn ", x) for x in w]
    if e: raise SystemExit("NOT SAVED\n- " + "\n- ".join(e))
    if Path(a.file).resolve() != (P / "plan.json").resolve(): dump(P / "plan.json", p)
    print(L.page(P, p)); print("Send this page to the user. They paste the plan, or say ok. Then build exactly that.")


def cues(a):
    import cues as C, kit
    P = project(a.project); tl = load(P / "timeline.json"); R = C.propose(tl); dump(P / "cues.json", C.as_sfx(R)); (P / "cue-sheet.md").write_text(f"# Sound cue sheet ({'real sound pack' if kit.have() else 'own generated sounds, the sound pack is not installed'})\n\n| time | what is seen | sound | why |\n|---|---|---|---|\n" + "\n".join(f"| {c['at']:.2f} | {c['event']} | {c['kit'] if not kit.why(c['kit']) else c['own']} | {c['why']} |" for c in R) + "\n", "utf-8"); print(P / "cue-sheet.md", len(R), "cues in", tl["project"]["duration"], "s")


def styles(a):
    P = project(a.project); S = load(a.file); L = S["styles"] if isinstance(S, dict) else S; known = {r["id"] for r in load(PSE / "knowledge" / "reference-inventory" / "reference_inventory.json")["references"]}; bad = []
    if len(L) != 5: bad.append(f"need exactly 5 styles, got {len(L)}")
    for i, s in enumerate(L, 1):
        bad += [f"style {i}: missing {f}" for f in FIELDS if not s.get(f)]; r = re.findall(r"REF-\d{3}", str(s.get("references"))); bad += [f"style {i}: unknown {x}" for x in r if x not in known]
        if not r or not re.search(r"\d+:\d\d|\d+(\.\d+)?\s*s\b|@\s*\d", str(s.get("references"))): bad.append(f"style {i}: references need a REF id with a timestamp")
    from look import cites; seen = load(P / "looked.json") if (P / "looked.json").exists() else {}
    bad += [f"style {i}: you have not looked at {r} at {t:g} s. Run: PSE look {P.name} {r}@{t:g} and open the picture" for i, s in enumerate(L, 1) for r, t in cites(s.get("references")) if r in known and not any(abs(t - x) <= 1.5 for x in seen.get(r, []))]
    bad += [f"style {i}: {f} has {len(str(s[f]))} letters, write it in at most 200" for i, s in enumerate(L, 1) for f in FIELDS if len(str(s.get(f) or "")) > 200]
    if not (isinstance(S, dict) and S.get("pronouns_from_user")): bad += [f"style {i}: {f} says '{m}'. Write 'the speaker' (Hinglish: 'speaker batate hain'), or set pronouns_from_user if the user told you" for i, s in enumerate(L, 1) for f in FIELDS for m in [gender_guess(s.get(f))] if m]
    for f in ("name", "family", "caption_look", "hook", "grade"):
        v = [str(s.get(f, i)).strip().lower() for i, s in enumerate(L)]
        if len(set(v)) < len(v): bad.append(f"styles are not distinct: same '{f}'")
    if bad: raise SystemExit("NOT SAVED\n- " + "\n- ".join(bad))
    rec = S.get("recommendation") if isinstance(S, dict) else None; dump(P / "styles.json", dict(project=load(P / "project.json")["id"], saved=now(), styles=L, recommendation=rec)); lab = {f: f.replace("_", " ").capitalize() for f in FIELDS}; cols = ["family", "cutting", "caption_look", "emotion", "best_use", "complexity"]; one = lambda x: ", ".join(map(str, x)) if isinstance(x, list) else str(x)
    md = "\n\n".join(f"## {i}. {s['name']}\n" + "\n".join(f"- **{lab[f]}:** {one(s[f])}" for f in FIELDS[1:]) for i, s in enumerate(L, 1)); tab = "| # | Style | " + " | ".join(c.replace("_", " ") for c in cols) + " |\n|---|---|" + "---|" * len(cols) + "\n" + "\n".join(f"| {i} | {s['name']} | " + " | ".join(one(s.get(c, "")) for c in cols) + " |" for i, s in enumerate(L, 1))
    (P / "styles.md").write_text(f"# Five directions for {P.name}\n\n{md}\n\n## Compare\n\n{tab}\n\n**My recommendation:** {rec or '-'}\n\nWhich editing style would you like me to proceed with? You can choose 1–5 or combine elements from multiple styles.\n", "utf-8"); (P / "approval.json").unlink(missing_ok=True); J = load(P / "project.json"); J["status"] = "waiting for style choice"; dump(P / "project.json", J)
    G = [("Idea", ["explanation"]), ("From your references", ["references"]), ("Opening hook", ["hook"]), ("First 3 seconds", ["first_3_seconds"]), ("Cutting", ["cutting"]), ("Captions", ["caption_look", "fonts", "caption_palette", "caption_animation"]), ("Colour", ["grade"]), ("Camera", ["camera"]), ("Transitions", ["transitions"]), ("B-roll", ["broll"]), ("Graphics", ["motion_graphics"]), ("Sound", ["sfx", "music"]), ("Feeling", ["emotion"]), ("Best for", ["best_use"]), ("Effort", ["complexity"]), ("You will see", ["viewer_sees"]), ("You will hear", ["viewer_hears"])]; names = S.get("check_names") if isinstance(S, dict) else None
    chat = "\n\n".join(f"### {i}. {s['name']}\n" + "\n".join(f"- **{t}:** " + " ".join(one(s[f]).rstrip(". ") + "." for f in q) for t, q in G) for i, s in enumerate(L, 1)); (P / "chat.md").write_text(f"{chat}\n\n{tab}\n\n**My recommendation:** {rec or '-'}\n\n" + (f"**Please check these names, the computer may have misheard them:** {one(names)}\n\n" if names else "") + "Which editing style would you like me to proceed with? You can choose 1–5 or combine elements from multiple styles.\n", "utf-8")
    print("saved", P / "styles.md"); print("Now read", P / "chat.md", "and put ALL of it in your answer (translate the text if the user writes Hinglish, keep all 17 labelled lines per style and the last question word for word; no he or she, and in Hinglish no 'rahi hain', write 'batate hain'). Then WAIT.")


def approve(a):
    P = project(a.project); J = load(P / "project.json")
    if not (P / "styles.json").exists(): raise SystemExit("No five styles saved for this project yet.")
    S = load(P / "styles.json"); mix = dict(x.split("=") for x in a.mix.split(",")) if a.mix else {}; ch = [int(x) for x in re.findall(r"\d", a.choice)]
    if not ch or any(not 1 <= x <= 5 for x in ch + [int(v) for v in mix.values()]): raise SystemExit("Choice must be 1 to 5.")
    if S["project"] != J["id"]: raise SystemExit("These styles belong to another project.")
    if not a.words.strip(): raise SystemExit("Write the user's own words that approve the style.")
    dump(P / "approval.json", dict(project=J["id"], source_sha256=J["sha256"], main=ch[0], also=ch[1:], mix={k: int(v) for k, v in mix.items()}, name=S["styles"][ch[0] - 1]["name"], user_words=a.words, approved=now(), scope="this project only")); J["status"] = "style approved"; dump(P / "project.json", J); print("approved", ch, mix)


def ready(P):
    """An approval counts only for its own project and its own footage."""
    f = P / "approval.json"
    if not f.exists(): return False
    a, J = load(f), load(P / "project.json"); return a["project"] == J["id"] and a["source_sha256"] == J["sha256"]


def status(a):
    P = project(a.project); J = load(P / "project.json"); print(json.dumps(dict(id=J["id"], status=J["status"], inspected=(P / "analysis.json").exists(), five_styles=(P / "styles.json").exists(), approved=ready(P), timeline=(P / "timeline.json").exists(), renders=[str(x.name) for x in sorted(P.glob("renders/*.mp4"))]), indent=1))


def tl_of(P, strict=True):
    import validate
    tl = load(P / "timeline.json"); e, w = validate.check(P, tl)
    if not is_demo(P, tl) and not ready(P): e.append("style not approved for this project and footage")
    for x in w: print("warn ", x)
    if e: print("\n".join("ERROR " + x for x in e))
    if e and strict: raise SystemExit(1)
    return tl


def check(a): tl_of(project(a.project)); print("timeline OK")


def prep(P, tl): import media; return media.prepare(P, tl)


def prepare(a): P = project(a.project); prep(P, tl_of(P, False)); print("media ready")


def stills(a):
    P = project(a.project); tl = tl_of(P, False); r, m = prep(P, tl); o = work(tl["project"]["id"]) / "stills"; shutil.rmtree(o, ignore_errors=True); run(["node", RENDER, "stills", r, m, o, a.times, a.scale]); print(o)


def audio(a):
    import mix
    P = project(a.project); tl = tl_of(P, False); o, rep = mix.build(P, tl); print(json.dumps({k: v for k, v in rep.items() if k != "sfx"}, indent=1)); return o


def picture_key(P, tl):
    """Changes when anything visible changes: the timeline without its sound, the drawing code, the pictures and the footage. Then a sound-only change does not draw the picture again."""
    P = Path(P).resolve(); F = [f for d in (PSE / "components", PSE / "scripts/rendering", P / "img") if d.exists() for f in d.rglob("*") if f.is_file() and "lookbook" not in f.parts and "node_modules" not in f.parts] + [PSE / "scripts/pse/media.py", P / "project.json"]
    return hashlib.sha1((json.dumps({k: v for k, v in tl.items() if k != "audio"}, sort_keys=True) + "|".join(f"{f.name}{f.stat().st_size}{f.stat().st_mtime_ns}" for f in sorted(F))).encode()).hexdigest()


def render(a):
    import mix
    P = project(a.project); tl = tl_of(P); W = work(tl["project"]["id"]); part = a.start is not None or a.end is not None; t0 = time.time(); t, u = a.start or 0, min(a.end or 1e9, tl["project"]["duration"]); v = W / "picture.mp4"
    full = not part and not a.draft; key, K = picture_key(P, tl), W / "picture.key"; same = full and v.exists() and K.exists() and K.read_text() == f"{key} {v.stat().st_size}"
    if same: print("picture unchanged: only the sound is made again"); wav, rep = mix.build(P, tl)
    else:
      K.unlink(missing_ok=True); r, m = prep(P, tl)
      with ThreadPoolExecutor(1) as ex: au = ex.submit(mix.build, P, tl); run(["node", RENDER, "video", r, m, v] + (["--from", t, "--to", u] if part else []) + (["--scale", .5, "--crf", 20] if a.draft else ["--crf", tl.get("export", {}).get("crf", 15), "--preset", "medium"])); wav, rep = au.result()
      if full: K.write_text(f"{key} {v.stat().st_size}")
    D = P / "renders"; D.mkdir(exist_ok=True); n = max([int(x) for q in D.glob("*.mp4") for x in re.findall(r"_v(\d+)", q.stem)] + [0]) + 1; o = Path(a.out) if a.out else D / f"{tl['project']['id']}_v{n}{'_part' if part else ''}{'_draft' if a.draft else ''}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", v, "-ss", t, "-t", u - t, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", 48000, "-movflags", "+faststart", "-metadata", f"comment=Pro-Shoot-Editor {tl['project']['id']}", o]); shutil.copy(P / "timeline.json", D / f"{o.stem}.timeline.json"); print(o, f"{o.stat().st_size/1e6:.1f} MB, {time.time()-t0:.0f}s", {k: rep[k] for k in ("lufs", "true_peak_db", "music_under_voice_db")}); return o


def qc(a):
    import qc as Q
    P = project(a.project); tl = load(P / "timeline.json"); v = Path(a.video) if a.video else max((x for x in (P / "renders").glob("*.mp4") if "_part" not in x.name and "_draft" not in x.name), key=lambda x: x.stat().st_mtime); Q.run_qc(P, tl, v)


def deliver(a):
    """Papers + video in <project>/delivery, and a copy of the video in 04_Exports/Drafts. Stops if the last quality check failed or belongs to another file."""
    import report as RP
    P = project(a.project); tl = load(P / "timeline.json"); J = load(P / "QC.json") if (P / "QC.json").exists() else None; v = max((x for x in (P / "renders").glob("*.mp4") if "_part" not in x.name and "_draft" not in x.name), key=lambda x: x.stat().st_mtime)
    if not J or Path(J["video"]).name != v.name or J["failed"]: raise SystemExit(f"Run 'pse.py qc' on {v.name} first and fix every FAIL.")
    bad = [x for x in RP.assets(P, tl) if x["licence"] == "NOT STATED"]
    if bad: raise SystemExit("Licence missing for: " + ", ".join(x["asset"] for x in bad))
    D = RP.deliver(P, tl, v, P / "delivery"); shutil.copy(P / "captions.srt", D) if (P / "captions.srt").exists() else None; shutil.copy(v, D / "final.mp4"); t = ROOT / "04_Exports/Drafts" / f"{a.name or tl['project'].get('title') or tl['project']['id']}.mp4"
    if t.exists(): raise SystemExit(f"{t} already exists. Give another --name.")
    shutil.copy(v, t); print("delivery folder:", D); print("draft:", t)


def feedback(a):
    f = PSE / "feedback" / ("preferences.json" if a.project == "global" else "project_notes.json"); L = load(f) if f.exists() else []; L.append(dict(date=now(), project=None if a.project == "global" else project(a.project).name, kind=a.kind, text=a.text, scope="permanent" if a.project == "global" else "this project only")); dump(f, L); print("saved in", f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="c", required=True)
    def c(n, *q): x = s.add_parser(n); [x.add_argument(*(k if isinstance(k, tuple) else (k,)), **o) for k, o in q]; x.set_defaults(f=globals()[n])
    c("new", ("video", {}), ("--name", {})); c("inspect", ("project", {}), ("--lang", {})); c("look", ("project", {}), ("refs", dict(nargs="*")), ("--mine", {})); c("cut", ("project", {}), ("--pause", dict(type=float, default=.34))); c("plan", ("project", {}), ("file", {})); c("cues", ("project", {})); c("styles", ("project", {}), ("file", {})); c("approve", ("project", {}), ("--choice", dict(required=True)), ("--words", dict(required=True)), ("--mix", dict(default="")))
    for n in ("status", "check", "audio", "prepare"): c(n, ("project", {}))
    c("stills", ("project", {}), ("times", {}), ("--scale", dict(default="0.5"))); c("render", ("project", {}), ("--from", dict(dest="start", type=float)), ("--to", dict(dest="end", type=float)), ("--draft", dict(action="store_true")), ("--out", {})); c("qc", ("project", {}), ("video", dict(nargs="?"))); c("deliver", ("project", {}), ("--name", {})); c("feedback", ("project", {}), ("text", {}), ("--kind", dict(default="correction", choices=["liked", "disliked", "captions", "colour", "fonts", "sound", "intensity", "rejected", "approved-combination", "recurring-mistake", "correction"])))
    a = p.parse_args(); a.f(a)

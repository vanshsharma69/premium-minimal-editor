r"""Create the editing studio: the folder that holds the engine, its packages and all of your projects. Windows 10 or 11.

  setup_studio.py <studio_dir>                       check this computer and copy the studio files (downloads nothing)
  setup_studio.py <studio_dir> --install [--sounds]  also download what the engine needs, and the free sound pack

--install downloads: Node packages with a small browser (about 500 MB), Python packages (about 3 GB with an NVIDIA card, 1 GB without),
the cut-out model IS-Net (180 MB). --sounds adds the SFX Kit by Wyzowl (CC0, 120 MB). The speech model (1.5 GB) comes with the first transcript.
Safe to run again, also for an update: your projects, footage, references and saved preferences are never touched.
"""
import hashlib, json, os, re, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "studio"
MODEL = ("https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx", "fc16ebd8b0c10d971d3513d564d01e29", Path.home() / ".u2net" / "isnet-general-use.onnx")
NAME = "premium-minimal-editor"
KIT = "92780e7ab0cdfb557497a988089c47f46e8c7412"
KEEP = ("Pro-Shoot-Editor/feedback/preferences.json", "Pro-Shoot-Editor/progress/", "Pro-Shoot-Editor/knowledge/reference-inventory/", "Pro-Shoot-Editor/scripts/analysis/visual_notes.py")  # yours once they exist
FRAMEWORK = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Microsoft.NET" / "Framework64" / "v4.0.30319"


def text(cmd):
    exe = shutil.which(cmd[0])
    if not exe: return ""
    r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def check():
    ok = []
    def say(good, line, need=True): print(("ok   " if good else "BAD  " if need else "--   ") + line); ok.append(good or not need)
    say(os.name == "nt", "Windows 10 or 11 (the face and text detector is part of Windows)")
    say((3, 11) <= sys.version_info[:2] <= (3, 13), f"Python {sys.version.split()[0]} (needs 3.11 to 3.13, tested with 3.12)")
    node = text(["node", "--version"]).strip(); say(bool(node) and int(re.search(r"\d+", node)[0]) >= 18, f"Node.js {node or 'not found, get it from https://nodejs.org'} (18 or newer)")
    say(bool(shutil.which("npm")), "npm"); filters = text(["ffmpeg", "-hide_banner", "-filters"])
    for t in ("ffmpeg", "ffprobe"): v = text([t, "-version"]); say(bool(v), v.split(" Copyright")[0] if v else f"{t} not found, get a full build from https://ffmpeg.org/download.html")
    if filters:
        miss = [x for x in ("cas", "lut3d", "zscale", "loudnorm", "ebur128") if f" {x} " not in filters]; say(not miss, "FFmpeg is a full build" if not miss else f"this FFmpeg has no {', '.join(miss)}: install a full build")
    say((FRAMEWORK / "csc.exe").exists(), ".NET Framework 4 compiler (comes with Windows)"); gpu = text(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]).strip()
    say(bool(gpu), f"NVIDIA card: {gpu}" if gpu else "no NVIDIA card found: everything works, but cut-outs and transcripts take much longer", False)
    return all(ok), bool(gpu)


def copy(studio):
    n = 0
    for f in sorted(HERE.rglob("*")):
        if not f.is_file() or "__pycache__" in f.parts: continue
        r = f.relative_to(HERE).as_posix(); t = studio / r
        if t.exists() and any(r.startswith(k) for k in KEEP): continue
        t.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, t); n += 1
    inv = studio / "Pro-Shoot-Editor/knowledge/reference-inventory/reference_inventory.json"; d = json.loads(inv.read_text("utf-8")); refs = studio / "02_Assets/References/Shoot editing References"
    for r in d["references"]:  # the engine wants full paths; only our own example reels are written here
        if not Path(r["path"]).is_absolute() or not Path(r["path"]).exists() and (refs / r["filename"]).exists(): r["path"] = str(refs / r["filename"])
    inv.write_text(json.dumps(d, indent=1, ensure_ascii=False), "utf-8")
    for f in (studio / "Pro-Shoot-Editor/demonstrations").rglob("project.json"):  # the example projects, too
        p = json.loads(f.read_text("utf-8")); s = Path(p["source"]); p["source"] = str(s if s.is_absolute() else (f.parent / s).resolve()); f.write_text(json.dumps(p, indent=1, ensure_ascii=False), "utf-8")
    print(f"copied {n} files to {studio}")


def detector(studio):
    """Compile the small face/text reader from its source. It only uses engines that are part of Windows."""
    d = studio / "Pro-Shoot-Editor/scripts/analysis"; m = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "WinMetadata"
    if (d / "winvision.exe").exists(): return
    lib = [m / f"Windows.{x}.winmd" for x in ("Foundation", "Storage", "Graphics", "Media", "Globalization")] + [FRAMEWORK / f"System.Runtime{x}.dll" for x in ("", ".WindowsRuntime", ".InteropServices.WindowsRuntime")]
    r = subprocess.run([str(FRAMEWORK / "csc.exe"), "/nologo", "/optimize+", "/out:winvision.exe", *[f"/r:{x}" for x in lib], "winvision.cs"], cwd=d, capture_output=True, text=True, errors="replace")
    if r.returncode: sys.exit("The face/text detector could not be compiled:\n" + r.stdout[-1500:])
    print("face and text detector ready")


def fetch(url, to, md5=None):
    print(f"downloading {url}", flush=True); to.parent.mkdir(parents=True, exist_ok=True); part = to.with_suffix(to.suffix + ".part"); h = hashlib.md5()
    with urllib.request.urlopen(url) as r, open(part, "wb") as f:
        while b := r.read(1 << 20): f.write(b); h.update(b)
    if md5 and h.hexdigest() != md5: part.unlink(); sys.exit(f"{to.name}: the download is damaged (checksum differs). Run this again.")
    part.replace(to)


def sounds(studio):
    home = studio / "02_Assets/Sound_Effects/sfx-kit"
    if (home / "sounds.json").exists(): return
    z = home.with_name("sfx-kit.zip"); tmp = home.with_name("_sfx-kit"); fetch(f"https://codeload.github.com/wyzowl/sfx-kit/zip/{KIT}", z); shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(z) as f: f.extractall(tmp)
    next(tmp.iterdir()).replace(home); shutil.rmtree(tmp); z.unlink(); print("sound pack ready (320 sounds, CC0)")


def install(studio, gpu):
    rm = studio / "motion/remotion"; npm, npx = shutil.which("npm"), shutil.which("npx"); py = studio / ".venv/Scripts/python.exe"
    if not (rm / "node_modules/remotion").exists(): subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=rm, check=True)
    if not list((rm / "node_modules").glob(".remotion/chrome-headless-shell/win64/*/chrome-headless-shell.exe")): subprocess.run([npx, "remotion", "browser", "ensure"], cwd=rm, check=True)
    if not py.exists(): subprocess.run([sys.executable, "-m", "venv", str(studio / ".venv")], check=True)
    pip = [str(py), "-m", "pip", "install", "--disable-pip-version-check"]; subprocess.run([*pip, "torch==2.10.0", "--index-url", "https://download.pytorch.org/whl/" + ("cu126" if gpu else "cpu")], check=True); subprocess.run([*pip, "-r", str(studio / "requirements.txt")], check=True)
    url, md5, to = MODEL
    if not to.exists() or to.stat().st_size != 178648008: fetch(url, to, md5)


def own_cache(studio):
    """Working files go to <studio>/cache, so two studios on one computer never share anything."""
    venv = studio / ".venv"
    if not (venv / "Lib/site-packages").exists() or venv.resolve() != venv: return  # not installed yet, or linked from somewhere else
    (venv / "Lib/site-packages/studio_cache.pth").write_text('import os, sys; os.environ.setdefault("PSE_CACHE", os.path.join(os.path.dirname(sys.prefix), "cache"))\n', "utf-8")


def missing(studio):
    rm = studio / "motion/remotion/node_modules"; return [n for n, good in (("Node packages", (rm / "remotion").exists()), ("browser", bool(list(rm.glob(".remotion/chrome-headless-shell/win64/*/chrome-headless-shell.exe")))), ("Python packages", (studio / ".venv/Scripts/python.exe").exists()), ("cut-out model", MODEL[2].exists()), ("face and text detector", (studio / "Pro-Shoot-Editor/scripts/analysis/winvision.exe").exists())) if not good]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace"); flags = {a for a in sys.argv[1:] if a.startswith("--")}; args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or flags - {"--install", "--sounds"}: sys.exit(__doc__)
    good, gpu = check()
    if not good: sys.exit("Fix the BAD lines first, then run this again.")
    studio = Path(args[0]).resolve()
    if HERE in studio.parents or studio == HERE: sys.exit("Choose a folder outside the skill, for example C:\\premium-minimal-editor-studio")
    copy(studio); detector(studio)
    if "--install" in flags: install(studio, gpu)
    if "--sounds" in flags: sounds(studio)
    own_cache(studio)
    note = Path(os.environ["PSE_CACHE"]) / "studio.txt" if os.environ.get("PSE_CACHE") else Path.home() / ".cache" / NAME / "studio.txt"; note.parent.mkdir(parents=True, exist_ok=True); note.write_text(str(studio), "utf-8")  # the skill finds the studio here
    m = missing(studio); print("sound pack: " + ("installed" if (studio / "02_Assets/Sound_Effects/sfx-kit/sounds.json").exists() else "not installed, the engine uses its own generated sounds (add it with --sounds)"))
    print(f"studio  {studio}\npython  {studio / '.venv/Scripts/python.exe'}\n" + ("still missing: " + ", ".join(m) + ". Run again with --install" if m else "READY"))


if __name__ == "__main__": main()

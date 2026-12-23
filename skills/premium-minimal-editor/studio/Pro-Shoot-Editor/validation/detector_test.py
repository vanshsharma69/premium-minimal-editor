"""Does the detector wrapper recover from a hang? Uses a stand-in that hangs on its first start."""
import sys, tempfile, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/analysis")); import vision
T = Path(tempfile.mkdtemp()); (T / "l.txt").write_text("a\nb\n"); fake = T / "fake.py"
fake.write_text("import sys,time,pathlib\nf=pathlib.Path(__file__).with_name('started')\nif not f.exists(): f.write_text('1'); time.sleep(60)\npathlib.Path(sys.argv[2]).write_text('{}\\n{}\\n')\n")
t = time.time(); vision.read(T / "l.txt", T / "o.txt", wait=3, exe=[sys.executable, str(fake)]); a = time.time() - t < 10 and len((T / "o.txt").read_text().splitlines()) == 2
fake.write_text("import time; time.sleep(60)")
try: vision.read(T / "l.txt", T / "o.txt", tries=2, wait=1, exe=[sys.executable, str(fake)]); b = False
except SystemExit as e: b = "Restart Windows" in str(e)
print("PASS" if a else "FAIL", "| recovers from one hang"); print("PASS" if b else "FAIL", "| clear message when it never answers")

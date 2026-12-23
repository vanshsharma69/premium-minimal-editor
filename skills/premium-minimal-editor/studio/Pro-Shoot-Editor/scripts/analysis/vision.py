"""Windows' built-in text and face detector, with a time limit: now and then it never answers (seen on 2026-12-23), then it is stopped and started again."""
import subprocess
from pathlib import Path
EXE = [str(Path(__file__).with_name("winvision.exe"))]


def read(listing, result, tries=3, wait=None, exe=None):
    n = sum(1 for x in Path(listing).read_text("utf-8").splitlines() if x.strip())
    for k in range(tries):
        try:
            subprocess.run([*(exe or EXE), str(listing), str(result)], check=True, capture_output=True, timeout=wait or 40 + 1.2 * n)
            if len(Path(result).read_text("utf-8").splitlines()) == n: return
            print(f"detector stopped early, try {k + 2}", flush=True)
        except subprocess.TimeoutExpired: print(f"detector did not answer, starting it again ({k + 1} of {tries})", flush=True)
    raise SystemExit("The Windows text/face detector does not answer. Restart Windows, then run this step again.")

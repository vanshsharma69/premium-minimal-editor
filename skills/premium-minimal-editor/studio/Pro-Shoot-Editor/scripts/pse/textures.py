"""Own surface textures (paper, chalk, cloth, canvas): made with maths, tileable, no licence needed. python textures.py -> components/textures/*.jpg
They are neutral grey (128 = no change) and laid over any colour with the 'overlay' or 'soft-light' blend."""
import numpy as np, cv2
from lib import *
N = 1080


def noise(rng, beta, lo=0., hi=1., stretch=(1, 1)):
    """Tileable noise: beta 0 = sand, 2 = clouds. lo/hi limit the detail size (1 = finest)."""
    fy, fx = np.fft.fftfreq(N)[:, None] * 2 * stretch[1], np.fft.fftfreq(N)[None] * 2 * stretch[0]; r = np.hypot(fx, fy); a = np.where((r > lo) & (r <= hi), 1 / np.maximum(r, 1 / N) ** (beta / 2 + .0), 0)
    x = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * a).real; return x / x.std()


def make():
    O = PSE / "components/textures"; O.mkdir(exist_ok=True, parents=True); g = np.random.default_rng(7); y, x = np.mgrid[0:N, 0:N] * 2 * np.pi / N; T = {}
    T["paper"] = 9 * noise(g, 0, .25) + 7 * noise(g, 1.6, 0, .12) + 5 * noise(g, .6, .1, .6, (1, 5)) + 5 * noise(g, .6, .1, .6, (5, 1))
    c = noise(g, 2.2, 0, .3); T["chalk"] = 11 * noise(g, .2, .2) + 9 * c + 14 * np.clip(noise(g, .8, .02, .9, (1, 9)), 1.2, 4) - 18
    w = np.sin(x * 180 + .5 * noise(g, 1.5, 0, .2)) * np.sin(y * 180 + .5 * noise(g, 1.5, 0, .2)); T["cloth"] = 13 * w + 15 * noise(g, .1, .15) + 8 * noise(g, 1.4, 0, .2)
    v = np.sign(np.sin(x * 135)) * np.sign(np.sin(y * 135)); T["canvas"] = cv2.GaussianBlur(12 * v + 12 * np.sin(x * 270) * .6, (0, 0), .9) + 10 * noise(g, .3, .1) + 13 * np.clip(noise(g, 1.8, .004, .08), 1, 4) - 8
    for k, a in T.items(): cv2.imwrite(str(O / f"{k}.jpg"), np.clip(128 + a, 0, 255).astype(np.uint8), [1, 90])
    print({k: (O / f"{k}.jpg").stat().st_size // 1024 for k in T}, "KB")


if __name__ == "__main__": make()

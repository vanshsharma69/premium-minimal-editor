"""Colour: measure the footage, build a look, write an editable .cube LUT.

Correction (white balance, exposure, black/white point) comes first, the creative look second. Skin hue is protected.
Recipe fields: temp, tint (Lab shift), ev, black, white (L* the 1 % / 99 % points should reach), mid (L* of the face or the median), contrast, sat, vibrance, shadow_ab, high_ab, hue [[centre, width, d_hue, sat, d_L]], lift
"""
import sys
import cv2
import numpy as np
# Looks derived from measured colour profiles
LOOKS = {
    "natural": dict(black=3, white=94, contrast=.08, sat=1.04, vibrance=.06, shadow_ab=[0, 0], high_ab=[0, 1]),
    "neutral": dict(black=3, white=93, contrast=.14, sat=1.06, vibrance=.1, shadow_ab=[-.5, -1], high_ab=[0, 1]),
    "clean-bright": dict(black=4, white=97, contrast=.1, sat=1.05, vibrance=.1, shadow_ab=[0, -1], high_ab=[0, .5]),
    "warm-contrast": dict(black=3, white=90, contrast=.24, sat=1.1, vibrance=.16, shadow_ab=[.5, -2.5], high_ab=[1.5, 5]),
    "moody": dict(black=1, white=82, contrast=.34, sat=1.02, vibrance=.1, shadow_ab=[-1, -4], high_ab=[2.5, 6]),
    "colour-pop": dict(black=2, white=95, contrast=.24, sat=1.2, vibrance=.22, shadow_ab=[0, -2], high_ab=[0, 2]),
    "warm-soft": dict(black=6, white=88, contrast=.12, sat=1.04, vibrance=.1, shadow_ab=[1.5, 1.5], high_ab=[2, 7]),
    "film-warm": dict(black=8, white=86, contrast=.18, sat=1.0, vibrance=.1, shadow_ab=[-2, -1], high_ab=[2, 6]),
}
lab = lambda im: cv2.cvtColor(im.astype(np.float32), cv2.COLOR_BGR2LAB)
unlab = lambda x: cv2.cvtColor(x.astype(np.float32), cv2.COLOR_LAB2BGR)
smooth = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def skin(im, box):
    x, y, w, h = box; H, W = im.shape[:2]; p = im[int((y + .35 * h) * H):int((y + .8 * h) * H), int((x + .25 * w) * W):int((x + .75 * w) * W)].reshape(-1, 1, 3) / 255.
    if len(p) < 50: return None
    L = lab(p)[:, 0]; k = (L[:, 0] > np.percentile(L[:, 0], 35)) & (L[:, 0] < np.percentile(L[:, 0], 85)); return np.median(L[k], 0)


def measure(frames, boxes=None):
    f = np.stack([cv2.resize(x, (180, 320)) for x in frames]); L = lab(f.reshape(-1, 1, 3) / 255.)[:, 0]; C = np.hypot(L[:, 1], L[:, 2]); n = L[(C < 9) & (L[:, 0] > 35) & (L[:, 0] < 92)]
    s = [skin(a, b) for a, b in zip(frames, boxes or []) if b]; s = [q for q in s if q is not None]; m = np.median(s, 0) if s else None
    d = dict(black=float(np.percentile(L[:, 0], 1)), p10=float(np.percentile(L[:, 0], 10)), mid=float(np.median(L[:, 0])), p90=float(np.percentile(L[:, 0], 90)), white=float(np.percentile(L[:, 0], 99)), chroma=float(np.median(C)), near_grey_ab=[float(np.median(n[:, 1])), float(np.median(n[:, 2]))] if len(n) > 500 else None)
    if m is not None: d["skin"] = dict(L=float(m[0]), a=float(m[1]), b=float(m[2]), hue=float(np.degrees(np.arctan2(m[2], m[1]))), chroma=float(np.hypot(m[1], m[2])))
    return d


def correction(m):
    """Gentle suggestion from the measurements; skin hue is moved toward the natural 45-58 degree range, never more than 8 units."""
    r = dict(temp=0., tint=0., black_in=m["black"], white_in=m["white"])
    if m["chroma"] < 10 and (m.get("skin") or dict(chroma=0))["chroma"] < 17: r["chroma_scale"] = float(np.clip(1.9 + .12 * (m["chroma"] - 5), 1.8, 2.4))  # flat (log-like) footage: a raw/graded pair shows raw and finished side by side, 1.7-2.7x more colour
    s = m.get("skin")
    if s:
        h = np.clip(s["hue"], 45, 58)
        if abs(h - s["hue"]) > .5: a, b = s["chroma"] * np.cos(np.radians(h)), s["chroma"] * np.sin(np.radians(h)); r["tint"], r["temp"] = float(np.clip(a - s["a"], -8, 8)), float(np.clip(b - s["b"], -8, 8))
        r["face_L"] = s["L"]
    elif m.get("near_grey_ab"): r["tint"], r["temp"] = float(np.clip(-.7 * m["near_grey_ab"][0], -6, 6)), float(np.clip(-.7 * m["near_grey_ab"][1], -6, 6))
    return r


def apply(bgr, c, k):
    """bgr float 0..1 (n,1,3) or image; c = correction, k = look."""
    x = lab(np.clip(bgr, 0, 1)); L, a, b = x[..., 0], x[..., 1], x[..., 2]
    w = smooth(L, 2, 30); a, b = a + c.get("tint", 0) * w, b + c.get("temp", 0) * w
    bi, wi = c["black_in"], max(c["white_in"], c["black_in"] + 20); y = np.clip((L - bi * .92) / (wi - bi * .92), 0, 1.15)
    if c.get("face_L") and k.get("face_L"):  # gamma that brings the face to the wanted brightness
        f = np.clip((c["face_L"] - bi) / (wi - bi), .05, .95); g = float(np.clip(np.log(np.clip((k["face_L"] - k["black"]) / (k["white"] - k["black"]), .05, .95)) / np.log(f), .6, 1.6)); y = np.where(y < 1, np.clip(y, 0, 1) ** g, y)
    s = k["contrast"]; piv = .5; y = np.where(y < 1, y + s * (y - piv) * (1 - np.abs(2 * np.clip(y, 0, 1) - 1) ** 1.5) * 1.3, y); y = np.where(y > .92, .92 + .08 * np.tanh((y - .92) / .08), y)
    L2 = k["black"] + y * (k["white"] - k["black"]) ; L2 = np.clip(L2, 0, 100)
    C = np.hypot(a, b); H = np.degrees(np.arctan2(b, a)) % 360; sk = np.exp(-.5 * (((H - 52 + 180) % 360 - 180) / 16) ** 2) * smooth(C, 6, 16) * (1 - smooth(C, 45, 65))
    cs = c.get("chroma_scale", 1) * k["sat"] * (1 + k["vibrance"] * (1 - np.clip(C / 60, 0, 1))); cs = cs * (1 - sk) + (1 + (cs - 1) * .45) * sk
    for hc, hw, dh, hs, dl in list(c.get("hue", [])) + list(k.get("hue", [])):
        m = np.exp(-.5 * (((H - hc + 180) % 360 - 180) / hw) ** 2) * smooth(C, 3, 12) * (1 - sk); H = H + dh * m; cs = cs * (1 + (hs - 1) * m); L2 = L2 + dl * m
    C2 = C * cs; C2 = np.where(C2 > 70, 70 + 25 * np.tanh((C2 - 70) / 25), C2); a2, b2 = C2 * np.cos(np.radians(H)), C2 * np.sin(np.radians(H)); lo, hi = 1 - smooth(L2, 8, 45), smooth(L2, 55, 92)
    a2 = a2 + k["shadow_ab"][0] * lo + k["high_ab"][0] * hi * (1 - .5 * sk); b2 = b2 + k["shadow_ab"][1] * lo + k["high_ab"][1] * hi * (1 - .5 * sk)
    return np.clip(unlab(np.stack([L2, a2, b2], -1)), 0, 1)


def cube(path, c, look, n=33, **over):
    k = {**LOOKS[look], **over} if isinstance(look, str) else {**LOOKS["neutral"], **look, **over}; g = np.linspace(0, 1, n); r = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 1, 3)  # B slowest, G, R fastest
    y = apply(r.astype(np.float32), c, k).reshape(-1, 3)[:, ::-1]
    with open(path, "w") as f: f.write(f"TITLE \"pse\"\nLUT_3D_SIZE {n}\n" + "\n".join("%.5f %.5f %.5f" % tuple(q) for q in y) + "\n")
    return k

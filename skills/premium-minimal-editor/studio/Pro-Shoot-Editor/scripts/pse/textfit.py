"""Real text sizes (same fonts, same letter spacing as the renderer), so text can be checked before rendering."""
from functools import lru_cache
from PIL import ImageFont
from lib import ROOT
F = {"Inter Tight": "InterTight-Variable.ttf", "Anton": "Anton-Regular.ttf", "Montserrat": "Montserrat-Variable.ttf", "DM Serif Display": "DMSerifDisplay-Regular.ttf", "Instrument Serif": "InstrumentSerif-Regular.ttf", "Playfair Display": "PlayfairDisplay-Variable.ttf", "Caveat": "Caveat-Variable.ttf", "Baloo 2": "Baloo2-Variable.ttf", "Archivo Black": "ArchivoBlack-Regular.ttf", "Bebas Neue": "BebasNeue-Regular.ttf", "Abril Fatface": "AbrilFatface-Regular.ttf", "Space Mono": "SpaceMono-Bold.ttf", "Noto Sans Devanagari": "NotoSansDevanagari-Variable.ttf"}


@lru_cache(256)
def font(name, weight):
    f = ("Poppins-ExtraBold.ttf" if weight >= 800 else "Poppins-Bold.ttf") if name == "Poppins" else F.get(name, F["Inter Tight"]); o = ImageFont.truetype(str(ROOT / "02_Assets" / "Fonts" / f), 200)
    try: ax = o.get_variation_axes(); o.set_variation_by_axes([weight if (a.get("name") or b"").lower().startswith(b"w") and a["maximum"] >= 700 else a["default"] for a in ax])
    except OSError: pass
    return o


def width(text, size, name="Inter Tight", weight=700, tracking=-.045):
    hi = any("\u0900" <= c <= "\u097f" for c in text); n = "Noto Sans Devanagari" if hi else name; w = font(n, weight).getlength(text) * size / 200; ls = tracking * size + 1.8 if name in ("Inter Tight", "Montserrat", "Poppins") else (0 if name == "Anton" else -.012 * size); return w + ls * len(text)


def fit(text, max_width, size, **k):
    """Largest size not above `size` that keeps the text inside max_width."""
    w = width(text, size, **k); return size if w <= max_width else int(size * max_width / w * .99)


def cluster_box(l, th):
    """(x0, y0, x1, y1, [(text, width, size)]) of a cluster layer."""
    T = dict(fontMain="Inter Tight", fontKey="Inter Tight", weightMain=700, weightKey=800, tracking=-.045); T.update(th or {}); R = []; H = 0
    for q in l["lines"]:
        key = q.get("role") == "key"; s = q.get("size", 150 if key else 76); t = " ".join(w["t"] for w in q["words"]); t = t.upper() if q.get("upper") else t; w = width(t, s, q.get("font", T["fontKey" if key else "fontMain"]), q.get("weight", T["weightKey" if key else "weightMain"]), T["tracking"]); h = s * q.get("leading", .92 if key else 1.); R.append((t, w, s, q.get("dx", 0), H + q.get("dy", 0), h)); H += h
    W = max(r[1] for r in R); al = l.get("align", "left"); x = l["x"] - (W / 2 if al == "center" else W if al == "right" else 0); y = l["y"] - (0 if l.get("anchorY") == "top" else H / 2)
    B = [(x + dx + ((W - w) / 2 if al == "center" else W - w if al == "right" else 0), y + a, x + dx + ((W - w) / 2 if al == "center" else W - w if al == "right" else 0) + w, y + a + h) for t, w, s, dx, a, h in R]; return min(b[0] for b in B), min(b[1] for b in B), max(b[2] for b in B), max(b[3] for b in B), [(r[0], round(r[1]), r[2]) for r in R]

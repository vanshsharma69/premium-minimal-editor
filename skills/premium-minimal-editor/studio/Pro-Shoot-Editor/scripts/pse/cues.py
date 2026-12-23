"""Cue sheet: every visible event of the timeline with one fitting sound. Sound comes last, when the picture is approved.
propose(tl) -> list of {at, event, kit, own, gain, why, keep}. It thins itself out: never two sounds within 0.16 s, never a sound on every caption."""
from lib import *
import kit
#        what appears            : (pack sound, own generated sound, gain for the own sound, priority 1..3, reason)
L = dict(stage=("whoosh-medium-soft", "swish", -3, 3, "scene change"), path=("writing-marker-draw", "paper", -4, 2, "line is drawn"), spiral=("writing-chalk-draw", "paper", -4, 2, "spiral is drawn"), ink=("foley-paper-slide", "paper", -2, 1, "ink figure appears"), photo=("foley-paper-touch", "paper", 0, 2, "photo lands"), quote=("tone-ding-low", "ding", -6, 1, "quote opens"),
  graph=("data-chart-reveal", "shimmer", -4, 2, "graph appears"), bars=("data-bar-grow", "pop", -2, 2, "bars grow"), chips=("pop-medium-in", "pop", 0, 2, "number pops in"), notify=("notification-message-in-soft", "ding", 0, 3, "message arrives"), timer=("time-stopwatch", "tick", 0, 2, "timer runs"), compare=("swish-soft", "swish", -3, 2, "comparison"), strip=("swipe-slow-soft", "swish", -4, 1, "cards slide"),
  orbit=("pop-small-in", "pop", -4, 1, "icons appear"), counter=("data-countup-short", "tick", 0, 2, "number counts up"), icons=("pop-small-in", "pop", -2, 2, "icons pop in"), pills=("pop-small-in", "pop", -2, 1, "tags pop in"), steptab=("click-snap-medium", "click", 0, 2, "chapter label"), chapter=("impact-medium-soft", "thud", -4, 3, "chapter card"), image=("foley-card-touch", "paper", -2, 2, "picture lands"),
  typed=("keyboard-typing-quick-short", "typing", 0, 2, "text is typed"), window=("click-mouse-soft", "click", 0, 2, "window opens"), marker=("writing-highlighter", "paper", -3, 2, "marker stroke"), endcard=("sting-minimal-short", "shimmer", 0, 3, "end card"), panel=("foley-card-slide", "swish", -4, 1, "panel slides in"), connector=("writing-pen-draw", "paper", -5, 1, "line connects"), arc=("shimmer-short-soft", "shimmer", -4, 1, "curved text"), halo=("shimmer-short-soft", "shimmer", -5, 1, "circle draws"))
T = dict(whip=("whoosh-fast-medium", "whoosh", 0, 3, "whip"), zoomblur=("move-zoom-in", "whoosh", 0, 3, "zoom"), flythrough=("whoosh-medium-medium", "whoosh", 0, 3, "fly through"), wipe=("swish-medium", "swish", 0, 3, "wipe"), tilt=("whoosh-medium-soft", "whoosh_low", -2, 3, "tilt"), flash=("mechanical-shutter-light", "shutter", 0, 3, "flash"), leak=("shimmer-medium-soft", "shimmer", -3, 2, "light leak"), invert=("digital-glitch-subtle", "glitch", 0, 2, "invert"), bars=("swish-medium", "swish", 0, 2, "bars"), shake=("impact-heavy-firm", "impact", -4, 3, "shake"), defocus=("reverse-whoosh-short-soft", "swish", -4, 1, "defocus"))


BIG = [("impact-heavy-firm", "thud", -3), ("impact-medium-soft", "impact", -10), ("impact-heavy-soft", "thud", -6), ("tone-ding-low", "ding", -8)]  # big words take turns, so they never sound like a machine gun


def events(tl):
    """(time, table row, label) of everything that starts to move."""
    E = [(t["at"] + (t["dur"] * t.get("pre", .5) if t["type"] in ("whip", "zoomblur", "tilt", "flythrough") else 0), T[t["type"]], f"transition {t['id']}") for t in tl["transitions"] if t["type"] in T]
    n = [-1]
    def item(q, at, name):
        c = q.get("camera") or []  # fast moves of a scene's camera
        for a, b in zip(c, c[1:]):
            d = max(abs(b.get("x", a.get("x", 0)) - a.get("x", b.get("x", 0))), abs(b.get("y", a.get("y", 0)) - a.get("y", b.get("y", 0)))); u = b["t"] - a["t"]
            if d > 700 and u < .6 and a["t"] > .3: E.append((at + a["t"] + u * .3, ("whoosh-fast-soft", "swish", -1, 3, "camera moves") if u < .35 else ("whoosh-medium-soft", "whoosh", -5, 3, "camera moves"), f"{name} camera {b['t']:g}"))
        if q["type"] in L: E.append((at + (q.get("draw") or [0])[0], L[q["type"]], name))
        if q["type"] == "cluster":
            for k in q["lines"]:
                if k.get("role") == "key" and k.get("size", 150) >= 190: n[0] += 1; E.append((at + k["words"][0].get("at", 0), (*BIG[n[0] % 4], 2, "big word"), name + " " + k["words"][0]["t"]))
        if q["type"] == "chips": E.extend((at + c.get("at", i * .18), (f"tone-step-{min(5, i + 1)}", "pop", 0, 2, "number pops in"), f"{name} {c['n']}") for i, c in enumerate(q["items"]) if i)
        if q["type"] == "graph": E.append((at + q["points"][-1][2], ("data-number-land", "click", 0, 3, "graph arrives"), name + " end"))
        if q["type"] == "words": E.extend((at + w["at"], ("click-snap-soft", "click", -3, 1, "word lands"), name + " " + w["t"]) for w in q["words"])
        for j, s in enumerate(q.get("items", []) if q["type"] == "stage" else []): item(s, at + s.get("at", 0), f"{name}/{s.get('id', s['type'])}")
    for l in tl["layers"]:
        if not l.get("off"): item(l, l["at"], l["id"])
    return sorted(E, key=lambda e: e[0])


def propose(tl, gap=.16, per_second=1.1):
    C = []; D = tl["project"]["duration"]
    for at, (k, own, g, pr, why), name in events(tl):
        if at > D - .05: continue
        c = dict(at=round(at, 3), event=name, kit=k, own=own, gain=g, priority=pr, why=why)
        if C and c["at"] - C[-1]["at"] < gap:
            if pr > C[-1]["priority"]: C[-1] = c
            continue
        if sum(q["kit"] == k for q in C[-3:]) >= 2 and pr < 3: continue  # the same sound three times in a row is noise
        C.append(c)
    while len(C) > max(4, D * per_second): i = min(range(len(C)), key=lambda i: (C[i]["priority"], (C[i + 1]["at"] if i + 1 < len(C) else D) - (C[i - 1]["at"] if i else 0))); C.pop(i)
    return C


def as_sfx(C): return [dict(id=f"cue{i+1:02d}", kind=f"kit:{c['kit']}", at=c["at"], purpose=c["why"], event=c["event"]) if not kit.why(c["kit"]) else dict(id=f"cue{i+1:02d}", kind=c["own"], at=c["at"], gain=c["gain"], purpose=c["why"], event=c["event"]) for i, c in enumerate(C)]

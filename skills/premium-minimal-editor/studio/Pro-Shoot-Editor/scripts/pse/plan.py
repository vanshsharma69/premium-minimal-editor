"""Scene plan page: one HTML file that shows, for every line of the script, 2-4 suggested scenes with a picture. The user reads, clicks, writes notes, and pastes the result in chat, or just says ok.
plan.json: {title, look, note, beats:[{from, to (seconds on the finished video or in the source), src (second in the source, for the picture), text, role: hook|announce|describe|problem|proof|list|cta, options:[{scene, name, what, why}], pick: 1}], assets:[{what, source, licence, size, cost}]}
scene = a name from knowledge/guides/scene_library.json, or "face" (speaker only, small camera move)."""
import base64, html
from lib import *
LIB = json.loads((PSE / "knowledge/guides/scene_library.json").read_text("utf-8")); BOOK = PSE / "components/lookbook"; slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
KIND = dict(face=("Speaker", "#8A93A6"), over=("Graphic on the speaker", "#F2A33A"), full=("Full-screen scene", "#2F6BFF"))
kind = lambda s: "face" if s == "face" else LIB[s]["kind"]


def check(p):
    E, W = [], []; B = p.get("beats", [])
    if len(B) < 3: E.append("a plan needs at least 3 beats")
    for i, b in enumerate(B, 1):
        o = b.get("options", [])
        if not 2 <= len(o) <= 4: E.append(f"beat {i}: give 2 to 4 options")
        for q in o:
            if q.get("scene") != "face" and q.get("scene") not in LIB: E.append(f"beat {i}: unknown scene '{q.get('scene')}'")
            if not q.get("what"): E.append(f"beat {i}: option '{q.get('name') or q.get('scene')}' does not say what is seen")
        if len({q.get("scene") for q in o}) < len(o): E.append(f"beat {i}: the options must be different scenes")
        if not 1 <= b.get("pick", 0) <= len(o): E.append(f"beat {i}: no recommended pick")
        if b["to"] <= b["from"]: E.append(f"beat {i}: ends before it starts")
    if E: return E, W
    K = [kind(b["options"][b["pick"] - 1]["scene"]) for b in B]; S = [b["options"][b["pick"] - 1]["scene"] for b in B]; D = [b["to"] - b["from"] for b in B]; T = sum(D); full = sum(d for d, k in zip(D, K) if k == "full") / T; run_ = 0
    for i, (b, k) in enumerate(zip(B, K), 1):
        if b.get("role") == "announce" and k == "full": W.append(f"beat {i}: a new point is announced, stay on the speaker; show it when it is described")
        run_ = run_ + D[i - 1] if k == "face" else 0
        if run_ > 5: W.append(f"beat {i}: {run_:.0f} s of plain speaker in a row")
        if D[i - 1] > 6: W.append(f"beat {i}: {D[i-1]:.0f} s with one idea, split it")
    if full > .65: W.append(f"{full:.0%} full-screen scenes: the speaker disappears")
    if T > 15 and full < .15: W.append(f"only {full:.0%} full-screen scenes: may look like a plain talking head")
    for s in set(S):
        if s != "face" and S.count(s) > max(2, len(S) // 4): W.append(f"'{s}' is used {S.count(s)} times")
    if not B[0].get("role") == "hook": W.append("the first beat should be the hook")
    return E, W


def b64(f): return "data:image/jpeg;base64," + base64.b64encode(Path(f).read_bytes()).decode()


def page(P, p):
    J = load(P / "project.json"); W = work(J["id"]) / "plan"; W.mkdir(parents=True, exist_ok=True); used = {}
    def thumb(t):
        f = W / f"{t:.2f}.jpg"
        if not f.exists(): run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", J["source"], "-frames:v", 1, "-vf", f"{sdr(probe(J['source']))}scale=-2:300", "-q:v", 5, f])
        return b64(f)
    h = lambda s: html.escape(str(s or "")); L = "ABCD"; T = p["beats"][-1]["to"] - p["beats"][0]["from"]
    strip = "".join(f'<a href="#b{i}" title="{h(b["text"])}" data-i="{i}" style="flex:{b["to"]-b["from"]:.2f}"></a>' for i, b in enumerate(p["beats"], 1)); C = []
    for i, b in enumerate(p["beats"], 1):
        O = ""
        for j, q in enumerate(b["options"]):
            s = q["scene"]; k = kind(s); im = f'<img src="{thumb(b.get("src", b["from"]))}" alt="">' if s == "face" else f'<img src="{b64(BOOK / (slug(s) + ".still.jpg"))}" alt="">' if (BOOK / (slug(s) + ".still.jpg")).exists() else ""; nm = q.get("name") or ("Speaker only" if s == "face" else LIB[s]["title"])
            O += f'<button type="button" class="o" data-i="{i}" data-l="{L[j]}" data-k="{k}" data-n="{h(nm)}" aria-pressed="{"true" if j + 1 == b["pick"] else "false"}">{im}<span class="t"><b>{L[j]}. {h(nm)}</b>{"<em>My pick</em>" if j + 1 == b["pick"] else ""}<span>{h(q["what"])}</span><small>{h(q.get("why"))}</small></span></button>'
        C.append(f'<section id="b{i}"><header><img src="{thumb(b.get("src", b["from"]))}" alt=""><div><p class="n">Part {i} · {b["from"]:.1f}–{b["to"]:.1f} s{" · " + h(b["role"]) if b.get("role") else ""}</p><p class="l">“{h(b["text"])}”</p></div></header><div class="os">{O}</div><textarea data-i="{i}" rows="1" aria-label="Your note for part {i}" placeholder="Want something else here? Write it."></textarea></section>')
    A = "".join(f'<tr><td>{h(a.get("what"))}</td><td>{h(a.get("source"))}</td><td>{h(a.get("licence"))}</td><td>{h(a.get("size"))}</td><td>{h(a.get("cost", "free"))}</td></tr>' for a in p.get("assets", [])); css = """
*{box-sizing:border-box}body{margin:0;background:#F4F3F0;color:#14161B;font:17px/1.5 'Segoe UI',system-ui,sans-serif}main{max-width:1060px;margin:auto;padding:36px 20px 150px}h1{font-size:34px;line-height:1.15;margin:0 0 8px;letter-spacing:-.02em}.sub{margin:0 0 22px;color:#555B68;max-width:62ch}
.strip{display:flex;gap:3px;height:50px;padding:12px 0;margin:0 0 4px;position:sticky;top:0;z-index:5;background:#F4F3F0}.strip a{border-radius:5px;min-width:4px}.key{display:flex;flex-wrap:wrap;gap:18px;font-size:14px;color:#555B68;margin:0 0 26px}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
section{background:#fff;border-radius:16px;padding:20px;margin:0 0 18px;scroll-margin-top:52px}header{display:flex;gap:16px;align-items:center;margin:0 0 16px}header img{height:96px;border-radius:8px}.n{margin:0;color:#6B7180;font-size:14px}.l{margin:2px 0 0;font-size:21px;line-height:1.3;font-weight:600}
.os{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px}.o{display:flex;gap:14px;text-align:left;background:#F7F7F5;border:3px solid transparent;border-radius:12px;padding:10px;font:inherit;color:inherit;cursor:pointer;align-items:flex-start}.o:hover{background:#EFEFEB}.o:focus-visible,textarea:focus-visible,.bar button:focus-visible{outline:3px solid #14161B;outline-offset:2px}.o[aria-pressed=true]{border-color:#2F6BFF;background:#EEF3FF}.o img{width:92px;border-radius:7px;flex:none}
.t{display:flex;flex-direction:column;gap:4px;font-size:15px;line-height:1.35}.t b{font-size:16px}.t em{font-style:normal;font-size:13px;font-weight:600;color:#1D4FD8}.t small{color:#6B7180;font-size:13.5px}textarea{width:100%;margin-top:12px;border:1px solid #D9D9D3;border-radius:10px;padding:10px 12px;font:inherit;font-size:15px;resize:vertical;background:#fff;color:inherit}
table{width:100%;border-collapse:collapse;font-size:15px}td,th{text-align:left;padding:8px 10px;border-bottom:1px solid #E6E6E1;vertical-align:top}.x{overflow-x:auto}.bar{position:fixed;left:0;right:0;bottom:0;background:#14161B;color:#fff;display:flex;gap:14px;justify-content:center;align-items:center;padding:14px 20px;flex-wrap:wrap}.bar button{border:0;border-radius:10px;padding:12px 22px;font:600 17px 'Segoe UI',system-ui;cursor:pointer;background:#2F6BFF;color:#fff}.bar span{font-size:15px}pre{white-space:pre-wrap;background:#fff;border-radius:12px;padding:16px;display:none}
@media(max-width:600px){h1{font-size:27px}header img{height:72px}.l{font-size:18px}}"""
    js = """const K=%s,$=(s,r=document)=>[...r.querySelectorAll(s)];function paint(){$('.o[aria-pressed=true]').forEach(o=>{const a=document.querySelector('.strip a[data-i="'+o.dataset.i+'"]');a.style.background=K[o.dataset.k]})}
$('.o').forEach(o=>o.onclick=()=>{$('.o[data-i="'+o.dataset.i+'"]').forEach(x=>x.setAttribute('aria-pressed',x===o));paint()});function text(){return 'My scene plan: '+$('.o[aria-pressed=true]').map(o=>{const n=document.querySelector('textarea[data-i="'+o.dataset.i+'"]').value.trim();return 'Part '+o.dataset.i+': '+o.dataset.l+' ('+o.dataset.n+')'+(n?' - note: '+n:'')}).join('; ')}
document.getElementById('c').onclick=async()=>{const t=text(),m=document.getElementById('m'),p=document.getElementById('p');try{await navigator.clipboard.writeText(t);m.textContent='Copied. Paste it in the chat.'}catch(e){p.style.display='block';p.textContent=t;getSelection().selectAllChildren(p);m.textContent='Select the text above and copy it.';p.scrollIntoView()}};paint()""" % json.dumps({k: v[1] for k, v in KIND.items()})
    doc = f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(p.get("title", P.name))}: scene plan</title><style>{css}</style><main><h1>{h(p.get("title", P.name))}</h1><p class="sub">{h(p.get("look"))} {h(p.get("note"))} My pick is already selected for each part. Happy with all of them? Just write “ok” in the chat.</p><nav class="strip" aria-label="Timeline">{strip}</nav><p class="key">' + "".join(f'<span><i style="background:{c}"></i>{n}</span>' for n, c in KIND.values()) + f'<span>{len(C)} parts, {T:.0f} seconds</span></p>{"".join(C)}' + (f'<section><p class="l">Pictures and sounds I would need</p><div class="x"><table><tr><th>What</th><th>From</th><th>Licence</th><th>Size</th><th>Cost</th></tr>{A}</table></div></section>' if A else "") + f'<pre id="p"></pre></main><div class="bar"><button id="c" type="button">Copy my plan</button><span id="m" role="status">Then paste it in the chat.</span></div><script>{js}</script></html>'
    o = P / "scene-plan.html"; o.write_text(doc, "utf-8"); return o

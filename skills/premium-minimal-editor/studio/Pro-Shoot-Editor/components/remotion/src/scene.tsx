/** Footage with camera, layout and subject matte; transitions; finishing. */
import React from 'react';
import {Img, staticFile, useVideoConfig} from 'remotion';
import {Clip, clamp, col, E, ez, keyAt, lerp, rnd, Transition, useT, useTl} from './core';

const pad = (n: number) => String(n).padStart(5, '0');
export const clipAt = (v: Clip[], t: number) => { for (let i = v.length - 1; i >= 0; i--) { const c = v[i], len = c.still ? c.out - c.in : (c.out - c.in) / (c.speed ?? 1); if (t >= c.at - 1e-4 && t < c.at + len + 1e-4) return c; } return undefined; };

/** Footage: frame-accurate picture of the active clip. `back` is drawn between background and subject. */
export const Footage: React.FC<{back?: React.ReactNode; hasBack: boolean; follow?: React.ReactNode; force?: Clip}> = ({back, hasBack, follow}) => {
  const {tl, base} = useTl(), t = useT(), {width: W, height: H} = useVideoConfig(), c = clipAt(tl.video, t); if (!c) return null;
  const s = tl.sources[c.source], fps = s.fps ?? 30, p = t - c.at, src = c.in + (c.still ? 0 : p * (c.speed ?? 1)), f = clamp(Math.floor(src * fps + 1e-3), 0, s.frames - 1) + 1, dir = `${base}/${c.source}`;
  const cam = keyAt(c.camera, p, {t: 0, scale: 1, fx: 0.5, fy: 0.42, dx: 0, dy: 0, rot: 0}), zoom = cam.scale * (1 + ((c.push ?? 0) / 100) * p), L = keyAt(c.layout, p, {t: 0, x: 0, y: 0, w: W, h: H, r: 0, border: 0, o: 1, rot: 0}), tr = keyAt(c.treat, p, {t: 0, blur: 0, bw: 0, dim: 0, subjectBw: 0, cutout: 0});
  const matte = (s.mattes ?? []).some(([a, b]: number[]) => src >= a - 1e-3 && src <= b + 1e-3), needSub = matte && (hasBack || tr.blur > 0 || tr.bw > 0 || tr.dim > 0 || tr.cutout > 0);
  const iw = s.width ?? W, ih = s.height ?? H, cover = Math.max(L.w / iw, L.h / ih), cw = iw * cover, ch = ih * cover, k = zoom, fx = cam.fx * cw, fy = cam.fy * ch;
  // Keep the focus point where it is in the window, but never show the picture's border.
  let ox = (L.w - cw) * cam.fx, oy = (L.h - ch) * cam.fy; ox += fx * (1 - k) + cam.dx; oy += fy * (1 - k) + cam.dy; if (!cam.free) { ox = Math.min(0, Math.max(L.w - cw * k, ox)); oy = Math.min(0, Math.max(L.h - ch * k, oy)); }
  const img: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: cw, height: ch, display: 'block'}, mir = c.mirror ? 'scaleX(-1)' : undefined;
  return (<div style={{position: 'absolute', left: L.x, top: L.y, width: L.w, height: L.h, borderRadius: L.r, overflow: 'hidden', opacity: L.o, transform: L.rot ? `rotate(${L.rot}deg)` : undefined, boxShadow: L.border || L.r ? `0 0 0 ${L.border}px ${col(tl.theme as any, tl.plate?.border, 'accent')}, 0 30px 80px rgba(0,0,0,.35)` : undefined}}>
    <div style={{position: 'absolute', left: 0, top: 0, width: cw, height: ch, transformOrigin: '0 0', transform: `translate(${ox}px,${oy}px) scale(${k}) ${cam.rot ? `rotate(${cam.rot}deg)` : ''}`}}>
      {tr.cutout < 1 ? <Img src={staticFile(`${dir}/f/${pad(f)}.jpg`)} style={{...img, transform: mir, filter: tr.bw > 0 && matte ? `grayscale(${tr.bw}) brightness(${1 - 0.1 * tr.bw})` : undefined}} /> : null}
      {tr.blur > 0 && matte ? <Img src={staticFile(`${dir}/b/${pad(f)}.jpg`)} style={{...img, transform: mir, opacity: tr.blur, filter: tr.bw > 0 ? `grayscale(${tr.bw})` : undefined}} /> : null}
      {tr.dim > 0 ? <div style={{...img, background: '#05070B', opacity: tr.dim}} /> : null}
      {tr.cutout > 0 ? <div style={{...img, background: col(tl.theme as any, tl.plate?.cutoutBg, 'paper'), opacity: tr.cutout}} /> : null}
      {/* text behind the subject keeps its place on the screen while the camera moves */}{back ? <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transformOrigin: '0 0', transform: `scale(${1 / k}) translate(${-ox - L.x}px,${-oy - L.y}px)`}}>{back}</div> : null}
      {needSub ? <Img src={staticFile(`${dir}/m/${pad(f)}.webp`)} style={{...img, transform: mir, filter: tr.subjectBw > 0 ? `grayscale(${tr.subjectBw})` : undefined}} /> : null}
      {follow ? <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transformOrigin: '0 0', transform: `scale(${cw / W})`}}>{follow}</div> : null}
    </div></div>);
};

/** Plate: what is behind the footage when it shrinks into a card. type colour|gradient|dots|grid */
export const Plate: React.FC = () => { const {tl, th} = useTl(), {width, height} = useVideoConfig(), p = tl.plate ?? {}, c = col(th, p.color, 'ink'), d = col(th, p.dot, 'rgba(255,255,255,.12)'); return <div style={{position: 'absolute', width, height, background: p.type === 'gradient' ? `linear-gradient(160deg, ${c}, ${col(th, p.color2, 'accent2')})` : c, ...(p.type === 'dots' ? {backgroundImage: `radial-gradient(${d} 3px, transparent 3.5px)`, backgroundSize: '46px 46px'} : p.type === 'grid' ? {backgroundImage: `linear-gradient(${d} 2px, transparent 2px), linear-gradient(90deg, ${d} 2px, transparent 2px)`, backgroundSize: '90px 90px'} : {})}} />; };

/** Style applied to the whole scene by transitions that bend the picture. `at` is the cut moment for whip/zoomblur/defocus/tilt. */
export const sceneFx = (ts: Transition[], t: number, W: number, H: number): React.CSSProperties => {
  const f: string[] = [], x: string[] = [];
  for (const q of ts) {
    const a = q.type === 'invert' || q.type === 'flash' ? q.at : q.at - q.dur * (q.pre ?? 0.45), p = (t - a) / q.dur; if (p < 0 || p >= 1) continue;
    const m = q.pre ?? 0.45, before = p < m, u = before ? E.in(p / m) : 1 - (E[q.ease ?? 'expoOut'] ?? E.expoOut)((p - m) / (1 - m)), dir = q.dir === 'left' ? -1 : q.dir === 'up' ? -1 : 1, vert = q.dir === 'up' || q.dir === 'down';
    if (q.type === 'invert') f.push('invert(1) hue-rotate(180deg) contrast(1.15)');
    if (q.type === 'flash') { const e = Math.pow(1 - p, q.curve ?? 2.2) * (q.amount ?? 1); f.push(`brightness(${1 + 1.6 * e}) contrast(${1 - 0.25 * e})`); }
    if (q.type === 'whip') { const d = (before ? 1 : -1) * dir * u * (vert ? H : W) * (q.amount ?? 0.55), n = [60, 90, 130].find((z) => z >= u * 130) ?? 130, sm = Math.max(2, Math.round((u * 40) / 2) * 2); x.push(vert ? `translateY(${d}px)` : `translateX(${d}px)`, `scale(${1 + 0.12 * u})`); if (u > 0.04) f.push(`url(#${vert ? 'vb' : 'hb'}${vert || u < 0.35 ? Math.min(40, sm) : n})`); }
    if (q.type === 'zoomblur') { x.push(`scale(${before ? 1 + u * (q.amount ?? 0.5) : 1 + u * (q.amount ?? 0.5) * 0.6})`); if (u > 0.03) f.push(`blur(${(u * (q.blur ?? 22)).toFixed(1)}px)`); }
    if (q.type === 'defocus') x.push(`scale(${1 + 0.09 * Math.min(1, u * 3)})`), f.push(`blur(${(u * (q.blur ?? 30)).toFixed(1)}px)`, `brightness(${1 + 0.12 * u})`);
    if (q.type === 'tilt') x.push(`perspective(1800px) rotateY(${dir * u * 34}deg) rotateZ(${dir * u * 9}deg) scale(${1 - 0.18 * u}) translateX(${-dir * u * 260}px)`);
    if (q.type === 'shake') { const e = 1 - p; x.push(`translate(${(rnd('x', Math.floor(t * 30)) - 0.5) * 2 * (q.amount ?? 14) * e}px, ${(rnd('y', Math.floor(t * 30)) - 0.5) * 2 * (q.amount ?? 14) * e}px) scale(1.02)`); }
  }
  return {filter: f.join(' ') || undefined, transform: x.join(' ') || undefined, transformOrigin: '50% 45%'};
};

/** While a whip moves the picture sideways, mirrored copies fill the empty side. */
export const whipDir = (ts: Transition[], t: number): '' | 'x' | 'y' => { for (const q of ts) if (q.type === 'whip') { const p = (t - q.at + q.dur * (q.pre ?? 0.45)) / q.dur; if (p >= 0 && p < 1) return q.dir === 'up' || q.dir === 'down' ? 'y' : 'x'; } return ''; };

/** Overlays drawn on top: flash light, light leak, colour wipes, disc wipe, fly-through subject, bars. */
export const TransitionOverlay: React.FC = () => {
  const {tl, th, base} = useTl(), t = useT(), {width: W, height: H} = useVideoConfig();
  return <>{tl.transitions.map((q) => {
    const start = q.type === 'flash' ? q.at : q.at - q.dur * (q.pre ?? 0.5), p = (t - start) / q.dur; if (p < 0 || p >= 1) return null;
    if (q.type === 'flash') return <div key={q.id} style={{position: 'absolute', inset: 0, background: col(th, q.color, '#fff'), opacity: Math.pow(1 - p, (q.curve ?? 2.2) + 0.2) * (q.amount ?? 1) * 0.85}} />;
    if (q.type === 'leak') { const m = q.pre ?? 0.5, k = Math.min(1, Math.sin(Math.PI * (p < m ? (0.5 * p) / m : 0.5 + (0.5 * (p - m)) / (1 - m))) + (q.bounce ?? 0) * Math.exp(-Math.pow((t - q.at - (q.bounceAt ?? 0.1)) / 0.035, 2))), c1 = q.color ?? '255,122,46', c2 = q.color2 ?? '255,64,120', X = lerp(-20, 115, E.sine(p)); return <div key={q.id} style={{position: 'absolute', inset: 0, mixBlendMode: 'screen', opacity: k * (q.amount ?? 1), background: `radial-gradient(60% 70% at ${X}% 40%, rgba(${c1},1), rgba(${c1},.65) 35%, transparent 75%), radial-gradient(45% 55% at ${X - 28}% 72%, rgba(${c2},.95), transparent 72%), radial-gradient(30% 34% at ${X + 6}% 30%, rgba(255,244,214,1), transparent 70%)`}} />; }
    if (q.type === 'wipe') { const cs: string[] = q.colors ?? ['accent', 'paper'], n = cs.length, vert = q.dir === 'up' || q.dir === 'down', sgn = q.dir === 'left' || q.dir === 'up' ? -1 : 1; const at = (i: number) => sgn * lerp(-108, 108, E.inOut(clamp(p * (1 + 0.22 * (n - 1)) - 0.22 * i))); return <React.Fragment key={q.id}>{cs.map((c, i) => { const pos = at(i), gap = i < n - 1 ? Math.max(0, Math.abs(at(i + 1) - pos) - 99) : 0 /* each band reaches to the next one, so the old scene never shows between them */; return <div key={i} style={{position: 'absolute', inset: 0, ...(vert ? {top: sgn > 0 ? `${-gap}%` : 0, bottom: sgn < 0 ? `${-gap}%` : 0} : {left: sgn > 0 ? `${-gap}%` : 0, right: sgn < 0 ? `${-gap}%` : 0}), background: col(th, c), transform: vert ? `translateY(${(pos / 100) * H}px)` : `translateX(${(pos / 100) * W}px) skewX(${-sgn * 6}deg) scaleX(1.12)`}} />; })}</React.Fragment>; }
    if (q.type === 'flythrough') { const s = tl.sources[q.source], f = Math.floor(q.t * (s.fps ?? 30)) + 1, k = E.in(p); return <Img key={q.id} src={staticFile(`${base}/${q.source}/m/${pad(f)}.webp`)} style={{position: 'absolute', left: 0, top: 0, width: W, height: H, transformOrigin: '50% 40%', transform: `translate(${lerp(-0.7, 0.9, p) * W * (q.dir === 'left' ? -1 : 1)}px, ${lerp(0.25, -0.1, p) * H}px) scale(${lerp(2.2, 4.6, k)})`, filter: `blur(${lerp(16, 30, k)}px)`}} />; }
    if (q.type === 'bars') return <React.Fragment key={q.id}>{Array.from({length: q.n ?? 6}, (_, i) => { const u = E.inOut(clamp(p * 1.5 - i * 0.08)), v = u < 0.5 ? u * 2 : 2 - u * 2; return <div key={i} style={{position: 'absolute', top: 0, height: H, left: (i * W) / (q.n ?? 6) - 1, width: W / (q.n ?? 6) + 2, background: col(th, q.color, 'ink'), transformOrigin: u < 0.5 ? '50% 0' : '50% 100%', transform: `scaleY(${v})`}} />; })}</React.Fragment>;
    return null;
  })}</>;
};

/** Vignette sits on the picture, under cards and text, so light cards stay clean. */
export const Vignette: React.FC = () => { const {tl} = useTl(), v = tl.finish?.vignette; return v ? <div style={{position: 'absolute', inset: 0, background: `radial-gradient(75% 62% at 50% 45%, transparent 55%, rgba(0,0,0,${v}))`}} /> : null; };

/** Finish: fine grain, optional letterbox and safe-area guide. */
export const Finish: React.FC = () => {
  const {tl} = useTl(), t = useT(), {width: W, height: H, fps} = useVideoConfig(), q = tl.finish ?? {}, seed = Math.floor(t * fps) % 97;
  return <>{q.grain ? <svg width={W} height={H} style={{position: 'absolute', inset: 0, opacity: q.grain, mixBlendMode: 'overlay'}}><filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves={2} seed={seed} stitchTiles="stitch" /><feColorMatrix type="saturate" values="0" /></filter><rect width="100%" height="100%" filter="url(#grain)" /></svg> : null}
    {q.fadeIn && t < q.fadeIn ? <div style={{position: 'absolute', inset: 0, background: '#000', opacity: 1 - t / q.fadeIn}} /> : null}{q.fadeOut && t > tl.project.duration - q.fadeOut ? <div style={{position: 'absolute', inset: 0, background: '#000', opacity: ez('linear', (t - tl.project.duration + q.fadeOut) / q.fadeOut)}} /> : null}
    {q.guides ? <div style={{position: 'absolute', inset: 0, borderTop: `${H * 0.12}px solid rgba(255,0,80,.22)`, borderBottom: `${H * 0.2}px solid rgba(255,0,80,.22)`, borderRight: `${W * 0.12}px solid rgba(255,0,80,.16)`, borderLeft: `${W * 0.06}px solid rgba(255,0,80,.16)`, boxSizing: 'border-box'}} /> : null}</>;
};

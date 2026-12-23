/** Type components: kinetic clusters, arc text, typed text, markers, and all caption modes. */
import React from 'react';
import {useVideoConfig} from 'remotion';
import {Anim, animStyle, clamp, col, E, ez, fontCss, Layer, lerp, rnd, shadow, Theme, useT, useTl} from './core';

const isKey = (s?: string) => s === 'key';
/** Paint for a word: plain colour or gradient, optional moving light sweep. */
const paint = (th: Theme, c: string | string[] | undefined, d: string, sweep: number | null): React.CSSProperties => {
  const a = Array.isArray(c) ? c.map((x) => col(th, x)) : [col(th, c, d)];
  if (a.length === 1 && sweep === null) return {color: a[0]};
  const g = a.length > 1 ? `linear-gradient(100deg, ${a.join(', ')})` : `linear-gradient(${a[0]},${a[0]})`;
  const s = sweep === null ? '' : `linear-gradient(105deg, transparent ${sweep - 16}%, rgba(255,255,255,.75) ${sweep}%, transparent ${sweep + 16}%), `;
  return {backgroundImage: s + g, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent'};
};

/** KineticCluster: a poster-like block. lines: [{words:[{t, at}], role:'lead'|'key', size, dx, dy, color, font, weight, skew, upper}] */
export const Cluster: React.FC<{l: Layer}> = ({l}) => {
  const {th} = useTl(), t = useT() - l.at, {fps} = useVideoConfig(), ends = l.dur - t;
  const al = l.align ?? 'left', drift = 1 + (l.drift ?? 0.012) * (t / Math.max(l.dur, 0.1)), tilt = l.rotate ?? 0;
  return (<div style={{position: 'absolute', left: l.x, top: l.y, transform: `translate(${al === 'center' ? '-50%' : al === 'right' ? '-100%' : '0'}, ${l.anchorY === 'top' ? '0' : '-50%'}) rotate(${tilt}deg) scale(${drift})`, transformOrigin: 'center', opacity: l.opacity ?? 1, textAlign: al, width: 'max-content'}}>
    {l.lines.map((q: any, i: number) => {
      const key = isKey(q.role), size = q.size ?? (key ? 150 : 76), sweepOn = q.sweep ?? (key && l.sweep), en: Anim = {...(key ? {type: 'blur-slide', frames: 7, dy: 46, blur: 24, ease: 'out'} : {type: 'blur-slide', frames: 6, dy: 24, blur: 12, ease: 'out'}), ...(l.enter ?? {}), ...(q.enter ?? {})} as Anim;
      return (<div key={i} style={{whiteSpace: 'nowrap', lineHeight: q.leading ?? (key ? 0.92 : 1.0), fontSize: size, transform: `translate(${q.dx ?? 0}px, ${q.dy ?? 0}px)`, position: 'relative', zIndex: key ? 1 : 2, textTransform: q.upper ? 'uppercase' : undefined, ...fontCss(th, q.font ?? (key ? th.fontKey : th.fontMain), q.weight ?? (key ? th.weightKey : th.weightMain)), fontStyle: q.italic ? 'italic' : undefined}}>
        {q.words.map((w: any, j: number) => {
          const p = t - (w.at ?? 0); const st = animStyle(en, p, ends, fps, l.exit ?? {type: 'fade', frames: 4});
          const c = w.color ?? q.color ?? (key ? ['accent', 'accent2'] : 'text'); const sw = sweepOn ? lerp(-30, 135, clamp((p - 0.25) / (l.sweepTime ?? 1.4))) : null;
          return (<span key={j} style={{display: 'inline-block', marginRight: j < q.words.length - 1 ? '0.2em' : 0, ...st}}>
            <span style={{display: 'inline-block', transform: q.skew ? `skewX(${-q.skew}deg)` : undefined, padding: '0.12em 0.05em 0.2em', margin: '-0.12em -0.05em -0.2em', filter: l.glow ? `drop-shadow(0 0 ${l.glow}px ${col(th, 'accent2')}99)` : l.shadow === false ? undefined : `drop-shadow(0 4px 14px rgba(0,0,0,${l.shadow ?? 0.42}))`, ...paint(th, c, 'text', sw)}}>{w.t}</span></span>);
        })}
      </div>);
    })}
  </div>);
};

/** ArcText: letters on a circle segment. radius < 0 bends the other way. */
export const ArcText: React.FC<{l: Layer}> = ({l}) => {
  const {th} = useTl(), t = useT() - l.at, {fps} = useVideoConfig(), size = l.size ?? 84, R = l.radius ?? 420, up = R > 0, r = Math.abs(R), chars = Array.from(l.text as string), adv = l.spacing ?? 0.56;
  const wd = chars.map((c) => (c === ' ' ? 0.3 : /[iIl1.,'!|]/.test(c) ? 0.32 : /[mwMW]/.test(c) ? 0.86 : /[A-Z]/.test(c) ? 0.68 : adv) * size), total = wd.reduce((a, b) => a + b, 0); let acc = -total / 2;
  return (<div style={{position: 'absolute', left: l.x, top: l.y, transform: `rotate(${(l.rotate ?? 0) + (l.spin ?? 0) * t}deg)`}}>{chars.map((c, i) => {
    const m = acc + wd[i] / 2; acc += wd[i]; const a = m / r, x = Math.sin(a) * r, y = up ? r - Math.cos(a) * r : Math.cos(a) * r - r, word = (l.text as string).slice(0, i).split(' ').length - 1, at = l.ats?.[word] ?? i * (l.stagger ?? 0.02);
    return (<span key={i} style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) rotate(${((up ? 1 : -1) * a * 180) / Math.PI}deg)`}}><span style={{display: 'inline-block', fontSize: size, color: col(th, l.color), textShadow: l.shadow === false ? undefined : shadow(0.8), ...fontCss(th, l.font ?? 'Baloo 2', l.weight ?? 800), ...animStyle({type: 'pop', frames: 7, overshoot: 1, ...(l.enter ?? {})}, t - at, l.dur - t, fps, l.exit ?? {type: 'fade', frames: 4})}}>{c}</span></span>);
  })}</div>);
};

/** TypedText: text typed letter by letter with a cursor. */
export const TypedText: React.FC<{l: Layer}> = ({l}) => {
  const {th} = useTl(), t = useT() - l.at, {fps} = useVideoConfig(), ch = Array.from(l.text as string), n = Math.floor(clamp((t - (l.delay ?? 0)) * (l.cps ?? 22), 0, ch.length)), typing = n > 0 && n < ch.length, blink = typing || Math.floor(t * 2) % 2 === 0;
  return (<div style={{position: 'absolute', left: l.x, top: l.y, width: l.w, fontSize: l.size ?? 60, lineHeight: 1.15, color: col(th, l.color), textAlign: l.align ?? 'left', transform: l.align === 'center' ? 'translateX(-50%)' : undefined, ...fontCss(th, l.font, l.weight), ...(l.dur - t < 0.13 ? {opacity: (l.dur - t) / 0.13} : {})}}>{ch.slice(0, n).join('')}<span style={{display: 'inline-block', width: '0.07em', height: '0.95em', background: col(th, l.cursor, 'accent'), marginLeft: '0.06em', verticalAlign: '-0.12em', opacity: blink && l.cursor !== 'none' ? 1 : 0}} /></div>);
};

/** Marker: hand-drawn circle, underline or highlight box that draws itself. */
export const Marker: React.FC<{l: Layer}> = ({l}) => {
  const {th} = useTl(), t = useT() - l.at, k = ez('out', t / (l.draw ?? 0.32)), w = l.w ?? 300, h = l.h ?? 120, c = col(th, l.color, 'danger'), o = clamp((l.dur - t) / 0.12), sw = l.stroke ?? 9;
  const d = l.shape === 'underline' ? `M4 ${h * 0.7} C ${w * 0.3} ${h * 0.45}, ${w * 0.65} ${h * 0.95}, ${w - 4} ${h * 0.55}` : `M ${w * 0.62} ${h * 0.06} C ${w * 0.2} ${-h * 0.04}, ${-w * 0.03} ${h * 0.3}, ${w * 0.04} ${h * 0.6} C ${w * 0.1} ${h * 1.02}, ${w * 0.75} ${h * 1.06}, ${w * 0.95} ${h * 0.62} C ${w * 1.06} ${h * 0.3}, ${w * 0.8} ${h * 0.02}, ${w * 0.42} ${h * 0.1}`;
  if (l.shape === 'highlight') return <div style={{position: 'absolute', left: l.x, top: l.y, width: w * k, height: h, background: c, borderRadius: 6, opacity: o * (l.opacity ?? 0.85), mixBlendMode: l.blend ?? 'multiply'}} />;
  return <svg style={{position: 'absolute', left: l.x, top: l.y, overflow: 'visible', opacity: o}} width={w} height={h}><path d={d} fill="none" stroke={c} strokeWidth={sw} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - k} /></svg>;
};

// ---------------------------------------------------------------- captions
type W = {w: string; at: number; end: number; key?: boolean}; type Chunk = {at: number; end: number; words: W[]; y?: number; x?: number; size?: number; mode?: string; color?: string};
/** Captions: mode line | single | stack | pill | plain | box | serif | mix (sans, key words bigger in italic serif). One chunk is on screen at a time. */
export const Captions: React.FC = () => {
  const {tl, th} = useTl(), t = useT(), {fps, width} = useVideoConfig(), c = tl.captions; if (!c?.chunks) return null;
  const k: Chunk | undefined = c.chunks.find((q: Chunk) => t >= q.at - 1e-4 && t < q.end); if (!k) return null;
  const s = {mode: 'line', size: 62, y: 1330, x: width / 2, maxWidth: 800, dim: 0.38, keyScale: 1.7, lead: 0, ...(c.style ?? {})} as any, mode = k.mode ?? s.mode, y = k.y ?? s.y, x = k.x ?? s.x, size = k.size ?? s.size, p = t - k.at, left = k.end - t, plain = mode === 'plain';
  const wrap: React.CSSProperties = {position: 'absolute', left: x, top: y, transform: 'translate(-50%,-50%)', width: s.maxWidth, textAlign: 'center', fontSize: size, lineHeight: s.leading ?? 1.08, color: col(th, k.color ?? s.color, 'text'), textShadow: s.shadow === false ? undefined : '0 2px 5px rgba(0,0,0,.45), 0 5px 26px rgba(0,0,0,.45)', ...fontCss(th, s.font, s.weight)};
  const on = (w: W) => t >= w.at - s.lead - 1e-4;
  if (mode === 'single' || mode === 'pill') {
    const i = Math.max(0, k.words.map((w) => on(w)).lastIndexOf(true)), w = k.words[i], q = t - Math.max(k.at, w.at - s.lead);
    if (mode === 'single') return <div style={wrap}><span style={{color: w.key ? col(th, s.keyColor, 'accent') : undefined, display: 'inline-block', ...animStyle({type: 'none', ...(s.enter ?? {})}, q, 9, fps)}}>{w.w}</span></div>;
    return <div style={{...wrap, textShadow: undefined}}><span style={{display: 'inline-block', padding: '0.18em 0.5em 0.24em', borderRadius: '0.42em', background: w.key ? col(th, s.keyColor, 'accent') : col(th, s.box, 'rgba(38,40,46,.82)'), color: w.key ? col(th, s.onKey, 'ink') : '#fff', transform: `scale(${lerp(0.92, 1, E.expoOut(clamp((q * fps + 1) / 4)))})`}}>{w.w}</span></div>;
  }
  if (mode === 'stack') {
    const ks = k.words.map((w, i) => (w.key ? i : -1)).filter((i) => i >= 0), a = ks.length ? ks[0] : k.words.length, b = ks.length ? ks[ks.length - 1] : k.words.length, parts = [k.words.slice(0, a), k.words.slice(a, b + 1), k.words.slice(b + 1)];
    const L = (ws: W[], big: boolean, al: number) => ws.length ? <div style={{fontSize: big ? size * s.keyScale : size, lineHeight: big ? 0.98 : 1.02, transform: `translateX(${al}px)`, whiteSpace: 'nowrap', color: big ? col(th, s.keyColor, 'accent') : undefined, position: 'relative', zIndex: big ? 1 : 2, ...(big ? fontCss(th, th.fontKey, th.weightKey) : {})}}>{ws.map((w, i) => <span key={i} style={{display: 'inline-block', marginRight: i < ws.length - 1 ? '0.2em' : 0, ...animStyle({type: 'blur-slide', frames: big ? 5 : 4, dy: big ? 26 : 14, blur: big ? 10 : 6, ...(s.enter ?? {})}, t - (w.at - s.lead), 9, fps)}}>{w.w}</span>)}</div> : null;
    const bigW = parts[1].map((w) => w.w).join(' ').length * size * s.keyScale * 0.25;
    return <div style={{...wrap, opacity: clamp(left * fps / 2)}}>{L(parts[0], false, -Math.min(120, bigW * 0.45))}{L(parts[1], true, 0)}{L(parts[2], false, Math.min(120, bigW * 0.45))}</div>;
  }
  return (<div style={{...wrap, opacity: clamp((left * fps) / 2), ...(plain ? {WebkitTextStroke: `${size * 0.14}px rgba(0,0,0,.9)`, paintOrder: 'stroke fill', textShadow: undefined} as any : {})}}>{k.words.map((w, i) => {
    const o = on(w), active = o && (i === k.words.length - 1 || !on(k.words[i + 1])), q = t - (w.at - s.lead);
    let st: React.CSSProperties = {};
    if (mode === 'line') st = {opacity: o ? lerp(s.dim, 1, clamp((q * fps + 1) / 2)) : s.dim, color: w.key && o ? col(th, s.keyColor, 'accent') : undefined};
    if (mode === 'serif') st = animStyle({type: 'rise', frames: 9, dy: 18, ...(s.enter ?? {})}, q, 9, fps);
    if (mode === 'mix') st = animStyle({type: 'focus', frames: 5, blur: 10, ...(s.enter ?? {})}, t - Math.min(w.at - s.lead, k.at + i * (s.flow ?? 0.09)), 9, fps); // the line fills quickly, so it never looks off-centre
    if (mode === 'box') st = {padding: '0 0.14em 0.06em', margin: '0 -0.14em', borderRadius: '0.18em', background: active ? col(th, s.keyColor, 'accent') : 'transparent', color: active ? col(th, s.onKey, 'ink') : undefined, textShadow: active ? 'none' : undefined};
    return <span key={i}><span style={{display: 'inline-block', ...(w.key && mode === 'serif' ? {fontFamily: `'Instrument Serif'`, fontStyle: 'italic', color: col(th, s.keyColor, 'accent')} : {}), ...(w.key && mode === 'mix' ? {fontFamily: `'Instrument Serif', 'Noto Sans Devanagari'`, fontStyle: 'italic', fontWeight: 400, fontSize: '1.42em', lineHeight: 0.8, letterSpacing: '-0.02em', color: col(th, s.keyColor, 'text')} : {}), ...st}}>{w.w}</span>{i < k.words.length - 1 ? ' ' : ''}</span>;
  })}</div>);
};
void rnd;

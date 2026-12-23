/** Shared types, easing, theme, fonts and animation helpers. Nothing here knows about one specific video. */
import React from 'react';
import {continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export type Theme = {accent: string; accent2: string; ink: string; paper: string; text: string; danger: string; fontMain: string; fontKey: string; weightMain: number; weightKey: number; tracking: number; [k: string]: any};
export type Anim = {type?: 'blur-slide' | 'focus' | 'pop' | 'rise' | 'fade' | 'scale-blur' | 'drop' | 'wipe' | 'none'; frames?: number; dx?: number; dy?: number; blur?: number; overshoot?: number; stagger?: number; ease?: string};
export type Key = {t: number; ease?: string; [k: string]: any};
export type Layer = {id: string; type: string; at: number; dur: number; z?: 'back' | 'front' | 'top'; follow?: boolean; enter?: Anim; exit?: Anim; x?: number; y?: number; [k: string]: any};
export type Clip = {id: string; source: string; in: number; out: number; at: number; speed?: number; camera?: Key[]; push?: number; layout?: Key[]; treat?: Key[]; mirror?: boolean; still?: boolean};
export type Transition = {id: string; type: string; at: number; dur: number; [k: string]: any};
export type Timeline = {schema: string; project: {id: string; fps: number; width: number; height: number; duration: number; [k: string]: any}; theme: Theme; plate?: any; sources: Record<string, any>; video: Clip[]; layers: Layer[]; captions?: any; transitions: Transition[]; finish?: any; [k: string]: any};

export const DEF: Theme = {accent: '#FFD23A', accent2: '#FF8A00', ink: '#0E1116', paper: '#F7F5EC', text: '#FFFFFF', danger: '#D81E34', fontMain: 'Inter Tight', fontKey: 'Inter Tight', weightMain: 700, weightKey: 800, tracking: -0.045};
export const Ctx = React.createContext<{tl: Timeline; th: Theme; base: string}>(null as any);
/** All layer types by name (filled in Edit.tsx), so scenes can hold other layers. */
export const REG: Record<string, React.FC<{l: Layer}>> = {};
export const useTl = () => React.useContext(Ctx);
export const col = (th: Theme, c?: string, d = 'text'): string => { const k = c ?? d; return (th as any)[k] ?? k; };
/** Readable colour on top of c: ink on light colours, white on dark ones. vis = c itself, or ink if c is too light to be seen on white. */
const lum = (c: string) => { const m = /^#?([0-9a-f]{6})/i.exec(c); if (!m) return 0; const v = parseInt(m[1], 16); return (0.299 * (v >> 16) + 0.587 * ((v >> 8) & 255) + 0.114 * (v & 255)) / 255; };
export const onCol = (c: string, ink = '#0E1116') => (lum(c) > 0.62 ? ink : '#FFFFFF');
export const visCol = (c: string, ink = '#0E1116') => (lum(c) > 0.62 ? ink : c);
export const useT = () => { const f = useCurrentFrame(); const {fps} = useVideoConfig(); return f / fps; };

export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const E: Record<string, (x: number) => number> = {
  linear: (x) => x, hold: () => 0,
  in: (x) => x * x * x, out: (x) => 1 - Math.pow(1 - x, 3), inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  expoOut: (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x)), expoIn: (x) => (x <= 0 ? 0 : Math.pow(2, 10 * x - 10)),
  sine: (x) => 0.5 - Math.cos(Math.PI * x) / 2, back: (x) => 1 + 2.1 * Math.pow(x - 1, 3) + 1.1 * Math.pow(x - 1, 2), softBack: (x) => 1 + 1.6 * Math.pow(x - 1, 3) + 0.6 * Math.pow(x - 1, 2),
};
export const ez = (n: string | undefined, x: number) => (E[n ?? 'inOut'] ?? E.inOut)(clamp(x));

/** Interpolate any numeric fields of a key list at time t. The ease belongs to the key we travel TO. */
export const keyAt = (keys: Key[] | undefined, t: number, d: Record<string, any>): any => {
  if (!keys?.length) return d;
  const full = keys.reduce<any[]>((a, k) => { a.push({...(a.length ? a[a.length - 1] : d), ...k}); return a; }, []);
  if (t <= full[0].t) return full[0];
  for (let i = 1; i < full.length; i++) if (t < full[i].t) {
    const a = full[i - 1], b = full[i], k = ez(b.ease, (t - a.t) / Math.max(1e-6, b.t - a.t)), o: any = {...a};
    for (const n in b) if (typeof b[n] === 'number' && typeof a[n] === 'number' && n !== 't') o[n] = lerp(a[n], b[n], k);
    return o;
  }
  return full[full.length - 1];
};

/** Repeatable pseudo-random number from any seed values. */
export const rnd = (...s: (number | string)[]) => { let h = 2166136261; for (const c of s.join('|')) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 13; h = Math.imul(h, 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

/** One element's entry/exit style. p0 = seconds since entry, p1 = seconds until it must be gone. */
export const animStyle = (a: Anim | undefined, p0: number, p1: number, fps: number, ex?: Anim): React.CSSProperties => {
  const q = {type: 'blur-slide', frames: 5, dx: 0, dy: 26, blur: 14, overshoot: 0, ...(a ?? {})} as Required<Anim>;
  if (p0 < -1e-6) return {opacity: 0};
  const go = (r: Required<Anim>, x: number, out: boolean): {tx: number; ty: number; s: number; o: number; bx: number; by: number; b: number; clip?: string} => {
    const k = out ? E.in(x) : r.type === 'pop' ? (r.overshoot ? 1 - E.back(x) : 1 - E.out(x)) : 1 - (E[r.ease ?? 'expoOut'] ?? E.expoOut)(x), z = {tx: 0, ty: 0, s: 1, o: 1, bx: 0, by: 0, b: 0} as any;
    const vis = out ? 1 - x : clamp(x * 2.2);
    if (r.type === 'none') return {...z, o: out && x >= 1 ? 0 : 1};
    if (r.type === 'fade') return {...z, o: out ? 1 - x : x};
    if (r.type === 'rise') return {...z, ty: k * r.dy, o: out ? 1 - x : x};
    if (r.type === 'pop') return {...z, s: 1 - 0.45 * k, o: vis};
    if (r.type === 'drop') return {...z, ty: -Math.abs(r.dy) * k * 3, o: vis, by: r.blur * k};
    if (r.type === 'scale-blur') return {...z, s: 1 + 0.6 * k, o: vis, b: r.blur * k};
    if (r.type === 'focus') return {...z, s: 1 - 0.14 * k, o: vis, b: r.blur * k};
    if (r.type === 'wipe') return {...z, clip: out ? `inset(-20% -5% -20% ${100 * x}%)` : `inset(-20% ${100 * (1 - E.out(x))}% -20% -5%)`};
    return {...z, tx: r.dx * k, ty: r.dy * k, o: vis, bx: Math.abs(r.dx) > Math.abs(r.dy) ? r.blur * k : 0, by: Math.abs(r.dx) > Math.abs(r.dy) ? 0 : r.blur * k};
  };
  const n = q.frames / fps; let v = go(q, n <= 0 ? 1 : clamp((p0 + 1 / fps) / n), false);
  if (ex && ex.type !== undefined || ex?.frames) { const e = {...q, frames: 5, ...ex} as Required<Anim>, m = e.frames / fps; if (p1 < m) v = go({...e, dy: -e.dy, dx: -e.dx}, clamp(1 - p1 / m), true); }
  const f = [v.b > 0.4 ? `blur(${v.b.toFixed(1)}px)` : '', v.bx > 0.8 ? `url(#hb${Math.min(40, Math.round(v.bx / 2) * 2)})` : '', v.by > 0.8 ? `url(#vb${Math.min(40, Math.round(v.by / 2) * 2)})` : ''].filter(Boolean).join(' ');
  return {opacity: v.o, transform: `translate(${v.tx.toFixed(2)}px,${v.ty.toFixed(2)}px) scale(${v.s.toFixed(4)})`, filter: f || undefined, clipPath: v.clip};
};

/** Directional blur filters, shared by text, cards and whips. */
export const Filters: React.FC = () => (<svg width={0} height={0} style={{position: 'absolute'}}><defs>
  {Array.from({length: 20}, (_, i) => (i + 1) * 2).map((n) => (<React.Fragment key={n}>
    <filter id={`hb${n}`} x="-60%" y="-10%" width="220%" height="120%"><feGaussianBlur stdDeviation={`${n} 0`} /></filter>
    <filter id={`vb${n}`} x="-10%" y="-60%" width="120%" height="220%"><feGaussianBlur stdDeviation={`0 ${n}`} /></filter></React.Fragment>))}
  {[60, 90, 130].map((n) => (<filter key={n} id={`hb${n}`} x="-30%" y="0%" width="160%" height="100%"><feGaussianBlur stdDeviation={`${n} 0`} edgeMode="duplicate" /></filter>))}
</defs></svg>);

const FONTS: [string, string, string, string?][] = [['Inter Tight', 'InterTight-Variable.ttf', '100 900'], ['Anton', 'Anton-Regular.ttf', '400'], ['Poppins', 'Poppins-Bold.ttf', '700'], ['Poppins', 'Poppins-ExtraBold.ttf', '800'], ['Montserrat', 'Montserrat-Variable.ttf', '100 900'], ['DM Serif Display', 'DMSerifDisplay-Regular.ttf', '400'], ['Instrument Serif', 'InstrumentSerif-Italic.ttf', '400', 'italic'], ['Instrument Serif', 'InstrumentSerif-Regular.ttf', '400'], ['Playfair Display', 'PlayfairDisplay-Variable.ttf', '400 900'], ['Caveat', 'Caveat-Variable.ttf', '400 700'], ['Baloo 2', 'Baloo2-Variable.ttf', '400 800'], ['Noto Sans Devanagari', 'NotoSansDevanagari-Variable.ttf', '100 900'], ['Archivo Black', 'ArchivoBlack-Regular.ttf', '400'], ['Bebas Neue', 'BebasNeue-Regular.ttf', '400'], ['Abril Fatface', 'AbrilFatface-Regular.ttf', '400'], ['Space Mono', 'SpaceMono-Bold.ttf', '700']];
let loaded = false;
export const loadFonts = () => {
  if (loaded || typeof document === 'undefined') return; loaded = true;
  const h = delayRender('fonts', {timeoutInMilliseconds: 60000});
  Promise.all(FONTS.map(([n, f, w, s]) => new FontFace(n, `url(${staticFile('fonts/' + f)})`, {weight: w, style: s ?? 'normal'}).load().then((x) => { (document.fonts as any).add(x); }).catch((e) => console.error('font missing', f, String(e))))).then(() => continueRender(h));
};
/** Letter spacing is tight on big words and normal on small ones (the 1.8 px offset does that). */
/** Hindi characters fall back to Noto Sans Devanagari in every style. */
export const fam = (f: string) => `'${f}', 'Noto Sans Devanagari', 'Segoe UI Emoji', sans-serif`;
export const fontCss = (th: Theme, f?: string, w?: number): React.CSSProperties => { const n = f ?? th.fontMain; const tight = n === 'Inter Tight' || n === 'Montserrat' || n === 'Poppins'; return {fontFamily: fam(n), fontWeight: w ?? th.weightMain, letterSpacing: tight ? `calc(${th.tracking}em + 1.8px)` : `${n === 'Anton' ? 0 : -0.012}em`, fontKerning: 'normal'}; };
export const shadow = (k = 1) => `0 ${2 * k}px ${6 * k}px rgba(0,0,0,.35), 0 ${8 * k}px ${34 * k}px rgba(0,0,0,.38)`;

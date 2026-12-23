/** Edit: draws one complete video from timeline.json. No timing or text is written here. */
import React from 'react';
import {AbsoluteFill, useVideoConfig} from 'remotion';
import {Ctx, DEF, Filters, Layer, loadFonts, REG, Timeline, useT} from './core';
import {ArcText, Captions, Cluster, Marker, TypedText} from './text';
import {ChapterCard, Connector, Counter, Disc, EndCard, IconCards, ImageCard, LowerThird, Panel, Pills, RangeBar, Rect, Shade, StepTab, Waveform, Window} from './cards';
import {Bars, Chips, Compare, Dot, Graph, Halo, Ink, LowBlur, Notify, Orbit, PathDraw, Photo, Quote, Spiral, Stage, Strip, Surface, Timer, Words} from './stage';
import {Finish, Footage, Plate, sceneFx, TransitionOverlay, Vignette, whipDir} from './scene';
loadFonts();

export const COMPONENTS: Record<string, React.FC<{l: Layer}>> = {cluster: Cluster, arc: ArcText, typed: TypedText, marker: Marker, icons: IconCards, pills: Pills, steptab: StepTab, lowerthird: LowerThird, counter: Counter, range: RangeBar, panel: Panel, image: ImageCard, chapter: ChapterCard, connector: Connector, window: Window, waveform: Waveform, endcard: EndCard, disc: Disc, shade: Shade, rect: Rect,
  stage: Stage, path: PathDraw, dot: Dot, spiral: Spiral, halo: Halo, ink: Ink, photo: Photo, quote: Quote, graph: Graph, bars: Bars, chips: Chips, notify: Notify, timer: Timer, compare: Compare, strip: Strip, orbit: Orbit, words: Words, lowblur: LowBlur, surface: Surface};
Object.assign(REG, COMPONENTS);
/** Group: several layers that share position, camera keys and visibility. */
const Draw: React.FC<{l: Layer}> = ({l}) => { const C = COMPONENTS[l.type]; if (!C) throw new Error(`Unknown layer type "${l.type}" (${l.id})`); return <C l={l} />; };

/** Caption zone, shade and texture always lie under the other graphics, whatever their place in the list. */
const under = (l: Layer) => (l.type === 'surface' ? 0 : l.type === 'lowblur' || l.type === 'shade' ? 1 : 2);
export const Edit: React.FC<{timeline: Timeline; base: string}> = ({timeline: tl, base}) => {
  const t = useT(), {width: W, height: H} = useVideoConfig(), th = {...DEF, ...(tl.theme ?? {})}, on = tl.layers.filter((l) => !l.off && t >= l.at - 1e-4 && t < l.at + l.dur - 1e-4).sort((a, b) => under(a) - under(b)), pick = (f: (l: Layer) => boolean) => on.filter(f).map((l) => <Draw key={l.id} l={l} />);
  const backs = pick((l) => l.z === 'back'), fol = pick((l) => !!l.follow && l.z !== 'back'), fx = sceneFx(tl.transitions, t, W, H), wd = whipDir(tl.transitions, t);
  return (<Ctx.Provider value={{tl, th, base}}><AbsoluteFill style={{background: tl.plate?.color ? ((th as any)[tl.plate.color] ?? tl.plate.color) : '#000', overflow: 'hidden'}}><Filters />
    <AbsoluteFill style={fx}><Plate />{wd ? [-1, 1].map((k) => <AbsoluteFill key={k} style={{transform: wd === 'x' ? `translateX(${k * (W - 2)}px) scaleX(-1)` : `translateY(${k * (H - 2)}px) scaleY(-1)`}}><Footage hasBack={false} /></AbsoluteFill>) : null}<Footage hasBack={backs.length > 0} back={backs.length ? backs : null} follow={fol.length ? fol : null} /><Vignette />{pick((l) => (l.z ?? 'front') === 'front' && !l.follow && !l.steady)}</AbsoluteFill>
    {pick((l) => (l.z ?? 'front') === 'front' && !l.follow && !!l.steady)}<Captions /><TransitionOverlay />{pick((l) => l.z === 'top')}<Finish /></AbsoluteFill></Ctx.Provider>);
};

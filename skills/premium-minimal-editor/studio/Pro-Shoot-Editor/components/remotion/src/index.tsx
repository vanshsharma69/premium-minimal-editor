import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Edit} from './Edit';
const empty: any = {schema: 'pse-timeline/1', project: {id: 'empty', fps: 30, width: 1080, height: 1920, duration: 1}, theme: {}, sources: {}, video: [], layers: [], transitions: []};
registerRoot(() => <Composition id="Edit" component={Edit as any} durationInFrames={30} fps={30} width={1080} height={1920} defaultProps={{timeline: empty, base: ''}} calculateMetadata={({props}: any) => { const p = props.timeline.project; return {durationInFrames: Math.max(1, Math.round(p.duration * p.fps)), fps: p.fps, width: p.width, height: p.height}; }} />);

/** Render driver. Uses the Remotion packages already installed in motion/remotion (nothing is downloaded).
 *  node render.mjs bundle
 *  node render.mjs stills <timeline.json> <mediaDir> <outDir> <t1,t2,...> [scale]
 *  node render.mjs video  <timeline.json> <mediaDir> <out.mp4> [--from s --to s --crf 16 --scale 1 --workers 4]
 * The browser is the one already installed in motion/remotion. If it is missing the script stops: it must never download one (user rule: ask before installing).
 * mediaDir holds <source>/f|m|b frames and any images used by the timeline.
 */
import {createRequire} from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import crypto from 'node:crypto'; import {fileURLToPath} from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), PSE = path.resolve(here, '../..'), RM = path.resolve(PSE, '../motion/remotion'), req = createRequire(path.join(RM, 'package.json'));
const {bundle} = req('@remotion/bundler'), {renderStill, renderMedia, selectComposition, openBrowser} = req('@remotion/renderer');
const CACHE = process.env.PSE_CACHE ?? path.join(os.homedir(), '.cache', 'pro-shoot-editor'), SRC = path.join(PSE, 'components', 'remotion', 'src');
const hash = () => { const h = crypto.createHash('sha1'); for (const f of fs.readdirSync(SRC).sort()) h.update(fs.readFileSync(path.join(SRC, f))); return h.digest('hex').slice(0, 12); };
export const getBundle = async () => {
  const out = path.join(CACHE, 'bundle', hash()); if (fs.existsSync(path.join(out, 'ready'))) return out;
  const pub = path.join(CACHE, 'public'); fs.mkdirSync(path.join(pub, 'fonts'), {recursive: true}); const F = path.resolve(PSE, '../02_Assets/Fonts'); for (const f of fs.readdirSync(F)) if (/\.(ttf|otf|woff2?)$/i.test(f)) fs.copyFileSync(path.join(F, f), path.join(pub, 'fonts', f));
  const X = path.join(PSE, 'components', 'textures'); fs.mkdirSync(path.join(pub, 'textures'), {recursive: true}); for (const f of fs.readdirSync(X)) fs.copyFileSync(path.join(X, f), path.join(pub, 'textures', f));
  const t = Date.now(); await bundle({entryPoint: path.join(SRC, 'index.tsx'), outDir: out, publicDir: pub, enableCaching: true, webpackOverride: (c) => ({...c, resolve: {...c.resolve, modules: [path.join(RM, 'node_modules'), 'node_modules']}, resolveLoader: {...(c.resolveLoader ?? {}), modules: [path.join(RM, 'node_modules'), 'node_modules']}})});
  fs.writeFileSync(path.join(out, 'ready'), ''); console.log(`bundle ${((Date.now() - t) / 1000).toFixed(1)}s`);
  const dirs = fs.readdirSync(path.join(CACHE, 'bundle')).map((d) => path.join(CACHE, 'bundle', d)).filter((d) => d !== out).sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs); for (const d of dirs.slice(2)) fs.rmSync(d, {recursive: true, force: true});
  return out;
};
/** Hard-link the project's media into the bundle (same drive, no copy). */
const link = (from, to) => { fs.mkdirSync(to, {recursive: true}); for (const e of fs.readdirSync(from, {withFileTypes: true})) { const a = path.join(from, e.name), b = path.join(to, e.name); if (e.isDirectory()) link(a, b); else { const s = fs.statSync(a); if (fs.existsSync(b)) { const o = fs.statSync(b); if (o.ino === s.ino && o.size === s.size) continue; fs.rmSync(b); } try { fs.linkSync(a, b); } catch { fs.copyFileSync(a, b); } } } };
const [mode, ...file3] = process.argv.slice(2), [tlFile, media, out] = file3.slice(0, 3).map((x) => (x && x !== '-' ? path.resolve(x) : x)), rest = file3.slice(3), opt = (n, d) => { const i = rest.indexOf('--' + n); return i < 0 ? d : rest[i + 1]; };
fs.mkdirSync(CACHE, {recursive: true}); process.chdir(CACHE); // build cache goes to the cache drive, not into the project
const serveUrl = await getBundle(); if (mode === 'bundle') process.exit(0);
const timeline = JSON.parse(fs.readFileSync(tlFile, 'utf-8')), base = timeline.project.id.replace(/[^\w-]/g, '_'); if (media !== '-') link(media, path.join(serveUrl, 'public', base));
const inputProps = {timeline, base}, chromiumOptions = {gl: 'angle'}, browserExecutable = path.join(RM, 'node_modules', '.remotion', 'chrome-headless-shell', 'win64', 'chrome-headless-shell-win64', 'chrome-headless-shell.exe'), onBrowserDownload = () => { throw new Error('Blocked: Remotion tried to download a browser. Ask the user first.'); }, log = (l) => { if (l.type === 'error' || /font missing/.test(l.text)) console.log('PAGE', l.text.slice(0, 300)); }, t0 = Date.now();
if (!fs.existsSync(browserExecutable)) { console.error('Browser not found: ' + browserExecutable + '. Nothing was downloaded. Ask the user before installing one.'); process.exit(2); }
const browser = await openBrowser('chrome', {chromiumOptions, browserExecutable, onBrowserDownload}), composition = await selectComposition({browserExecutable, onBrowserDownload, serveUrl, id: 'Edit', inputProps, puppeteerInstance: browser, chromiumOptions, onBrowserLog: log});
if (mode === 'stills') { const fps = timeline.project.fps, list = rest[0].split(',').map(Number), scale = Number(rest[1] ?? 0.5); fs.mkdirSync(out, {recursive: true}); let i = 0; await Promise.all([0, 1, 2].map(async () => { while (i < list.length) { const t = list[i++]; await renderStill({browserExecutable, onBrowserDownload, serveUrl, composition, frame: Math.min(composition.durationInFrames - 1, Math.round(t * fps)), output: path.join(out, `${t.toFixed(2).padStart(6, '0')}.jpeg`), imageFormat: 'jpeg', jpegQuality: 88, inputProps, puppeteerInstance: browser, scale, onBrowserLog: log, chromiumOptions}); } })); }
else { const fps = timeline.project.fps, a = Math.round(Number(opt('from', 0)) * fps), b = Math.min(composition.durationInFrames - 1, Math.round(Number(opt('to', 1e9)) * fps) - 1); let last = 0; await renderMedia({browserExecutable, onBrowserDownload, serveUrl, composition, codec: 'h264', outputLocation: out, inputProps, muted: true, concurrency: Number(opt('workers', 4)), crf: Number(opt('crf', 15)), scale: Number(opt('scale', 1)), x264Preset: opt('preset', 'veryfast'), pixelFormat: 'yuv420p', colorSpace: 'bt709', imageFormat: 'jpeg', jpegQuality: 95, frameRange: [a, b], chromiumOptions, puppeteerInstance: browser, onBrowserLog: log, onProgress: ({progress}) => { if (progress - last > 0.24) { last = progress; console.log(`${Math.round(progress * 100)}% ${((Date.now() - t0) / 1000).toFixed(0)}s`); } }}); }
await browser.close({silent: true}); console.log(`${mode} done ${((Date.now() - t0) / 1000).toFixed(1)}s`); process.exit(0);

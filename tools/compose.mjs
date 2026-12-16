// compose.mjs — rendered shot frames + on-screen text + grain/vignette -> final frames -> mp4 (with audio if given)
//   node tools/compose.mjs stories/heist --q=final [--w=1920 --h=1080] [--audio=stories/heist/mix.wav] [--out=stories/heist/out.mp4]
//   node tools/compose.mjs stories/heist --q=draft --still=12.5 --out=x.png       (one composed frame)
//   node tools/compose.mjs stories/heist --q=draft --sheet=2 --out=sheet.jpg       (contact sheet every 2 s)
import { chromium } from 'playwright';
import { spawnSync } from 'node:child_process';
import { resolve, join, dirname, relative } from 'node:path';
import { mkdirSync, rmSync, existsSync, readFileSync, statSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const [, , story, ...rest] = process.argv;
const opt = Object.fromEntries(rest.map(a => { const s = a.replace(/^--/, ''), i = s.indexOf('='); return i < 0 ? [s, ''] : [s.slice(0, i), s.slice(i + 1)]; }));
const plan = JSON.parse(readFileSync(join(story, 'plan.json'), 'utf8'));
const asp = plan.aspect || [16, 9];
const W = +(opt.w ?? (asp[0] > asp[1] ? 1920 : 1080)), H = +(opt.h ?? Math.round(W * asp[1] / asp[0]));
const q = opt.q || 'final', workers = +(opt.workers ?? 3);
const page = resolve(HERE, '../engine/html/compose.html');
const planRel = relative(dirname(page), resolve(story, 'plan.json'));
const url = `file://${page}?plan=${encodeURI(planRel)}&q=${q}&w=${W}&h=${H}`;

async function open() {
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  p.on('console', m => { if (m.type() === 'error') console.error('[page]', m.text()); });
  p.on('pageerror', e => console.error('[page error]', e.message));
  await p.goto(url); await p.waitForFunction(() => window.READY === true, null, { timeout: 60000 });
  return { b, p };
}
const shot = async (p, t, path, type = 'jpeg') => { await p.evaluate(t => window.seek(t), t); await p.locator('#st').screenshot({ path, type, ...(type === 'jpeg' ? { quality: 94 } : {}) }); };
const dur = plan.frames / plan.fps;

if (opt.still) { const { b, p } = await open(); await shot(p, +opt.still, opt.out, opt.out.endsWith('.png') ? 'png' : 'jpeg'); await b.close(); console.log('still ->', opt.out); process.exit(0); }
if (opt.sheet) {
  const every = +opt.sheet, tmp = resolve(opt.out + '.d'); rmSync(tmp, { recursive: true, force: true }); mkdirSync(tmp, { recursive: true });
  const { b, p } = await open(); let i = 0;
  const times = opt.mid ? plan.shots.map(s => (s.s + s.e) / 2) : Array.from({ length: Math.floor(dur / every) }, (_, k) => k * every + every / 2);
  for (const t of times) await shot(p, t, join(tmp, `s_${String(i++).padStart(3, '0')}.jpg`));
  await b.close();
  const cols = +(opt.cols || 4), rows = Math.ceil(i / cols);
  spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '1', '-i', join(tmp, 's_%03d.jpg'), '-vf', `scale=${opt.tw || 480}:-1,tile=${cols}x${rows}:padding=4:color=black`, '-frames:v', '1', opt.out], { stdio: 'inherit' });
  console.log('sheet ->', opt.out, i, 'frames'); process.exit(0);
}

const N = plan.frames, tmp = resolve(story, `composed_${q}`); mkdirSync(tmp, { recursive: true });
const fp = i => join(tmp, `c_${String(i).padStart(5, '0')}.jpg`);
// a cached composed frame is reused only if it is newer than the plan, the text page AND the rendered frame under it
const mt = f => { try { return statSync(f).mtimeMs; } catch { return Infinity; } };
const baseT = Math.max(mt(resolve(story, 'plan.json')), mt(fileURLToPath(new URL('../engine/html/compose.html', import.meta.url))));
const srcOf = i => { for (const s of plan.shots) if (i >= s.f0 && i < s.f0 + s.frames) return resolve(story, 'render', q, s.uid, `f_${String(i - s.f0 + 1).padStart(4, '0')}.png`); return null; };
const fresh = i => { const c = mt(fp(i)); if (c === Infinity) return false; const src = srcOf(i); return c > baseT && (!src || c > mt(src)); };
let done = 0; const t0 = Date.now();
await Promise.all(Array.from({ length: workers }, async (_, w) => {
  const { b, p } = await open();
  for (let i = w; i < N; i += workers) { if (!opt.force && fresh(i)) { done++; continue; } await shot(p, i / plan.fps, fp(i)); if (++done % 48 === 0) process.stdout.write(`\r${done}/${N}`); }
  await b.close();
}));
for (let i = 0; i < N; i++) if (!existsSync(fp(i))) { console.error('missing composed frame', i); process.exit(1); }
const out = opt.out || join(story, `out_${q}.mp4`);
const a = ['-y', '-loglevel', 'error', '-framerate', String(plan.fps), '-i', join(tmp, 'c_%05d.jpg')];
if (opt.audio) a.push('-i', opt.audio);
a.push('-c:v', 'libx264', '-preset', 'slow', '-crf', q === 'final' ? '16' : '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart');
if (opt.audio) a.push('-c:a', 'aac', '-b:a', '256k', '-shortest');
a.push(out);
const r = spawnSync('ffmpeg', a, { stdio: 'inherit' });
console.log(`\ncomposed ${N} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${out}`); process.exit(r.status || 0);

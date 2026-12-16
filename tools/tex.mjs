// tex.mjs — render HTML to PNG (prop textures: phone screens, cards, documents, maps; and overlay frames).
//   node tools/tex.mjs in.html out.png --w=1170 --h=2532 [--transparent] [--q=key=val&k2=v2]
//   node tools/tex.mjs --batch jobs.json        (jobs: [{in, out, w, h, transparent, q}]) — one browser for all
import { chromium } from 'playwright';
import { resolve, dirname } from 'node:path';
import { mkdirSync, readFileSync } from 'node:fs';

const args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter(a => a.startsWith('--')).map(a => { const s = a.slice(2), i = s.indexOf('='); return i < 0 ? [s, true] : [s.slice(0, i), s.slice(i + 1)]; }));
const pos = args.filter(a => !a.startsWith('--'));
const jobs = opt.batch ? JSON.parse(readFileSync(pos[0] || opt.batch, 'utf8'))
  : [{ in: pos[0], out: pos[1], w: +(opt.w || 1080), h: +(opt.h || 1920), transparent: !!opt.transparent, q: opt.q || '' }];

const b = await chromium.launch({ args: ['--allow-file-access-from-files', '--font-render-hinting=none'] });
for (const j of jobs) {
  const p = await b.newPage({ viewport: { width: +j.w, height: +j.h }, deviceScaleFactor: 1 });
  p.on('pageerror', e => console.error('[page error]', j.in, e.message));
  await p.goto('file://' + resolve(j.in) + (j.q ? '?' + j.q : ''));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(60);
  mkdirSync(dirname(resolve(j.out)), { recursive: true });
  await p.screenshot({ path: j.out, omitBackground: !!j.transparent });
  await p.close();
  console.log('tex ->', j.out);
}
await b.close();

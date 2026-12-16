#!/usr/bin/env python3
"""render.py — render every shot's frames (resumable; a fresh Blender per chunk so memory never builds up).

    python3 tools/render.py stories/heist --q draft            # all shots
    python3 tools/render.py stories/heist --q final --only 05_messages,06_orders --chunk 48
Frames -> stories/<x>/render/<q>/<uid>/f_0001.png ... Re-running skips finished frames. Then compose:
    node tools/compose.mjs stories/heist --q=final --audio=stories/heist/mix_en.wav
Speed on an M1 (16:9): draft ~0.6 s/frame, check ~1.5 s, final ~4-6 s (1600x900).
"""
import argparse, json, subprocess, sys, time, shutil
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
BL = '/Applications/Blender.app/Contents/MacOS/Blender' if sys.platform == 'darwin' else (shutil.which('blender') or 'blender')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('story'); ap.add_argument('--q', default='draft'); ap.add_argument('--only', default='')
    ap.add_argument('--chunk', type=int, default=72); ap.add_argument('--blender', default=BL)
    a = ap.parse_args(); st = Path(a.story).resolve(); plan = json.loads((st / 'plan.json').read_text())
    only = [x for x in a.only.split(',') if x]; T0 = time.time(); total = sum(s['frames'] for s in plan['shots'] if not only or s['uid'] in only); done = 0
    for s in plan['shots']:
        if only and s['uid'] not in only: continue
        d = st / 'render' / a.q / s['uid']; d.mkdir(parents=True, exist_ok=True)
        for f0 in range(1, s['frames'] + 1, a.chunk):
            f1 = min(s['frames'], f0 + a.chunk - 1)
            if all((d / f'f_{f:04d}.png').exists() for f in range(f0, f1 + 1)): done += f1 - f0 + 1; continue
            t = time.time()
            r = subprocess.run([a.blender, '-b', '--factory-startup', '-P', str(SK / 'engine' / 'film.py'), '--', str(st), s['uid'], a.q, str(f0), str(f1)],
                               capture_output=True, text=True)
            if r.returncode or 'Traceback' in r.stdout + r.stderr:
                print(f"ERROR {s['uid']} {f0}-{f1}\n" + '\n'.join((r.stdout + r.stderr).splitlines()[-15:])); sys.exit(1)
            done += f1 - f0 + 1; el = time.time() - T0
            print(f"{s['uid']:<18} {f0:4d}-{f1:4d}  {(time.time() - t) / (f1 - f0 + 1):5.2f} s/f   {done}/{total}  eta {el / done * (total - done) / 60:5.1f} min", flush=True)
    print(f'render done in {(time.time() - T0) / 60:.1f} min')

if __name__ == '__main__': main()

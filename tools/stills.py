#!/usr/bin/env python3
"""stills.py — one still per shot (fast look check before any real render) + a contact sheet.

    python3 tools/stills.py stories/heist [--q draft] [--at 0.5] [--only 05_messages,06_orders] [--cols 4]
Writes stories/<x>/stills/<uid>.png and stories/<x>/stills/sheet.jpg (shot uid printed on each tile).
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

SK = Path(__file__).resolve().parent.parent
BL = '/Applications/Blender.app/Contents/MacOS/Blender' if sys.platform == 'darwin' else 'blender'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('story'); ap.add_argument('--q', default='draft'); ap.add_argument('--at', type=float, default=0.5)
    ap.add_argument('--only', default=''); ap.add_argument('--cols', type=int, default=4); ap.add_argument('--blender', default=BL)
    a = ap.parse_args(); st = Path(a.story).resolve(); plan = json.loads((st / 'plan.json').read_text())
    out = st / 'stills'; out.mkdir(exist_ok=True); only = [x for x in a.only.split(',') if x]
    fails = []
    for s in plan['shots']:
        if only and s['uid'] not in only: continue
        t = (s['e'] - s['s']) * a.at; p = out / f"{s['uid']}.png"; t0 = time.time()
        r = subprocess.run([a.blender, '-b', '--factory-startup', '-P', str(SK / 'engine' / 'film.py'), '--', str(st), s['uid'], a.q, f'--still={t:.3f}', f'--out={p}'],
                           capture_output=True, text=True)
        ok = p.exists() and r.returncode == 0 and 'Traceback' not in r.stdout + r.stderr
        print(f"{s['uid']:<18} {'ok ' if ok else 'ERR'} {time.time() - t0:5.1f}s")
        if not ok:
            fails.append(s['uid']); err = [l for l in (r.stdout + r.stderr).splitlines() if 'Error' in l or 'line ' in l or 'Traceback' in l]
            print('   ', '\n    '.join(err[-8:]))
    tiles = sorted(out.glob('[0-9][0-9]_*.png'))
    if tiles:
        lst = out / 'list.txt'; lst.write_text(''.join(f"file '{t}'\n" for t in tiles))
        rows = (len(tiles) + a.cols - 1) // a.cols
        vf = (f"scale=480:-1,drawtext=text='%{{metadata\\:lavf.image2dec.source_basename}}':x=8:y=8:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.5,"
              f"tile={a.cols}x{rows}:padding=4:color=black")
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-vf', f"scale=480:-1,tile={a.cols}x{rows}:padding=4:color=black", '-frames:v', '1', str(out / 'sheet.jpg')])
        print('sheet ->', out / 'sheet.jpg')
    if fails: print('FAILED:', ', '.join(fails)); sys.exit(1)

if __name__ == '__main__': main()

#!/usr/bin/env python3
"""textures.py — render every prop texture a story lists (stories/<x>/textures.json) with one browser.

textures.json: {"swift_strip.png": {"html": "doc", "w": 700, "h": 4200, "d": {...}},          # d -> ?d=<json>
                "icon_bank.png":   {"html": "face", "w": 600, "h": 800, "q": {"ic": "bank", "l1": "BANK"}, "transparent": true},
                "lock.png":        {"html": "lockscreen", "w": 900, "h": 1913, "q": {"time": "2:13", "n": [[...]]}}}
html = a template in engine/html/ (doc, face, slab, lockscreen) or a path to your own .html.
    python3 tools/textures.py stories/heist [--only name.png]
"""
import json, subprocess, sys, tempfile, urllib.parse
from pathlib import Path

SK = Path(__file__).resolve().parent.parent

def main():
    st = Path(sys.argv[1]); only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    spec = json.loads((st / 'textures.json').read_text()); jobs = []
    (st / 'tex').mkdir(exist_ok=True)
    for name, t in spec.items():
        if only and name != only: continue
        html = t['html']; p = SK / 'engine' / 'html' / f'{html}.html'
        if not p.exists(): p = (st / html).resolve()
        q = dict(t.get('q', {}))
        if 'd' in t: q['d'] = json.dumps(t['d'])
        q = {k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in q.items()}
        jobs.append({'in': str(p), 'out': str(st / 'tex' / name), 'w': t.get('w', 1024), 'h': t.get('h', 1024),
                     'transparent': t.get('transparent', False), 'q': urllib.parse.urlencode(q, quote_via=urllib.parse.quote)})
    jf = Path(tempfile.mkstemp(suffix='.json')[1]); jf.write_text(json.dumps(jobs))
    r = subprocess.run(['node', str(SK / 'tools' / 'tex.mjs'), '--batch', str(jf)], cwd=SK)
    sys.exit(r.returncode)

if __name__ == '__main__': main()

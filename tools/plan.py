#!/usr/bin/env python3
"""plan.py — script.json + timing_<lang>.json -> plan.json (absolute shot list + on-screen text list).

    python3 tools/plan.py stories/heist [--lang en] [--fps 24]

script.json beats (besides the voice text):
  "shots": [{"id": "city"}, {"id": "clock", "cut": "printer", "args": {...}}]
      first shot starts with the beat; others CUT when the voice says the `cut` word ("printer", or "printer#2" = 2nd time).
      "cut": "+1.4" = 1.4 s after the beat starts.
  "text":  [{"style": "date", "text": "4 FEB 2016", "at": "Thursday", "until": "+2.5", "pos": "tl"}]
      at/until: a word, "word+0.8", "+sec" (from the beat start for at, from `at` for until) or "end" (end of the beat).
The film = lead (silence before the first word) + voice + tail (held last shot).
"""
import argparse, json, re
from pathlib import Path

def find(words, beat, key, after=0.0):
    """time of a word inside a beat window (case-insensitive prefix), '#n' = nth hit"""
    key = str(key); nth = 0
    if '#' in key: key, n = key.split('#'); nth = int(n) - 1
    k = key.lower()
    hits = [w for w in words if beat['s'] - 0.05 <= w['s'] < beat['e'] + 0.05 and re.sub(r"[^\w$%]", "", w['w'].lower()).startswith(re.sub(r"[^\w$%]", "", k)) and w['s'] >= after - 1e-6]
    if len(hits) <= nth: raise SystemExit(f"plan: word '{key}' not found in beat {beat['id']} (words: {' '.join(w['w'] for w in words if beat['s'] <= w['s'] < beat['e'])})")
    return hits[nth]['s']

def when(spec, words, beat, base):
    if spec is None: return None
    s = str(spec)
    if s == 'end': return beat['e']
    if s.startswith('+'): return base + float(s[1:])
    m = re.match(r'^(.*[^+\-])([+\-]\d*\.?\d+)$', s)        # "word+0.8" = 0.8 s after the word starts
    if m and not m.group(1).startswith('+'): return find(words, beat, m.group(1)) + float(m.group(2))
    return find(words, beat, s)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('story'); ap.add_argument('--lang', default='en')
    ap.add_argument('--fps', type=int, default=24); ap.add_argument('--lead', type=float, default=0.5); ap.add_argument('--tail', type=float, default=1.6)
    a = ap.parse_args(); st = Path(a.story)
    script = json.loads((st / 'script.json').read_text()); timing = json.loads((st / f'timing_{a.lang}.json').read_text())
    L = a.lead
    words = [dict(w, s=w['s'] + L, e=w['e'] + L) for w in timing['words']]
    beats = [dict(b, s=b['s'] + L, e=b['e'] + L) for b in timing['beats']]
    dur = timing['dur'] + L + a.tail
    beats[0]['s'] = 0.0; beats[-1]['e'] = dur
    cuts, texts, sfx = [], [], []
    for sb, tb in zip(script['beats'], beats):
        for i, sh in enumerate(sb.get('shots', [])):
            t = tb['s'] if i == 0 or 'cut' not in sh else when(sh['cut'], words, tb, tb['s']) - 0.06
            cuts.append({'id': sh['id'], 's': round(max(0, t), 3), 'args': sh.get('args', {}), 'beat': sb['key']})
        for c in sb.get('sfx', []):
            t0 = when(c.get('at', '+0'), words, tb, tb['s']) + c.get('offset', 0.0)
            sfx.append({k: v for k, v in c.items() if k not in ('at', 'offset')} | {'t': round(t0, 3)})
        for tx in sb.get('text', []):
            t0 = when(tx.get('at', '+0'), words, tb, tb['s'])
            t1 = when(tx.get('until', 'end'), words, tb, t0)
            texts.append({k: v for k, v in tx.items() if k not in ('at', 'until')} | {'t0': round(t0, 3), 't1': round(t1, 3), 'beat': sb['key']})
    cuts.sort(key=lambda c: c['s'])
    shots = []
    for i, c in enumerate(cuts):
        e = cuts[i + 1]['s'] if i + 1 < len(cuts) else dur
        f0 = round(c['s'] * a.fps); f1 = round(e * a.fps)
        if f1 - f0 < 1: continue
        shots.append(c | {'uid': f"{len(shots):02d}_{c['id']}", 'e': round(e, 3), 'f0': f0, 'frames': f1 - f0})
    # text hygiene: nothing may cross a cut by a few frames (fade it out 2 frames before the cut), and every text stays >= 1.2 s
    starts = [sh['s'] for sh in shots[1:]]
    for t in texts:
        for c in starts:
            if c < t['t1'] <= c + 0.35 and t['t0'] < c - 0.3: t['t1'] = round(c - 2 / a.fps, 3)
        if t['t1'] - t['t0'] < 1.2:
            sh0 = max([sh['s'] for sh in shots if sh['s'] <= t['t0']] or [0])
            t['t0'] = round(max(sh0, t['t1'] - 1.2), 3)
    plan = {'fps': a.fps, 'aspect': script.get('aspect', [16, 9]), 'accent': script.get('accent', 'amber'), 'lead': L, 'dur': round(dur, 3), 'frames': round(dur * a.fps),
            'timing': f'timing_{a.lang}.json', 'lang': a.lang, 'shots': shots, 'texts': texts, 'sfx': sfx,
            'words': [{'w': w['w'], 's': round(w['s'], 3), 'e': round(w['e'], 3)} for w in words]}
    (st / 'plan.json').write_text(json.dumps(plan, indent=1))
    print(f"plan: {len(shots)} shots, {len(texts)} texts, {dur:.1f} s, {plan['frames']} frames")
    for s in shots: print(f"  {s['uid']:<18} {s['s']:6.2f}-{s['e']:6.2f}  ({s['e'] - s['s']:.1f}s)")

if __name__ == '__main__':
    main()

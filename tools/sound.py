#!/usr/bin/env python3
"""sound.py — the score + ambience + soft sound effects + voice -> one mix (-14 LUFS), all made in code.

    uv run --with numpy --with scipy tools/sound.py stories/heist [--lang en] [--mood tense|wonder|neutral]

Reads plan.json (shots, sfx cues) and voice_<lang>.wav. Writes stories/<x>/mix_<lang>.wav.
Score: a dark cinematic bed in D minor: low drone (detuned, filtered), a slow soft sub pulse, pad chords that change
every 8 s, and a swell into every beat marked "swell" in script.json. Ambience per shot id (AMB below, or "amb" in the
shot entry): city air, server hum, room tone. Effects only from script.json "sfx" cues (anchored to words).
SOUND RULES (hard): no sound on cuts, transitions or on-screen text; nothing that sounds like a gunshot or a click;
no percussion in the music; every sound fades in >= 5 ms and out >= 30 ms; effects and music stay under the voice.
Effect kinds (lite): swell, impact_soft. The full skill adds printer, paper, stamp, chips, buzz, hum, whoosh.
"""
import argparse, json, sys, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(11)
AMB = {"city": "city", "manila": "city", "servers": "server", "printer": "room", "clock": "room", "chips": "room"}

def env(n, a=0.01, r=0.08):
    e = np.ones(n); A = max(int(a * SR), int(0.005 * SR)); R = max(int(r * SR), int(0.03 * SR))
    A = min(A, n // 2); R = min(R, n - A)
    e[:A] = np.linspace(0, 1, A) ** 1.5; e[n - R:] *= np.linspace(1, 0, R) ** 1.5; return e
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, f0, f1, o=2): return sosfilt(butter(o, [f0, f1], 'band', fs=SR, output='sos'), x)
def noise(d): return rng.standard_normal(int(d * SR))
def osc(f, d, kind='sin', ph=0.0):
    t = np.arange(int(d * SR)) / SR
    p = 2 * np.pi * (np.cumsum(np.broadcast_to(f, t.shape)) / SR if np.ndim(f) else f * t) + ph
    if kind == 'saw': return 2 * ((p / (2 * np.pi)) % 1) - 1
    return np.sin(p)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

def score(dur, swells=(), mood='tense'):
    n = int((dur + 1) * SR); t = np.arange(n) / SR; out = np.zeros(n)
    root = 38 if mood != 'wonder' else 41                       # D2 (or F2)
    # drone: two detuned saws, low-passed, slow filter breathing
    dr = (osc(hz(root) * 0.998, dur + 1, 'saw') + osc(hz(root) * 1.003, dur + 1, 'saw') + 0.5 * osc(hz(root + 7), dur + 1, 'saw'))
    dr = lp(dr, 260, 2) * (0.55 + 0.25 * np.sin(2 * np.pi * t / 11.0))
    out += dr * 0.16
    # pads: minor progression, 8 s per chord, soft attack
    prog = [[50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 49, 52]] if mood != 'wonder' else [[53, 57, 60], [50, 53, 57], [46, 50, 53], [48, 52, 55]]
    L = 8.0; k = 0; s0 = 0.0
    while s0 < dur:
        ch = prog[k % len(prog)]; d = L + 1.5; m = int(d * SR)
        pad = sum(osc(hz(nn) * (1 + 0.002 * j), d) + 0.3 * osc(hz(nn) * 2.001, d) for j, nn in enumerate(ch))
        pad = lp(pad, 1400) * env(m, 2.2, 2.0) * 0.05
        a = int(s0 * SR); e = min(n, a + m); out[a:e] += pad[:e - a]
        s0 += L; k += 1
    # slow sub pulse (a felt heartbeat, no click): sine 48 Hz bursts at 66 bpm, gentle
    beat = 60 / 66; s0 = 4.0
    while s0 < dur - 1:
        m = int(0.5 * SR); x = osc(np.linspace(58, 44, m), 0.5) * env(m, 0.03, 0.4) * 0.22
        a = int(s0 * SR); e = min(n, a + m); out[a:e] += x[:e - a]
        if (int(s0 / beat)) % 2 == 0:
            a2 = a + int(0.28 * SR); e2 = min(n, a2 + m); out[a2:e2] += x[:e2 - a2] * 0.55
        s0 += beat * 2
    # swells into marked moments: filtered noise + rising pad, peaks at the moment
    for sw in swells:
        d = 2.2; m = int(d * SR); a = int((sw - d) * SR)
        x = lp(noise(d), 1800) * np.linspace(0, 1, m) ** 2.5 * 0.10 + osc(np.linspace(hz(root + 24), hz(root + 31), m), d) * np.linspace(0, 1, m) ** 3 * 0.04
        x *= env(m, 0.5, 0.06)
        if a >= 0: e = min(n, a + m); out[a:e] += x[:e - a]
    return out[:n]

def ambience(kind, d):
    m = int(d * SR); t = np.arange(m) / SR
    if kind == 'city':   # distant traffic wash + air, slow movement
        x = lp(noise(d), 500, 2) * (0.8 + 0.2 * np.sin(2 * np.pi * t / 5)) * 0.5 + bp(noise(d), 1500, 4000) * 0.04
    elif kind == 'server':   # fan hum + 120 Hz mains, soft
        x = bp(noise(d), 120, 900) * 0.45 + osc(120, d) * 0.05 + osc(240, d) * 0.02
    else:   # room tone
        x = lp(noise(d), 300) * 0.35
    return x * env(m, 0.25, 0.25)

def fx(kind, d):
    d = max(0.2, d); m = int(d * SR); t = np.arange(m) / SR
    if kind == 'printer':   # motor whirr with a slow rhythm + paper feed
        x = bp(noise(d), 300, 2500) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 1.6 * t))) * 0.5 + osc(95 + 8 * np.sin(2 * np.pi * 0.7 * t), d) * 0.12
        return x * env(m, 0.08, 0.2)
    if kind == 'paper':     # a soft slide
        return bp(noise(d), 1500, 7000) * env(m, 0.03, d * 0.6) * 0.35
    if kind == 'stamp':     # soft thud: low sine drop + a little felt noise (NOT a crack)
        L = int(0.35 * SR); x = osc(np.linspace(110, 55, L), 0.35) * env(L, 0.006, 0.28) * 0.9 + lp(noise(0.35), 600) * env(L, 0.006, 0.12) * 0.25
        return np.pad(x, (0, max(0, m - L)))[:max(m, L)]
    if kind == 'chips':     # muffled rattle that slides away (low-passed, no clicks)
        x = lp(bp(noise(d), 1200, 5000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * t))), 3500) * np.linspace(1, 0.2, m) * 0.35
        return x * env(m, 0.02, 0.4)
    if kind == 'buzz':      # phone vibration on a table
        x = osc(160, d) * (np.sin(2 * np.pi * 2.5 * t) > 0) * 0.25; return lp(x, 900) * env(m, 0.02, 0.05)
    if kind == 'hum':       return bp(noise(d), 100, 600) * 0.3 * env(m, 0.3, 0.3)
    if kind == 'whoosh_soft':
        return bp(noise(d), 300, 2500) * np.sin(np.pi * np.linspace(0, 1, m)) ** 2 * 0.25
    if kind == 'impact_soft':   # deep cinematic boom (sub + filtered noise), long decay, never sharp
        L = int(2.0 * SR); x = osc(np.linspace(62, 34, L), 2.0) * env(L, 0.02, 1.6) * 0.8 + lp(noise(2.0), 300) * env(L, 0.02, 0.9) * 0.35
        return x
    return np.zeros(m)

def place(bus, x, t, g=1.0):
    s = int(t * SR)
    if s >= len(bus) or s + len(x) <= 0: return
    if s < 0: x = x[-s:]; s = 0
    e = min(len(bus), s + len(x)); bus[s:e] += x[:e - s] * g

def read_wav(p):
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2: x = x.reshape(-1, 2).mean(1)
        sr = w.getframerate()
    if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    return x

def lufs_norm(x, target=-17.0):   # mono measure; the file is dual-mono stereo (+3 dB) -> -14 LUFS
    try:
        import pyloudnorm as pyln
        meter = pyln.Meter(SR); l = meter.integrated_loudness(x); return x * 10 ** ((target - l) / 20)
    except Exception:
        rms = np.sqrt(np.mean(x ** 2)) + 1e-9; return x * (10 ** ((target + 3.0) / 20) / rms)

# relative loudness of each effect kind (judge r2: impacts/stamp sat 5-9 dB over the voice, printer too close)
KIND_GAIN = {'impact_soft': 0.35, 'stamp': 0.3, 'printer': 0.3, 'chips': 0.6, 'paper': 0.7}

def limit(x, ceil=0.85, look=0.005, rel=0.08):
    """peak limiter: gain = ceil/peak where the 5 ms window peaks above ceil, smoothed (fast attack, 80 ms release)."""
    a = np.abs(x); k = max(1, int(look * SR))
    from scipy.ndimage import maximum_filter1d
    pk = maximum_filter1d(a, size=2 * k + 1)
    g = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    r = np.exp(-1 / (rel * SR)); out = g.copy()
    for i in range(1, len(g)): out[i] = g[i] if g[i] < out[i - 1] else out[i - 1] * r + g[i] * (1 - r)
    return x * out

def level(v, win=0.4, spread_db=3.0):
    """even out the voice: slow gain riding on 0.4 s RMS so loud and quiet lines sit within ~6 dB (max +-spread_db*2)."""
    hop = int(win * SR); m = len(v) // hop
    if m < 2: return v
    rms = np.sqrt(np.array([np.mean(v[i * hop:(i + 1) * hop] ** 2) for i in range(m)]) + 1e-12)
    talk = rms > rms.max() * 0.05
    if talk.sum() < 2: return v
    tgt = np.median(rms[talk]); g = np.ones(m)
    g[talk] = np.clip(tgt / rms[talk], 10 ** (-2 * spread_db / 20), 10 ** (2 * spread_db / 20))
    for i in range(1, m): g[i] = g[i] if talk[i] else g[i - 1]          # hold the gain through pauses
    gs = np.interp(np.arange(len(v)), (np.arange(m) + 0.5) * hop, g)
    k = int(0.15 * SR); gs = np.convolve(gs, np.ones(k) / k, mode='same')  # smooth: no pumping
    return v * gs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('story'); ap.add_argument('--lang', default='en'); ap.add_argument('--mood', default=None)
    a = ap.parse_args(); st = Path(a.story)
    plan = json.loads((st / 'plan.json').read_text()); script = json.loads((st / 'script.json').read_text())
    dur = plan['dur']; n = int((dur + 0.5) * SR); lead = plan.get('lead', 0.0)
    voice = read_wav(st / f'voice_{plan.get("lang", a.lang)}.wav'); voice = np.pad(voice, (int(lead * SR), 0))
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]; voice = level(voice); voice /= max(1e-6, np.abs(voice).max()); voice *= 0.9
    venv = lp(np.abs(voice), 6, 1); venv /= max(1e-6, venv.max()); speak = np.clip(venv * 3, 0, 1)
    swells = [c['t'] for c in plan.get('sfx', []) if c['kind'] == 'swell']
    mus = score(dur, swells, a.mood or script.get('mood', 'tense'))[:n]; mus = np.pad(mus, (0, n - len(mus)))
    mus *= 0.16 / max(1e-6, np.abs(mus).max()) * (1 - 0.62 * speak)
    amb = np.zeros(n)
    for s in plan['shots']:
        k = s.get('args', {}).get('amb') or AMB.get(s['id'])
        if k: place(amb, ambience(k, s['e'] - s['s'] + 0.3), s['s'] - 0.15)
    amb *= 0.07 / max(1e-6, np.abs(amb).max() or 1) * (1 - 0.5 * speak)
    sfx = np.zeros(n)
    for c in plan.get('sfx', []):
        if c['kind'] == 'swell': continue
        place(sfx, fx(c['kind'], c.get('len', 0.8)), c['t'], c.get('gain', KIND_GAIN.get(c['kind'], 1.0)))
    if np.abs(sfx).max() > 0: sfx *= 0.3 / np.abs(sfx).max() * (1 - 0.9 * speak)   # effects dip ~14 dB under speech
    mix = voice + mus + amb + sfx
    fi = int(0.4 * SR); mix[:fi] *= np.linspace(0, 1, fi)
    tail = int(1.0 * SR); mix[-tail:] *= np.linspace(1, 0, tail) ** 1.5
    for _ in range(3):                 # loudness to -14 LUFS, then a smooth look-ahead limiter keeps peaks <= -1 dB
        mix = lufs_norm(mix); mix = limit(mix, 0.78)
    pk = np.abs(mix).max()
    if pk > 0.89: mix *= 0.89 / pk
    out = st / f'mix_{a.lang}.wav'
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
    print('mix ->', out, f'{dur:.1f}s')

if __name__ == '__main__': main()

---
name: explainer3d-lite
description: Make short cinematic 3D true-story explainer videos (a costly typo, a units mix-up, a heist, a near miss) in a dark evidence-room look - props lit by parallel light bars on a navy floor, giant 3D numbers, dot-matrix date stamps, an italic narration line and a dark score - 16:9 (or 9:16). Blender (EEVEE, code only, no AI video) + an HTML text layer + a free voice with word timings, all on your own computer. Use when someone wants a cinematic 3D explainer, a documentary-style 3D video about a true story, or says "explainer3d lite".
---

# Explainer3D Lite

`SKILL` = this folder. Worked example: `stories/orbiter/` ("Lost to a unit", 36 s): read its `script.json`,
`textures.json` and `shots.py` before writing your own.

## 0. Setup (once)
- **Blender 4.2+**. On a Mac the tools find `/Applications/Blender.app`. Elsewhere, put `blender` on PATH.
- **Node 18+**: `cd SKILL && npm install && npx playwright install chromium`
- **Python 3.10+**, **ffmpeg**, **uv**, and `pip install edge-tts` (the free voice).
- Check: `python3 tools/stills.py stories/orbiter --q draft --only 00_probe` (one still in about 20 s).

## 1. The format (follow it)
- **A true story with one mystery.** Collect real sources and numbers into `"sources"`. Never invent facts.
- **Hook (first 5 s):** a date + a place + a mystery. Put the date in amber dot-matrix and the place in a big white serif,
  top-left, over a slowly moving shot. No title or logo.
- **A new shot every 2.5-5 s**, cut on the word that names its subject. Every shot has a slow camera move.
- **Every claim has an object on screen:** a document, a card, tiles, a glass panel or a giant number.
- **Use one accent colour per film** (amber, cyan, orange or violet). Red = failure, green = OK.
- **Ending:** call back to the hook image, then a question to the viewer or one italic thesis line, then an end card
  with the sources and "3D stand-in models. Illustrative."
- **Voice:** calm and close, like telling a friend a true story. Use short sentences and real numbers, about 2.8 words a second.

## 2. Script (`stories/<name>/script.json`; copy the orbiter one)
Each beat has `en` (the voice line), `shots`, `text` and optional `sfx`:
- `shots`: `[{"id": "<function in shots.py>", "cut": "<word>", "args": {...}}]`. The first shot starts with the beat.
- `text`: `{"style", "text", "at": "<word>|word+0.8|+sec", "until": "<word>|end|+sec", "pos": "tl|tr|bl|br|c", "dy"}`.
  The styles are:
  - `date` (amber dot-matrix)
  - `place` (big serif)
  - `big` (giant serif number, currency sign in the accent; add `"count": true` to roll it up)
  - `say` (italic narration line; the part after `|` is in the accent)
  - `led` / `red` / `green` (tracked mono labels; dot-matrix is only for the date)
  - `src` (small grey source tag)
  - `head` (serif headline; `[A]` marks a letter in red, e.g. "FAND[A]TION")
  - `veil` + `brand` + `sources` (end card)

  Keep at most 2 text items on screen at once, in the corners. Hold every label at least 1.2 s; text leaves by the
  cut. Put the stakes (the big number) on screen in the first 3 s.
- `sfx`: only `swell` and `impact_soft` (soft, never on text or cuts).

## 3. Voice -> plan -> textures -> stills
```
python3 tools/voice.py stories/<x>/script.json --lang en     # edge-tts (free) -> voice_en.wav + word timings
python3 tools/plan.py stories/<x> --tail 3.2                 # shot + text times -> plan.json
python3 tools/textures.py stories/<x>                        # HTML -> PNG (doc.html, slab.html, face.html)
python3 tools/stills.py stories/<x> --q draft                # one still per shot -> stills/sheet.jpg
```
**Look at every still at full size** before rendering: the key words must be readable and in focus, not cropped, and not
washed out by a light bar. Fix the shot and re-run with `--only <uid>`.

## 4. Shots (`stories/<x>/shots.py`)
`def <id>(ctx):` builds one shot: `void(warm=ACCENT)`, then the props, then `ctx.camera([(t, cam_xyz, target_xyz), ...],
lens, fstop)`. The ctx gives you:
- `ctx.dur`, `ctx.args`, `ctx.tex("x.png")`
- `ctx.w("word")`: the time the word is spoken, in seconds from the shot start
- `ctx.animate(obj, "location"|"rotation_euler"|"scale", [(t, value)], ease)`

Props (`engine/props.py`): `paper(png, w, h, curl)`, `receipt(png, w, length)`, `slab(png, w, h)`,
`glass_panel(w, h, icon_png, edge)`, `card(png)`, `digit_tiles("150", glyph_m=...)`, `text3d("$327M", m=gold())`,
`gold()`, `cream()`. Primitives and materials are in `engine/core.py`.

## 5. Render -> music -> video
`bash tools/make.sh stories/<x> draft` (about 0.5-1 s a frame), then `bash tools/make.sh stories/<x> final` (about 4-6 s a frame on
an M1). Before you hand it over: check the length with `ffprobe`, look at the last frame, and check that the audio peaks are ≤ -1 dB.

## Sound rules
No sound on cuts or text. Nothing gun-like, no clicks. Music sits ≥ 10 dB under the voice.

## Gotchas
- Keep `haze=0` in `void()`. EEVEE fog blocks the sun lamps that make the light bars.
- Paper on the floor sits 1-2 mm up. A strip must not dip under the floor.
- If text on a prop is unreadable, move the camera closer or make the text bigger in the HTML. Don't add more words.

---
The full skill (in the community at https://erikkos.com) adds: night cities from the air, offices and bedrooms lit
through blinds, server corridors, phones, printers, clocks, stamps, a cloned-voice setup, sound effects, the 28-video
format study and the judge workflow.

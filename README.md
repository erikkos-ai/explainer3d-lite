# Explainer3D Lite: free AI skill for cinematic 3D explainer videos

Give your AI a true story and it makes a cinematic 3D explainer video, rendered on your own computer. It uses a dark "evidence room" look: props lit by light bars, big gold numbers, dot-matrix date stamps and a dark score. **Free voice, no API key, no paid AI video tool.** Everything is built in Blender from code.

![Demo: the Mars probe lost to a unit](docs/demo.gif)

Get the full skill (night cities, blinds-lit offices, server halls, phones, printers, the cloned-voice setup, sound effects, the judge) and the step-by-step videos in my community: **https://erikkos.com**

## How to use

1. Download this repo (green **Code** button → **Download ZIP**) and unzip it.
2. Put the folder in your project's skills folder:
   - Claude Code: `.claude/skills/explainer3d-lite/`
   - OpenCode / Antigravity: `.agents/skills/explainer3d-lite/`
3. Install [Blender](https://www.blender.org/download/) (free), then open the project in your AI tool and type:

> Use the explainer3d lite skill. Make a 40-second cinematic 3D explainer about a true story: the Gimli Glider, the plane that ran out of fuel because of a kilograms vs pounds mix-up. Show me the beat list before you render.

You need Blender 4.2+, Node 20+, Python 3 and ffmpeg. The AI installs the rest. More ready-to-paste prompts are in `COPY-PASTE.txt`.

## What's inside

![Stills from the demo](docs/stills.jpg)

- **The evidence room** (`engine/sets.py`): an endless navy floor with a tile grid, raked by parallel light bars in your film's accent colour.
- **Props** (`engine/props.py`): paper documents, receipt strips, thick info cards, glass panels with icons, bank cards, digit tiles and giant 3D numbers. Their text comes from HTML pages, so any words or numbers work.
- **The text layer** (`engine/html/compose.html`): dot-matrix date stamps, a serif place name, giant rolling numbers, an italic narration line, source tags and an end card.
- **The pipeline** (`tools/`): voice with word timings → shot plan → stills check → render → music → final MP4. Each shot cuts on a spoken word.
- **A full example story with its source** (`stories/orbiter/`): "Lost to a unit", the 1999 Mars Climate Orbiter.

## Licence

MIT. Make your own stories with it. Fonts are SIL OFL (see `engine/fonts/`).

---

Made by Erik Kos. Want the full skill, the step-by-step videos and the rest of my AI video skills? Join the community: **https://erikkos.com**

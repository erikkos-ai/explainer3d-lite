#!/usr/bin/env bash
# make.sh — one story, start to finish:  bash tools/make.sh stories/heist [draft|check|final] [en]
#   voice (cached) -> plan -> textures -> render all shots (resumable) -> sound mix -> compose -> mp4
set -euo pipefail
ST=${1:?story folder}; Q=${2:-draft}; L=${3:-en}
cd "$(dirname "$0")/.."
[ -f "$ST/voice_$L.wav" ] || python3 tools/voice.py "$ST/script.json" --lang "$L"
python3 tools/plan.py "$ST" --lang "$L" --tail 3.2
python3 tools/textures.py "$ST"
python3 tools/render.py "$ST" --q "$Q"
uv run -q --with numpy --with scipy --with pyloudnorm tools/sound.py "$ST" --lang "$L"
node tools/compose.mjs "$ST" --q="$Q" --audio="$ST/mix_$L.wav" --out="$ST/out_${Q}_$L.mp4"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$ST/out_${Q}_$L.mp4")
echo "done: $ST/out_${Q}_$L.mp4  ($D s)"

#!/usr/bin/env python3
"""whisper_words.py a.wav b.wav ... > words.json   — local word timings (faster-whisper, free, offline after first run).
Run with: uv run -q -p 3.12 --with faster-whisper --with "av<14" python3 tools/whisper_words.py ...
Prints {"a.wav": [{"w","s","e"}...], ...}"""
import json, sys
from faster_whisper import WhisperModel
m = WhisperModel(__import__('os').environ.get('WHISPER_MODEL', 'small.en'), device='cpu', compute_type='int8')
out = {}
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    out[f] = [{'w': w.word.strip(), 's': round(w.start, 3), 'e': round(w.end, 3)} for s in segs for w in s.words]
print(json.dumps(out))

#!/usr/bin/env python3
"""The channel voice (deep male, Supertonic 3, offline), chosen by the owner on 27 Dec 2026.
Usage: ./venv_v1/bin/python tts_voice.py LINES.txt OUT.wav [voice=9] [speed=1.12] [gap=0.16]
LINES.txt has one sentence per line. Writes OUT.wav (44.1 kHz) and OUT.wav.json with the start and end second of each line.
Word{sounds like} fixes a pronunciation: write Myth{Mith}, or it sounds like "meth"."""
import json, os, re, sys
import numpy as np, sherpa_onnx as so, soundfile as sf
arg = sys.argv[3:] + [None] * 3
sid, speed, gap = int(arg[0] or 9), float(arg[1] or 1.12), float(arg[2] or .16)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sherpa-onnx-supertonic-3-tts-int8-2026-05-11', '')
tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=so.OfflineTtsSupertonicModelConfig(
    D + 'duration_predictor.int8.onnx', D + 'text_encoder.int8.onnx', D + 'vector_estimator.int8.onnx',
    D + 'vocoder.int8.onnx', D + 'tts.json', D + 'unicode_indexer.bin', D + 'voice.bin'), num_threads=4)))
starts, ends, lines, parts, pos = [], [], [], [], 0.0
for raw in (l.strip() for l in open(sys.argv[1], encoding='utf8') if l.strip()):
    g = so.GenerationConfig(); g.sid = sid; g.num_steps = 16; g.speed = speed; g.extra['lang'] = 'en'
    a = tts.generate(re.sub(r'[^\s{]+\{([^}]*)\}', r'\1', raw), g); sr = a.sample_rate; s = np.array(a.samples, 'float32')
    on = np.where(np.abs(s) > .01)[0]
    if not len(on): sys.exit('empty audio for: ' + raw)
    s = s[max(0, on[0] - int(.01 * sr)):on[-1] + int(.05 * sr)]
    s = np.clip(s * np.clip(.085 / np.sqrt(np.mean(s[np.abs(s) > .02] ** 2)), .5, 2.5), -.98, .98)   # even level per line
    n = int(.006 * sr); s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    starts.append(round(pos, 3)); ends.append(round(pos + len(s) / sr, 3)); lines.append(re.sub(r'\{[^}]*\}', '', raw))
    parts += [s, np.zeros(int(gap * sr), 'float32')]; pos += len(s) / sr + int(gap * sr) / sr
sf.write(sys.argv[2], np.concatenate(parts[:-1]), sr)
json.dump(dict(starts=starts, ends=ends, lines=lines), open(sys.argv[2] + '.json', 'w'), indent=1)
print(f'duration_s {ends[-1]:.2f}, {len(lines)} lines')

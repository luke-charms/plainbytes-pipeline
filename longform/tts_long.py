#!/usr/bin/env python3
"""Narrate a long-form script offline, one sentence at a time, and write exact cue times for the animation.

Usage (from the repo root): ./venv_v1/bin/python longform/tts_long.py SCRIPT.txt OUTDIR [--voice supertonic:9] [--speed 1.08]
Voices: supertonic:0-9 (0-4 female, 5-9 male, 44.1 kHz) or kokoro:3 (af_heart, the Shorts voice), kokoro:14, kokoro:16 ...
Writes OUTDIR/voice.wav and OUTDIR/cues.json. Finished sentences are cached, so an edit only re-voices what changed.
"""
import argparse, hashlib, json, os, re, sys
import numpy as np, sherpa_onnx as so, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 44100
GAP_LINE, GAP_BEAT, GAP_SECTION, LEAD, TAIL = 0.20, 0.42, 0.95, 0.15, 5.5


def parse(path):
    sections, beat = [], None
    for raw in open(path, encoding='utf8'):
        s = raw.strip()
        if not s or s.startswith('#'): continue
        if s.startswith('== '): sections.append(dict(id=s[3:], beats=[]))
        elif s.startswith('-- '): beat = dict(id=s[3:], lines=[]); sections[-1]['beats'].append(beat)
        else: beat['lines'].append(s)
    return sections


def supertonic(sid, speed, threads):
    d = os.path.join(ROOT, 'sherpa-onnx-supertonic-3-tts-int8-2026-05-11') + '/'
    tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=so.OfflineTtsSupertonicModelConfig(
        d + 'duration_predictor.int8.onnx', d + 'text_encoder.int8.onnx', d + 'vector_estimator.int8.onnx',
        d + 'vocoder.int8.onnx', d + 'tts.json', d + 'unicode_indexer.bin', d + 'voice.bin'), num_threads=threads)))
    def say(text):
        g = so.GenerationConfig(); g.sid = sid; g.num_steps = 16; g.speed = speed; g.extra['lang'] = 'en'
        a = tts.generate(text, g); return np.array(a.samples, 'float32'), a.sample_rate
    return say


def kokoro(sid, speed, threads):
    # reuse the pronunciation fixes of the Shorts voice (tts_v1.py) without running that script
    src = open(os.path.join(ROOT, 'tts_v1.py'), encoding='utf8').read().split('text = open(')[0]
    os.environ.setdefault('KOKORO_V1_DIR', os.path.join(ROOT, 'kokoro-multi-lang-v1_0'))
    ns = {}; exec(src, ns); d = ns['D']
    words = set(re.findall(r"[A-Za-z']+", open(ARGS.script, encoding='utf8').read().lower()))
    extra = {w: ns['guess'](w) for w in words if w not in ns['lex']}
    bad = [w for w, p in extra.items() if not p]
    if bad: print('UNKNOWN WORDS (Kokoro will skip them):', bad)
    lexfile = os.path.join(ARGS.outdir, 'extra_lexicon.txt')
    open(lexfile, 'w', encoding='utf8').write('zzqx z\n' + ''.join(f'{w} {p}\n' for w, p in extra.items() if p))
    tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(
        model=d + 'model.onnx', voices=d + 'voices.bin', tokens=d + 'tokens.txt', data_dir=d + 'espeak-ng-data',
        dict_dir=d + 'dict', lexicon=d + 'lexicon-us-en.txt,' + lexfile, lang='en-us'), num_threads=threads), max_num_sentences=1))
    def say(text):
        a = tts.generate(text, sid=sid, speed=speed); return np.array(a.samples, 'float32'), a.sample_rate
    return say


def clean(a, sr):
    """Trim silence, resample to 44.1 kHz, even out the level between sentences."""
    env = np.convolve(np.abs(a), np.ones(int(sr * .01)) / int(sr * .01), 'same')
    on = np.where(env > 0.008)[0]
    if not len(on): sys.exit('empty audio')
    a = a[max(0, on[0] - int(.03 * sr)):on[-1] + int(.08 * sr)]
    if sr != SR:
        import librosa; a = librosa.resample(a, orig_sr=sr, target_sr=SR)
    loud = np.abs(a) > 0.02
    a = a * np.clip(0.085 / np.sqrt(np.mean(a[loud] ** 2)), 0.5, 2.5)
    n = int(.008 * SR); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
    return np.clip(a, -.98, .98)


ap = argparse.ArgumentParser()
ap.add_argument('script'); ap.add_argument('outdir'); ap.add_argument('--voice', default='supertonic:9')
ap.add_argument('--speed', type=float, default=1.08); ap.add_argument('--threads', type=int, default=4)
ap.add_argument('--short', action='store_true', help='tight pauses for a Short')
ARGS = ap.parse_args()
if ARGS.short: GAP_LINE, GAP_BEAT, LEAD, TAIL = 0.10, 0.16, 0.0, 0.9
os.makedirs(os.path.join(ARGS.outdir, 'lines'), exist_ok=True)
engine, sid = ARGS.voice.split(':')
say = None
out, t, cues = [np.zeros(int(LEAD * SR), 'float32')], LEAD, []
secs = parse(ARGS.script)
for si, s in enumerate(secs):
    cs = dict(id=s['id'], start=round(t, 3), beats=[]); cues.append(cs)
    for bi, b in enumerate(s['beats']):
        cb = dict(id=b['id'], start=round(t, 3), lines=[]); cs['beats'].append(cb)
        for li, raw in enumerate(b['lines']):
            text = re.sub(r"[^\s{]+\{([^}]*)\}", r'\1', raw)   # spoken form; Word{sounds like} fixes a pronunciation or a number
            shown = re.sub(r'\{[^}]*\}', '', raw)                 # written form for cues and subtitles
            key = hashlib.md5(f'{ARGS.voice}|{ARGS.speed}|{text}'.encode()).hexdigest()[:12]
            f = os.path.join(ARGS.outdir, 'lines', key + '.wav')
            if not os.path.exists(f):
                say = say or dict(supertonic=supertonic, kokoro=kokoro)[engine](int(sid), ARGS.speed, ARGS.threads)
                sf.write(f, clean(*say(text)), SR)
            a = sf.read(f, dtype='float32')[0]
            words = [(re.sub(r'\{[^}]*\}', '', w), len(re.sub(r'^[^\s{]+\{([^}]*)\}', r'\1', w))) for w in re.findall(r'[^\s{]+(?:\{[^}]*\}\S*)?', raw)]
            cb['lines'].append(dict(text=shown, words=words, start=round(t, 3), end=round(t + len(a) / SR, 3)))
            last_l, last_b, last_s = li == len(b['lines']) - 1, bi == len(s['beats']) - 1, si == len(secs) - 1
            gap = GAP_LINE if not last_l else GAP_BEAT if not last_b else GAP_SECTION if not last_s else TAIL
            out += [a, np.zeros(int(gap * SR), 'float32')]; t += len(a) / SR + int(gap * SR) / SR
json.dump(dict(voice=ARGS.voice, duration=round(t, 3), sections=cues), open(os.path.join(ARGS.outdir, 'cues.json'), 'w'), indent=1)
sf.write(os.path.join(ARGS.outdir, 'voice.wav'), np.concatenate(out), SR)
print('duration %d:%05.2f' % (t // 60, t % 60), 'voice', ARGS.voice)

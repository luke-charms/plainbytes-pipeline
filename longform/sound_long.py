#!/usr/bin/env python3
"""Music bed, sound effects and final mix for a long video, all synthesized (no licences to worry about).
Usage: python3 longform/sound_long.py WORK_DIR OUT.mp4    (needs voice.wav, cues.json and silent.mp4 in WORK_DIR)"""
import json, os, re, subprocess, sys
import numpy as np, soundfile as sf
work, out = sys.argv[1], sys.argv[2]
SR = 44100; cues = json.load(open(f'{work}/cues.json')); T = cues['duration']; N = int(T * SR) + SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
mus, fx = np.zeros(N, 'float32'), np.zeros(N, 'float32')
rng = np.random.RandomState(7); cache = {}

def put(buf, seg, t, g=1.0):
    i = int(t * SR)
    if i < 0 or i >= N: return
    n = min(len(seg), N - i); buf[i:i + n] += g * seg[:n]
def note(m, d, kind):
    k = (m, round(d, 3), kind)
    if k not in cache:
        t = np.arange(int(d * SR)) / SR; f = hz(m)
        if kind == 'pad': w = sum(np.sin(2 * np.pi * f * q * t) * a for q, a in ((1, 1), (1.004, .7), (2, .22))) * np.minimum(1, t / .35) * np.minimum(1, (d - t) / .5)
        elif kind == 'bass': w = (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.2) * np.minimum(1, t / .005)
        else: w = (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + .12 * np.sin(8 * np.pi * f * t) * np.exp(-t * 14)) * np.exp(-t * 5) * np.minimum(1, t / .003)
        cache[k] = w.astype('float32')
    return cache[k]
tt = np.arange(int(.2 * SR)) / SR
KICK = np.sin(2 * np.pi * (48 * tt + 3.2 * (1 - np.exp(-tt * 28)))) * np.exp(-tt * 15)
th = np.arange(int(.05 * SR)) / SR; HAT = np.diff(rng.randn(len(th) + 1)) * np.exp(-th * 90)
# chords (root, tones), bpm, layers per section, so eight minutes don't sit on one loop
A = [(57, 60, 64, 69), (53, 60, 65, 69), (48, 60, 64, 67), (55, 59, 62, 67)]
B = [(50, 57, 62, 65), (55, 59, 62, 67), (48, 60, 64, 67), (57, 60, 64, 69)]
C = [(53, 60, 65, 69), (55, 59, 62, 67), (52, 59, 64, 67), (57, 60, 64, 69)]
D = [(57, 60, 64, 69), (57, 60, 64, 69), (53, 60, 65, 69), (52, 56, 59, 64)]
STYLE = dict(intro=(A, 104, 'pkhb', 0), m1=(C, 100, 'pkhb', 0), m2=(B, 92, 'pb', -2), m3=(A, 108, 'pkhb', 2), m4=(C, 88, 'pb', -3), m5=(B, 100, 'pkhb', 0), heat=(D, 84, 'b', -2), slow=(D, 84, 'b', -2), fix=(C, 104, 'pkhb', 3),
  drain=(B, 108, 'pkhb', 0), hot=(D, 96, 'pkb', -2), apps=(C, 108, 'pkhb', 0), dark=(B, 100, 'pkhb', -2), night=(C, 92, 'pb', -3), fast=(A, 112, 'pkhb', 2), router=(D, 100, 'pkhb', -2), plan=(B, 108, 'pkhb', 0), micro=(C, 108, 'pkhb', 0), public=(A, 104, 'pkhb', 0),
  listen=(C, 104, 'pkhb', 0), goodbye=(A, 108, 'pkhb', 0), vpn=(D, 96, 'pkb', -2), spot=(B, 104, 'pkhb', 0), leak=(D, 84, 'b', -2),
  cleaner=(A, 108, 'pkhb', 0), worn=(D, 92, 'pkb', -2), full=(C, 104, 'pkhb', 0))   # Shorts
secs = cues['sections']
for i, s in enumerate(secs):
    a = s['start'] - .2 if i else 0; b = secs[i + 1]['start'] - .35 if i + 1 < len(secs) else T
    ch, bpm, lay, tr = STYLE.get(s['id'], (A, 100, 'pkhb', 0)); q = 60 / bpm; t, bar = a, 0
    while t < b - .3:
        c = ch[bar % 4]; quiet = bar % 8 >= 6                       # breathing room every 8 bars
        for m in c[1:]: put(mus, note(m + tr, 4 * q, 'pad'), t, .05)
        for beat in range(4):
            u = t + beat * q
            if u > b: break
            if 'b' in lay and beat in (0, 2): put(mus, note(c[0] - 12 + tr, .9, 'bass'), u, .30)
            if 'k' in lay and not quiet and beat in (0, 2): put(mus, KICK, u, .34)
            if 'h' in lay and not quiet: put(mus, HAT, u + q / 2, .035)
        if 'p' in lay:
            for e, k in enumerate((1, 3, 2, 3, 1, 2, 3, 2) if bar % 2 else (1, 2, 3, 2, 3, 2, 1, 2)):
                if t + e * q / 2 < b and not (quiet and e % 2): put(mus, note(c[k] + 12 + tr, .6, 'pluck'), t + e * q / 2, .085)
        t += 4 * q; bar += 1
    i0, i1 = int(max(0, b - .5) * SR), int(b * SR); mus[i0:i1] *= np.linspace(1, .15, i1 - i0)

def noise(d, f0, f1, shape):  # swept band noise = whoosh
    n = int(d * SR); t = np.arange(n) / SR; x = rng.randn(n); y = np.zeros(n); lp = bp = 0.0
    f = 2 * np.sin(np.pi * np.geomspace(f0, f1, n) / SR)
    for j in range(n): lp += f[j] * bp; hp = x[j] - lp - .6 * bp; bp += f[j] * hp; y[j] = bp
    return (y / np.abs(y).max() * shape(t / d)).astype('float32')
soft = noise(.38, 500, 2600, lambda u: np.sin(np.pi * u) ** 2); big = noise(.75, 250, 4200, lambda u: np.sin(np.pi * u ** 1.4) ** 2)
t = np.arange(int(.9 * SR)) / SR; boom = np.sin(2 * np.pi * (52 * t + 5 * (1 - np.exp(-t * 12)))) * np.exp(-t * 4.5)
ding = sum(np.sin(2 * np.pi * hz(m) * t) * np.exp(-t * d) for m, d in ((84, 6), (91, 8))) * .5
t2 = np.arange(int(.09 * SR)) / SR; popn = np.sin(2 * np.pi * (420 * t2 + 2600 * t2 ** 2)) * np.exp(-t2 * 38)
for i, s in enumerate(secs):
    if i: put(fx, big, s['start'] - .3, .16); put(fx, boom, s['start'] + .1, .30)
    for j, bt in enumerate(s['beats']):
        if j: put(fx, soft, bt['start'] - .02, .075)
        if bt['id'].endswith('verdict'): put(fx, ding, bt['lines'][0]['start'] + .98, .13)
        for l in bt['lines'][1:]: put(fx, popn, l['start'] - .02, .07)
fade = np.ones(N, 'float32'); k = int((3.5 if T > 120 else .8) * SR); e = int(T * SR); fade[e - k:e] = np.linspace(1, 0, k) ** 1.5; fade[e:] = 0
sf.write(f'{work}/music.wav', mus / np.abs(mus).max() * .8 * fade, SR); sf.write(f'{work}/fx.wav', fx, SR)
mix = (f'[0:a]apad=whole_dur={T},asplit[v][k];[1:a]volume=0.20[m];[m][k]sidechaincompress=threshold=0.03:ratio=3:attack=25:release=380[md];'
       f'[v][md][2:a]amix=inputs=3:duration=first:normalize=0,atrim=0:{T}')
inp = ['-i', f'{work}/voice.wav', '-i', f'{work}/music.wav', '-i', f'{work}/fx.wav']; ln = 'loudnorm=I=-14:TP=-1.5:LRA=11'
r = subprocess.run(['ffmpeg', '-hide_banner', *inp, '-filter_complex', mix + f',{ln}:print_format=json[a]', '-map', '[a]', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr
m = json.loads(re.search(r'\{[^{}]*\}\s*$', r[:r.rindex('}') + 1]).group())
ln += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', mix + f',{ln},aresample=48000[a]', '-map', '[a]', '-c:a', 'aac', '-b:a', '256k', '-ac', '2', f'{work}/mix.m4a'], check=True)
if os.path.exists(f'{work}/silent.mp4'):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{work}/silent.mp4', '-i', f'{work}/mix.m4a', '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', out], check=True)
# subtitles for YouTube, one cue per sentence (long ones split in two)
def ts(x): return '%02d:%02d:%06.3f' % (x // 3600, x // 60 % 60, x % 60)
srt, n = [], 0
for l in (l for s in secs for b in s['beats'] for l in b['lines']):
    w, parts = l['text'].split(), []; k = max(1, -(-len(l['text']) // 84)); size = -(-len(w) // k)
    parts = [' '.join(w[i:i + size]) for i in range(0, len(w), size)]; tot = sum(map(len, parts)); a = l['start']
    for p in parts: b_ = a + (l['end'] - l['start']) * len(p) / tot; n += 1; srt.append(f"{n}\n{ts(a).replace('.', ',')} --> {ts(b_).replace('.', ',')}\n{p}\n"); a = b_
open(f'{work}/subtitles.srt', 'w').write('\n'.join(srt)); print('mixed', round(T, 2), 's; input loudness', m['input_i'])
for s in secs: print('%d:%02d' % (s['start'] // 60, s['start'] % 60), s['id'])

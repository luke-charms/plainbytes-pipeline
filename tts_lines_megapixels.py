import sys, json, numpy as np, soundfile as sf
src = open('tts_v1.py').read().split("t = time.time(); a = tts.generate")[0]
sys.argv = ['x', 'script_megapixels_lines.txt', 'voiceover_megapixels.wav', '3', '1.0']
exec(src)
lines = [l.strip() for l in open('script_megapixels_lines.txt') if l.strip()]
sr, parts, starts, ends, pos = None, [], [], [], 0.0
for l in lines:
    a = tts.generate(l, sid=3, speed=1.0); sr = a.sample_rate
    s = np.array(a.samples, dtype=np.float32)
    # trim silence edges
    nz = np.where(np.abs(s) > 0.01)[0]; s = s[nz[0]:nz[-1] + 1]
    gap = np.zeros(int(0.30 * sr), dtype=np.float32)
    starts.append(pos); pos += len(s) / sr; ends.append(pos); pos += 0.30
    parts += [s, gap]
audio = np.concatenate(parts[:-1])
sf.write('voiceover_megapixels.wav', audio, sr)
json.dump({'starts': starts, 'ends': ends, 'lines': lines}, open('voiceover_megapixels.wav.json', 'w'))
print('dur', len(audio) / sr, len(lines), 'lines')

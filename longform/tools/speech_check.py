"""Hear the narration back with Whisper: ./venv_v1/bin/python longform/tools/speech_check.py WORK_DIR [part parts]   (run 4 parts at once for a long video)
Prints score, start time, script line and what was heard. Digits versus words is fine; look for wrong words.
Needs once: curl -sSL https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.en.tar.bz2 | tar xj -C ~/voices"""
import difflib, json, os, re, sys
import librosa, sherpa_onnx as so, soundfile as sf
D = os.path.expanduser("~/voices/sherpa-onnx-whisper-small.en/small.en-"); W = sys.argv[1]
k, n = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
r = so.OfflineRecognizer.from_whisper(D + "encoder.int8.onnx", D + "decoder.int8.onnx", D + "tokens.txt", num_threads=1)
a, sr = sf.read(W + "/voice.wav", dtype="float32"); a = librosa.resample(a, orig_sr=sr, target_sr=16000)
L = [l for s in json.load(open(W + "/cues.json"))["sections"] for b in s["beats"] for l in b["lines"]]
N = lambda t: re.findall(r"[a-z0-9%']+", t.lower())
for l in L[k::n]:
    st = r.create_stream(); st.accept_waveform(16000, a[max(0, int(l["start"] * 16000) - 1600):int(l["end"] * 16000) + 2400]); r.decode_stream(st)
    print(round(difflib.SequenceMatcher(None, N(l["text"]), N(st.result.text)).ratio(), 2), round(l["start"], 1), "|", l["text"], "\n      >", st.result.text.strip(), flush=True)

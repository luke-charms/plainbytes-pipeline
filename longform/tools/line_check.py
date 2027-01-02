"""Before the stills: does any scene ask for a script line that isn't there, or a word that isn't in it?  python3 longform/tools/line_check.py SCENES.js WORK_DIR"""
import json, re, sys
src = open(sys.argv[1], encoding="utf-8").read(); src = src[src.index("const SCENES"):]
for s in json.load(open(sys.argv[2] + "/cues.json"))["sections"]:
    for b in s["beats"]:
        m = re.search(r"^  " + re.escape(b["id"]) + r"\(B\) \{(.*?)(?=^  \w+\(B\) \{|^\};)", src, re.S | re.M)
        if not m: print("no scene:", b["id"]); continue
        n = len(b["lines"])
        for k in re.findall(r"B\.(?:on|L|E|w)\((\d)", m[1]):
            if int(k) >= n: print(f"{b['id']}: uses line {k}, has {n}"); break
        for k, q, w in re.findall(r"""B\.w\((\d), (['"])(.*?)\2""", m[1]):
            if int(k) < n and w.lower() not in b["lines"][int(k)]["text"].lower(): print(f"{b['id']}: '{w}' not in line {k}: {b['lines'][int(k)]['text']}")

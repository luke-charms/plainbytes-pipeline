#!/usr/bin/env python3
"""PlainBytes Short: How AI image generators work. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog)
DUR = 43.7
GREEN = (120, 220, 130); RCOL = (255, 90, 90); BCOL = (90, 150, 255)

def chunks(s):
    parts = [p.strip() for p in re.split(r'(?<=,)\s+', s) if p.strip()]
    out = []
    for p in parts:
        ws = p.split()
        if len(ws) > 7:
            h = (len(ws) + 1) // 2
            out += [' '.join(ws[:h]), ' '.join(ws[h:])]
        else:
            out.append(p)
    return out


import json
VO = json.load(open('voiceover_imagegen.wav.json'))
SCENES = VO['starts'] + [99]
SPEECH_END = VO['ends'][-1]
TITLES = [(SCENES[0], SCENES[1], "AI doesn't draw"), (SCENES[1], SCENES[2], "Photo buried in static"),
          (SCENES[2], SCENES[3], "Static + a hint, repeat"), (SCENES[3], SCENES[4], "Blur, edges, detail"),
          (SCENES[4], SCENES[5], "Learned from captions"), (SCENES[5], SCENES[6], "The catch"),
          (SCENES[6], 44, "Next: AI chips")]
CAPS = []
for li, line in enumerate(VO['lines']):
    sents = [s.strip() for s in re.split(r'(?<=[.?])\s+', line) if s.strip()]
    a0, b0 = VO['starts'][li], VO['ends'][li]
    tot = sum(len(s) for s in sents); t = a0
    for si, s in enumerate(sents):
        d_ = (b0 - a0) * len(s) / tot
        if not (li == 0 and si == 0):
            cs = chunks(s); ct = sum(len(c) for c in cs); u = t
            for c in cs:
                e = d_ * len(c) / ct
                CAPS.append((u, u + e, c)); u += e
        t += d_

def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = eob((t - a) / 0.35)
            size = 50 * (0.85 + 0.15 * p)
            lines = wrap(s, 50, 640)
            y0 = 118 - (len(lines) - 1) * 31
            for i, l in enumerate(lines):
                tx(d, 360, y0 + i * 62, l, size, WHITE, stroke=5)
            bw = 130 * eo3((t - a) / 0.5)
            rr(d, (360 - bw / 2, y0 + len(lines) * 62 - 20, 360 + bw / 2, y0 + len(lines) * 62 - 12), 4, fill=OR)
            return

def draw_caption(d, t):
    for a, b, s in CAPS:
        if a <= t < b:
            off = 14 * (1 - eo3((t - a) / 0.15))
            lines = wrap(s, 38, 640)
            y0 = 905 - (len(lines) - 1) * 24 + off
            for i, l in enumerate(lines):
                tx(d, 360, y0 + i * 50, l, 38, WHITE, stroke=7)
            return




# ---------- picture helpers (supersampled, pasted onto img) ----------
_RNG = np.random.RandomState(7)
_NOISE = {}
def _noise(sz):
    if sz not in _NOISE:
        _NOISE[sz] = _RNG.randint(0, 256, (sz, sz, 3)).astype(np.float32)
    return _NOISE[sz]
_BASE = {}
def base_pic(sz, kind='cat'):
    key = (sz, kind)
    if key in _BASE: return _BASE[key]
    im = Image.new('RGB', (sz, sz), (255, 214, 140)); dd = ImageDraw.Draw(im)
    k = sz / 200.0
    dd.rectangle([0, 0, sz, sz * 0.62], fill=(255, 190, 110))
    dd.ellipse([140 * k, 22 * k, 180 * k, 62 * k], fill=(255, 245, 190))          # sun
    dd.rectangle([0, sz * 0.62, sz, sz], fill=(90, 70, 60))                       # floor
    dd.ellipse([40 * k, 100 * k, 150 * k, 190 * k], fill=(60, 60, 70))             # cat body
    dd.ellipse([60 * k, 70 * k, 130 * k, 130 * k], fill=(60, 60, 70))              # head
    dd.polygon([(64 * k, 82 * k), (68 * k, 50 * k), (86 * k, 74 * k)], fill=(60, 60, 70))
    dd.polygon([(126 * k, 82 * k), (122 * k, 50 * k), (104 * k, 74 * k)], fill=(60, 60, 70))
    dd.ellipse([78 * k, 90 * k, 90 * k, 102 * k], fill=(255, 230, 90))
    dd.ellipse([100 * k, 90 * k, 112 * k, 102 * k], fill=(255, 230, 90))
    dd.rectangle([0, sz * 0.62, sz, sz * 0.64], fill=(70, 52, 46))
    _BASE[key] = np.asarray(im).astype(np.float32)
    return _BASE[key]

def paste_pic(img, d, x, y, sz, noise, border=OR, kind='cat'):
    """noise 0..1 (1 = pure static). Returns fresh ImageDraw."""
    n = round(clamp(noise) * 24) / 24.0
    px = int(sz * S)
    arr = base_pic(px, kind) * (1 - n) + _noise(px) * n
    # blur-ish look for mid noise is not needed; keep crisp static
    pic = Image.fromarray(arr.astype(np.uint8))
    m = Image.new('L', (px, px), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, px - 1, px - 1], radius=14 * S, fill=255)
    img.paste(pic, (int(x * S), int(y * S)), m)
    d2 = ImageDraw.Draw(img)
    rr(d2, (x, y, x + sz, y + sz), 14, outline=border, w=4)
    return d2

def arrow(d, x1, y1, x2, y2, col=OR, w=8):
    ln(d, [(x1, y1), (x2, y2)], col, w)
    a = math.atan2(y2 - y1, x2 - x1)
    poly(d, [(x2, y2), (x2 - 22 * math.cos(a - 0.5), y2 - 22 * math.sin(a - 0.5)), (x2 - 22 * math.cos(a + 0.5), y2 - 22 * math.sin(a + 0.5))], col)

def scene1(img, d, t, tl):
    robot(d, 360, 300, 0.9, t, 'normal', arms=(14, 14))
    d = paste_pic(img, d, 235, 560, 250, 1.0, border=OR)
    # crossed-out pencil
    if tl > 1.6:
        p = eo3((tl - 1.6) / 0.4)
        ln(d, [(255, 580), (255 + 210 * p, 580 + 210 * p)], RED, 14)
        ln(d, [(465, 580), (465 - 210 * p, 580 + 210 * p)], RED, 14)
    return d

def scene2(img, d, t, tl):
    # photo -> static (forward), then arrow back = "undo"
    steps = [0.0, 0.35, 0.7, 1.0]
    k = int(clamp(tl / 3.2) * 3.999)
    for i, nz in enumerate(steps):
        x = 40 + i * 165
        if i > k: continue
        d = paste_pic(img, d, x, 330, 150, nz, border=OR if i < 3 else BLUE)
        if i < 3 and i + 1 <= k:
            arrow(d, x + 150 + 2, 405, x + 163, 405, SOFT, 5)
    tx(d, 360, 530, "add noise", 36, SOFT, stroke=4)
    if tl > 3.8:
        a = eo3((tl - 3.8) / 0.6)
        ln(d, [(620, 580), (620, 640), (100 + 0, 640), (100, 590)], OR, 8) if a > 0.99 else None
        ln(d, [(620, 580), (620, 640)], OR, 8)
        ln(d, [(620 - 520 * a, 640), (620, 640)], OR, 8)
        if a > 0.95: arrow(d, 100, 640, 100, 590, OR, 8)
        tx(d, 360, 700, "AI learns to undo it", 42, OR, stroke=5)
    return d

def scene3(img, d, t, tl):
    # prompt -> numbers hint ; static -> less noise loop
    rr(d, (80, 270, 640, 350), 20, fill=PANEL, outline=BLUE, w=3)
    tx(d, 360, 310, '"a cozy cat"', 36, WHITE)
    arrow(d, 360, 360, 360, 410, BLUE, 6)
    nums = "0.3  -1.2  0.8  0.1"
    tx(d, 360, 440, nums, 34, BLUE, stroke=3)
    tx(d, 360, 480, "numbers = a hint", 26, SOFT, stroke=3)
    cyc = (tl * 0.45) % 1.0
    nz = 1.0 - cyc
    d = paste_pic(img, d, 235, 520, 250, nz, border=OR)
    ang = tl * 3.0
    for i in range(3):  # loop dots
        a = ang + i * 2.09
        cx, cy = 360 + 190 * math.cos(a), 645 + 150 * math.sin(a)
        ell(d, cx, cy, 8, fill=OR)
    tx(d, 360, 800, "remove a little noise, repeat", 28, WHITE, stroke=4)
    return d

def scene4(img, d, t, tl):
    labels = ["step 1", "step 10", "step 30", "step 50"]
    nzs = [1.0, 0.7, 0.3, 0.0]
    sizes = 270
    for i in range(4):
        if tl < 0.3 + i * 1.4: continue
        x = 60 + (i % 2) * 320; y = 290 + (i // 2) * 270
        sz = 270 * 0.9
        d = paste_pic(img, d, x, y, 240, nzs[i], border=OR if i < 3 else GREEN)
        tx(d, x + 120, y + 258, labels[i], 26, WHITE, stroke=4)
    return d

def scene5(img, d, t, tl):
    caps = ["cat", "cozy", "sunset", "dog", "robot", "tree"]
    n = min(6, int(tl * 1.6) + 1)
    for i in range(n):
        x = 70 + (i % 3) * 205; y = 300 + (i // 3) * 250
        a = eo3((tl - i * 0.6) / 0.4)
        d = paste_pic(img, d, x, y, 170, 0.0 if i % 2 == 0 else 0.0, border=TOKCOL[i % 6])
        rr(d, (x, y + 176, x + 170, y + 214), 10, fill=PANEL)
        tx(d, x + 85, y + 195, caps[i], 26, WHITE)
    if tl > 3.4:
        tx(d, 360, 800, "billions of captioned images", 32, OR, stroke=4)
    return d

def scene6(img, d, t, tl):
    # weird hand with too many fingers + garbled text
    cx, cy = 250, 520
    rr(d, (cx - 80, cy - 40, cx + 80, cy + 90), 30, fill=(240, 190, 150), outline=DARK, w=4)
    nf = 7 if tl > 0.8 else 5
    for i in range(nf):
        a = -math.pi / 2 + (i - (nf - 1) / 2) * (1.9 / (nf - 1)) * 0.9
        x1, y1 = cx + 60 * math.sin(a + 0), cy - 30
        x2, y2 = cx + 150 * math.sin(a), cy - 30 - 140 * math.cos(a)
        ln(d, [(x1, y1), (x2, y2)], (240, 190, 150), 22)
    tx(d, cx, 735, "7 fingers?", 34, RED, stroke=4) if tl > 0.8 else None
    rr(d, (440, 430, 670, 560), 16, fill=PANEL, outline=OR, w=3)
    tx(d, 555, 495, "COZEY CAFÈ" if False else "CAZY CFEA", 30, WHITE)
    tx(d, 555, 595, "garbled text", 28, RED, stroke=3) if tl > 1.6 else None
    if tl > 2.6:
        tx(d, 360, 800, "it copies patterns, no facts", 32, OR, stroke=4)
    return d

def scene7(img, d, t, tl):
    cx, cy, sc = 360, 420, 1.25
    arms = (125, 125) if tl < 1.5 else (14, 14)
    robot(d, cx, cy, sc, t, 'happy', arms=arms)
    if tl > 2.4:
        p = eob((tl - 2.4) / 0.4)
        chip_logo(d, 238, 760, 62 * p)
        tx(d, 290, 760, "PlainBytes", 44 * p, WHITE, anchor='lm', kind='p')
    return d


TOKCOL = [(255, 176, 32), (255, 120, 80), (120, 200, 255), (140, 220, 140), (210, 150, 255), (255, 210, 90)]
SC = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def render_frame(tn, idx=0):
    img = BG.copy(); d = ImageDraw.Draw(img)
    si = max(i for i in range(7) if tn >= SCENES[i])
    r = SC[si](img, d, tn, tn - SCENES[si])
    d = r if r is not None else ImageDraw.Draw(img)
    draw_title(d, tn); draw_caption(d, tn)
    for st_ in SCENES[1:7]:
        if 0 <= tn - st_ < 0.15:
            img = Image.blend(img, Image.new('RGB', img.size, WHITE), 0.25 * (1 - (tn - st_) / 0.15))
    return img.reduce(S)

def preview(times, out):
    os.makedirs(out, exist_ok=True)
    for t in times: render_frame(t).save(f"{out}/f_{t:05.2f}.png")

def full(outfile):
    tmp = outfile.replace('.mp4', '_tmp.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-an',
           '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(render_frame(i / FPS, i).tobytes())
        if i % 150 == 0: print('frame', i, '/', n, flush=True)
    p.stdin.close()
    if p.wait() == 0: os.rename(tmp, outfile); print('done', outfile)
    else: print('ffmpeg failed')

if __name__ == '__main__':
    if sys.argv[1] == 'preview': preview([float(x) for x in sys.argv[3:]], sys.argv[2])
    else: full(sys.argv[2])

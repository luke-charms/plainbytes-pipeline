#!/usr/bin/env python3
"""PlainBytes Short: How SSDs store data. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog)
DUR = 42.7
GREEN = (120, 220, 130); RCOL = (255, 90, 90); BCOL = (90, 150, 255)

SENTS = ["Your SSD has no moving parts, so how does it remember anything?", "Here's what's actually happening.",
         "Picture millions of tiny buckets that hold electrons instead of water.",
         "To save a one or a zero, the drive pushes electrons through a thin wall into a cell.",
         "Trapped charge means one value, and no charge means the other.",
         "To read a file, the controller checks how much charge each cell holds.",
         "It reads thousands of cells at once, which is why SSDs feel so fast.",
         "Modern drives even store several charge levels in one cell, and stack the cells in layers like a skyscraper.",
         "The catch?", "Every write wears that thin wall a little.",
         "So a smart controller spreads writes evenly, but every cell still has a limited number of writes.",
         "Next up: how a hard drive works.", "Follow for more."]
SS = [0, 4.01, 5.70, 9.55, 14.21, 17.61, 21.14, 25.38, 31.35, 31.98, 34.07, 37.68, 39.95]
SPEECH_END = 41.1
SCENES = [0, 5.70, 9.55, 17.61, 25.38, 31.35, 39.95, 99]
TITLES = [(0, 5.7, "Your SSD has no moving parts"), (5.7, 9.55, "Cells = tiny electron buckets"), (9.55, 17.61, "Charge in = data saved"),
          (17.61, 25.38, "Read the charge, all at once"), (25.38, 31.35, "More levels, more layers"), (31.35, 39.95, "The catch: wear"),
          (39.95, 44, "Next: how a hard drive works")]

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

CAPS = []
for i, s in enumerate(SENTS):
    if i == 0: continue
    a = SS[i]; b = SS[i + 1] if i + 1 < len(SS) else SPEECH_END
    b = min(b, SPEECH_END) if i + 1 >= len(SS) else b
    cs = chunks(s); tot = sum(len(c) for c in cs); t = a
    for c in cs:
        d_ = (b - a) * len(c) / tot
        CAPS.append((t, t + d_, c)); t += d_
CAPS.append((SPEECH_END, DUR, "")) if False else None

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


EL = (150, 200, 255)

def cell_box(d, x, y, w, h, charge, label=None):
    rr(d, (x, y, x + w, y + h), 10, fill=(40, 34, 30), outline=TAN, w=3)
    n = int(charge)
    for i in range(n):
        ell(d, x + 18 + (i % 4) * (w - 36) / 3.0, y + h - 18 - (i // 4) * 20, 7, fill=EL)

def scene1(img, d, t, tl):
    # SSD board
    rr(d, (170, 330, 550, 600), 22, fill=(36, 70, 52), outline=OR, w=4)
    for i, (x, y) in enumerate([(200, 360), (200, 480), (360, 360), (360, 480)]):
        rr(d, (x, y, x + 150, y + 100), 10, fill=(20, 20, 24), outline=SOFT, w=2)
        for k in range(3): ln(d, [(x + 20, y + 28 + k * 22), (x + 130, y + 28 + k * 22)], (90, 90, 100), 3, cap=False)
    rr(d, (200, 590, 520, 625), 4, fill=(230, 180, 60))
    # spinning disc crossed out
    cx, cy = 360, 735
    ell(d, cx, cy, 52, fill=(70, 70, 80), outline=SOFT, w=3)
    a = tl * 6
    ln(d, [(cx, cy), (cx + 46 * math.cos(a), cy + 46 * math.sin(a))], WHITE, 5)
    ell(d, cx, cy, 10, fill=DARK)
    tx(d, 160, 735, "moving parts", 28, SOFT, stroke=3, anchor='mm') if False else None
    if tl > 1.0:
        cross(d, cx, cy, 70, (tl - 1.0) / 0.4)
    if tl > 1.6:
        tx(d, 360, 280, "no spinning disc", 32, SOFT, stroke=3)
    return d

def cross(d, cx, cy, r, p):
    q = eob(clamp(p))
    ln(d, [(cx - r * q, cy - r * q), (cx + r * q, cy + r * q)], RED, 14)
    ln(d, [(cx + r * q, cy - r * q), (cx - r * q, cy + r * q)], RED, 14)

def bucket(d, cx, y, w, h, fill_frac, p_col=EL):
    top = w; bot = w * 0.7
    poly(d, [(cx - top / 2, y), (cx + top / 2, y), (cx + bot / 2, y + h), (cx - bot / 2, y + h)], fill=(52, 44, 38))
    n = int(fill_frac * 6)
    for i in range(n):
        ell(d, cx - bot / 2 + 12 + (i % 3) * (bot - 24) / 2, y + h - 12 - (i // 3) * 16, 6, fill=p_col)

def scene2(img, d, t, tl):
    cols, rows_ = 4, 3
    for r_ in range(rows_):
        for c in range(cols):
            idx = r_ * cols + c
            x = 120 + c * 160; y = 290 + r_ * 150
            fr = clamp((tl - 0.3 - idx * 0.12) / 0.8) * (0.3 + 0.7 * ((idx * 5) % 7) / 6.0)
            bucket(d, x, y, 100, 90, fr)
    if tl > 2.2:
        tx(d, 360, 770, "bucket = cell", 34, OR, stroke=4)
        tx(d, 360, 812, "holds electrons", 28, SOFT, stroke=3)
    return d

def scene3(img, d, t, tl):
    def stack(cx, charged, tl_):
        rr(d, (cx - 110, 300, cx + 110, 350), 10, fill=TAN); tx(d, cx, 325, "control gate", 22, WHITE)
        # thin wall
        rr(d, (cx - 110, 440, cx + 110, 452), 3, fill=(255, 200, 80))
        tx(d, cx - 170, 446, "thin wall", 24, (255, 200, 80), stroke=2)
        rr(d, (cx - 110, 470, cx + 110, 590), 12, fill=(40, 34, 30), outline=OR, w=3)
        tx(d, cx, 618, "cell", 22, SOFT, stroke=2)
    if tl < 4.6:
        cx = 360
        stack(cx, True, tl)
        for i in range(8):
            ph = clamp((tl - 0.6 - i * 0.28) / 1.2)
            y = lerp(380, 535, eio(ph)) if ph > 0 else None
            if y is not None:
                ell(d, cx - 84 + (i % 4) * 56, y + (i // 4) * 0, 10, fill=EL)
        # arrows
        if tl > 0.5: tx(d, 360, 730, "electrons pushed through", 30, SOFT, stroke=3)
        if tl > 2.8: tx(d, 360, 775, "trapped inside", 34, OR, stroke=4)
    else:
        q = eo3((tl - 4.6) / 0.5)
        for cx, ch, lab, col in [(190, 8, "charge", OR), (530, 0, "no charge", SOFT)]:
            rr(d, (cx - 100, 340, cx + 100, 360), 4, fill=(255, 200, 80))
            rr(d, (cx - 100, 380, cx + 100, 540), 12, fill=(40, 34, 30), outline=col, w=3)
            for i in range(ch): ell(d, cx - 76 + (i % 4) * 50, 430 + (i // 4) * 60, 11, fill=EL)
            tx(d, cx, 590, lab, 34 * q, col, stroke=4)
        tx(d, 190, 650, "one value", 30, WHITE, stroke=3)
        tx(d, 530, 650, "the other", 30, WHITE, stroke=3)
    return d

def scene4(img, d, t, tl):
    cols, rows_ = 8, 6
    cur = int(tl * 1.6) % rows_
    for r_ in range(rows_):
        y = 300 + r_ * 70
        hot = (r_ == cur) and tl > 0.5
        if hot:
            rr(d, (62, y - 30, 658, y + 30), 12, fill=(70, 50, 24), outline=OR, w=4)
        for c in range(cols):
            x = 100 + c * 74
            lv = ((r_ * 5 + c * 3) % 5) / 4.0
            rr(d, (x - 24, y - 22, x + 24, y + 22), 6, fill=(40, 34, 30), outline=TAN, w=2)
            hh = 40 * lv
            if hh > 1: rr(d, (x - 20, y + 20 - hh, x + 20, y + 20), 3, fill=EL if not hot else (255, 220, 120))
    if tl > 0.5:
        tx(d, 360, 760, "a whole row at once", 36, OR, stroke=4)
        tx(d, 360, 806, "= very fast", 30, SOFT, stroke=3)
    return d

def scene5(img, d, t, tl):
    # left: cell with levels; right: layered stack
    x0 = 70
    rr(d, (x0, 330, x0 + 250, 640), 14, fill=(40, 34, 30), outline=OR, w=3)
    lvl = clamp(tl / 0.1) * (int(tl / 0.9) % 4 + 1) if tl > 0.4 else 0
    for k in range(4):
        y = 600 - k * 66
        on = (k < lvl)
        rr(d, (x0 + 24, y - 24, x0 + 226, y + 24), 8, fill=EL if on else (60, 52, 46))
    tx(d, x0 + 125, 690, "many levels", 30, WHITE, stroke=3)
    tx(d, x0 + 125, 725, "per cell", 30, SOFT, stroke=3)
    # stack
    layers = int(clamp((tl - 1.0) / 3.5) * 6) + (1 if tl > 1.0 else 0)
    for k in range(min(layers, 6)):
        y = 600 - k * 52
        col = PAL_L[k % len(PAL_L)]
        poly(d, [(400, y), (640, y), (660, y - 18), (420, y - 18)], fill=col)
        rr(d, (400, y, 640, y + 26), 3, fill=tuple(int(v * 0.6) for v in col))
    if layers > 0:
        tx(d, 530, 690, "stacked layers", 30, WHITE, stroke=3)
        tx(d, 530, 725, "like a skyscraper", 30, SOFT, stroke=3)
    return d

PAL_L = [(255, 160, 60), (255, 200, 80), (120, 220, 130), (90, 150, 255), (200, 120, 255), (255, 120, 120)]

def scene6(img, d, t, tl):
    wear = clamp((tl - 0.8) / 5.0)
    # wall thickness shrinking
    th = lerp(26, 6, wear)
    rr(d, (160, 300, 560, 320), 4, fill=TAN)
    rr(d, (160, 360 - th / 2, 560, 360 + th / 2), 3, fill=(255, 200, 80))
    rr(d, (160, 400, 560, 470), 12, fill=(40, 34, 30), outline=OR, w=3)
    tx(d, 360, 270, "the thin wall", 28, SOFT, stroke=3)
    rnd = random.Random(3)
    for i in range(int(wear * 7)):
        x = 190 + rnd.random() * 340
        ln(d, [(x, 360 - th / 2 - 2), (x + rnd.randint(-10, 10), 360 + th / 2 + 2)], RED, 3)
    # evenly filling bars
    n = 8
    for i in range(n):
        x = 100 + i * 70
        h = 150 * wear * (0.9 + 0.1 * math.sin(i))
        rr(d, (x - 22, 740 - 150, x + 22, 740), 6, fill=(50, 40, 32))
        if h > 2: rr(d, (x - 22, 740 - h, x + 22, 740), 6, fill=(255, 140, 60) if wear < 0.85 else RED)
    tx(d, 360, 535, "controller spreads writes evenly", 28, OR, stroke=3)
    if tl > 6.0:
        tx(d, 360, 790, "but writes are limited", 32, RED, stroke=4)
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

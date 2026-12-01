#!/usr/bin/env python3
"""PlainBytes Short: How a data center works. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog)
DUR = 38.8
GREEN = (120, 220, 130); RCOL = (255, 90, 90); BCOL = (90, 150, 255)

SENTS = ["Every AI answer you get comes from a building packed with computers.", "Here's what's actually happening.",
         "Picture a giant warehouse where thousands of servers sit in tall rows, like books on library shelves.",
         "When you ask a question, your request travels over cables to one of those servers, and the answer comes back in a blink.",
         "Running all of that takes huge amounts of electricity, and nearly all of it turns into heat.",
         "So the building runs giant cooling systems, with fans, chilled air, and sometimes water, to keep the chips from overheating.",
         "The catch?",
         "As AI grows, these buildings need more and more power, which is why towns are now debating where to put them.",
         "Next up: how pen testing works.", "Follow for more."]
SS = [0, 3.74, 5.44, 10.92, 17.17, 21.89, 28.12, 28.57, 34.57, 36.45]
SPEECH_END = 37.3
SCENES = [0, 5.44, 10.92, 17.17, 21.89, 28.12, 34.57, 99]
TITLES = [(0, 5.44, "AI answers live in a building"), (5.44, 10.92, "Thousands of servers in rows"), (10.92, 17.17, "Your request travels there"),
          (17.17, 21.89, "Power in, heat out"), (21.89, 28.12, "Cooling keeps chips alive"), (28.12, 34.57, "The catch: power hungry"),
          (34.57, 40, "Next: how pen testing works")]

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
HOT = (255, 110, 60)

def rack(d, x, y, w, h, tl=0.0, seed=0, lit=True):
    rr(d, (x, y, x + w, y + h), 8, fill=(34, 32, 38), outline=TAN, w=3)
    n = max(3, int(h // 34))
    for i in range(n):
        yy = y + 12 + i * (h - 24) / n
        rr(d, (x + 8, yy, x + w - 8, yy + (h - 24) / n - 6), 4, fill=(52, 50, 58))
        on = lit and (math.sin(tl * 4 + i * 1.7 + seed * 2.3) > -0.2)
        ell(d, x + w - 20, yy + (h - 24) / n / 2 - 3, 4, fill=(120, 220, 130) if on else (60, 70, 62))
        ln(d, [(x + 16, yy + (h - 24) / n / 2 - 3), (x + w - 40, yy + (h - 24) / n / 2 - 3)], (80, 78, 88), 3, cap=False)

def scene1(img, d, t, tl):
    # building
    p = eo3(tl / 0.6)
    rr(d, (150, 420, 570, 720), 10, fill=(44, 42, 50), outline=OR, w=4)
    rr(d, (130, 395, 590, 430), 6, fill=(70, 64, 60))
    for r_ in range(3):
        for c in range(6):
            x = 180 + c * 62; y = 460 + r_ * 70
            on = math.sin(tl * 3 + r_ * 2.1 + c * 1.3) > -0.3
            rr(d, (x, y, x + 40, y + 44), 5, fill=(255, 190, 70) if on else (70, 62, 52))
    rr(d, (320, 650, 400, 720), 6, fill=(30, 28, 34), outline=SOFT, w=2)
    tx(d, 360, 358, "DATA CENTER", 34, OR, stroke=4)
    # chat bubble
    if tl > 1.2:
        q = eob((tl - 1.2) / 0.5)
        rr(d, (200, 250 - 0, 520, 320), 22, fill=WHITE)
        tx(d, 360, 285, "AI answer", 32 * q, DARK, stroke=0)
    return d

def scene2(img, d, t, tl):
    for i in range(4):
        q = eo3(clamp((tl - 0.2 - i * 0.35) / 0.5))
        x = 80 + i * 150
        h = 420 * q
        if h > 70:
            rack(d, x, 700 - h, 120, h, tl, i)
    ln(d, [(60, 702), (660, 702)], TAN, 4)
    if tl > 2.4:
        tx(d, 360, 770, "like books on shelves", 32, OR, stroke=4)
    return d

def scene3(img, d, t, tl):
    # phone left, rack right
    rr(d, (70, 430, 190, 640), 18, fill=(40, 40, 48), outline=OR, w=4)
    rr(d, (84, 456, 176, 612), 8, fill=(60, 70, 90))
    tx(d, 130, 535, "?", 52, WHITE, stroke=3)
    rack(d, 500, 360, 150, 330, tl, 1)
    ln(d, [(195, 520), (495, 520)], TAN, 4)
    ln(d, [(195, 560), (495, 560)], TAN, 4)
    for i in range(4):
        ph = ((tl * 0.7 + i * 0.25) % 1.0)
        ell(d, lerp(200, 490, ph), 520, 10, fill=OR)
        ell(d, lerp(490, 200, ph), 560, 10, fill=(120, 220, 130))
    tx(d, 345, 470, "your request", 28, OR, stroke=3)
    tx(d, 345, 610, "answer in a blink", 28, (120, 220, 130), stroke=3)
    return d

def scene4(img, d, t, tl):
    # bolt -> rack -> heat
    poly(d, [(110, 380), (180, 380), (150, 470), (205, 470), (100, 640), (130, 520), (80, 520)], fill=(255, 215, 70))
    tx(d, 140, 690, "electricity in", 28, (255, 215, 70), stroke=3)
    rack(d, 280, 380, 160, 300, tl, 2)
    heat = clamp(tl / 3.0)
    for k in range(4):
        x = 500 + k * 42
        pts = []
        for j in range(12):
            yy = 660 - j * 24 - ((tl * 60) % 24)
            pts.append((x + 10 * math.sin(j * 0.9 + tl * 4 + k), yy))
        col = (255, int(180 - 90 * heat), int(80 - 30 * heat))
        ln(d, pts, col, 6)
    tx(d, 570, 720, "heat out", 30, HOT, stroke=3)
    if tl > 3.0:
        tx(d, 360, 790, "nearly all of it", 30, SOFT, stroke=3)
    return d

def scene5(img, d, t, tl):
    # rack with cool air in, fan
    rack(d, 240, 330, 240, 340, tl, 3)
    # fan
    cx, cy = 360, 760
    ell(d, cx, cy, 52, fill=(40, 40, 48), outline=SOFT, w=3)
    for k in range(4):
        a = tl * 8 + k * math.pi / 2
        ln(d, [(cx, cy), (cx + 44 * math.cos(a), cy + 44 * math.sin(a))], (90, 170, 255), 9)
    ell(d, cx, cy, 8, fill=DARK)
    # cool air arrows from both sides
    for side in (-1, 1):
        for k in range(3):
            ph = (tl * 0.8 + k * 0.33) % 1.0
            x = 360 + side * lerp(300, 150, ph)
            ln(d, [(x, 440 + k * 70), (x - side * 40, 440 + k * 70)], (90, 170, 255), 6)
    tx(d, 360, 290, "fans + chilled air", 30, (90, 170, 255), stroke=3)
    if tl > 3.4:
        for i in range(5):
            ph = (tl * 0.9 + i * 0.2) % 1.0
            ell(d, 90 + i * 30, 640 + ph * 120, 7, fill=(90, 170, 255))
        tx(d, 130, 600, "water", 26, (90, 170, 255), stroke=3)
    return d

def scene6(img, d, t, tl):
    # rising power bars
    for i in range(5):
        q = eo3(clamp((tl - 0.3 - i * 0.4) / 0.6))
        h = (60 + i * 55) * q
        x = 80 + i * 62
        col = OR if i < 4 else RED
        if h > 2: rr(d, (x, 640 - h, x + 44, 640), 6, fill=col)
    tx(d, 235, 690, "power needed", 28, WHITE, stroke=3)
    # town houses with question mark
    if tl > 2.8:
        q = eob((tl - 2.8) / 0.5)
        for i in range(3):
            x = 420 + i * 78
            poly(d, [(x, 600), (x + 30, 560), (x + 60, 600)], fill=(200, 120, 90))
            rr(d, (x + 6, 600, x + 54, 650), 3, fill=(120, 100, 90))
        tx(d, 540, 520, "?", 70 * q, OR, stroke=4)
        tx(d, 540, 690, "where to build?", 28, SOFT, stroke=3)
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

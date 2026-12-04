#!/usr/bin/env python3
"""PlainBytes Short: How AI search works. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog)
DUR = 39.0
GREEN = (120, 220, 130); RCOL = (255, 90, 90)

SENTS = ["AI search doesn't just look up websites.", "Here's what's actually happening.",
 "Think of a librarian who reads ten books for you, then writes one short answer.",
 "First, the AI splits your question into several smaller searches, and runs them all at once.",
 "Then it pulls the best pages it finds, and reads them in seconds.",
 "Next, a language model writes a summary, predicting one word at a time from what it just read, and adds links to its sources.",
 "That's why you can ask a long, messy question and still get a straight answer.",
 "The catch?", "The model can misread a page, or trust a bad one, so the summary can be wrong.",
 "Those source links are how you check.", "Next up: how password managers work.", "Follow for more."]
SS = [0, 2.45, 4.12, 8.69, 13.34, 16.79, 23.45, 27.45, 28.04, 32.64, 35.05, 36.65]
SPEECH_END = 37.46
SCENES = [0, 4.12, 8.69, 13.34, 16.79, 27.45, 35.05, 99]
TITLES = [(0, 4.12, "AI search isn't a lookup"), (4.12, 8.69, "A librarian reads for you"), (8.69, 13.34, "Your question gets split"),
          (13.34, 16.79, "It reads the best pages"), (16.79, 27.45, "Then it writes a summary"), (27.45, 35.05, "The catch"),
          (35.05, 39, "Next: password managers")]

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
    cs = chunks(s); tot = sum(len(c) for c in cs); t = a
    for c in cs:
        d_ = (b - a) * len(c) / tot
        CAPS.append((t, t + d_, c)); t += d_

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

def page(d, x, y, w=120, h=150, col=(235, 235, 240), lines=4, hl=None, a=1.0):
    rr(d, (x, y, x + w, y + h), 12, fill=col, outline=hl, w=5 if hl else 0)
    for i in range(lines):
        ww = (w - 40) * (1 if i < lines - 1 else 0.6)
        rr(d, (x + 20, y + 28 + i * 24, x + 20 + ww, y + 36 + i * 24), 4, fill=(150, 150, 165))
    rr(d, (x + 20, y + 10, x + 20 + w * 0.4, y + 18), 4, fill=BLUE)

def searchbar(d, x0, y, x1, label, size=30):
    rr(d, (x0, y, x1, y + 70), 35, fill=(245, 245, 248))
    ell(d, x0 + 38, y + 33, 14, outline=DARK, w=5)
    ln(d, [(x0 + 48, y + 43), (x0 + 60, y + 55)], DARK, 6)
    tx(d, x0 + 82, y + 35, label, size, DARK, anchor='lm')

def scene1(img, d, t, tl):
    robot(d, 360, 330, 1.0, t, 'normal', arms=(14, 14))
    a = eo3((tl - 0.4) / 0.6)
    if a > 0:
        searchbar(d, 70, 620, 650, "how do planes fly?")
    for i in range(3):
        s = clamp((tl - 1.4 - i * 0.25) / 0.4)
        if s > 0:
            y = 720 + i * 0
            page(d, 110 + i * 170, 720 + (1 - eo3(s)) * 30, 110, 90, lines=2)
    return d

def scene2(img, d, t, tl):
    robot(d, 190, 400, 0.8, t, 'happy', arms=(14, 14))
    cols = [(255, 176, 32), (120, 200, 255), (140, 220, 140)]
    for i in range(3):
        s = clamp((tl - 0.3 - i * 0.4) / 0.4)
        if s > 0:
            y = 640 - i * 62
            rr(d, (400, y + (1 - eo3(s)) * -40, 640, y + 50 + (1 - eo3(s)) * -40), 8, fill=cols[i])
            rr(d, (400, y + 40 + (1 - eo3(s)) * -40, 640, y + 50 + (1 - eo3(s)) * -40), 5, fill=tuple(int(v * .7) for v in cols[i]))
    tx(d, 520, 330, "10 books", 34, WHITE, stroke=4) if tl > 1.8 else None
    if tl > 2.8:
        p = eob((tl - 2.8) / 0.5)
        ln(d, [(330, 560), (330 + 0, 600)], OR, 6, cap=False) if False else None
        rr(d, (130, 640, 330, 640 + 110 * p), 14, fill=PANEL, outline=OR, w=4)
        if p > 0.9:
            tx(d, 230, 695, "1 short", 32, WHITE, stroke=0)
            tx(d, 230, 730, "answer", 32, OR, stroke=0)
    return d

def scene3(img, d, t, tl):
    rr(d, (60, 250, 660, 340), 24, fill=PANEL, outline=OR, w=3)
    tx(d, 360, 295, "your long, messy question", 30, WHITE)
    labels = ["how it works", "pros and cons", "latest news"]
    cols = [(255, 176, 32), (120, 200, 255), (140, 220, 140)]
    for i in range(3):
        s = clamp((tl - 0.8 - i * 0.12) / 0.5)
        if s <= 0: continue
        x = 60 + i * 205
        ln(d, [(360, 345), (x + 95, 345 + 105 * eo3(s))], SOFT, 5)
        y = 470
        rr(d, (x, y, x + 190, y + 70), 18, fill=cols[i])
        tx(d, x + 95, y + 35, labels[i], 24, DARK)
        pr = clamp((tl - 1.8) / 1.8)
        rr(d, (x, y + 95, x + 190, y + 113), 9, fill=(60, 52, 46))
        rr(d, (x, y + 95, x + 190 * pr, y + 113), 9, fill=cols[i])
    if tl > 2.2:
        tx(d, 360, 700, "all at the same time", 38, OR, stroke=4)
    return d

def scene4(img, d, t, tl):
    for i in range(6):
        x = 60 + (i % 3) * 205; y = 280 + (i // 3) * 200
        good = i in (0, 2, 4)
        sel = clamp((tl - 0.8) / 0.5)
        page(d, x, y, 170, 160, hl=(GREEN if (good and sel > 0) else None), lines=4)
        if sel > 0 and not good:
            rr(d, (x, y, x + 170, y + 160), 12, fill=(30, 28, 26)) if False else None
    if tl > 1.8:
        tx(d, 360, 700, "reads in seconds", 40, OR, stroke=4)
    return d

def scene5(img, d, t, tl):
    for i in range(3):
        page(d, 100 + i * 190, 260, 120, 100, lines=2)
        s = clamp((tl - 0.3 - i * 0.2) / 0.4)
        if s > 0: ln(d, [(160 + i * 190, 370), (160 + i * 190 + (330 - 160 - i * 190) * 0.3, 410)], SOFT, 4)
    rr(d, (60, 420, 660, 700), 22, fill=PANEL, outline=OR, w=3)
    words = "Planes fly because wings push air down, lifting them up.".split()
    n = int(clamp((tl - 0.8) / 7.0) * len(words))
    cur = ""; lines_ = []
    for w_ in words[:n]:
        trial = (cur + " " + w_).strip()
        if tw(trial, 32) > 520: lines_.append(cur); cur = w_
        else: cur = trial
    lines_.append(cur + ("|" if int(tl * 3) % 2 == 0 else ""))
    for i, l in enumerate(lines_):
        tx(d, 90, 465 + i * 44, l, 32, WHITE, anchor='lm')
    if n >= 4 and tl > 9:
        for i, lab in enumerate(["[1]", "[2]", "[3]"]):
            rr(d, (90 + i * 90, 640, 160 + i * 90, 682), 12, fill=BLUE)
            tx(d, 125 + i * 90, 661, lab, 26, WHITE)
    if tl > 7.0:
        tx(d, 360, 760, "one word at a time", 34, OR, stroke=4)
    return d

def scene6(img, d, t, tl):
    page(d, 90, 270, 150, 140, lines=3)
    ln(d, [(110, 290), (220, 390)], RCOL, 10); ln(d, [(220, 290), (110, 390)], RCOL, 10) if tl > 0.8 else None
    tx(d, 165, 440, "bad page", 28, RCOL, stroke=3) if tl > 0.8 else None
    if tl > 1.8:
        rr(d, (300, 270, 650, 420), 20, fill=PANEL, outline=RCOL, w=4)
        tx(d, 475, 330, "confident...", 34, WHITE)
        tx(d, 475, 375, "but wrong", 34, RCOL)
    if tl > 4.4:
        p = eob((tl - 4.4) / 0.5)
        for i, lab in enumerate(["[1]", "[2]"]):
            rr(d, (190 + i * 170, 560, 330 + i * 170, 620), 16, fill=BLUE)
            tx(d, 260 + i * 170, 590, "source " + lab[1], 26, WHITE)
        ell(d, 360, 700, 34 * p, outline=GREEN, w=7)
        ln(d, [(344, 700), (356, 712), (378, 686)], GREEN, 8)
        tx(d, 360, 770, "click and check", 38, GREEN, stroke=4)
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

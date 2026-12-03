#!/usr/bin/env python3
"""PlainBytes Short: What AI tokens are. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog)
DUR = 45.1
GREEN = (120, 220, 130); RCOL = (255, 90, 90); BCOL = (90, 150, 255)

SENTS = ["AI doesn't read words.", "It reads tokens.", "Here's what's actually happening.", "Think of building blocks.",
         "The AI chops every sentence into small pieces, and each piece gets a number.", "Common words are one piece.",
         "Rare words get split up, so unbelievable becomes about three.", "The model never sees letters, only those numbers.",
         "Then it predicts the next piece, one at a time, over and over.", "In English, one token is about three quarters of a word.",
         "A thousand words is roughly thirteen hundred tokens, and that's what you pay for, and what limits how much the AI remembers in a chat.",
         "The catch?", "Many other languages need more tokens for the same sentence, so they cost more.",
         "And it's why AI once struggled to count letters in a word.", "Next up: what open source AI models are.", "Follow for more."]
SS = [0, 1.56, 2.69, 4.31, 5.64, 10.01, 11.72, 15.26, 18.1, 21.57, 24.7, 31.99, 32.8, 37.0, 40.16, 42.76]
SPEECH_END = 43.58
SCENES = [0, 4.31, 10.01, 15.26, 21.57, 31.99, 40.16, 99]
TITLES = [(0, 4.31, "AI doesn't read words"), (4.31, 10.01, "Sentence = small pieces"), (10.01, 15.26, "Rare words get split"),
          (15.26, 21.57, "Predict the next piece"), (21.57, 31.99, "1 token = 3/4 of a word"), (31.99, 40.16, "The catch"),
          (40.16, 44, "Next: open source AI")]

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



TOKCOL = [(255, 176, 32), (255, 120, 80), (120, 200, 255), (140, 220, 140), (210, 150, 255), (255, 210, 90)]

def blk(d, x, y, w, h, label, col, num=None, size=30):
    rr(d, (x, y, x + w, y + h), 12, fill=col)
    rr(d, (x, y + h - 10, x + w, y + h), 6, fill=tuple(int(v * 0.7) for v in col))
    tx(d, x + w / 2, y + h / 2 - 4, label, size, DARK, stroke=0)
    if num is not None:
        tx(d, x + w / 2, y + h + 26, str(num), 26, WHITE, stroke=3)

def scene1(img, d, t, tl):
    p = eo3(tl / 0.6)
    robot(d, 360, 330, 1.0, t, 'normal', arms=(14, 14))
    words = ["cats", "love", "naps"]
    for i, w_ in enumerate(words):
        x = 120 + i * 170
        sh = clamp((tl - 1.2 - i * 0.3) / 0.6)
        col = (60, 52, 46) if sh == 0 else TOKCOL[i]
        rr(d, (x, 680, x + 150, 740), 12, fill=col)
        tx(d, x + 75, 710, w_, 30, WHITE if sh == 0 else DARK)
    if tl > 2.4:
        ln(d, [(360, 750), (360, 790)], RED, 8)
        tx(d, 360, 810, "?", 34, RED, stroke=3) if False else None
    return d

def scene2(img, d, t, tl):
    # sentence chopped into numbered blocks
    pieces = ["The", " AI", " chops", " every", " sen", "tence"]
    nums = [464, 9552, 82190, 1535, 2849, 1296]
    wd = 100
    for i, (pc, n) in enumerate(zip(pieces, nums)):
        a = clamp((tl - 0.4 - i * 0.28) / 0.5)
        if a <= 0: continue
        x = 60 + (i % 3) * 215; y = 320 + (i // 3) * 190
        blk(d, x, y + (1 - eo3(a)) * -30, 190, 80, pc.strip(), TOKCOL[i % 6], n if a > 0.8 else None, 32)
    if tl > 4.0:
        tx(d, 360, 740, "piece  =  number", 40, OR, stroke=4)
    return d

def scene3(img, d, t, tl):
    # common word = one block ; rare word split
    a = eo3(tl / 0.5)
    tx(d, 160, 300, "common", 26, SOFT, stroke=3)
    blk(d, 70, 330, 180, 80, "the", TOKCOL[0], None, 34)
    tx(d, 160, 440, "1 piece", 30, WHITE, stroke=3)
    if tl > 1.0:
        q = eo3((tl - 1.0) / 0.5)
        tx(d, 490, 300, "rare", 26, SOFT, stroke=3)
        rr(d, (330, 330, 650, 410), 12, fill=(60, 52, 46)) if tl < 2.4 else None
        if tl < 2.4:
            tx(d, 490, 370, "unbelievable", 34, WHITE)
        else:
            sp = eo3((tl - 2.4) / 0.6)
            for i, pc in enumerate(["un", "believ", "able"]):
                wdt = [90, 150, 120][i]; x0 = [330, 330 + 90 + 12 * sp, 330 + 90 + 150 + 24 * sp][i] - (0 if i == 0 else 0)
                blk(d, x0 - 12 * sp, 330 + 0, wdt, 80, pc, TOKCOL[(i + 2) % 6], None, 30)
            tx(d, 490, 480, "3 pieces", 30, WHITE, stroke=3)
    return d

def scene4(img, d, t, tl):
    seq = [464, 9552, 82190, 1535]
    for i, n in enumerate(seq):
        blk(d, 50 + i * 160, 330, 140, 80, str(n), TOKCOL[i], None, 28)
    # predicted next
    k = int(tl * 1.2)
    blink = (int(tl * 3) % 2 == 0)
    rr(d, (50 + 4 * 160 - 0, 330, 50 + 4 * 160 + 0, 410), 1, fill=None)
    cx = 360
    tx(d, cx, 500, "next piece = ?", 44, OR, stroke=4)
    ln(d, [(cx, 530), (cx, 590)], OR, 8)
    # loop arrow: new block appears again and again
    nb = 1 + int(tl / 1.3)
    for i in range(min(nb, 4)):
        blk(d, 50 + i * 160, 640, 140, 80, str([3290, 77, 5013, 612][i]), TOKCOL[(i + 3) % 6], None, 28)
    tx(d, 360, 780, "again and again", 32, SOFT, stroke=3)
    return d

def scene5(img, d, t, tl):
    # 1000 words ~ 1300 tokens
    tx(d, 360, 300, "1,000 words", 44, WHITE, stroke=4)
    ln(d, [(360, 340), (360, 400)], OR, 8)
    p = clamp((tl - 1.0) / 3.0)
    tx(d, 360, 450, f"~{int(1300 * p):,} tokens", 56, OR, stroke=5)
    if tl > 4.5:
        rr(d, (80, 540, 640, 640), 20, fill=PANEL, outline=OR, w=3)
        tx(d, 360, 590, "you pay per token", 38, WHITE)
    if tl > 7.0:
        rr(d, (80, 670, 640, 770), 20, fill=PANEL, outline=BLUE, w=3)
        tx(d, 360, 720, "limits chat memory", 38, WHITE)
    return d

def scene6(img, d, t, tl):
    # other languages -> more tokens; letters hidden
    rr(d, (60, 280, 660, 420), 18, fill=PANEL)
    tx(d, 90, 310, "English", 26, SOFT, anchor='lm', stroke=2)
    for i in range(4): blk(d, 90 + i * 140, 330, 120, 60, "", TOKCOL[i], None)
    if tl > 1.5:
        rr(d, (60, 440, 660, 640), 18, fill=PANEL)
        tx(d, 90, 470, "other language", 26, SOFT, anchor='lm', stroke=2)
        n = min(10, int((tl - 1.5) * 4) + 1)
        for i in range(n):
            blk(d, 80 + (i % 5) * 112, 490 + (i // 5) * 70, 100, 56, "", TOKCOL[i % 6], None)
        tx(d, 560, 470, "more = $$", 28, RED, anchor='mm', stroke=3)
    if tl > 5.5:
        tx(d, 360, 720, "s t r a w b e r r y ?", 40, WHITE, stroke=4)
        tx(d, 360, 775, "AI never sees letters", 30, SOFT, stroke=3)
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

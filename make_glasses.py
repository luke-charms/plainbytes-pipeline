#!/usr/bin/env python3
"""PlainBytes Short: How AI smart glasses work. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog, phone)
DUR = 40.7
GREEN = (120, 220, 130); RCOL = (255, 90, 90)

SENTS = ["Smart glasses don't have a tiny supercomputer in them.", "Here's what's actually happening.",
         "Think of them as a pair of eyes and ears with a long leash to your phone.",
         "A small camera and tiny microphones capture what you see and hear.",
         "That data is sent over Bluetooth to your phone, or on to the cloud.",
         "There, an AI model figures out what it's looking at and writes an answer.",
         "The answer comes back as a voice, played by speakers right next to your ear.",
         "It takes about a second, because the glasses are too small for a big battery or a hot chip.",
         "The catch?", "The camera sees what you see, so people nearby may be recorded without knowing.",
         "Next up: how a smart ring tracks your sleep.", "Follow for more."]
SS = [0.1, 3.3, 5.29, 9.21, 12.89, 16.72, 20.55, 24.91, 29.92, 31.0, 35.54, 38.27]
SPEECH_END = 39.2
SCENES = [0, 5.29, 9.21, 16.72, 24.91, 29.92, 35.54, 99]
TITLES = [(0, 5.29, "Smart glasses aren't supercomputers"), (5.29, 9.21, "Eyes and ears on a leash"), (9.21, 16.72, "Capture, then send out"),
          (16.72, 24.91, "AI answers in your ear"), (24.91, 29.92, "Small battery, small chip"), (29.92, 35.54, "The catch: it sees what you see"),
          (35.54, 44, "Next: how a smart ring works")]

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



def glasses(d, cx, cy, s=1.0, cam=True, rec=False, t=0.0):
    for sx in (-1, 1):
        rr(d, (cx + sx * 100 * s - 78 * s, cy - 55 * s, cx + sx * 100 * s + 78 * s, cy + 55 * s), 38 * s, fill=PANEL, outline=OR, w=8 * s)
    ln(d, [(cx - 24 * s, cy - 15 * s), (cx + 24 * s, cy - 15 * s)], OR, 8 * s)
    for sx in (-1, 1):
        ln(d, [(cx + sx * 178 * s, cy - 25 * s), (cx + sx * 215 * s, cy - 40 * s)], OR, 8 * s)
    if cam:
        ell(d, cx - 178 * s, cy - 50 * s, 11 * s, fill=BLUE, outline=WHITE, w=2)
    if rec and int(t * 3) % 2 == 0:
        ell(d, cx + 178 * s, cy - 50 * s, 10 * s, fill=RCOL)

def cloud(d, cx, cy, s=1.0, col=SOFT):
    for dx, dy, r_ in ((-50, 10, 38), (0, -14, 50), (52, 8, 40)):
        ell(d, cx + dx * s, cy + dy * s, r_ * s, fill=col)
    rr(d, (cx - 88 * s, cy + 5 * s, cx + 92 * s, cy + 48 * s), 20 * s, fill=col)

def packets(d, p0, p1, tl, col, n=4, speed=0.9, r_=11):
    for k in range(n):
        u = (tl * speed + k / n) % 1.0
        ell(d, lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u), r_, fill=col)

def dashed(d, p0, p1, col, n=14):
    for k in range(n):
        a = k / n; b = (k + 0.55) / n
        ln(d, [(lerp(p0[0], p1[0], a), lerp(p0[1], p1[1], a)), (lerp(p0[0], p1[0], b), lerp(p0[1], p1[1], b))], col, 6, cap=False)

def small_phone(d, cx, cy, s=1.0):
    rr(d, (cx - 55 * s, cy - 100 * s, cx + 55 * s, cy + 100 * s), 18 * s, fill=PANEL, outline=SOFT, w=5 * s)
    ell(d, cx, cy + 78 * s, 6 * s, fill=SOFT)

def scene1(img, d, t, tl):
    glasses(d, 360, 520, 1.25, t=t)
    if tl > 1.3:
        p = eob((tl - 1.3) / 0.5)
        rr(d, (260, 270, 460, 350), 16, fill=PANEL, outline=SOFT, w=4)
        tx(d, 360, 310, "SUPER CPU", 30 * p, SOFT, stroke=3)
        if tl > 2.2:
            q = eob((tl - 2.2) / 0.4)
            ln(d, [(300, 275), (420, 345)], RCOL, 12 * q); ln(d, [(420, 275), (300, 345)], RCOL, 12 * q)
    if tl > 3.4:
        tx(d, 360, 760, "just a camera, mics, speakers", 32, OR, stroke=4)
    return d

def scene2(img, d, t, tl):
    glasses(d, 185, 520, 0.72, t=t)
    small_phone(d, 580, 520, 1.15)
    dashed(d, (290, 520), (520, 520), OR)
    packets(d, (290, 520), (520, 520), tl, BLUE, 3)
    tx(d, 185, 625, "eyes + ears", 30, WHITE, stroke=4)
    tx(d, 580, 665, "phone", 30, WHITE, stroke=4)
    if tl > 1.8:
        tx(d, 360, 790, "a long leash to your phone", 32, OR, stroke=4)
    return d

def scene3(img, d, t, tl):
    if tl < 3.68:
        glasses(d, 360, 560, 1.3, t=t)
        for k in range(3):
            r_ = 30 + ((tl * 70 + k * 40) % 120)
            a = 1 - (r_ - 30) / 120
            ell(d, 360 - 178 * 1.3, 560 - 50 * 1.3, r_, outline=tuple(int(lerp(40, v, a)) for v in BLUE), w=3)
        tx(d, 130, 400, "camera", 30, BLUE, stroke=4)
        if tl > 1.2:
            for k in range(3):
                r_ = 14 + ((tl * 60 + k * 30) % 60)
                a = 1 - (r_ - 14) / 60
                ell(d, 360 + 120, 560 - 10, r_, outline=tuple(int(lerp(40, v, a)) for v in OR), w=3)
            tx(d, 560, 400, "mics", 30, OR, stroke=4)
        tx(d, 360, 790, "captures what you see + hear", 30, SOFT, stroke=4)
    else:
        q = tl - 3.68
        glasses(d, 130, 480, 0.45, t=t)
        small_phone(d, 360, 480, 0.9)
        cloud(d, 600, 470, 0.8)
        dashed(d, (205, 480), (300, 480), BLUE, 6)
        packets(d, (205, 480), (300, 480), q, BLUE, 2)
        dashed(d, (425, 480), (525, 480), SOFT, 6)
        packets(d, (425, 480), (525, 480), q, SOFT, 2)
        tx(d, 252, 395, "Bluetooth", 26, BLUE, stroke=3)
        tx(d, 360, 620, "phone", 28, WHITE, stroke=3)
        tx(d, 600, 560, "cloud", 28, WHITE, stroke=3)
        tx(d, 360, 790, "sent to phone, or the cloud", 30, OR, stroke=4)
    return d

def scene4(img, d, t, tl):
    if tl < 3.83:
        cloud(d, 360, 380, 1.4)
        rr(d, (270, 430, 450, 510), 18, fill=PANEL, outline=OR, w=4)
        tx(d, 360, 470, "AI model", 34, WHITE, stroke=3)
        dots = "." * (1 + int(tl * 3) % 3)
        tx(d, 360, 570, "thinking" + dots, 30, SOFT, stroke=3)
        if tl > 1.8:
            p = eob((tl - 1.8) / 0.4)
            rr(d, (190, 640, 530, 720), 24, fill=WHITE)
            tx(d, 360, 680, "It's a coffee shop.", 30 * p, DARK, stroke=0)
        tx(d, 360, 790, "figures out, writes an answer", 30, OR, stroke=4)
    else:
        q = tl - 3.83
        glasses(d, 360, 500, 1.3, t=t)
        for k in range(3):
            r_ = 20 + ((q * 60 + k * 25) % 75)
            a = 1 - (r_ - 20) / 75
            for sgn in (1,):
                ell(d, 360 + 215 * 1.3, 500 - 40 * 1.3 + 40, r_, outline=tuple(int(lerp(40, v, a)) for v in GREEN), w=4)
        tx(d, 360, 660, "voice, right at your ear", 32, GREEN, stroke=4)
        tx(d, 360, 790, "speakers in the arms", 30, SOFT, stroke=3)
    return d

def scene5(img, d, t, tl):
    cx, cy, r_ = 360, 440, 140
    ell(d, cx, cy, r_, outline=SOFT, w=8)
    a = tl * 2.2
    ln(d, [(cx, cy), (cx + r_ * 0.85 * math.sin(a), cy - r_ * 0.85 * math.cos(a))], OR, 10)
    ell(d, cx, cy, 12, fill=OR)
    tx(d, cx, cy + 200, "~1 second", 46, WHITE, stroke=5)
    if tl > 1.2:
        rr(d, (200, 700, 360, 760), 12, outline=SOFT, w=5)
        rr(d, (360, 718, 372, 742), 4, fill=SOFT)
        rr(d, (206, 706, 240, 754), 8, fill=RCOL)
        tx(d, 280, 800, "tiny battery", 26, SOFT, stroke=3)
        rr(d, (430, 700, 520, 760), 10, fill=PANEL, outline=OR, w=4)
        tx(d, 475, 730, "chip", 26, WHITE, stroke=3)
        tx(d, 475, 800, "can't run hot", 26, SOFT, stroke=3)
    return d

def scene6(img, d, t, tl):
    if tl < 1.1:
        tx(d, 360, 480, "?", 160 * eob(tl / 0.4), OR, stroke=8)
        return d
    glasses(d, 190, 520, 0.7, rec=True, t=t)
    # camera view cone
    poly(d, [(250, 495), (640, 380), (640, 640)], (70, 52, 36))
    for i, x in enumerate((470, 560, 620)):
        ell(d, x, 470 + i * 15, 20, fill=SOFT)
        rr(d, (x - 26, 495 + i * 15, x + 26, 560 + i * 15), 14, fill=SOFT)
    if tl > 2.4:
        tx(d, 540, 345, "people nearby", 28, SOFT, stroke=3)
    if tl > 3.4:
        p = eob((tl - 3.4) / 0.4)
        tx(d, 360, 740, "recorded without knowing", 32 * p, RCOL, stroke=4)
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

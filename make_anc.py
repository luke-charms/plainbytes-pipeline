#!/usr/bin/env python3
"""PlainBytes Short: How noise-cancelling headphones work. 720x1280, 30fps. Reuses helpers from the ChatGPT template."""
import math, os, sys, re, subprocess, random
import numpy as np
from PIL import Image, ImageDraw
import template_chatgpt_video as T
from template_chatgpt_video import (S, W, H, FPS, OR, OR2, RED, WHITE, SOFT, DARK, PANEL, TAN, BLUE, BG, rr, ell, ln, poly, tx, tw,
                                    wrap, glow, robot, chip_logo, bolt, clamp, lerp, eo3, eio, eob, prog)
DUR = 43.0
GREEN = (120, 220, 130); RCOL = (255, 90, 90); BCOL = (90, 150, 255)

SENTS = ["Your noise cancelling headphones don't block sound.", "They fight it.", "Here's what's actually happening.",
         "Sound is a wave, like ripples on a pond.", "Two ripples that are exact opposites cancel out and leave flat water.",
         "Tiny microphones on the headphones listen to the noise around you.",
         "A chip flips that wave upside down, and the speaker plays this mirror image.",
         "The noise and its mirror image meet at your ear, and they add up to almost nothing.",
         "All this happens in a few millionths of a second, thousands of times every second.",
         "The catch?", "It works best on steady sounds, like engine hum.",
         "A sudden bang or a voice is too fast and too messy to cancel.",
         "Next up: how an SSD stores your files.", "Follow for more."]
SS = [0.25, 2.91, 4.15, 5.84, 8.63, 12.19, 16.01, 20.4, 25.03, 29.51, 30.46, 33.71, 37.93, 40.23]
SPEECH_END = 41.2
SCENES = [0, 5.84, 12.19, 16.01, 25.03, 29.51, 37.93, 99]
TITLES = [(0, 5.84, "Headphones don't block sound"), (5.84, 12.19, "Opposite waves cancel out"), (12.19, 16.01, "Tiny mics listen to noise"),
          (16.01, 25.03, "Flip it, play the mirror"), (25.03, 29.51, "Done in millionths of a second"), (29.51, 37.93, "The catch: sudden sounds"),
          (37.93, 44, "Next: how an SSD works")]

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


def wave(d, x0, x1, yc, amp, ph, col, w=7, f=0.035, env=None):
    pts = []
    n = int((x1 - x0) / 6)
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        e = 1.0 if env is None else env(x)
        pts.append((x, yc - amp * e * math.sin((x - x0) * f * 2 * math.pi / 6 * 1.0 + ph)))
    ln(d, pts, col, w)

def phones(d, cx, cy, s=1.0, glowcol=None):
    pts = [(cx + s * 150 * math.cos(math.pi + math.pi * k / 24), cy - s * 20 + s * 150 * math.sin(math.pi + math.pi * k / 24)) for k in range(25)]
    ln(d, pts, TAN, int(18 * s))
    for sx in (-1, 1):
        rr(d, (cx + sx * 150 * s - 38 * s, cy - 50 * s, cx + sx * 150 * s + 38 * s, cy + 90 * s), int(18 * s), fill=OR, outline=WHITE, w=3)

def scene1(img, d, t, tl):
    phones(d, 360, 560, 1.15)
    amp = 26
    wave(d, 30, 150, 560, amp, -tl * 9, RCOL, 7)
    tx(d, 90, 470, "noise", 30, RCOL, stroke=3)
    if tl > 2.7:
        p = eo3((tl - 2.7) / 0.5)
        wave(d, 150, 280, 560, amp * p, tl * 9 + math.pi, BCOL, 7)
        tx(d, 215, 700, "anti-noise", 28, BCOL, stroke=3)
    if tl > 1.0:
        tx(d, 360, 790, "blocking ✗   fighting ✓", 34, OR, stroke=4) if tl > 3.0 else None
    return d

def scene2(img, d, t, tl):
    ph = tl * 5
    wave(d, 60, 660, 360, 50, -ph, RCOL, 8)
    tx(d, 360, 292, "wave A", 28, RCOL, stroke=3)
    if tl > 2.8:
        p = eo3((tl - 2.8) / 0.5)
        wave(d, 60, 660, 520, 50 * p, -ph + math.pi, BCOL, 8)
        tx(d, 360, 452, "mirror wave", 28, BCOL, stroke=3)
        k = clamp((tl - 3.6) / 1.2)
        wave(d, 60, 660, 700, 50 * (1 - k), -ph, WHITE, 8)
        tx(d, 360, 790, "A + mirror = flat", 34, OR, stroke=4)
    else:
        wave(d, 60, 660, 700, 50, -ph, WHITE, 8)
        tx(d, 360, 790, "ripples on a pond", 34, SOFT, stroke=4)
    return d

def scene3(img, d, t, tl):
    cx, cy = 400, 520
    rr(d, (cx - 110, cy - 150, cx + 110, cy + 150), 50, fill=OR, outline=WHITE, w=4)
    ell(d, cx - 40, cy - 120, 16, fill=WHITE)
    tx(d, cx - 40, cy - 168, "mic", 28, WHITE, stroke=3)
    wave(d, 30, cx - 120, cy - 60, 26, -tl * 9, RCOL, 7)
    for k in range(3):
        r_ = 40 + ((tl * 60 + k * 30) % 90)
        a = 1 - (r_ - 40) / 90
        ell(d, cx - 40, cy - 120, r_, outline=tuple(int(lerp(40, v, a)) for v in SOFT), w=3)
    tx(d, 360, 760, "listening to the noise", 34, OR, stroke=4)
    return d

def scene4(img, d, t, tl):
    if tl < 4.39:
        wave(d, 30, 190, 440, 40, -tl * 9, RCOL, 7)
        rr(d, (200, 330, 380, 550), 24, fill=PANEL, outline=OR, w=4)
        tx(d, 290, 440, "chip", 40, WHITE, stroke=3)
        tx(d, 290, 590, "flip ↕", 32, OR, stroke=3)
        wave(d, 390, 560, 440, 40, -tl * 9 + math.pi, BCOL, 7)
        rr(d, (570, 380, 670, 500), 18, fill=TAN, outline=WHITE, w=3)
        tx(d, 620, 440, "🔈" if False else "spk", 26, WHITE, stroke=2)
        tx(d, 360, 720, "speaker plays the mirror", 32, BCOL, stroke=4) if tl > 2.0 else None
    else:
        q = tl - 4.39
        ell(d, 360, 480, 70, fill=TAN, outline=WHITE, w=4)
        tx(d, 360, 480, "EAR", 34, WHITE, stroke=3)
        wave(d, 30, 280, 480, 40, -tl * 9, RCOL, 7)
        wave(d, 440, 690, 480, 40, tl * 9 + math.pi, BCOL, 7)
        k = clamp((q - 1.0) / 1.0)
        if k > 0:
            ell(d, 360, 480, 70 + 12 * math.sin(q * 6), outline=GREEN, w=5)
            tx(d, 360, 640, "≈ silence", 56 * eob(k), GREEN, stroke=5)
        tx(d, 360, 760, "meet at your ear", 32, SOFT, stroke=3)
    return d

def scene5(img, d, t, tl):
    cx, cy, r_ = 360, 500, 150
    ell(d, cx, cy, r_, outline=SOFT, w=8)
    a = tl * 9
    ln(d, [(cx, cy), (cx + r_ * 0.85 * math.sin(a), cy - r_ * 0.85 * math.cos(a))], OR, 10)
    ell(d, cx, cy, 12, fill=OR)
    for k in range(12):
        b = k * math.pi / 6
        ln(d, [(cx + (r_ - 18) * math.sin(b), cy - (r_ - 18) * math.cos(b)), (cx + (r_ - 4) * math.sin(b), cy - (r_ - 4) * math.cos(b))], SOFT, 4)
    tx(d, 360, 740, "millionths of a second", 34, OR, stroke=4)
    if tl > 2.0:
        tx(d, 360, 790, "× thousands per second", 30, SOFT, stroke=3)
    return d

def scene6(img, d, t, tl):
    if tl < 4.2:
        ph = tl * 5
        wave(d, 60, 660, 400, 50, -ph, RCOL, 8)
        wave(d, 60, 660, 540, 50, -ph + math.pi, BCOL, 8)
        k = clamp((tl - 0.5) / 1.0)
        wave(d, 60, 660, 690, 50 * (1 - k), -ph, WHITE, 8)
        if tl > 1.0:
            tx(d, 360, 300, "steady hum ✓", 40, GREEN, stroke=4)
    else:
        q = tl - 4.2
        rnd = random.Random(int(q * 14))
        pts = [(60 + 600 * k / 80, 450 + (rnd.uniform(-90, 90) if 25 < k < 55 else rnd.uniform(-8, 8))) for k in range(81)]
        ln(d, pts, RCOL, 7)
        pts2 = [(x, 690 + (y - 450) * 0.8) for x, y in pts]
        ln(d, pts2, WHITE, 6)
        tx(d, 360, 300, "bang / voice ✗", 40, RCOL, stroke=4)
        tx(d, 360, 580, "too fast, too messy", 30, SOFT, stroke=3)
        tx(d, 360, 790, "leaks through", 34, OR, stroke=4)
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

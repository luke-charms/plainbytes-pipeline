#!/usr/bin/env python3
"""PlainBytes Short: How smart rings work. 720x1280, 30fps. Frames piped to ffmpeg."""
import math, os, sys, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H, S, FPS = 720, 1280, 2, 30
DUR = 43.5
OR = (255, 176, 32); OR2 = (226, 136, 20); RED = (255, 90, 54); WHITE = (255, 255, 255)
SOFT = (243, 217, 184); DARK = (22, 17, 13); PANEL = (48, 36, 28); EYE = (255, 243, 214)
TAN = (150, 112, 78); BLUE = (120, 200, 255)

INTER = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
POP = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'


@lru_cache(maxsize=None)
def F(size, kind='b'):
    return ImageFont.truetype(INTER if kind == 'b' else POP, max(1, int(round(size * S))))


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def eo3(t): t = clamp(t); return 1 - (1 - t) ** 3
def eio(t): t = clamp(t); return 3 * t * t - 2 * t * t * t
def eob(t, s=1.70158):
    t = clamp(t); return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
def prog(t, a, dur): return clamp((t - a) / dur)


# ---------- drawing helpers (coordinates in 720x1280 space) ----------
def rr(d, box, r, fill=None, outline=None, w=0):
    d.rounded_rectangle([box[0] * S, box[1] * S, box[2] * S, box[3] * S], radius=max(0, r * S),
                        fill=fill, outline=outline, width=round(w * S))

def ell(d, cx, cy, rx, ry=None, fill=None, outline=None, w=0):
    ry = rx if ry is None else ry
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill, outline=outline, width=round(w * S))

def poly(d, pts, fill):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill)

def ln(d, pts, fill, w, cap=True):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, round(w * S)), joint='curve')
    if cap:
        for x, y in (pts[0], pts[-1]):
            ell(d, x, y, w / 2, fill=fill)

def tx(d, x, y, s, size, fill=WHITE, anchor='mm', kind='b', stroke=0, sf=DARK):
    d.text((x * S, y * S), s, font=F(size, kind), fill=fill, anchor=anchor,
           stroke_width=round(stroke * S), stroke_fill=sf)

def tw(s, size, kind='b'):
    return F(size, kind).getlength(s) / S

def wrap(s, size, maxw, kind='b'):
    words, lines, cur = s.split(' '), [], ''
    for w_ in words:
        trial = (cur + ' ' + w_).strip()
        if tw(trial, size, kind) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def rotpoly(d, cx, cy, w, h, ang, fill):
    a = math.radians(ang); c, s_ = math.cos(a), math.sin(a)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + dx * c - dy * s_, cy + dx * s_ + dy * c))
    poly(d, pts, fill)

def glow(img, box, color, r=26, a=150, rad=30):
    x0, y0, x1, y1 = [int(v * S) for v in box]
    pad = int(r * S * 2)
    ov = Image.new('RGBA', (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([pad, pad, pad + x1 - x0, pad + y1 - y0], radius=int(rad * S), fill=color + (a,))
    ov = ov.filter(ImageFilter.GaussianBlur(r * S))
    img.paste(ov, (x0 - pad, y0 - pad), ov)


# ---------- background ----------
def make_bg():
    ys = np.linspace(0, 1, H * S)[:, None, None]
    xs = np.linspace(0, 1, W * S)[None, :, None]
    t = np.clip(0.65 * ys + 0.35 * xs, 0, 1)
    c1 = np.array((26, 20, 16), float); c2 = np.array((48, 32, 21), float)
    arr = (c1 + (c2 - c1) * t).astype(np.uint8)
    arr = np.broadcast_to(arr, (H * S, W * S, 3)).copy()
    im = Image.fromarray(arr, 'RGB')
    d = ImageDraw.Draw(im)
    col = (66, 46, 30)
    for y0, dirx in ((250, 1), (700, 1), (1000, 1)):
        for side in (0, 1):
            xs_ = (lambda x: x) if side == 0 else (lambda x: W - x)
            pts = [(xs_(0), y0), (xs_(34), y0), (xs_(54), y0 + 20), (xs_(74), y0 + 20)]
            ln(d, pts, col, 3, cap=False)
            ell(d, *pts[-1], 5, fill=col)
    return im

BG = make_bg()


# ---------- characters / props ----------
def robot(d, cx, cy, sc, t, mood='normal', arms=(14, 14), look=0.0, bob=True):
    y = cy + (math.sin(t * 4.2) * 5 * sc if bob else 0)
    for side, th in ((-1, arms[0]), (1, arms[1])):
        sx, sy = cx + side * 66 * sc, y + 105 * sc
        a = math.radians(th)
        ex, ey = sx + side * math.sin(a) * 80 * sc, sy + math.cos(a) * 80 * sc
        ln(d, [(sx, sy), (ex, ey)], OR2, 17 * sc)
        ell(d, ex, ey, 15 * sc, fill=OR)
    rr(d, (cx - 68 * sc, y + 66 * sc, cx + 68 * sc, y + 196 * sc), 28 * sc, fill=OR2)
    rr(d, (cx - 40 * sc, y + 98 * sc, cx + 40 * sc, y + 152 * sc), 14 * sc, fill=DARK)
    ell(d, cx - 16 * sc, y + 125 * sc, 7 * sc, fill=RED)
    ell(d, cx + 12 * sc, y + 125 * sc, 7 * sc, fill=OR)
    ln(d, [(cx, y - 80 * sc), (cx, y - 112 * sc)], OR2, 7 * sc)
    ell(d, cx, y - 121 * sc, 11 * sc, fill=RED)
    rr(d, (cx - 114 * sc, y - 30 * sc, cx - 90 * sc, y + 22 * sc), 9 * sc, fill=OR2)
    rr(d, (cx + 90 * sc, y - 30 * sc, cx + 114 * sc, y + 22 * sc), 9 * sc, fill=OR2)
    rr(d, (cx - 96 * sc, y - 82 * sc, cx + 96 * sc, y + 62 * sc), 36 * sc, fill=OR)
    rr(d, (cx - 76 * sc, y - 62 * sc, cx + 76 * sc, y + 42 * sc), 24 * sc, fill=DARK)
    e1, e2, ey = cx - 32 * sc, cx + 32 * sc, y - 20 * sc
    my = y + 22 * sc
    blink = (t % 3.6) < 0.12
    if mood in ('normal', 'flat', 'read') and blink:
        for ex in (e1, e2):
            ln(d, [(ex - 11 * sc, ey), (ex + 11 * sc, ey)], EYE, 5 * sc)
    elif mood in ('normal', 'flat', 'read'):
        for ex in (e1, e2):
            ell(d, ex, ey, 14 * sc, fill=EYE)
            ell(d, ex + look * 6 * sc, ey, 6 * sc, fill=DARK)
    if mood == 'normal':
        pts = [(cx - 24 * sc + i * 6 * sc, my + 8 * sc * (1 - ((i - 4) / 4) ** 2)) for i in range(9)]
        ln(d, pts, EYE, 5 * sc)
    elif mood in ('flat', 'read'):
        ln(d, [(cx - 18 * sc, my + 6 * sc), (cx + 18 * sc, my + 6 * sc)], EYE, 5 * sc)
    elif mood == 'confused':
        ell(d, e1, ey, 15 * sc, fill=EYE); ell(d, e1 + 3 * sc, ey, 6 * sc, fill=DARK)
        ell(d, e2, ey + 2 * sc, 9 * sc, fill=EYE); ell(d, e2 - 1 * sc, ey + 2 * sc, 4 * sc, fill=DARK)
        ln(d, [(e2 - 16 * sc, ey - 22 * sc), (e2 + 14 * sc, ey - 32 * sc)], EYE, 5 * sc)
        pts = [(cx - 24 * sc + i * 6 * sc, my + 6 * sc + math.sin(i * 1.3) * 4 * sc) for i in range(9)]
        ln(d, pts, EYE, 5 * sc)
    elif mood == 'smug':
        for ex in (e1, e2):
            ell(d, ex, ey, 14 * sc, fill=EYE); ell(d, ex + 3 * sc, ey + 3 * sc, 6 * sc, fill=DARK)
            rr(d, (ex - 16 * sc, ey - 16 * sc, ex + 16 * sc, ey - 2 * sc), 0, fill=DARK)
            ln(d, [(ex - 15 * sc, ey - 2 * sc), (ex + 15 * sc, ey - 2 * sc)], EYE, 4 * sc, cap=False)
        ln(d, [(cx - 24 * sc, my + 4 * sc), (cx + 6 * sc, my + 12 * sc), (cx + 26 * sc, my - 2 * sc)], EYE, 5 * sc)
    elif mood == 'happy':
        for ex in (e1, e2):
            ln(d, [(ex - 11 * sc, ey + 6 * sc), (ex, ey - 6 * sc), (ex + 11 * sc, ey + 6 * sc)], EYE, 5 * sc)
        d.pieslice([(cx - 22 * sc) * S, (my - 12 * sc) * S, (cx + 22 * sc) * S, (my + 22 * sc) * S], 0, 180, fill=EYE)
    elif mood == 'oops':
        for ex in (e1, e2):
            ell(d, ex, ey, 16 * sc, fill=EYE); ell(d, ex + 2 * sc, ey - 3 * sc, 4 * sc, fill=DARK)
        ell(d, cx, my + 5 * sc, 9 * sc, 7 * sc, fill=EYE)
        dy = (t * 26) % 26
        poly(d, [(cx + 92 * sc, y - 62 * sc + dy), (cx + 84 * sc, y - 44 * sc + dy), (cx + 100 * sc, y - 44 * sc + dy)], BLUE)
        ell(d, cx + 92 * sc, y - 42 * sc + dy, 8 * sc, fill=BLUE)
    return y


def hand_pos(cx, y, sc, side, th):
    a = math.radians(th)
    return (cx + side * 66 * sc + side * math.sin(a) * 80 * sc, y + 105 * sc + math.cos(a) * 80 * sc)


def bubble(d, box, tail, fill=WHITE):
    rr(d, box, 28, fill=fill)
    x0, y0, x1, y1 = box
    tx_, ty_ = tail
    bx = clamp(tx_, x0 + 40, x1 - 40)
    poly(d, [(bx - 22, y1 - 4), (bx + 22, y1 - 4), (tx_, ty_)], fill)


def cat(d, cx, cy, r):
    c = (255, 200, 120)
    poly(d, [(cx - r * 0.95, cy - r * 0.2), (cx - r * 0.8, cy - r * 1.3), (cx - r * 0.1, cy - r * 0.75)], c)
    poly(d, [(cx + r * 0.95, cy - r * 0.2), (cx + r * 0.8, cy - r * 1.3), (cx + r * 0.1, cy - r * 0.75)], c)
    ell(d, cx, cy, r, r * 0.88, fill=c)
    for sx in (-1, 1):
        ell(d, cx + sx * r * 0.38, cy - r * 0.1, r * 0.12, r * 0.16, fill=DARK)
        ln(d, [(cx + sx * r * 0.45, cy + r * 0.28), (cx + sx * r * 1.15, cy + r * 0.2)], DARK, 2.5, cap=False)
        ln(d, [(cx + sx * r * 0.45, cy + r * 0.36), (cx + sx * r * 1.15, cy + r * 0.46)], DARK, 2.5, cap=False)
    poly(d, [(cx - r * 0.1, cy + r * 0.12), (cx + r * 0.1, cy + r * 0.12), (cx, cy + r * 0.24)], (230, 120, 110))


def chip_logo(d, cx, cy, s):
    for i in (-1, 0, 1):
        ln(d, [(cx + i * 0.5 * s, cy - 0.62 * s), (cx + i * 0.5 * s, cy - 0.46 * s)], OR, 0.07 * s)
        ln(d, [(cx + i * 0.5 * s, cy + 0.46 * s), (cx + i * 0.5 * s, cy + 0.62 * s)], OR, 0.07 * s)
        ln(d, [(cx - 0.62 * s, cy + i * 0.5 * s), (cx - 0.46 * s, cy + i * 0.5 * s)], OR, 0.07 * s)
        ln(d, [(cx + 0.46 * s, cy + i * 0.5 * s), (cx + 0.62 * s, cy + i * 0.5 * s)], OR, 0.07 * s)
    rr(d, (cx - 0.46 * s, cy - 0.46 * s, cx + 0.46 * s, cy + 0.46 * s), 0.12 * s, fill=DARK, outline=OR, w=0.07 * s)
    tx(d, cx, cy + 0.02 * s, 'P', 0.62 * s, OR, kind='p')


def bolt(d, cx, cy, s, fill):
    pts = [(0.15, -1), (-0.55, 0.1), (-0.05, 0.1), (-0.2, 1), (0.6, -0.2), (0.05, -0.2)]
    poly(d, [(cx + x * s, cy + y * s) for x, y in pts], fill)


# ---------- titles & captions ----------

# time warp: new (voiceover) time -> old (animation) time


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


# ======================= SMART RING VIDEO =======================
import json
_J = json.load(open('voiceover_ring.wav.json'))
ST = _J['starts']; ENDS = _J['ends']; TXT = _J['lines']
DUR = round(ENDS[-1] + 1.6, 2)
SENT = [(ST[i], ENDS[i], TXT[i]) for i in range(len(TXT))]

def make_caps():
    caps = []
    for a, b, s in SENT[1:]:
        words = s.split(' ')
        chunks, cur = [], ''
        for w_ in words:
            if cur and len(cur) + 1 + len(w_) > 30:
                chunks.append(cur); cur = w_
            else:
                cur = (cur + ' ' + w_).strip()
        chunks.append(cur)
        tot = sum(len(c) for c in chunks); t0 = a
        for c in chunks:
            t1 = t0 + (b - a) * len(c) / tot
            caps.append((t0, t1, c)); t0 = t1
    return caps
CAPS = make_caps()

TITLES = [(0.1, ST[1] - 0.05, "A smart ring doesn't read your mind"), (ST[1], ST[2] - 0.05, "Here's the real story"),
          (ST[2], ST[3] - 0.05, "A tiny flashlight"), (ST[3], ST[4] - 0.05, "Lights shine into skin"),
          (ST[4], ST[5] - 0.05, "Blood soaks up light"), (ST[5], ST[6] - 0.05, "The wobble is your pulse"),
          (ST[6], ST[7] - 0.05, "More sensors join in"), (ST[7], ST[8] - 0.05, "Move or sleep?"),
          (ST[8], ST[9] - 0.05, "Software makes scores"), (ST[9], ST[10] - 0.05, "The catch: estimates"),
          (ST[10], ST[11] - 0.05, "Trends, not a doctor"), (ST[11], ST[12] - 0.05, "Next: Wi-Fi 7"),
          (ST[12], DUR, "Follow for more")]

def warp(tn): return float(tn)
GREEN = (120, 220, 150); SKIN = (240, 190, 150); BLOOD = (230, 60, 70)

def tag(d, cx, cy, s, size=30, fill=OR, p=1.0):
    if p <= 0: return
    w_ = tw(s, size) + 40
    rr(d, (cx - w_ / 2 * p, cy - 26 * p, cx + w_ / 2 * p, cy + 26 * p), 14 * p, fill=fill)
    if p > 0.6:
        tx(d, cx, cy + 1, s, size * p, DARK, kind='p')

def bigtext(d, x, y, s, size, fill=WHITE):
    tx(d, x, y, s, size, fill, kind='p', stroke=4)

def phone(d, cx, cy, sc=1.0, fill=PANEL, screen=None):
    rr(d, (cx - 70 * sc, cy - 130 * sc, cx + 70 * sc, cy + 130 * sc), 20 * sc, fill=fill, outline=WHITE, w=5)
    rr(d, (cx - 58 * sc, cy - 112 * sc, cx + 58 * sc, cy + 112 * sc), 12 * sc, fill=screen or DARK)

def arc(d, cx, cy, r, a0, a1, col, w):
    d.arc([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], a0, a1, fill=col, width=round(w * S))

def ring(d, cx, cy, r, th=34, col=OR, sensor=True):
    ell(d, cx, cy, r, fill=None, outline=col, w=th)
    ell(d, cx, cy, r + th / 2, fill=None, outline=OR2, w=3)
    if sensor:
        rr(d, (cx - 34, cy + r - th / 2 - 4, cx + 34, cy + r + th / 2 + 4), 10, fill=DARK)
        for dx in (-18, 0, 18):
            ell(d, cx + dx, cy + r - th / 2 + 4, 5, fill=GREEN)

def wave(tl, x, speed=1.0):
    ph = (x / 60.0 - tl * speed * 2.2) % 3.0
    return -70 * math.exp(-((ph - 1.0) * 5) ** 2) + 28 * math.exp(-((ph - 1.4) * 4) ** 2)

def scene1(img, d, t, tl):
    pe = eob(tl / 0.5)
    ring(d, 360, 500, 120 * pe, 44)
    if tl > 1.0:
        tag(d, 200, 740, "mind reading: no", 26, fill=RED, p=eob((tl - 1.0) / 0.4))
    if tl > 2.4:
        tag(d, 520, 740, "sensors: yes", 26, fill=GREEN, p=eob((tl - 2.4) / 0.4))

def scene2(img, d, t, tl):
    pe = eob(tl / 0.5)
    rr(d, (290, 300 + (1 - pe) * 80, 430, 760), 70, fill=SKIN)
    rr(d, (278, 520, 442, 580), 18, fill=OR, outline=OR2, w=4)
    if tl > 0.7:
        for k in range(5):
            a = lerp(-0.6, 0.6, k / 4)
            ln(d, [(360, 580), (360 + 200 * math.sin(a), 580 + 120 * math.cos(a) + 40)], (255, 240, 120), 6)
        glow(img, (300, 560, 420, 600), (255, 240, 120), 24, 140)
        tag(d, 360, 270, "tiny flashlight", 28, fill=WHITE, p=eob((tl - 1.0) / 0.4))

def scene3(img, d, t, tl):
    ell(d, 360, 520, 230, 170, fill=SKIN)
    rr(d, (150, 650, 570, 705), 24, fill=OR)
    rr(d, (320, 660, 400, 695), 8, fill=DARK)
    for dx in (-26, 0, 26):
        ell(d, 360 + dx, 676, 6, fill=GREEN)
    beat = 0.5 + 0.5 * math.sin(tl * 7)
    vr = 34 + (10 * beat if tl > 3.0 else 0)
    ell(d, 360, 500, vr, fill=BLOOD)
    if tl > 0.3:
        a = 0.5 + 0.5 * math.sin(tl * 5)
        for dx in (-26, 0, 26):
            ln(d, [(360 + dx, 660), (360 + dx * 0.5, 540)], GREEN, 4 if tl > 3.0 and beat > 0.5 else 7, cap=False)
        tag(d, 200, 300, "LED lights", 26, fill=GREEN, p=eob((tl - 0.4) / 0.4))
    if tl > 3.0:
        tag(d, 520, 300, "blood absorbs light", 26, fill=BLOOD, p=eob((tl - 3.0) / 0.4))

def scene4(img, d, t, tl):
    rr(d, (60, 360, 660, 620), 24, fill=PANEL, outline=WHITE, w=4)
    pts = [(80 + i * 8, 490 + wave(tl, 80 + i * 8)) for i in range(0, 73)]
    ln(d, pts, GREEN, 6, cap=False)
    tag(d, 360, 300, "light bounces back", 28, fill=WHITE, p=eob(tl / 0.4))
    if tl > 1.2:
        bigtext(d, 360, 700, "72 beats per minute", 38, OR)

def scene5(img, d, t, tl):
    # thermometer
    p1 = eob(tl / 0.5)
    rr(d, (170, 340, 230, 600), 30, fill=WHITE)
    ell(d, 200, 620, 46 * p1, fill=RED)
    rr(d, (186, 560 - 120 * eio(tl / 1.2), 214, 600), 10, fill=RED)
    tag(d, 200, 740, "temperature", 26, fill=OR, p=eob((tl - 0.5) / 0.4))
    # motion
    if tl > 0.9:
        sh = math.sin(tl * 14) * 14
        ring(d, 520 + sh, 480, 70, 28, sensor=False)
        for k in (-1, 1):
            ln(d, [(600 + k * 70 + 20, 400), (610 + k * 70 + 20, 560)], BLUE, 5, cap=False) if False else None
        ln(d, [(410, 420), (440, 400), (410, 380)], BLUE, 6)
        ln(d, [(630, 420), (600, 400), (630, 380)], BLUE, 6)
        tag(d, 520, 740, "motion", 26, fill=BLUE, p=eob((tl - 1.1) / 0.4))

def scene6(img, d, t, tl):
    hs = [200, 220, 160, 190, 90, 70, 110, 60, 50, 80, 55, 45]
    for i, h in enumerate(hs):
        p = eob((tl - 0.2 - i * 0.12) / 0.4)
        x = 100 + i * 45
        rr(d, (x - 16, 700 - h * p, x + 16, 700), 6, fill=OR if i < 4 else BLUE)
    tag(d, 220, 380, "moving", 26, fill=OR, p=eob((tl - 0.3) / 0.4))
    if tl > 1.8:
        ell(d, 520, 400, 40, fill=SOFT)
        ell(d, 538, 388, 36, fill=(48, 36, 28))
        tag(d, 520, 480, "asleep", 26, fill=BLUE, p=eob((tl - 1.8) / 0.4))

def scene7(img, d, t, tl):
    p = eio(tl / 1.6)
    for cx, lab, num, v, col in ((200, "Sleep", "82", 0.82, BLUE), (520, "Recovery", "74", 0.74, GREEN)):
        arc(d, cx, 520, 80, 0, 360, PANEL, 20)
        arc(d, cx, 520, 80, -90, -90 + 360 * v * p, col, 20)
        tx(d, cx, 520, str(int(int(num) * p)), 52, WHITE, kind='p')
        tx(d, cx, 650, lab, 30, WHITE, kind='p')
    tag(d, 360, 330, "numbers become scores", 28, fill=WHITE, p=eob((tl - 0.3) / 0.4))

def scene8(img, d, t, tl):
    if tl < 2.55:
        ring(d, 200, 520, 70, 28)
        tx(d, 330, 520, "≈", 70, WHITE, kind='p')
        tag(d, 520, 520, "estimate", 30, fill=OR, p=eob(tl / 0.4))
        if tl > 1.0:
            tx(d, 330, 640, "≠", 70, RED, kind='p')
            tag(d, 520, 640, "diagnosis", 30, fill=RED, p=eob((tl - 1.0) / 0.4))
    else:
        k = tl - 2.55
        pts = [(90 + i * 20, 560 - i * 6 + math.sin(i * 1.7) * 26) for i in range(0, 28)]
        n = int(len(pts) * eio(k / 1.3)) + 1
        ln(d, pts[:n], GREEN, 7)
        tag(d, 360, 400, "good for trends", 28, fill=GREEN, p=eob((k - 0.2) / 0.4))
        if k > 1.6:
            rr(d, (326, 650, 394, 718), 14, fill=WHITE)
            rr(d, (352, 662, 368, 706), 3, fill=RED); rr(d, (338, 676, 382, 692), 3, fill=RED)
            ln(d, [(310, 640), (410, 730)], RED, 8)
            tag(d, 360, 780, "not a doctor", 26, fill=RED, p=eob((k - 1.6) / 0.4))

def scene9(img, d, t, tl):
    cx, cy, sc = 360, 420, 1.25
    arms = (125, 125) if tl < 1.5 else (14, 14)
    robot(d, cx, cy, sc, t, 'happy', arms=arms)
    if tl < 2.0:
        tag(d, 360, 790, "next: Wi-Fi 7", 28, p=eob((tl - 0.1) / 0.4))
    else:
        p = eob((tl - 2.0) / 0.4)
        chip_logo(d, 238, 760, 62 * p)
        tx(d, 290, 760, "PlainBytes", 44 * p, WHITE, anchor='lm', kind='p')


STARTS = [ST[i] for i in (2, 3, 5, 6, 7, 8, 9, 11)]
BOUNDS = [0, ST[2], ST[3], ST[5], ST[6], ST[7], ST[8], ST[9], ST[11], DUR + 1]
SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8, scene9]
def render_frame(tn, idx=0):
    t = warp(tn)
    img = BG.copy()
    d = ImageDraw.Draw(img)
    for i, fn in enumerate(SCENES):
        if BOUNDS[i] <= t < BOUNDS[i + 1]:
            r = fn(img, d, t, t - BOUNDS[i])
            if r is not None: d = r
            break
    draw_title(d, t)
    draw_caption(d, tn)
    for st_ in STARTS:
        if 0 <= t - st_ < 0.15:
            a = 0.25 * (1 - (t - st_) / 0.15)
            img = Image.blend(img, Image.new('RGB', img.size, WHITE), a)
    return img.reduce(S)



def preview(times, out):
    os.makedirs(out, exist_ok=True)
    for t in times:
        render_frame(t, int(t * 30)).save(f"{out}/f_{t:05.2f}.png")


def full(outfile):
    tmp = outfile.replace('.mp4', '_tmp.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-an', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(render_frame(i / FPS, i).tobytes())
        if i % 150 == 0:
            print('frame', i, '/', n, flush=True)
    p.stdin.close()
    if p.wait() == 0:
        os.rename(tmp, outfile)
        print('done', outfile)
    else:
        print('ffmpeg failed')


if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        preview([float(x) for x in sys.argv[3:]], sys.argv[2])
    else:
        full(sys.argv[2])


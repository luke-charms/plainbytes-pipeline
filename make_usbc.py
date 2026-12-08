#!/usr/bin/env python3
"""PlainBytes Short: How USB-C works. 720x1280, 30fps. Frames piped to ffmpeg."""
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


# ======================= USB-C VIDEO =======================
import json
_J = json.load(open('voiceover_usbc.wav.json'))
ST = _J['starts']; ENDS = _J['ends']; TXT = _J['lines']
DUR = ENDS[-1] + 1.6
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

TITLES = [(0.1, ST[1] - 0.05, "Just a shape"), (ST[1], ST[2] - 0.05, "Here's the real story"),
          (ST[2], ST[3] - 0.05, "A door that always fits"), (ST[3], ST[4] - 0.05, "Charger and phone talk"),
          (ST[4], ST[5] - 0.05, "Charger lists, phone picks"), (ST[5], ST[6] - 0.05, "Power Delivery"),
          (ST[6], ST[7] - 0.05, "Data speed varies"), (ST[7], ST[8] - 0.05, "A tiny chip inside"),
          (ST[8], ST[9] - 0.05, "No chip: about 60W max"), (ST[9], ST[10] - 0.05, "The catch: look-alikes"),
          (ST[10], ST[11] - 0.05, "Check the label"), (ST[11], ST[12] - 0.05, "Next: passwords"),
          (ST[12], DUR, "Follow for more")]

def warp(tn): return float(tn)
GREEN = (120, 220, 150)

def tag(d, cx, cy, s, size=30, fill=OR, p=1.0):
    if p <= 0: return
    w_ = tw(s, size) + 40
    rr(d, (cx - w_ / 2 * p, cy - 26 * p, cx + w_ / 2 * p, cy + 26 * p), 14 * p, fill=fill)
    if p > 0.6:
        tx(d, cx, cy + 1, s, size * p, DARK, kind='p')

def bigtext(d, x, y, s, size, fill=WHITE):
    tx(d, x, y, s, size, fill, kind='p', stroke=4)

def pulses(d, a, b, t, col=OR, n=3, size=9, speed=0.7):
    for k in range(n):
        f = (t * speed + k / n) % 1.0
        ell(d, lerp(a[0], b[0], f), lerp(a[1], b[1], f), size, fill=col)

def phone(d, cx, cy, sc=1.0, fill=PANEL, screen=None):
    rr(d, (cx - 70 * sc, cy - 130 * sc, cx + 70 * sc, cy + 130 * sc), 20 * sc, fill=fill, outline=WHITE, w=5)
    rr(d, (cx - 58 * sc, cy - 112 * sc, cx + 58 * sc, cy + 112 * sc), 12 * sc, fill=screen or DARK)

def battery(d, cx, cy, level, col=GREEN, w=300, h=100):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 18, outline=WHITE, w=6)
    rr(d, (cx + w / 2, cy - 22 * h / 100, cx + w / 2 + 16, cy + 22 * h / 100), 6, fill=WHITE)
    if level > 0.01:
        rr(d, (cx - w / 2 + 10, cy - h / 2 + 10, cx - w / 2 + 10 + (w - 20) * level, cy + h / 2 - 10), 10, fill=col)

def usbc(d, cx, cy, s=1.0, col=WHITE):
    rr(d, (cx - 90 * s, cy - 36 * s, cx + 90 * s, cy + 36 * s), 36 * s, fill=PANEL, outline=col, w=6)
    rr(d, (cx - 62 * s, cy - 8 * s, cx + 62 * s, cy + 8 * s), 8 * s, fill=OR)

def charger(d, cx, cy, sc=1.0):
    rr(d, (cx - 50 * sc, cy - 50 * sc, cx + 50 * sc, cy + 50 * sc), 16 * sc, fill=PANEL, outline=WHITE, w=5)
    rr(d, (cx - 16 * sc, cy + 50 * sc, cx + 16 * sc, cy + 66 * sc), 4 * sc, fill=WHITE)
    bolt(d, cx, cy, 24 * sc, OR)

def bolt(d, cx, cy, s, fill):
    pts = [(0.15, -1), (-0.55, 0.1), (-0.05, 0.1), (-0.2, 1), (0.6, -0.2), (0.05, -0.2)]
    poly(d, [(cx + x * s, cy + y * s) for x, y in pts], fill)

def cable(d, a, b, col=WHITE, w=12):
    ln(d, [a, (a[0] + (b[0] - a[0]) * 0.5, a[1] + 30), b], col, w)

def scene1(img, d, t, tl):
    pe = eob(tl / 0.5)
    usbc(d, 360, 520, 1.5 * pe)
    if tl > 1.0:
        tag(d, 200, 700, "shape: yes", 28, fill=GREEN, p=eob((tl - 1.0) / 0.4))
    if tl > 2.6:
        tag(d, 520, 700, "speed: ?", 28, fill=RED, p=eob((tl - 2.6) / 0.4))

def scene2(img, d, t, tl):
    pe = eob(tl / 0.5)
    rr(d, (110, 400 - 90 * pe, 230, 400 + 90 * pe), 14, fill=OR, outline=WHITE, w=5)
    ell(d, 205, 400, 7, fill=DARK)
    tag(d, 170, 560, "same plug", 26, fill=WHITE, p=eob((tl - 0.6) / 0.4))
    if tl > 1.6:
        p = eio((tl - 1.6) / 0.6)
        rr(d, (260, 300, 260 + 380 * p, 320), 10, fill=BLUE)
        pulses(d, (260, 310), (640, 310), tl, BLUE, 3, 6, 0.6) if p > 0.99 else None
        tag(d, 450, 260, "tiny hallway", 24, fill=BLUE, p=eob((tl - 2.0) / 0.4))
    if tl > 2.6:
        p = eio((tl - 2.6) / 0.6)
        rr(d, (260, 440, 260 + 380 * p, 560), 16, fill=GREEN)
        tag(d, 450, 610, "huge hallway", 24, fill=GREEN, p=eob((tl - 3.0) / 0.4))

def scene3(img, d, t, tl):
    phone(d, 170, 650, 0.7)
    charger(d, 560, 640, 1.0)
    cable(d, (225, 650), (505, 650), WHITE, 10)
    if tl < 2.84:
        if tl > 0.2:
            bubble(d, (60, 390, 320, 480), (170, 548))
            tx(d, 190, 435, "hello?", 30, DARK, kind='p')
        if tl > 1.3:
            bubble(d, (400, 390, 660, 480), (560, 585))
            tx(d, 530, 435, "hello!", 30, DARK, kind='p')
    else:
        k = tl - 2.84
        if k > 0.1:
            bubble(d, (390, 330, 670, 460), (560, 585))
            tx(d, 530, 372, "I can give:", 24, DARK, kind='p')
            tx(d, 530, 420, "5V  9V  20V", 32, OR2, kind='p')
        if k > 2.2:
            bubble(d, (50, 390, 330, 480), (170, 548))
            tx(d, 190, 435, "20V, please", 28, DARK, kind='p')

def scene4(img, d, t, tl):
    bigtext(d, 360, 300, "USB Power Delivery", 38, BLUE)
    vs = [("5V", 0.25), ("9V", 0.45), ("15V", 0.7), ("20V", 1.0)]
    for i, (lab, h) in enumerate(vs):
        p = eob((tl - 0.3 - i * 0.45) / 0.5)
        x = 130 + i * 150
        top = 760 - 300 * h * clamp(p)
        if p > 0:
            rr(d, (x - 40, top, x + 40, 760), 12, fill=OR if i < 3 else GREEN)
            tx(d, x, 790, lab, 26, WHITE, kind='p')
    if tl > 2.6:
        tag(d, 360, 400, "sets the voltage", 28, fill=WHITE, p=eob((tl - 2.6) / 0.4))

def scene5(img, d, t, tl):
    tx(d, 360, 300, "data lanes", 32, SOFT, kind='p')
    rr(d, (80, 380, 640, 400), 10, fill=BLUE)
    pulses(d, (80, 390), (640, 390), tl, BLUE, 2, 7, 0.25)
    tag(d, 360, 450, "slow trickle", 24, fill=BLUE, p=eob((tl - 0.4) / 0.4))
    if tl > 1.4:
        p = eio((tl - 1.4) / 0.5)
        rr(d, (80, 540, 80 + 560 * p, 660), 20, fill=GREEN)
        pulses(d, (80, 600), (640, 600), tl * 3, DARK, 6, 10, 0.9)
        tag(d, 360, 720, "tens of gigabits a second", 24, fill=GREEN, p=eob((tl - 1.9) / 0.4))

def scene6(img, d, t, tl):
    if tl < 4.35:
        cable(d, (90, 540), (630, 540), TAN, 14)
        rr(d, (60, 510, 110, 570), 10, fill=PANEL, outline=WHITE, w=4)
        rr(d, (610, 510, 660, 570), 10, fill=PANEL, outline=WHITE, w=4)
        p = eob((tl - 0.4) / 0.5)
        glow(img, (310, 505, 410, 575), OR, 20, 120) if p > 0.5 else None
        rr(d, (330 - 20 * p, 520 - 30 * p, 390 + 20 * p, 580 + 30 * p), 8 * p, fill=OR, outline=DARK, w=3)
        tx(d, 360, 550, "chip", 24 * p, DARK, kind='p')
        tag(d, 360, 340, "tiny chip inside", 28, fill=WHITE, p=eob((tl - 1.2) / 0.4))
        tag(d, 360, 720, "tells devices its limits", 24, fill=OR, p=eob((tl - 2.4) / 0.4))
    else:
        k = tl - 4.35
        cable(d, (90, 420), (630, 420), TAN, 14)
        tag(d, 360, 330, "no chip", 28, fill=RED, p=eob(k / 0.4))
        rr(d, (80, 580, 640, 650), 20, outline=WHITE, w=4)
        rr(d, (84, 584, 84 + 552 * 0.28 * eio((k - 0.2) / 0.7), 646), 17, fill=OR)
        tx(d, 360, 560, "power limit", 24, WHITE, kind='p')
        if k > 1.0:
            bigtext(d, 360, 720, "about 60 W", 40, OR)

def scene7(img, d, t, tl):
    for cx, lab in ((210, "cable A"), (510, "cable B")):
        cable(d, (cx - 110, 360), (cx + 110, 360), TAN, 14)
        rr(d, (cx - 130, 335, cx - 100, 385), 8, fill=PANEL, outline=WHITE, w=4)
        rr(d, (cx + 100, 335, cx + 130, 385), 8, fill=PANEL, outline=WHITE, w=4)
        tx(d, cx, 300, lab, 26, WHITE, kind='p')
    if tl > 0.8:
        battery(d, 210, 560, 0.95 * eio((tl - 0.8) / 1.5), GREEN, 200, 70)
        battery(d, 510, 560, 0.1 * eio((tl - 0.8) / 1.5), RED, 200, 70)
    if tl > 2.4:
        tag(d, 210, 660, "charges a laptop", 22, fill=GREEN, p=eob((tl - 2.4) / 0.4))
        tag(d, 510, 660, "crawls", 22, fill=RED, p=eob((tl - 3.0) / 0.4))

def scene8(img, d, t, tl):
    cable(d, (110, 480), (610, 480), TAN, 14)
    p = eob(tl / 0.5)
    rr(d, (360 - 120 * p, 530 - 40 * p, 360 + 120 * p, 530 + 40 * p), 12, fill=WHITE)
    tx(d, 360, 530, "100W  40Gbps", 24 * p, DARK, kind='p')
    tag(d, 360, 680, "read the label", 28, fill=GREEN, p=eob((tl - 0.8) / 0.4))

def scene9(img, d, t, tl):
    cx, cy, sc = 360, 420, 1.25
    arms = (125, 125) if tl < 1.5 else (14, 14)
    robot(d, cx, cy, sc, t, 'happy', arms=arms)
    if tl < 2.0:
        tag(d, 360, 790, "next: password managers", 28, p=eob((tl - 0.1) / 0.4))
    else:
        p = eob((tl - 2.0) / 0.4)
        chip_logo(d, 238, 760, 62 * p)
        tx(d, 290, 760, "PlainBytes", 44 * p, WHITE, anchor='lm', kind='p')


STARTS = [ST[i] for i in (2, 3, 5, 6, 7, 9, 10, 11)]
BOUNDS = [0, ST[2], ST[3], ST[5], ST[6], ST[7], ST[9], ST[10], ST[11], DUR + 1]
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


#!/usr/bin/env python3
"""PlainBytes Short: How an eSIM works. 720x1280, 30fps. Frames piped to ffmpeg."""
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


# ======================= eSIM VIDEO =======================
DUR = 43.6
ST = [0.0, 2.65, 4.65, 7.12, 12.12, 16.7, 21.31, 22.69, 25.77, 30.47, 37.19, 39.27]
ENDS = [2.37, 4.37, 6.84, 11.84, 16.42, 21.03, 22.41, 25.49, 30.19, 36.91, 38.99, 42.09]
TXT = ["An eSIM isn't a SIM card that vanished.",
       "Here's what's actually happening.",
       "Think of it like an empty library card.",
       "Inside your phone is a tiny chip, soldered onto the board, with room for a carrier profile.",
       "When you scan a QR code, your phone downloads that profile over the internet.",
       "The profile holds the secret keys that prove to the network you're a paying customer.",
       "Want a new carrier?",
       "Download another profile, no plastic card needed.",
       "Most phones can store several profiles, but only a few can be active at once.",
       "The catch: you can't just pop a card into another phone, so switching phones usually means asking your carrier to transfer it.",
       "Next up: how Face ID works.",
       "Follow PlainBytes for more tech, explained simply."]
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

TITLES = [(0.1, 4.6, "eSIM: the SIM didn't vanish"), (4.65, 7.0, "An empty library card"),
          (7.12, 12.0, "A chip inside your phone"), (12.12, 16.6, "Scan, then download"),
          (16.7, 21.2, "Secret keys prove it's you"), (21.31, 25.7, "New carrier = new profile"),
          (25.77, 30.4, "Several stored, few active"), (30.47, 37.1, "The catch: transfers"),
          (37.19, 39.2, "Next: Face ID"), (39.27, 43.6, "Follow for more")]

def warp(tn): return float(tn)
GREEN = (120, 220, 150)

def tag(d, cx, cy, s, size=30, fill=OR, p=1.0):
    if p <= 0: return
    w_ = tw(s, size) + 40
    rr(d, (cx - w_ / 2 * p, cy - 26 * p, cx + w_ / 2 * p, cy + 26 * p), 14 * p, fill=fill)
    if p > 0.6:
        tx(d, cx, cy + 1, s, size * p, DARK, kind='p')

def phone_(d, cx, cy, w=90, h=160, screen=(30, 60, 90)):
    if w < 30 or h < 40: return
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 16, fill=PANEL, outline=WHITE, w=4)
    rr(d, (cx - w / 2 + 8, cy - h / 2 + 14, cx + w / 2 - 8, cy + h / 2 - 14), 8, fill=screen)

def simcard(d, cx, cy, s=1.0, col=BLUE, fade=1.0):
    pts = [(-40, -55), (20, -55), (40, -35), (40, 55), (-40, 55)]
    poly(d, [(cx + x * s, cy + y * s) for x, y in pts], col)
    rr(d, (cx - 22 * s, cy - 18 * s, cx + 22 * s, cy + 24 * s), 5 * s, fill=OR)

def pulses(d, a, b, t, col=OR, n=3, size=9, speed=0.7):
    for k in range(n):
        f = (t * speed + k / n) % 1.0
        ell(d, lerp(a[0], b[0], f), lerp(a[1], b[1], f), size, fill=col)

def profile(d, cx, cy, s=1.0, col=OR, label="CARRIER A"):
    rr(d, (cx - 100 * s, cy - 40 * s, cx + 100 * s, cy + 40 * s), 12 * s, fill=col)
    tx(d, cx, cy + 1, label, 24 * s, DARK, kind='p')

def keyicon(d, cx, cy, s=1.0, col=OR):
    ell(d, cx - 18 * s, cy, 18 * s, outline=col, w=7 * s)
    ln(d, [(cx, cy), (cx + 46 * s, cy)], col, 7 * s)
    ln(d, [(cx + 34 * s, cy), (cx + 34 * s, cy + 14 * s)], col, 7 * s)
    ln(d, [(cx + 46 * s, cy), (cx + 46 * s, cy + 14 * s)], col, 7 * s)

def qr(d, cx, cy, s=1.0):
    rr(d, (cx - 60 * s, cy - 60 * s, cx + 60 * s, cy + 60 * s), 8 * s, fill=WHITE)
    import random
    rnd = random.Random(7)
    for i in range(7):
        for j in range(7):
            corner = (i < 3 and j < 3) or (i > 3 and j < 3) or (i < 3 and j > 3)
            if corner or rnd.random() < 0.5:
                x0 = cx - 49 * s + i * 14 * s; y0 = cy - 49 * s + j * 14 * s
                rr(d, (x0, y0, x0 + 12 * s, y0 + 12 * s), 1, fill=DARK)

def chipbox(d, cx, cy, s=1.0, p=1.0):
    for i in (-1, 0, 1):
        ln(d, [(cx + i * 22 * s, cy - 44 * s), (cx + i * 22 * s, cy - 30 * s)], OR2, 5 * s)
        ln(d, [(cx + i * 22 * s, cy + 30 * s), (cx + i * 22 * s, cy + 44 * s)], OR2, 5 * s)
    rr(d, (cx - 40 * s, cy - 30 * s, cx + 40 * s, cy + 30 * s), 8 * s, fill=DARK, outline=OR, w=4 * s)
    tx(d, cx, cy + 1, "eSIM", 20 * s, OR, kind='p')

def scene1(img, d, t, tl):
    pe = eob(tl / 0.5)
    simcard(d, 200, 520, 1.5 * pe)
    if tl > 1.2:
        p = eo3((tl - 1.2) / 1.0)
        ln(d, [(110, 430), (290, 610)], RED, 14 * p)
        ln(d, [(290, 430), (110, 610)], RED, 14 * p)
    phone_(d, 520, 520, 130 * pe, 230 * pe)
    if tl > 3.0:
        tx(d, 360, 330, "?", 64 * eob((tl - 3.0) / 0.3), OR, stroke=4)

def scene2(img, d, t, tl):
    p = eob(tl / 0.45)
    rr(d, (360 - 150 * p, 380, 360 + 150 * p, 560), 18, fill=SOFT)
    if p > 0.9:
        ln(d, [(240, 430), (480, 430)], TAN, 8)
        ln(d, [(240, 480), (400, 480)], TAN, 8)
        tag(d, 360, 640, "empty, ready to fill", 28, fill=WHITE, p=eob((tl - 0.9) / 0.4))

def scene3(img, d, t, tl):
    pe = eob(tl / 0.5)
    phone_(d, 360, 500, 260 * pe, 460 * pe, screen=(36, 28, 22))
    if tl > 0.6:
        chipbox(d, 360, 500, 1.6 * eob((tl - 0.6) / 0.4))
    if tl > 1.8:
        tag(d, 360, 270, "soldered in", 28, p=eob((tl - 1.8) / 0.4))
    if tl > 3.2:
        profile(d, 360, 500, 0.7 * eob((tl - 3.2) / 0.4), col=GREEN, label="PROFILE") if False else None
        tag(d, 360, 790, "room for a profile", 28, fill=WHITE, p=eob((tl - 3.2) / 0.4))

def scene4(img, d, t, tl):
    phone_(d, 190, 520, 130, 230)
    qr(d, 520, 400, 1.0 * eob(tl / 0.4))
    if tl > 1.0 and tl < 4.6:
        pulses(d, (470, 440), (255, 500), tl, col=OR, n=3, size=9, speed=0.6)
        tag(d, 360, 270, "scan the QR code", 28, p=eob((tl - 1.0) / 0.4))
    if tl > 2.4 and tl < 4.6:
        k = clamp((tl - 2.4) / 2.0)
        rr(d, (90, 700, 290, 726), 12, outline=WHITE, w=3)
        rr(d, (92, 702, 92 + 196 * k, 724), 10, fill=GREEN)
        tag(d, 190, 775, "downloading profile", 24, fill=WHITE, p=eob((tl - 2.5) / 0.4))
    if tl > 4.58:
        p = eob((tl - 4.58) / 0.4)
        profile(d, 190, 520, 0.55 * p, col=GREEN, label="PROFILE")
        keyicon(d, 520, 640, 1.2 * p)
        tag(d, 520, 740, "secret keys", 28, p=eob((tl - 5.2) / 0.4))
        if tl > 6.6:
            ell(d, 520, 520, 36 * eob((tl - 6.6) / 0.3), fill=GREEN)
            ln(d, [(504, 520), (516, 534), (538, 506)], DARK, 8)

def scene5(img, d, t, tl):
    phone_(d, 360, 480, 160, 280)
    k = eio((tl - 1.3) / 0.8)
    profile(d, 360 - 330 * k, 480, 0.6, col=OR2, label="CARRIER A")
    if tl > 1.3:
        profile(d, 360 + 330 * (1 - k), 480, 0.6, col=OR, label="CARRIER B")
    tag(d, 360, 710, "just a download", 30, fill=WHITE, p=eob((tl - 2.2) / 0.4))

def scene6(img, d, t, tl):
    phone_(d, 360, 430, 170, 300)
    labels = ["A", "B", "C", "D"]
    for i, lb in enumerate(labels):
        p = eob((tl - 0.3 - i * 0.35) / 0.4)
        on = i < 2
        cx = 150 + i * 140
        rr(d, (cx - 50, 640, cx + 50, 710), 14 * p, fill=GREEN if on else PANEL, outline=WHITE if not on else None, w=3)
        if p > 0.6: tx(d, cx, 676, lb, 34, DARK if on else WHITE, kind='p')
    if tl > 2.4:
        tag(d, 360, 780, "few active at once", 28, p=eob((tl - 2.4) / 0.4))

def scene7(img, d, t, tl):
    phone_(d, 170, 480, 130, 230)
    phone_(d, 550, 480, 130, 230)
    chipbox(d, 170, 480, 0.8)
    if tl < 2.6:
        k = eio(tl / 2.0)
        profile(d, 170, 480, 0.0)
        ln(d, [(240, 480), (260, 480)], WHITE, 4)
    if tl > 0.8:
        tag(d, 360, 600, "can't pop it out", 28, fill=RED, p=eob((tl - 0.8) / 0.4))
        ln(d, [(300, 440), (420, 520)], RED, 12 * eo3((tl - 1.2) / 0.5))
        ln(d, [(420, 440), (300, 520)], RED, 12 * eo3((tl - 1.2) / 0.5))
    if tl > 3.4:
        p = eob((tl - 3.4) / 0.4)
        profile(d, 360, 300, 0.6 * p, col=GREEN, label="CARRIER")
        pulses(d, (170, 330), (550, 420), tl, col=GREEN, n=3, size=8, speed=0.4) if p > 0.9 else None
        tag(d, 360, 740, "ask carrier to transfer", 28, fill=WHITE, p=eob((tl - 4.6) / 0.4))

def scene8(img, d, t, tl):
    cx, cy, sc = 360, 420, 1.25
    arms = (125, 125) if tl < 1.5 else (14, 14)
    robot(d, cx, cy, sc, t, 'happy', arms=arms)
    if tl < 2.0:
        tag(d, 360, 790, "next: Face ID", 36, p=eob((tl - 0.1) / 0.4))
    else:
        p = eob((tl - 2.0) / 0.4)
        chip_logo(d, 238, 760, 62 * p)
        tx(d, 290, 760, "PlainBytes", 44 * p, WHITE, anchor='lm', kind='p')


STARTS = ST[2:10]
BOUNDS = [0, ST[2], ST[3], ST[4], ST[6], ST[8], ST[9], ST[10], DUR + 1]
SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]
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


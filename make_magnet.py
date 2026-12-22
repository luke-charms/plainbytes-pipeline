#!/usr/bin/env python3
"""PlainBytes Short: Myth - A magnet can't wipe your phone. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_magnet.py preview outdir t1 t2 ... | python3 make_magnet.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 27.87
DUR = 28.7
SLUG = 'magnet'
PAL = hook.pick_palette(SLUG)
BG, INK, HI, HIINK, STAMPC = PAL['bg'], PAL['ink'], PAL['hi'], PAL['hi_ink'], PAL['stamp']
WHITE = (255, 255, 255); LIT = (60, 200, 110); BLK = (14, 18, 24); RED = STAMPC
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
SOFT = mix(BG, INK, 0.12)
INTER = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'

@lru_cache(maxsize=None)
def F(size): return ImageFont.truetype(INTER, max(1, int(round(size * S))))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def eo3(t): t = clamp(t); return 1 - (1 - t) ** 3
def eob(t, s=1.70158): t = clamp(t); return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
def pop(t, a, dur=0.35): return eob((t - a) / dur)

def rr(d, box, r, fill=None, outline=None, w=0):
    d.rounded_rectangle([box[0] * S, box[1] * S, box[2] * S, box[3] * S], radius=max(0, r * S), fill=fill, outline=outline, width=round(w * S))
def ell(d, cx, cy, rx, ry=None, fill=None, outline=None, w=0):
    ry = rx if ry is None else ry
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill, outline=outline, width=round(w * S))
def poly(d, pts, fill): d.polygon([(x * S, y * S) for x, y in pts], fill=fill)
def ln(d, pts, fill, w, cap=True):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, round(w * S)), joint='curve')
    if cap:
        for x, y in (pts[0], pts[-1]): ell(d, x, y, w / 2, fill=fill)
def tx(d, x, y, s, size, fill=INK, anchor='mm'):
    d.text((x * S, y * S), s, font=F(size), fill=fill, anchor=anchor)
def tw(s, size): return F(size).getlength(s) / S

def label(d, cx, cy, s, size, fill=INK, ink=BG, padx=22):
    w = tw(s, size) + 2 * padx; h = size * 1.5
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 3, fill=fill)
    tx(d, cx, cy, s, size, ink)


def label(d, cx, cy, s, size, fill=INK, ink=BG, padx=22):
    w = tw(s, size) + 2 * padx; h = size * 1.5
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 3, fill=fill)
    tx(d, cx, cy, s, size, ink)



# ---------- props ----------
GREEN = (30, 190, 100); YEL = (255, 200, 30); MRED = (225, 40, 55); BLUE = (40, 120, 255)

def magnet(d, cx, cy, sc, ang=0.0, col=MRED):
    a = math.radians(ang); c, s_ = math.cos(a), math.sin(a)
    def T(x, y): return (cx + (x * c - y * s_) * sc, cy + (x * s_ + y * c) * sc)
    r = 38
    arc = [T(r * math.cos(math.radians(k)), r * math.sin(math.radians(k))) for k in range(0, 181, 10)]
    ln(d, arc, col, 26 * sc, cap=False)
    ln(d, [T(-r, 0), T(-r, -46)], col, 26 * sc, cap=False)
    ln(d, [T(r, 0), T(r, -46)], col, 26 * sc, cap=False)
    ln(d, [T(-r, -46), T(-r, -68)], (240, 240, 245), 26 * sc, cap=False)
    ln(d, [T(r, -46), T(r, -68)], (240, 240, 245), 26 * sc, cap=False)

def field(d, cx, cy, t, sc=1.0, ang=0.0, n=3):
    for k in range(n):
        p = (t * 1.3 + k / n) % 1.0
        r = (40 + p * 90) * sc
        d.arc([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], ang - 70, ang + 70, fill=mix(BG, INK, 1 - p), width=round(5 * S))

def cross(d, cx, cy, sc, col=(235, 40, 60)):
    ln(d, [(cx - 34 * sc, cy - 34 * sc), (cx + 34 * sc, cy + 34 * sc)], col, 12 * sc)
    ln(d, [(cx + 34 * sc, cy - 34 * sc), (cx - 34 * sc, cy + 34 * sc)], col, 12 * sc)

def check(d, cx, cy, sc, col=GREEN):
    ln(d, [(cx - 28 * sc, cy), (cx - 8 * sc, cy + 24 * sc), (cx + 32 * sc, cy - 26 * sc)], col, 13 * sc)

def phone(d, cx, cy, wd=420, ht=560, screen=(244, 245, 250)):
    if wd < 30 or ht < 30: return
    rr(d, (cx - wd / 2, cy - ht / 2, cx + wd / 2, cy + ht / 2), wd * 0.1, fill=(24, 26, 34))
    rr(d, (cx - wd / 2 + 12, cy - ht / 2 + 12, cx + wd / 2 - 12, cy + ht / 2 - 12), wd * 0.08, fill=screen)

TILE = [(255, 120, 90), (80, 170, 255), (255, 200, 60), (120, 210, 140), (190, 130, 255), (255, 150, 200)]
def photo(d, cx, cy, sz, i):
    rr(d, (cx - sz / 2, cy - sz / 2, cx + sz / 2, cy + sz / 2), sz * 0.14, fill=TILE[i % 6])
    poly(d, [(cx - sz * 0.32, cy + sz * 0.28), (cx - sz * 0.05, cy - sz * 0.12), (cx + sz * 0.12, cy + sz * 0.28)], (255, 255, 255))
    poly(d, [(cx - sz * 0.02, cy + sz * 0.28), (cx + sz * 0.16, cy + sz * 0.02), (cx + sz * 0.34, cy + sz * 0.28)], mix(TILE[i % 6], (255, 255, 255), 0.6))
    ell(d, cx + sz * 0.22, cy - sz * 0.22, sz * 0.07, fill=(255, 255, 255))

def cassette(d, cx, cy, sc, col=INK):
    rr(d, (cx - 100 * sc, cy - 62 * sc, cx + 100 * sc, cy + 62 * sc), 12 * sc, fill=col)
    rr(d, (cx - 74 * sc, cy - 40 * sc, cx + 74 * sc, cy + 8 * sc), 8 * sc, fill=BG)
    for sx in (-38, 38):
        ell(d, cx + sx * sc, cy - 16 * sc, 17 * sc, fill=col); ell(d, cx + sx * sc, cy - 16 * sc, 6 * sc, fill=BG)
    poly(d, [(cx - 60 * sc, cy + 62 * sc), (cx - 44 * sc, cy + 30 * sc), (cx + 44 * sc, cy + 30 * sc), (cx + 60 * sc, cy + 62 * sc)], mix(col, BG, 0.35))

def hdd(d, cx, cy, sc, col=INK):
    rr(d, (cx - 100 * sc, cy - 80 * sc, cx + 100 * sc, cy + 80 * sc), 14 * sc, fill=col)
    ell(d, cx - 8 * sc, cy, 60 * sc, fill=mix(BG, (255, 255, 255), 0.5)); ell(d, cx - 8 * sc, cy, 20 * sc, fill=col)
    ln(d, [(cx + 70 * sc, cy - 60 * sc), (cx + 6 * sc, cy + 14 * sc)], BG, 8 * sc)

def chip(d, cx, cy, sc, fill_t=None, n=4):
    sz = 300 * sc
    for i in range(-3, 4):
        ln(d, [(cx + i * 36 * sc, cy - sz / 2 - 24 * sc), (cx + i * 36 * sc, cy - sz / 2)], INK, 8 * sc, cap=False)
        ln(d, [(cx + i * 36 * sc, cy + sz / 2), (cx + i * 36 * sc, cy + sz / 2 + 24 * sc)], INK, 8 * sc, cap=False)
        ln(d, [(cx - sz / 2 - 24 * sc, cy + i * 36 * sc), (cx - sz / 2, cy + i * 36 * sc)], INK, 8 * sc, cap=False)
        ln(d, [(cx + sz / 2, cy + i * 36 * sc), (cx + sz / 2 + 24 * sc, cy + i * 36 * sc)], INK, 8 * sc, cap=False)
    rr(d, (cx - sz / 2, cy - sz / 2, cx + sz / 2, cy + sz / 2), 22 * sc, fill=INK)
    cell = sz / (n + 1.0)
    for i in range(n):
        for j in range(n):
            x = cx - sz / 2 + cell * (i + 1); y = cy - sz / 2 + cell * (j + 1)
            on = fill_t is not None and ((i * 7 + j * 3) % 10) / 10.0 * 0.9 < fill_t
            rr(d, (x - cell * 0.36, y - cell * 0.36, x + cell * 0.36, y + cell * 0.36), 6 * sc, fill=YEL if on else mix(INK, BG, 0.25))

def jar(d, cx, cy, sc, dots=1.0, shake=0.0):
    cx += shake
    rr(d, (cx - 46 * sc, cy - 56 * sc, cx + 46 * sc, cy + 60 * sc), 20 * sc, fill=(255, 255, 255), outline=INK, w=5 * sc)
    rr(d, (cx - 38 * sc, cy - 76 * sc, cx + 38 * sc, cy - 54 * sc), 8 * sc, fill=INK)
    for k, (dx, dy) in enumerate(((-16, 10), (14, 22), (-4, 36), (18, -2), (-20, 34))):
        if k / 5.0 < dots: ell(d, cx + dx * sc, cy + dy * sc, 7 * sc, fill=YEL, outline=(180, 120, 0), w=1.5 * sc)

def compass(d, cx, cy, sc, ang):
    ell(d, cx, cy, 90 * sc, fill=(255, 255, 255), outline=INK, w=8 * sc)
    a = math.radians(ang); c, s_ = math.cos(a), math.sin(a)
    def P(x, y): return (cx + (x * c - y * s_) * sc, cy + (x * s_ + y * c) * sc)
    poly(d, [P(-12, 0), P(0, -70), P(12, 0)], MRED); poly(d, [P(-12, 0), P(0, 70), P(12, 0)], (60, 60, 70))
    ell(d, cx, cy, 8 * sc, fill=INK)

def lens(d, cx, cy, sc, jx=0.0, jy=0.0):
    ell(d, cx, cy, 60 * sc, fill=(70, 74, 88)); ell(d, cx, cy, 46 * sc, fill=(30, 32, 40))
    ell(d, cx + jx, cy + jy, 24 * sc, fill=(40, 70, 140)); ell(d, cx + jx - 8 * sc, cy + jy - 8 * sc, 7 * sc, fill=(190, 215, 255))

# ---------- captions ----------
SENT = [
    (0.00, 1.39, "A magnet can't wipe your phone.", {"can't", 'wipe'}),
    (1.69, 4.92, "Old hard drives and cassettes stored data as magnetism.", {'old', 'magnetism.'}),
    (5.22, 8.19, "Your phone doesn't. Flash memory stores electric charge.", {"doesn't.", 'electric', 'charge.'}),
    (8.49, 11.99, "Like tiny sealed jars of electrons. A magnet can't open them.", {'sealed', 'electrons.', "can't"}),
    (12.29, 15.61, "But magnets do fool two things. Your compass, and your camera.", {'fool', 'compass,', 'camera.'}),
    (15.91, 19.63, "Apple says magnets can disable the lens sensors in iPhone cameras.", {'apple', 'disable', 'lens'}),
    (19.93, 23.69, "So a magnetic case can glitch your camera, but never erase your photos.", {'glitch', 'never', 'erase'}),
    (23.99, 26.62, "Your photos are safe. A magnet can't wipe your phone.", {'safe.', "can't", 'wipe'}),
    (26.92, 27.87, "Follow PlainBytes.", {'plainbytes.'}),
]
def build_caps():
    caps = []
    for a, b, s, kw in SENT[1:]:
        kwl = {k.lower() for k in kw}
        words = s.split(); chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 3 or w.endswith((',', '.', '?', ':')) and len(cur) >= 2 or len(' '.join(cur)) > 18:
                chunks.append(cur); cur = []
        if cur:
            if chunks and len(cur) == 1 and len(chunks[-1]) < 3: chunks[-1] += cur
            else: chunks.append(cur)
        tot = sum(len(' '.join(c)) + 2 for c in chunks); t0 = a
        for c in chunks:
            dt = (b - a) * (len(' '.join(c)) + 2) / tot
            caps.append((t0, t0 + dt, c, kwl)); t0 += dt
    return caps
CAPS = build_caps()

def draw_caption(d, t):
    if t >= 27.95: return
    for a, b, ws, kw in CAPS:
        if a <= t < b + 0.15:
            off = 12 * (1 - eo3((t - a) / 0.12))
            size = 54
            sp = tw(' ', size); total = sum(tw(w, size) for w in ws) + sp * (len(ws) - 1)
            x = 360 - total / 2; y = 905 + off
            for w in ws:
                ww = tw(w, size); key = w.lower() in kw
                if key:
                    rr(d, (x - 8, y - 38, x + ww + 8, y + 38), 12, fill=HI)
                    tx(d, x, y, w, size, HIINK, 'lm')
                else:
                    d.text((x * S, y * S), w, font=F(size), fill=WHITE, anchor='lm', stroke_width=round(7 * S), stroke_fill=BLK)
                x += ww + sp
            return



TITLES = [(1.69, 5.22, "Old storage = magnetic"), (5.22, 8.49, "Flash = electric charge"), (8.49, 12.29, "Sealed jars of charge"),
          (12.29, 15.91, "What magnets DO fool"), (15.91, 19.93, "Lens sensors"), (19.93, 23.99, "Glitch, not erase"), (23.99, 26.92, "Myth busted")]
def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = pop(t, a)
            tx(d, 360, 110, s, 50 * (0.85 + 0.15 * p), INK)
            bw = 150 * eo3((t - a) / 0.4)
            rr(d, (360 - bw / 2, 150, 360 + bw / 2, 158), 4, fill=HI)
            return

def scene_hook(img, d, t):
    hook.draw_hook(img, d, t, "A magnet can't wipe your phone", ["can't"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    # phone with photo-grid screen, wobbling; magnet charging at it from the right
    wob = math.sin(t * 16) * 4
    phone(d, 235 + wob, 730, 210, 270, (244, 245, 250))
    for i in range(6):
        photo(d, 235 + wob + (i % 2 - 0.5) * 80, 680 + (i // 2) * 62, 64, i)
    mx = 560 - 70 * min(1, t / 0.5) + math.sin(t * 14) * 5
    field(d, mx - 70, 740, t * 1.5, 0.8, 180)
    magnet(d, mx, 740, 1.15, -90 + math.sin(t * 9) * 8)
    if t > 0.9: check(d, 235 + wob, 745, 1.3 * pop(t, 0.9, 0.3) + 0.01, GREEN)
    return d

def scene_old(img, d, t):
    pc = pop(t, 1.8); ph = pop(t, 2.8)
    cassette(d, 215, 400, 1.15 * pc + 0.01)
    hdd(d, 505, 400, 1.1 * ph + 0.01)
    if t > 2.1: tx(d, 215, 520, "Cassette", 28 * pop(t, 2.1) + 0.01, INK)
    if t > 3.1: tx(d, 505, 520, "Hard drive", 28 * pop(t, 3.1) + 0.01, INK)
    # magnetic stripes N S N S ...
    if t > 3.7:
        for i in range(8):
            t0 = 3.7 + 0.12 * i
            if t >= t0:
                p = pop(t, t0, 0.2)
                x = 130 + i * 65
                rr(d, (x - 28 * p, 600 - 40 * p, x + 28 * p, 600 + 40 * p), 6, fill=MRED if i % 2 == 0 else BLUE)
                tx(d, x, 600, "N" if i % 2 == 0 else "S", 30 * p + 0.01, WHITE)
    if t > 4.3: label(d, 360, 730, "DATA = MAGNETISM", 34 * pop(t, 4.3) + 0.01, INK, BG)
    return d

def scene_flash(img, d, t):
    pc = pop(t, 5.3)
    ft = clamp((t - 6.0) / 1.0) if t > 6.0 else None
    chip(d, 360, 440, 0.9 * pc + 0.01, ft)
    if t > 6.0:
        for k in range(3):
            p = (t * 0.9 + k / 3) % 1.0
            tx(d, 130 + k * 230, 270 + 20 * math.sin(t * 6 + k), "⚡" if False else "+", 40, YEL)
    if t > 6.7: label(d, 360, 690, "ELECTRIC CHARGE", 36 * pop(t, 6.7) + 0.01, INK, BG)
    if t > 7.5:
        p = pop(t, 7.5)
        magnet(d, 250, 770, 0.7 * p + 0.01, 0)
        tx(d, 330, 770, "≠", 60 * p + 0.01, INK)
        tx(d, 450, 770, "magnetism", 30 * p + 0.01, INK)
    return d

def scene_jars(img, d, t):
    xs = (150, 285, 420); ys = (400, 570)
    for k in range(6):
        t0 = 8.6 + 0.18 * k
        if t >= t0:
            p = pop(t, t0, 0.3)
            sh = math.sin(t * 40) * 2 if 10.4 < t < 11.0 else 0
            jar(d, xs[k % 3], ys[k // 3], 0.9 * p + 0.01, clamp((t - t0 - 0.2) / 0.6), sh)
    if t > 10.2:
        p = eo3((t - 10.2) / 0.7)
        mx = 720 - 80 * p
        field(d, mx - 60, 485, t, 1.0, 180)
        magnet(d, mx, 485, 1.2, -90)
    if t > 11.1:
        p = pop(t, 11.1)
        label(d, 360, 760, "STILL SEALED", 38 * p + 0.01, GREEN, WHITE)
    return d

def scene_fooled(img, d, t):
    magnet(d, 360, 340, 1.1 + 0.04 * math.sin(t * 10), 180)
    field(d, 360, 340, t, 1.3, 90, 3)
    if t >= 12.5:
        p = pop(t, 12.5)
        ang = 40 * math.sin(t * 13) + (t - 12.5) * 200
        compass(d, 205, 560, 0.95 * p + 0.01, ang)
        tx(d, 205, 700, "Compass", 30 * p + 0.01, INK)
    if t >= 13.9:
        p = pop(t, 13.9)
        lens(d, 515, 560, 1.25 * p + 0.01, math.sin(t * 17) * 9, math.cos(t * 13) * 7)
        tx(d, 515, 700, "Camera", 30 * p + 0.01, INK)
    if t > 14.9: label(d, 360, 780, "FOOLED, NOT ERASED", 32 * pop(t, 14.9) + 0.01, INK, BG)
    return d

def scene_lens(img, d, t):
    phone(d, 330, 530, 340, 560, (40, 44, 58))
    rr(d, (200, 330, 330, 460), 26, fill=(70, 74, 88))
    near = eo3((t - 16.4) / 0.8)
    jx = math.sin(t * 19) * 9 * near; jy = math.cos(t * 15) * 7 * near
    lens(d, 235, 365, 0.52, jx * 0.6, jy * 0.6); lens(d, 300, 425, 0.52, -jx * 0.6, jy * 0.6)
    if t > 16.2:
        mx = 640 - 130 * near
        field(d, mx - 50, 410, t, 0.9, 180)
        magnet(d, mx, 410, 1.0, -90)
    if t > 17.3:
        p = pop(t, 17.3)
        label(d, 480, 690, "LENS SENSOR", 28 * p + 0.01, BLUE, WHITE)
        ln(d, [(400, 665), (330, 470)], BLUE, 5 * p + 0.01)
    if t > 18.4: label(d, 360, 780, "DISABLED", 36 * pop(t, 18.4) + 0.01, RED, WHITE, padx=28)
    return d

def scene_case(img, d, t):
    pc = pop(t, 20.0)
    phone(d, 190, 390, 190 * pc + 0.01, 260 * pc + 0.01, (40, 44, 58))
    if t > 20.2:
        p = pop(t, 20.2)
        d.arc([(190 - 50 * p) * S, (350 - 50 * p) * S, (190 + 50 * p) * S, (350 + 50 * p) * S], 0, 360, fill=MRED, width=round(9 * S))
        tx(d, 190, 545, "magnetic case", 24 * p + 0.01, INK)
    if t > 21.0:
        p = pop(t, 21.0)
        gl = 1 if int(t * 12) % 2 == 0 else -1
        lens(d, 520 + gl * 6, 390, 1.0 * p + 0.01, gl * 8, 0)
        tx(d, 520, 500, "glitchy camera", 26 * p + 0.01, RED)
    if t > 21.9:
        for i in range(6):
            t0 = 21.9 + 0.2 * i
            if t >= t0:
                p = pop(t, t0, 0.3)
                cx = 215 + (i % 3) * 145; cy = 640 + (i // 3) * 105
                photo(d, cx, cy, 90 * p + 0.01, i)
                if t > t0 + 0.5 and t > 22.9: check(d, cx + 34, cy - 34, 0.38, GREEN)
    return d

def scene_payoff(img, d, t):
    wob = math.sin(t * 8) * 3
    phone(d, 300, 500, 300, 480, (244, 245, 250))
    for i in range(6):
        photo(d, 300 + (i % 2 - 0.5) * 120, 400 + (i // 2) * 110, 96, i)
    magnet(d, 520 + wob, 470, 1.25, -90)
    p = pop(t, 24.2)
    check(d, 300, 500, 2.0 * p + 0.01, GREEN)
    label(d, 360, 790, "PHOTOS SAFE", 40 * pop(t, 24.6) + 0.01, GREEN, WHITE, padx=30)
    return d

def logo(d, cx, cy, s):
    rr(d, (cx - 0.46 * s, cy - 0.46 * s, cx + 0.46 * s, cy + 0.46 * s), 0.12 * s, fill=INK)
    tx(d, cx, cy + 0.02 * s, 'P', 0.62 * s, BG)
    for i in (-1, 0, 1):
        ln(d, [(cx + i * 0.5 * s, cy - 0.62 * s), (cx + i * 0.5 * s, cy - 0.46 * s)], INK, 0.07 * s)
        ln(d, [(cx + i * 0.5 * s, cy + 0.46 * s), (cx + i * 0.5 * s, cy + 0.62 * s)], INK, 0.07 * s)
        ln(d, [(cx - 0.62 * s, cy + i * 0.5 * s), (cx - 0.46 * s, cy + i * 0.5 * s)], INK, 0.07 * s)
        ln(d, [(cx + 0.46 * s, cy + i * 0.5 * s), (cx + 0.62 * s, cy + i * 0.5 * s)], INK, 0.07 * s)

def scene_end(img, d, t):
    p = pop(t, 26.92, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [1.69, 5.22, 8.49, 12.29, 15.91, 19.93, 23.99, 26.92]
def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 1.69: d = scene_hook(img, d, t)
    else:
        if t < 5.22: d = scene_old(img, d, t)
        elif t < 8.49: d = scene_flash(img, d, t)
        elif t < 12.29: d = scene_jars(img, d, t)
        elif t < 15.91: d = scene_fooled(img, d, t)
        elif t < 19.93: d = scene_lens(img, d, t)
        elif t < 23.99: d = scene_case(img, d, t)
        elif t < 26.92: d = scene_payoff(img, d, t)
        else: d = scene_end(img, d, t)
        draw_title(d, t)
        draw_caption(d, t)
    for c in CUTS:
        if 0 <= t - c < 0.12:
            img = Image.blend(img, Image.new('RGB', img.size, WHITE), 0.3 * (1 - (t - c) / 0.12))
    return img.reduce(S)

def preview(times, out):
    os.makedirs(out, exist_ok=True)
    for t in times: render_frame(t, int(t * 30)).save(f"{out}/f_{t:05.2f}.png")

def full(outfile):
    tmp = outfile.replace('.mp4', '_tmp.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-an', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp]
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

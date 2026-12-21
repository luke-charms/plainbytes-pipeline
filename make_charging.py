#!/usr/bin/env python3
"""PlainBytes Short: Myth - Your phone can't overcharge overnight. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_charging.py preview outdir t1 t2 ... | python3 make_charging.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 27.19
DUR = 28.1
SLUG = 'charging'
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
    if size < 4: return
    w = tw(s, size) + 2 * padx; h = size * 1.5
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 3, fill=fill)
    tx(d, cx, cy, s, size, ink)


def label(d, cx, cy, s, size, fill=INK, ink=BG, padx=22):
    if size < 4: return
    w = tw(s, size) + 2 * padx; h = size * 1.5
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 3, fill=fill)
    tx(d, cx, cy, s, size, ink)



# ---------- props ----------
GREEN = (30, 190, 100); BLUE = (28, 76, 255); AMBER = (255, 170, 20); HOT = (255, 70, 40)

def battery(d, cx, cy, w, h, level, col=GREEN, label_pct=True, size=None):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 22, fill=WHITE, outline=INK, w=8)
    rr(d, (cx + w / 2 + 2, cy - h * 0.14, cx + w / 2 + 20, cy + h * 0.14), 6, fill=INK)
    lv = clamp(level)
    if lv > 0.01:
        rr(d, (cx - w / 2 + 12, cy - h / 2 + 12, cx - w / 2 + 12 + (w - 24) * lv, cy + h / 2 - 12), 12, fill=col)
    if label_pct:
        tx(d, cx, cy, f"{int(round(lv * 100))}%", size or h * 0.42, INK if lv < 0.55 else WHITE)

def bolt(d, cx, cy, sc, col=AMBER):
    poly(d, [(cx + 8 * sc, cy - 46 * sc), (cx - 26 * sc, cy + 6 * sc), (cx - 2 * sc, cy + 6 * sc), (cx - 10 * sc, cy + 46 * sc),
             (cx + 26 * sc, cy - 10 * sc), (cx + 2 * sc, cy - 10 * sc)], col)

def phone(d, cx, cy, wd=300, ht=500, level=1.0, col=GREEN):
    rr(d, (cx - wd / 2, cy - ht / 2, cx + wd / 2, cy + ht / 2), 40, fill=(24, 26, 34))
    rr(d, (cx - wd / 2 + 12, cy - ht / 2 + 12, cx + wd / 2 - 12, cy + ht / 2 - 12), 30, fill=(244, 245, 250))
    battery(d, cx, cy - 10, wd * 0.62, wd * 0.34, level, col)

def cable(d, x0, y0, x1, y1, col=INK, cut=0.0):
    if cut <= 0:
        ln(d, [(x0, y0), (x1, y1)], col, 12)
    else:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        g = 22 * cut
        ln(d, [(x0, y0), (mx - g - 18, my)], col, 12)
        ln(d, [(mx + g + 18, my), (x1, y1)], col, 12)

def plug(d, cx, cy, sc, col=INK):
    rr(d, (cx - 28 * sc, cy - 22 * sc, cx + 28 * sc, cy + 22 * sc), 8 * sc, fill=col)
    ln(d, [(cx - 12 * sc, cy - 22 * sc), (cx - 12 * sc, cy - 44 * sc)], col, 8 * sc, cap=False)
    ln(d, [(cx + 12 * sc, cy - 22 * sc), (cx + 12 * sc, cy - 44 * sc)], col, 8 * sc, cap=False)

def chip(d, cx, cy, sc, col=BLUE):
    for i in (-1, 0, 1):
        for sx in (-1, 1):
            ln(d, [(cx + sx * 40 * sc, cy + i * 22 * sc), (cx + sx * 58 * sc, cy + i * 22 * sc)], INK, 6 * sc, cap=False)
            ln(d, [(cx + i * 22 * sc, cy + sx * 40 * sc), (cx + i * 22 * sc, cy + sx * 58 * sc)], INK, 6 * sc, cap=False)
    rr(d, (cx - 42 * sc, cy - 42 * sc, cx + 42 * sc, cy + 42 * sc), 10 * sc, fill=col)
    tx(d, cx, cy, "STOP", 20 * sc, WHITE)

def check(d, cx, cy, sc, col=GREEN):
    ln(d, [(cx - 28 * sc, cy), (cx - 8 * sc, cy + 24 * sc), (cx + 32 * sc, cy - 26 * sc)], col, 13 * sc)

def cross(d, cx, cy, sc, col=(235, 40, 60)):
    ln(d, [(cx - 34 * sc, cy - 34 * sc), (cx + 34 * sc, cy + 34 * sc)], col, 12 * sc)
    ln(d, [(cx + 34 * sc, cy - 34 * sc), (cx - 34 * sc, cy + 34 * sc)], col, 12 * sc)

def glass(d, cx, cy, sc, fill):
    pts = [(cx - 60 * sc, cy - 70 * sc), (cx + 60 * sc, cy - 70 * sc), (cx + 46 * sc, cy + 70 * sc), (cx - 46 * sc, cy + 70 * sc)]
    f = clamp(fill)
    if f > 0:
        top = cy + 70 * sc - 140 * sc * f
        wl = lambda y: 46 * sc + 14 * sc * ((cy + 70 * sc - y) / (140 * sc))
        poly(d, [(cx - wl(top), top), (cx + wl(top), top), (cx + 46 * sc, cy + 70 * sc), (cx - 46 * sc, cy + 70 * sc)], BLUE)
    ln(d, pts[:2] + [pts[2], pts[3]], INK, 8 * sc, cap=False)
    ln(d, [pts[0], pts[3]], INK, 8 * sc)
    ln(d, [pts[1], pts[2]], INK, 8 * sc)
    ln(d, [pts[3], pts[2]], INK, 8 * sc)

def tap(d, cx, cy, sc, open_):
    rr(d, (cx - 20 * sc, cy - 60 * sc, cx + 20 * sc, cy), 8 * sc, fill=INK)
    rr(d, (cx - 20 * sc, cy - 40 * sc, cx + 110 * sc, cy - 10 * sc), 12 * sc, fill=INK)
    rr(d, (cx + 90 * sc, cy - 10 * sc, cx + 112 * sc, cy + 14 * sc), 6 * sc, fill=INK)
    ln(d, [(cx, cy - 60 * sc), (cx, cy - 86 * sc)], INK, 8 * sc)
    ln(d, [(cx - 26 * sc, cy - 86 * sc), (cx + 26 * sc, cy - 86 * sc)], HOT if open_ else GREEN, 10 * sc)

def therm(d, cx, cy, sc, lv):
    rr(d, (cx - 22 * sc, cy - 120 * sc, cx + 22 * sc, cy + 70 * sc), 22 * sc, fill=WHITE, outline=INK, w=7)
    ell(d, cx, cy + 90 * sc, 40 * sc, fill=HOT, outline=INK, w=7)
    top = cy + 70 * sc - 180 * sc * clamp(lv)
    rr(d, (cx - 11 * sc, top, cx + 11 * sc, cy + 90 * sc), 6 * sc, fill=HOT)

def moon(d, cx, cy, sc):
    ell(d, cx, cy, 70 * sc, fill=INK)
    ell(d, cx + 38 * sc, cy - 20 * sc, 62 * sc, fill=BG)

def star(d, cx, cy, r, col):
    pts = []
    for i in range(10):
        a = math.pi / 5 * i - math.pi / 2; rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    poly(d, pts, col)

def clock(d, cx, cy, sc, ang):
    ell(d, cx, cy, 44 * sc, fill=WHITE, outline=INK, w=7)
    ln(d, [(cx, cy), (cx, cy - 28 * sc)], INK, 6 * sc)
    a = math.radians(ang)
    ln(d, [(cx, cy), (cx + 20 * sc * math.sin(a), cy - 20 * sc * math.cos(a))], HOT, 6 * sc)

# ---------- captions ----------
STARTS = [0.0, 2.2105, 4.9182, 7.7117, 9.0799, 12.6734, 17.3177, 19.5674, 21.452, 23.1323, 24.5095, 26.2416]
ENDS = [1.9105, 4.6182, 7.4117, 8.7799, 12.3734, 17.0177, 19.2674, 21.152, 22.8323, 24.2095, 25.9416, 27.1899]
LINES = ["Your phone can't overcharge overnight.", "At one hundred percent, a tiny chip cuts the power.", "Like a tap that shuts itself when the glass is full.",
         "But full isn't free.", "Heat, and sitting at one hundred percent, slowly age a battery.", "So iPhones learn your routine, hold at eighty percent, and finish just before you wake.",
         "Samsung phones can cap at eighty five.", "The real danger isn't the night.", "It's a phone under your pillow.", "So plug in tonight.", "Your phone can't overcharge.", "Follow PlainBytes."]
KEYS = [set(), {'100%', 'tiny', 'chip', 'cuts'}, {'tap', 'shuts', 'full.'}, {'full', 'free.'}, {'heat,', '100%,', 'age'},
        {'learn', 'eighty', 'percent,', 'wake.'}, {'cap', '85.'}, {'danger', 'night.'}, {'pillow.'}, {'plug', 'tonight.'}, {"can't", 'overcharge.'}, {'plainbytes.'}]
CAPTXT = {1: "At 100 percent, a tiny chip cuts the power.", 4: "Heat, and sitting at 100 percent, slowly age a battery.", 5: "So iPhones learn your routine, hold at 80 percent, and finish just before you wake.", 6: "Samsung phones can cap at 85."}
NUM = {1: "At 100%, a tiny chip cuts the power.", 4: "Heat, and sitting at 100%, slowly age a battery.", 5: "So iPhones learn your routine, hold at 80%, and finish just before you wake.", 6: "Samsung phones can cap at 85."}

def build_caps():
    caps = []
    for i in range(1, len(LINES)):
        a, b = STARTS[i], ENDS[i]; s = NUM.get(i, LINES[i]); kwl = KEYS[i]
        words = s.split(); chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 3 or (w.endswith((',', '.', '?', ':')) and len(cur) >= 2) or len(' '.join(cur)) > 18:
                chunks.append(cur); cur = []
        if cur:
            if chunks and len(cur) == 1 and len(chunks[-1]) < 3: chunks[-1] += cur
            else: chunks.append(cur)
        tot = sum(len(' '.join(c)) + 2 for c in chunks); t0 = a
        for c in chunks:
            dt = (b + 0.3 - a) * (len(' '.join(c)) + 2) / tot
            caps.append((t0, t0 + dt, c, kwl)); t0 += dt
    return caps
CAPS = build_caps()

def draw_caption(d, t):
    if t >= 26.2: return
    for a, b, ws, kw in CAPS:
        if a <= t < b:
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

TITLES = [(2.21, 4.92, "A chip cuts the power"), (4.92, 7.71, "Like a self-closing tap"), (7.71, 9.08, "Full isn't free"),
          (9.08, 12.67, "What really ages it"), (12.67, 17.32, "Smart charging"), (17.32, 19.57, "Samsung has it too"),
          (19.57, 21.45, "The night is fine"), (21.45, 23.13, "Heat is the enemy"), (23.13, 24.51, "Plug in"), ]
def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = pop(t, a)
            tx(d, 360, 110, s, 52 * (0.85 + 0.15 * p), INK)
            bw = 150 * eo3((t - a) / 0.4)
            rr(d, (360 - bw / 2, 150, 360 + bw / 2, 158), 4, fill=HI)
            return

# ---------- scenes ----------
def scene_hook(img, d, t):
    hook.draw_hook(img, d, t, "Your phone can't overcharge overnight", ["can't"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    sh = math.sin(t * 16) * 5
    phone(d, 250 + sh, 770, 240, 330, 0.5 + 0.5 * clamp(t / 1.6), GREEN)
    bolt(d, 470, 800 + math.sin(t * 8) * 8, 1.3 * (1 + 0.08 * math.sin(t * 10)))
    bolt(d, 80, 700 - math.sin(t * 8) * 8, 0.9 * (1 - 0.08 * math.sin(t * 10)))
    return d

def scene_chip(img, d, t):
    a = t - 2.21
    lv = 0.88 + 0.12 * clamp(a / 0.7)
    phone(d, 360, 480, 260, 420, lv)
    cut = clamp((t - 3.9) / 0.3)
    cable(d, 360, 690, 360, 760, INK, 0) if cut == 0 else None
    # plug line from phone bottom to chip
    if cut == 0:
        ln(d, [(360, 690), (360, 770)], INK, 12)
    else:
        ln(d, [(360, 690), (360, 720)], INK, 12); ln(d, [(360, 780), (360, 800)], INK, 12)
        if (t - 3.9) < 0.5:
            bolt(d, 360, 750, 0.9 * (1 - (t - 3.9) / 0.5) + 0.01, AMBER)
    if t > 3.3:
        p = pop(t, 3.3); chip(d, 360, 750, 0.9 * p + 0.01)
    if t > 2.8 and t < 3.9: label(d, 360, 270, "100%", 40 * pop(t, 2.8) + 0.01, GREEN, WHITE)
    if t > 4.0: label(d, 360, 270, "POWER OFF", 36 * pop(t, 4.0) + 0.01, HOT, WHITE)
    return d

def scene_tap(img, d, t):
    f = clamp((t - 5.1) / 1.9) * 1.0
    open_ = f < 1.0
    tap(d, 330, 400, 1.6, open_)
    gx, gy = 560 - 100, 640
    if open_:
        # water stream
        ln(d, [(330 + 110 * 1.6 + 0, 400 + 14 * 1.6), (330 + 110 * 1.6, gy - 70 * 1.0 + 140 * (1 - f) - 20)], BLUE, 10)
    glass(d, 330 + 176, 640, 1.2, f)
    if f >= 1.0:
        label(d, 360, 800, "AUTO SHUT-OFF", 34 * pop(t, 7.0) + 0.01, GREEN, WHITE)
    return d

def scene_full(img, d, t):
    battery(d, 340, 560, 380, 190, 1.0, GREEN)
    p = pop(t, 7.75)
    label(d, 360, 760, "FULL ≠ FREE", 46 * p + 0.01, HOT, WHITE, padx=30)
    bolt(d, 600, 480, 0.9)
    return d

def scene_heat(img, d, t):
    if t < 10.6:
        th = clamp((t - 9.2) / 1.2)
        therm(d, 250, 470, 1.7, th)
        for k in range(3):
            y = 360 + k * 70
            ln(d, [(380, y), (400, y - 20), (420, y), (440, y - 20)], HOT, 8)
        if t > 9.8: label(d, 520, 640, "HEAT", 40 * pop(t, 9.8) + 0.01, HOT, WHITE)
    else:
        a = t - 10.6
        battery(d, 330, 480, 340, 170, 1.0, GREEN, True)
        clock(d, 560, 440, 1.4, a * 160)
        # health bar draining
        hb = 1 - 0.28 * clamp((t - 11.0) / 1.4)
        rr(d, (140, 640, 580, 690), 24, fill=WHITE, outline=INK, w=5)
        rr(d, (146, 646, 146 + 428 * hb, 684), 20, fill=mix(GREEN, HOT, 1 - hb) if hb < 1 else GREEN)
        tx(d, 360, 740, "battery health", 28, INK)
        label(d, 360, 580, "SITTING AT 100%", 30 * pop(t, 10.7) + 0.01, INK, BG)
    return d

def scene_ios(img, d, t):
    # timeline: 10pm -> 7am. battery level curve
    x0, x1, yb, yt = 130, 590, 700, 330
    a = t - 12.67
    d.line([(x0 * S, yb * S), (x1 * S, yb * S)], fill=INK, width=4 * S)
    tx(d, x0, yb + 30, "10 PM", 24, INK); tx(d, x1, yb + 30, "7 AM", 24, INK)
    prog = clamp((t - 13.2) / 3.4)
    # curve: rises to 0.8 quickly, holds, then to 1.0 near end
    def lvl(p):
        if p < 0.25: return 0.2 + 0.6 * (p / 0.25)
        if p < 0.78: return 0.8
        return 0.8 + 0.2 * ((p - 0.78) / 0.22)
    pts = []
    N = 60
    for i in range(int(N * prog) + 1):
        p = i / N
        pts.append((x0 + (x1 - x0) * p, yb - (yb - yt) * lvl(p)))
    if len(pts) > 1: ln(d, pts, GREEN, 12)
    # 80% line
    y80 = yb - (yb - yt) * 0.8
    if t > 14.0:
        d.line([(x0 * S, y80 * S), (x1 * S, y80 * S)], fill=HOT, width=3 * S)
        label(d, 520, y80 - 36, "HOLD 80%", 26 * pop(t, 14.0) + 0.01, HOT, WHITE)
    if t > 13.0 and t < 14.2: clock(d, 200, 400, 1.2 * pop(t, 13.0) + 0.01, (t - 13.0) * 200)
    if t > 15.9: label(d, 470, yt - 36, "100% AT WAKE-UP", 26 * pop(t, 15.9) + 0.01, GREEN, WHITE)
    return d

def scene_samsung(img, d, t):
    rr(d, (110, 420, 610, 640), 30, fill=WHITE, outline=INK, w=6)
    tx(d, 360, 470, "Protect battery", 32, INK)
    rr(d, (150, 520, 570, 550), 15, fill=SOFT)
    v = 1.0 - 0.15 * eo3((t - 17.7) / 0.6)
    rr(d, (150, 520, 150 + 420 * v, 550), 15, fill=GREEN)
    ell(d, 150 + 420 * v, 535, 22, fill=INK)
    tx(d, 360, 600, "Max 85%", 30, INK)
    label(d, 360, 760, "LIMIT: 85%", 40 * pop(t, 18.5) + 0.01, HOT, WHITE, padx=28)
    return d

def scene_night(img, d, t):
    moon(d, 360, 450, 1.5)
    for i, (sx, sy) in enumerate(((180, 330), (540, 300), (560, 520), (190, 560))):
        r = 22 * (1 + 0.2 * math.sin(t * 6 + i))
        star(d, sx, sy, r, AMBER)
    if t > 20.2:
        battery(d, 360, 700, 300, 120, 1.0, GREEN)
        check(d, 560, 700, 0.7)
    return d

def scene_pillow(img, d, t):
    # pillow with phone under it, heat waves
    rr(d, (100, 520, 620, 700), 70, fill=mix(BG, INK, 0.16), outline=INK, w=6)
    rr(d, (270, 640, 450, 790), 20, fill=(24, 26, 34))
    for k in range(4):
        x = 190 + k * 110
        y = 450 - (t * 60 + k * 30) % 90
        ln(d, [(x, y), (x + 14, y - 22), (x, y - 44), (x + 14, y - 66)], HOT, 8)
    if t > 22.0: label(d, 360, 830, "TOO HOT", 38 * pop(t, 22.0) + 0.01, HOT, WHITE)
    return d

def scene_plug(img, d, t):
    s = pop(t, 23.2)
    plug(d, 360, 480, 2.2 * s + 0.01)
    bolt(d, 360, 640, 1.4 * s + 0.01)
    if t > 23.8: check(d, 360, 760, 1.0 * pop(t, 23.8) + 0.01)
    return d

def scene_payoff(img, d, t):
    pulse = 1 + 0.04 * math.sin(t * 8)
    battery(d, 360, 520, 400 * pulse, 200 * pulse, 1.0, GREEN)
    p = pop(t, 24.7)
    label(d, 360, 760, "CAN'T OVERCHARGE", 40 * p + 0.01, HI, WHITE, padx=28)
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
    p = pop(t, 26.24, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [2.2105, 4.9182, 7.7117, 9.0799, 12.6734, 17.3177, 19.5674, 21.452, 23.1323, 24.5095, 26.2416]
SCENES = [(2.2105, scene_chip), (4.9182, scene_tap), (7.7117, scene_full), (9.0799, scene_heat), (12.6734, scene_ios), (17.3177, scene_samsung),
          (19.5674, scene_night), (21.452, scene_pillow), (23.1323, scene_plug), (24.5095, scene_payoff), (26.2416, scene_end)]

def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 2.2105: d = scene_hook(img, d, t)
    else:
        fn = scene_end
        for st, f_ in SCENES:
            if t >= st: fn = f_
        d = fn(img, d, t)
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

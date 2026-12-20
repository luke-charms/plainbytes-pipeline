#!/usr/bin/env python3
"""PlainBytes Short: Myth - Airplane mode doesn't have to kill your Wi-Fi. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_airplane.py preview outdir t1 t2 ... | python3 make_airplane.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 25.2
DUR = 26.0
SLUG = 'airplane'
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
GREEN = (30, 190, 100); OFFC = (150, 150, 160)
def wifi(d, cx, cy, sc, col, dot=True):
    for r in (84, 56, 28):
        rr_ = r * sc
        d.arc([(cx - rr_) * S, (cy - rr_) * S, (cx + rr_) * S, (cy + rr_) * S], 228, 312, fill=col, width=max(1, round(16 * sc * S)))
    if dot: ell(d, cx, cy - 2 * sc, 11 * sc, fill=col)

def plane(d, cx, cy, sc, col, ang=0.0):
    a = math.radians(ang); c, s_ = math.cos(a), math.sin(a)
    def P(pts): return [(cx + (x * c - y * s_) * sc, cy + (x * s_ + y * c) * sc) for x, y in pts]
    poly(d, P([(0, -90), (14, -50), (14, 40), (0, 70), (-14, 40), (-14, -50)]), col)
    poly(d, P([(10, -10), (95, 36), (95, 56), (10, 30)]), col)
    poly(d, P([(-10, -10), (-95, 36), (-95, 56), (-10, 30)]), col)
    poly(d, P([(8, 44), (42, 76), (42, 88), (8, 70)]), col)
    poly(d, P([(-8, 44), (-42, 76), (-42, 88), (-8, 70)]), col)

def bt(d, cx, cy, sc, col):
    pts = [(-22, -26), (22, 18), (0, 40), (0, -40), (22, -18), (-22, 26)]
    ln(d, [(cx + x * sc, cy + y * sc) for x, y in pts], col, 9 * sc)

def tower(d, cx, cy, sc, col):
    ln(d, [(cx, cy - 40 * sc), (cx - 30 * sc, cy + 44 * sc)], col, 9 * sc)
    ln(d, [(cx, cy - 40 * sc), (cx + 30 * sc, cy + 44 * sc)], col, 9 * sc)
    ln(d, [(cx - 18 * sc, cy + 8 * sc), (cx + 18 * sc, cy + 8 * sc)], col, 7 * sc)
    for r in (34, 58):
        rr_ = r * sc
        d.arc([(cx - rr_) * S, (cy - 44 * sc - rr_) * S, (cx + rr_) * S, (cy - 44 * sc + rr_) * S], 215, 325, fill=col, width=round(7 * sc * S))

def cross(d, cx, cy, sc, col=(235, 40, 60)):
    ln(d, [(cx - 34 * sc, cy - 34 * sc), (cx + 34 * sc, cy + 34 * sc)], col, 12 * sc)
    ln(d, [(cx + 34 * sc, cy - 34 * sc), (cx - 34 * sc, cy + 34 * sc)], col, 12 * sc)

def check(d, cx, cy, sc, col=GREEN):
    ln(d, [(cx - 28 * sc, cy), (cx - 8 * sc, cy + 24 * sc), (cx + 32 * sc, cy - 26 * sc)], col, 13 * sc)

def toggle(d, cx, cy, on, col=GREEN):
    on = clamp(on)
    rr(d, (cx - 56, cy - 28, cx + 56, cy + 28), 28, fill=mix(OFFC, col, on))
    ell(d, cx - 28 + 56 * on, cy, 23, fill=WHITE)

def phone(d, cx, cy, wd=420, ht=560):
    rr(d, (cx - wd / 2, cy - ht / 2, cx + wd / 2, cy + ht / 2), 44, fill=(24, 26, 34))
    rr(d, (cx - wd / 2 + 14, cy - ht / 2 + 14, cx + wd / 2 - 14, cy + ht / 2 - 14), 34, fill=(244, 245, 250))

def settings_row(d, cx, y, name, icon, on, wd=370):
    rr(d, (cx - wd / 2, y - 48, cx + wd / 2, y + 48), 20, fill=WHITE)
    icon(d, cx - wd / 2 + 52, y)
    tx(d, cx - wd / 2 + 88, y, name, 24, (30, 30, 40), 'lm')
    toggle(d, cx + wd / 2 - 78, y, on)

def ic_plane(d, x, y): plane(d, x, y, 0.28, (255, 150, 30), 0)
def ic_wifi(d, x, y): wifi(d, x, y + 18, 0.34, (40, 120, 255))
def ic_bt(d, x, y): bt(d, x, y, 0.8, (40, 120, 255))
def ic_cell(d, x, y): tower(d, x, y + 4, 0.55, (60, 190, 100))

def headphones(d, cx, cy, sc, col):
    d.arc([(cx - 70 * sc) * S, (cy - 70 * sc) * S, (cx + 70 * sc) * S, (cy + 70 * sc) * S], 180, 360, fill=col, width=round(14 * sc * S))
    rr(d, (cx - 86 * sc, cy - 6 * sc, cx - 52 * sc, cy + 56 * sc), 12 * sc, fill=col)
    rr(d, (cx + 52 * sc, cy - 6 * sc, cx + 86 * sc, cy + 56 * sc), 12 * sc, fill=col)

def key(d, cx, cy, sc, col):
    ell(d, cx - 22 * sc, cy, 16 * sc, outline=col, w=7 * sc)
    ln(d, [(cx - 6 * sc, cy), (cx + 40 * sc, cy)], col, 7 * sc)
    ln(d, [(cx + 28 * sc, cy), (cx + 28 * sc, cy + 14 * sc)], col, 7 * sc)

def lock(d, cx, cy, sc, closed, col=INK):
    rr(d, (cx - 20 * sc, cy - 4 * sc, cx + 20 * sc, cy + 28 * sc), 6 * sc, fill=col)
    if closed:
        d.arc([(cx - 13 * sc) * S, (cy - 32 * sc) * S, (cx + 13 * sc) * S, (cy - 2 * sc) * S], 180, 360, fill=col, width=round(6 * sc * S))
        ln(d, [(cx - 13 * sc, cy - 17 * sc), (cx - 13 * sc, cy - 4 * sc)], col, 6 * sc, cap=False)
        ln(d, [(cx + 13 * sc, cy - 17 * sc), (cx + 13 * sc, cy - 4 * sc)], col, 6 * sc, cap=False)
    else:
        d.arc([(cx - 13 * sc + 26 * sc) * S, (cy - 40 * sc) * S, (cx + 13 * sc + 26 * sc) * S, (cy - 10 * sc) * S], 180, 360, fill=col, width=round(6 * sc * S))

def door(d, cx, cy, w, h, col, icon, sc):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 18, fill=col)
    icon(d, cx, cy - 14, sc)

# ---------- captions ----------
SENT = [
    (0.00, 2.00, "Airplane mode doesn't have to kill your Wi-Fi.", {'doesn\'t', 'wi-fi'}),
    (2.47, 6.45, "It switches your radios off, but Wi-Fi and Bluetooth can go straight back on.", {'off,', 'wi-fi', 'bluetooth', 'back'}),
    (6.66, 9.09, "Just tap them again, while airplane mode stays on.", {'tap', 'stays'}),
    (9.31, 12.50, "Think of a house with three doors: cellular, Wi-Fi, and Bluetooth.", {'three', 'cellular,', 'wi-fi,', 'bluetooth.'}),
    (12.76, 15.48, "Airplane mode locks all three, but you hold the keys.", {'locks', 'keys.'}),
    (15.66, 18.11, "Many airlines allow Wi-Fi and Bluetooth in flight.", {'allow', 'wi-fi', 'bluetooth'}),
    (18.42, 20.77, "So your headphones and in-flight Wi-Fi still work.", {'headphones', 'wi-fi', 'work.'}),
    (21.07, 23.68, "Next time you board, don't let airplane mode kill your Wi-Fi.", {'board,', 'kill', 'wi-fi.'}),
    (24.21, 25.20, "Follow PlainBytes.", {'plainbytes.'}),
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
    if t >= 25.3: return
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


TITLES = [(2.47, 6.66, "Radios off... then back on"), (6.66, 9.31, "Airplane mode stays ON"), (9.31, 12.76, "Three doors"),
          (12.76, 15.66, "You hold the keys"), (15.66, 18.42, "Airlines allow it"), (18.42, 21.07, "Still working"), (21.07, 24.21, "Don't give up Wi-Fi")]
def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = pop(t, a)
            tx(d, 360, 110, s, 52 * (0.85 + 0.15 * p), INK)
            bw = 150 * eo3((t - a) / 0.4)
            rr(d, (360 - bw / 2, 150, 360 + bw / 2, 158), 4, fill=HI)
            return

def scene_hook(img, d, t):
    hook.draw_hook(img, d, t, "Airplane mode doesn't have to kill your Wi-Fi", ["doesn't"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    sh = math.sin(t * 14) * 6
    plane(d, 215 + sh, 725 + math.sin(t * 6) * 8, 1.05, INK, 35 + math.sin(t * 5) * 6)
    p = 1.0 + 0.06 * math.sin(t * 9)
    wifi(d, 470, 800 + math.sin(t * 7) * 5, 1.15 * p, HI)
    if int(t * 5) % 2 == 0 and t < 1.3: cross(d, 470, 740, 0.9)
    return d

def phone_scene(d, t, wifi_on, bt_on, cell_on, air_on=1.0, y=520):
    phone(d, 360, y)
    settings_row(d, 360, y - 170, "Airplane", ic_plane, air_on)
    settings_row(d, 360, y - 55, "Cellular", ic_cell, cell_on)
    settings_row(d, 360, y + 60, "Wi-Fi", ic_wifi, wifi_on)
    settings_row(d, 360, y + 175, "Bluetooth", ic_bt, bt_on)

def scene_radios(img, d, t):
    a = t - 2.47
    off = lambda t0: 1 - clamp((t - t0) / 0.3)
    wifi_on = eo3((t - 5.4) / 0.35) if t > 5.4 else 1 - eo3((t - 3.2) / 0.3)
    bt_on = eo3((t - 5.75) / 0.35) if t > 5.75 else 1 - eo3((t - 3.6) / 0.3)
    cell_on = 1 - eo3((t - 3.0) / 0.3)
    phone_scene(d, t, wifi_on, bt_on, cell_on, eo3((t - 2.6) / 0.3))
    if t > 5.4: label(d, 360, 850 - 10, "BACK ON", 34 * pop(t, 5.4) + 0.01, GREEN, WHITE)
    return d

def scene_tap(img, d, t):
    wifi_on = 1 - eo3((t - 6.8) / 0.2) if t < 7.5 else eo3((t - 7.5) / 0.25)
    phone_scene(d, t, wifi_on, 1.0, 0.0, 1.0)
    # finger tap on Wi-Fi toggle
    p = clamp((t - 6.9) / 0.5)
    fx = 360 + 170 - 78 + 50 * (1 - eo3(p)); fy = 580 + 80 * (1 - eo3(p)) + (8 if 7.45 < t < 7.65 else 0)
    ell(d, 442 + 50 * (1 - eo3(p)), 580 + 70 * (1 - eo3(p)), 24, fill=(255, 205, 170), outline=(120, 80, 50), w=3)
    if t > 7.9: label(d, 360, 850, "AIRPLANE MODE STAYS ON", 30 * pop(t, 7.9) + 0.01, INK, BG)
    return d

def scene_doors(img, d, t):
    # roof + house
    poly(d, [(110, 380), (360, 250), (610, 380)], INK)
    rr(d, (130, 380, 590, 700), 10, fill=mix(BG, INK, 0.12))
    for i, (name, ic, t0) in enumerate((("Cellular", lambda d_, x, y, s: tower(d_, x, y + 10, s, WHITE), 10.0), ("Wi-Fi", lambda d_, x, y, s: wifi(d_, x, y + 34, s, WHITE), 10.85), ("Bluetooth", lambda d_, x, y, s: bt(d_, x, y, s, WHITE), 11.7))):
        cx = 215 + i * 145
        if t >= t0:
            p = pop(t, t0)
            door(d, cx, 580, 112 * p + 0.01, 220 * p + 0.01, (40, 120, 255) if i else (60, 170, 100), ic, 0.62 * p)
            tx(d, cx, 740, name, 26 * p + 0.01, INK)
    return d

def scene_keys(img, d, t):
    poly(d, [(110, 380), (360, 250), (610, 380)], INK)
    rr(d, (130, 380, 590, 700), 10, fill=mix(BG, INK, 0.12))
    for i in range(3):
        cx = 215 + i * 145
        unlocked = i > 0 and t > 14.5 + 0.35 * (i - 1)
        rr(d, (cx - 56, 470, cx + 56, 690), 18, fill=(60, 170, 100) if (i == 0) else (40, 120, 255))
        lock(d, cx, 560, 1.5, not unlocked and t > 13.5 + 0.2 * i, WHITE)
        if i == 0 and t > 14.2: cross(d, cx, 640, 0.6)
        if unlocked: check(d, cx, 640, 0.6, WHITE)
    if t > 14.1:
        p = pop(t, 14.1)
        key(d, 360 + 20 * (1 - p), 790, 1.6 * p + 0.01, INK)
    return d

def scene_airline(img, d, t):
    plane(d, 360, 370, 1.5 + 0.03 * math.sin(t * 6), INK, 90)
    items = ((215, "Cell", lambda d_, x, y: tower(d_, x, y, 0.7, INK), False, 16.2), (360, "Wi-Fi", lambda d_, x, y: wifi(d_, x, y + 26, 0.8, INK), True, 16.7), (505, "Bluetooth", lambda d_, x, y: bt(d_, x, y, 0.95, INK), True, 17.2))
    for cx, name, ic, ok, t0 in items:
        if t >= t0:
            p = pop(t, t0)
            rr(d, (cx - 62, 600, cx + 62, 760), 20, fill=WHITE)
            ic(d, cx, 650)
            (check if ok else cross)(d, cx, 722, 0.45 * p + 0.01)
            tx(d, cx, 785, name, 24, INK)
    return d

def scene_work(img, d, t):
    dy = math.sin(t * 5) * 6
    headphones(d, 215, 470 + dy, 1.7, INK)
    for k in range(3):
        a = ((t * 1.2 + k / 3) % 1.0)
        d.arc([(215 + 40 + a * 70) * S, (470 - 40) * S, (215 + 130 + a * 70) * S, (470 + 50) * S], 300, 60, fill=mix(BG, INK, 1 - a), width=round(6 * S)) if False else None
    bt(d, 215, 700, 1.1, (40, 120, 255))
    check(d, 275, 740, 0.5)
    if t > 19.2:
        p = pop(t, 19.2)
        wifi(d, 505, 560, 1.4 * p + 0.01, INK)
        plane(d, 505, 420, 0.7 * p + 0.01, INK, 35)
        check(d, 570, 650, 0.6 * p + 0.01)
        tx(d, 505, 740, "in-flight Wi-Fi", 26 * p + 0.01, INK)
    return d

def scene_payoff(img, d, t):
    pulse = 1 + 0.05 * math.sin(t * 8)
    plane(d, 240, 500, 1.2, INK, 35)
    wifi(d, 470, 560, 1.5 * pulse, HI)
    p = pop(t, 22.6)
    label(d, 360, 760, "DON'T KILL YOUR WI-FI", 38 * p + 0.01, RED, WHITE, padx=28)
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
    p = pop(t, 24.21, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [2.47, 6.66, 9.31, 12.76, 15.66, 18.42, 21.07, 24.21]
def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 2.47: d = scene_hook(img, d, t)
    else:
        if t < 6.66: d = scene_radios(img, d, t)
        elif t < 9.31: d = scene_tap(img, d, t)
        elif t < 12.76: d = scene_doors(img, d, t)
        elif t < 15.66: d = scene_keys(img, d, t)
        elif t < 18.42: d = scene_airline(img, d, t)
        elif t < 21.07: d = scene_work(img, d, t)
        elif t < 24.21: d = scene_payoff(img, d, t)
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

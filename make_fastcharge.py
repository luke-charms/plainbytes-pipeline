#!/usr/bin/env python3
"""PlainBytes Short: Myth - fast charging doesn't fry your battery. 720x1280, 30fps. Real-time scene timing."""
import math, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageChops
import template_chatgpt_video as T
import hook
from template_chatgpt_video import rr, ell, ln, poly, tx, tw, wrap, glow, eob, eo3, eio, clamp, lerp, prog

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'fastcharge'
PAL = hook.pick_palette(SLUG)
BGC, INK, ACC, KEY, HI, HII = PAL['bg'], PAL['ink'], PAL['accent'], PAL['stamp'], PAL['hi'], PAL['hi_ink']
def mix(a, b, p): return tuple(int(a[i] + (b[i] - a[i]) * p) for i in range(3))
PANEL = mix(BGC, INK, 0.14); PANEL2 = mix(BGC, INK, 0.28)
SPK = (34, 36, 50); SPK_HI = (70, 74, 96)
GREEN = (30, 200, 110); AMBER = (255, 170, 20)
GOOD = GREEN if sum(BGC) > 380 and BGC[1] < 200 or True else GREEN

DUR = 29.3
STARTS = [0, 2.99, 5.75, 9.95, 13.85, 15.47, 20.81, 24.24, 27.41]
TITLES = [(2.99, 5.75, "Sprint while it's low"), (5.75, 9.95, "Half a charge in 30 min"), (9.95, 13.85, "Then it slows down"),
          (13.85, 15.47, "The real danger"), (15.47, 20.81, "Above 95\u00b0F = damage"), (20.81, 24.24, "Heat beats speed"),
          (24.24, 27.41, "Fast is not fried")]
SPANS = [(0.0, 1.77, None, None),
         (2.99, 5.25, "Your phone only sprints while the battery is low.", {'sprints', 'low.'}),
         (5.75, 9.35, "A recent iPhone can hit half a charge in thirty minutes, Apple says.", {'half', 'thirty', 'minutes,'}),
         (9.95, 13.25, "Then it slows down on purpose, like a runner easing off near the finish.", {'slows', 'purpose,', 'finish.'}),
         (13.85, 15.0, "The real danger is heat.", {'heat.'}),
         (15.47, 20.2, "Apple warns that above ninety-five degrees Fahrenheit, a battery can lose capacity for good.", {'ninety-five', 'Fahrenheit,', 'lose', 'good.'}),
         (20.81, 23.7, "A hot car or a snug case can hurt it more than a fast charger.", {'hot', 'snug', 'hurt'}),
         (24.24, 26.0, "So fast charging doesn't fry your battery.", {"doesn't", 'fry'}),
         (26.1, 26.9, "Heat does.", {'Heat'}),
         (27.41, 28.3, "Follow PlainBytes.", {'PlainBytes.'})]
SPANS = [s for s in SPANS if s[2]]


def build_caps():
    caps = []
    for a, b, s, keys in SPANS:
        words = s.split(' ')
        chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 3 or w.endswith(('.', ',')):
                chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        # merge a lone single short word into the previous chunk if it keeps <=4 words
        lens = [sum(len(w) + 1 for w in c) for c in chunks]
        tot = sum(lens); t0 = a
        for c, l in zip(chunks, lens):
            t1 = t0 + (b - a) * l / tot
            caps.append((t0, t1, c, keys)); t0 = t1
    return caps
CAPS = build_caps()


def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = eob((t - a) / 0.3)
            size = 50 * (0.85 + 0.15 * p)
            lines = wrap(s, 50, 640)
            y0 = 112 - (len(lines) - 1) * 31
            for i, l in enumerate(lines):
                tx(d, 360, y0 + i * 62, l, size, INK, stroke=0)
            bw = 130 * eo3((t - a) / 0.5)
            rr(d, (360 - bw / 2, y0 + len(lines) * 62 - 18, 360 + bw / 2, y0 + len(lines) * 62 - 10), 4, fill=KEY)
            return


def draw_caption(d, t):
    for a, b, ws, keys in CAPS:
        if a <= t < b:
            off = 12 * (1 - eo3((t - a) / 0.12))
            size = 42
            sp = tw(' ', size)
            total = sum(tw(w, size) for w in ws) + sp * (len(ws) - 1)
            x = 360 - total / 2
            for w in ws:
                col = KEY if w in keys else INK
                tx(d, x, 905 + off, w, size, col, anchor='lm', stroke=7, sf=BGC)
                x += tw(w, size) + sp
            return



# ---------- props ----------
GREEN = (60, 220, 130); AMBER = (255, 170, 20); HOT = (255, 80, 40)
DARKTXT = (10, 25, 40)

def pill(d, cx, cy, s, size, fill, ink=(255, 255, 255), q=1.0):
    w_ = (tw(s, size) + 36) * q / 2
    rr(d, (cx - w_, cy - size * 0.85 * q, cx + w_, cy + size * 0.85 * q), 16, fill=fill)
    if q > 0.8: tx(d, cx, cy, s, size, ink)

def bolt(d, cx, cy, sc=1.0, col=None):
    col = col or (255, 214, 10)
    pts = [(14, -60), (-30, 8), (-4, 8), (-16, 60), (30, -10), (4, -10)]
    poly(d, [(cx + x * sc, cy + y * sc) for x, y in pts], col)

def flame(d, cx, cy, sc=1.0, wob=0.0):
    outer = [(0, -90), (30, -40), (52, 5), (44, 50), (0, 78), (-44, 50), (-52, 5), (-26, -30), (-10, -50)]
    poly(d, [(cx + (x + wob * (y < 0) * 6) * sc, cy + y * sc) for x, y in outer], HOT)
    inner = [(0, -30), (22, 10), (24, 44), (0, 62), (-24, 44), (-20, 8)]
    poly(d, [(cx + x * sc, cy + y * sc) for x, y in inner], AMBER)
    inner2 = [(0, 8), (11, 34), (0, 52), (-11, 34)]
    poly(d, [(cx + x * sc, cy + y * sc) for x, y in inner2], (255, 240, 150))

def battery(d, cx, cy, w, h, level, col=None, outline=None):
    col = col or GREEN; outline = outline or INK
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    rr(d, (x0, y0, x1, y1), 18, fill=mix(BGC, INK, 0.10), outline=outline, w=8)
    rr(d, (x1 + 2, cy - h * 0.18, x1 + 20, cy + h * 0.18), 6, fill=outline)
    lv = clamp(level)
    if lv > 0.02:
        rr(d, (x0 + 10, y0 + 10, x0 + 10 + (w - 20) * lv, y1 - 10), 10, fill=col)

def phone(d, cx, cy, w, h, level, shake=0.0, col=None):
    col = col or GREEN
    cx += shake
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 34, fill=(24, 26, 40), outline=INK, w=8)
    rr(d, (cx - w / 2 + 14, cy - h / 2 + 14, cx + w / 2 - 14, cy + h / 2 - 14), 24, fill=mix(BGC, INK, 0.12))
    rr(d, (cx - 28, cy - h / 2 + 22, cx + 28, cy - h / 2 + 34), 6, fill=(24, 26, 40))
    bw, bh = w * 0.62, h * 0.30
    battery(d, cx - 6, cy + 30, bw, bh, level, col)

def thermo(d, cx, top, bot, level, marker=None):
    rr(d, (cx - 26, top, cx + 26, bot), 26, fill=mix(BGC, INK, 0.12), outline=INK, w=7)
    ell(d, cx, bot + 24, 48, fill=HOT)
    hgt = (bot - top - 20) * clamp(level)
    rr(d, (cx - 12, bot - hgt, cx + 12, bot + 20), 12, fill=HOT)
    if marker is not None:
        my = bot - (bot - top - 20) * marker
        ln(d, [(cx + 36, my), (cx + 100, my)], KEY, 6)
        return my

def sun(d, cx, cy, sc=1.0, t=0.0):
    ell(d, cx, cy, 38 * sc, fill=(255, 200, 30))
    for i in range(8):
        a = i * math.pi / 4 + t * 1.5
        ln(d, [(cx + 52 * sc * math.cos(a), cy + 52 * sc * math.sin(a)), (cx + 72 * sc * math.cos(a), cy + 72 * sc * math.sin(a))], (255, 200, 30), 8 * sc)


# ---------- scenes ----------
def scene1(img, d, t, tl):
    hook.draw_hook(img, d, tl, "Fast charging doesn't fry your battery.", ["doesn't"], PAL, S, W, H)
    # big battery filling fast from frame 0, shaking bolt; flame pops in on "Heat does."
    cyc = (tl * 0.9) % 1.0
    lv = 0.06 + 0.94 * eo3(cyc)
    shake = math.sin(tl * 40) * 3
    ox = 300 if tl > 2.0 else 360
    battery(d, ox + shake, 730, 300 if tl > 2.0 else 380, 170, lv, GREEN)
    bolt(d, ox + shake, 730, 1.0 + 0.12 * math.sin(tl * 14))
    if tl > 2.05:
        q = eob((tl - 2.05) / 0.3)
        flame(d, 570, 730, 1.15 * q, math.sin(tl * 18))
        pill(d, 570, 840, "HEAT", 30, KEY, q=q)


def scene2(img, d, t, tl):
    lv = 0.05 + 0.45 * eio(clamp(tl / 1.6))
    sh = math.sin(tl * 36) * 2 * (1 - clamp(tl / 1.6))
    # speed lines
    for i in range(5):
        y = 330 + i * 70; off = (tl * 500 + i * 90) % 140
        ln(d, [(120 - off * 0.2, y), (160 + 0 * off, y)], mix(BGC, INK, 0.3), 6)
        ln(d, [(560, y), (600 + off * 0.2, y)], mix(BGC, INK, 0.3), 6)
    phone(d, 360, 510, 260, 440, lv, sh)
    bolt(d, 354, 440, 0.85 + 0.1 * math.sin(tl * 12))
    tx(d, 354, 655, f"{int(lv * 100)}%", 40, INK)
    if tl > 0.45:
        pill(d, 360, 810, "SPRINT", 38, GREEN, ink=DARKTXT, q=eob((tl - 0.45) / 0.3))
    if tl > 1.7:
        pill(d, 360, 810, "while it's low", 34, ACC, ink=(17, 17, 17), q=eob((tl - 1.7) / 0.3))


def scene3(img, d, t, tl):
    ell(d, 190, 480, 100, outline=INK, w=9); ell(d, 190, 480, 93, fill=mix(BGC, INK, 0.12))
    for i in range(12):
        a = i * math.pi / 6
        ln(d, [(190 + 80 * math.sin(a), 480 - 80 * math.cos(a)), (190 + 90 * math.sin(a), 480 - 90 * math.cos(a))], INK, 4)
    ang = math.pi * clamp(tl / 2.2)   # half circle = 30 min
    ln(d, [(190, 480), (190 + 66 * math.sin(ang), 480 - 66 * math.cos(ang))], ACC, 9)
    ell(d, 190, 480, 8, fill=INK)
    tx(d, 190, 625, "30 min", 36, INK)
    if tl > 0.35:
        q = eob((tl - 0.35) / 0.3)
        poly(d, [(330 + 0 * q, 480), (310, 458), (310, 502)], ACC)
    lv = 0.5 * eio(clamp(tl / 2.2))
    battery(d, 510, 480, 230, 130, lv, GREEN)
    tx(d, 510, 600, f"{int(lv * 100)}%", 44, INK)
    if tl > 0.9:
        pill(d, 360, 715, "half a charge", 36, GREEN, ink=DARKTXT, q=eob((tl - 0.9) / 0.3))
    if tl > 2.4:
        pill(d, 360, 800, "on a recent iPhone", 30, ACC, ink=(17, 17, 17), q=eob((tl - 2.4) / 0.3))
    if tl > 3.2:
        tx(d, 360, 270, "Apple's own figure", 30, mix(INK, BGC, 0.15))


def curve_pt(x): return 1 - math.exp(-4.2 * x)

def scene4(img, d, t, tl):
    gx0, gy0, gx1, gy1 = 110, 700, 610, 300
    rr(d, (gx0 - 10, gy1 - 20, gx1 + 20, gy0 + 20), 18, fill=PANEL)
    ln(d, [(gx0, gy1), (gx0, gy0), (gx1, gy0)], INK, 5)
    tx(d, gx0 + 10, gy1 - 6, "charge speed", 24, mix(INK, BGC, 0.2), anchor='lm')
    tx(d, gx1 - 40, gy0 + 34, "battery %", 24, mix(INK, BGC, 0.2))
    prog_ = clamp(tl / 1.8)
    pts = []
    n = 40
    for i in range(n + 1):
        x = i / n * prog_
        # speed = how fast it charges: high at the start, tapering off
        sp_ = math.exp(-3.0 * x)
        pts.append((gx0 + 10 + x * (gx1 - gx0 - 30), gy0 - 10 - sp_ * (gy0 - gy1 - 60)))
    if len(pts) > 1: ln(d, pts, KEY, 10)
    ell(d, pts[-1][0], pts[-1][1], 14, fill=INK)
    if tl > 0.5:
        pill(d, 250, 390, "FAST", 32, GREEN, ink=DARKTXT, q=eob((tl - 0.5) / 0.3))
    if tl > 1.6:
        pill(d, 480, 610, "SLOWS DOWN", 30, AMBER, ink=(17, 17, 17), q=eob((tl - 1.6) / 0.3))
    if tl > 2.7:
        pill(d, 360, 790, "on purpose", 34, ACC, ink=(17, 17, 17), q=eob((tl - 2.7) / 0.3))


def scene5(img, d, t, tl):
    q = eob(tl / 0.35)
    flame(d, 360, 500, 2.3 * q, math.sin(tl * 16))
    if tl > 0.5:
        pill(d, 360, 790, "HEAT", 56, KEY, q=eob((tl - 0.5) / 0.3))


def scene6(img, d, t, tl):
    lv = 0.2 + 0.8 * eio(clamp(tl / 1.5))
    my = thermo(d, 150, 280, 700, lv, marker=0.72)
    if tl > 1.5:
        q = eob((tl - 1.5) / 0.3)
        pill(d, 300, my - 4, "95\u00b0F / 35\u00b0C", 28, KEY, q=q) if False else None
        tx(d, 260, my - 36, "95\u00b0F", 40 * q, KEY, anchor='lm')
        tx(d, 260, my + 6, "35\u00b0C", 30 * q, KEY, anchor='lm')
    if tl > 2.6:
        q = eob((tl - 2.6) / 0.3)
        lost = eo3((tl - 3.0) / 0.9) if tl > 3.0 else 0.0
        bx, by, bw_, bh_ = 500, 500, 210, 300
        rr(d, (bx - bw_ / 2, by - bh_ / 2, bx + bw_ / 2, by + bh_ / 2), 22, fill=mix(BGC, INK, 0.10), outline=INK, w=8)
        rr(d, (bx - 40, by - bh_ / 2 - 18, bx + 40, by - bh_ / 2 - 2), 6, fill=INK)
        # capacity fill shrinks, lost portion hatched
        full = bh_ - 20; keep = 1 - 0.35 * lost
        rr(d, (bx - bw_ / 2 + 10, by + bh_ / 2 - 10 - full * keep, bx + bw_ / 2 - 10, by + bh_ / 2 - 10), 12, fill=GREEN)
        if lost > 0.05:
            rr(d, (bx - bw_ / 2 + 10, by - bh_ / 2 + 10, bx + bw_ / 2 - 10, by + bh_ / 2 - 10 - full * keep - 4), 8,
               fill=mix(BGC, KEY, 0.25), outline=KEY, w=3)
    if tl > 3.9:
        pill(d, 500, 790, "lost for good", 32, KEY, q=eob((tl - 3.9) / 0.3))


def scene7(img, d, t, tl):
    base = 700
    q1 = eo3((tl - 0.1) / 0.6); q2 = eo3((tl - 0.9) / 0.8)
    ln(d, [(80, base), (640, base)], INK, 5)
    # left: fast charger
    bolt(d, 190, 360, 0.9)
    rr(d, (150, base - 70 * q1, 230, base), 8, fill=GREEN)
    tx(d, 190, base + 36, "fast charger", 26, INK)
    # right: hot car / snug case
    sun(d, 530, 330, 1.0, tl)
    rr(d, (490, base - 300 * q2, 570, base), 8, fill=HOT)
    tx(d, 530, base + 38, "hot car / case", 26, INK)
    if tl > 1.9:
        pill(d, 360, 815, "heat wins", 38, KEY, q=eob((tl - 1.9) / 0.3))


def scene8(img, d, t, tl):
    q = eob(tl / 0.35)
    pill(d, 200, 380, "FAST", 50, GREEN, ink=DARKTXT, q=q)
    if tl > 0.3:
        tx(d, 360, 380, "\u2260", 90 * eob((tl - 0.3) / 0.3), INK)
    pill(d, 540, 380, "FRIED", 50, KEY, q=eob((tl - 0.3) / 0.35))
    if tl > 1.1:
        k = eob((tl - 1.1) / 0.4)
        flame(d, 230, 620, 1.1 * k, math.sin(tl * 16))
        tx(d, 400, 600, "HEAT", 64 * k, KEY, anchor='lm')
        tx(d, 400, 670, "does", 40 * k, INK, anchor='lm')


def endcard(img, d, t, tl):
    p = eob(tl / 0.35)
    d.rectangle((0, 0, W * S, H * S), fill=BGC)
    rr(d, (200 - 50 * p, 560 - 50 * p, 200 + 50 * p, 560 + 50 * p), 12 * p, fill=(30, 34, 54), outline=KEY, w=6)
    tx(d, 200, 562, "P", 62 * p, KEY)
    tx(d, 280, 560, "PlainBytes", 62 * p, INK, anchor='lm')
    tx(d, 360, 690, "tech explained simply", 32 * p, mix(INK, BGC, 0.25))


SCENES = [(0, 2.99, scene1), (2.99, 5.75, scene2), (5.75, 9.95, scene3), (9.95, 13.85, scene4),
          (13.85, 15.47, scene5), (15.47, 20.81, scene6), (20.81, 24.24, scene7), (24.24, 27.41, scene8)]


def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BGC)
    d = ImageDraw.Draw(img)
    if t >= 27.41:
        endcard(img, d, t, t - 27.41)
        if t < 28.3:
            draw_caption(d, t)
    else:
        for a, b, fn in SCENES:
            if a <= t < b:
                fn(img, d, t, t - a)
                break
        d = ImageDraw.Draw(img)
        if t >= 2.99:
            draw_title(d, t)
        if t >= 2.99 or t >= 24.24:
            draw_caption(d, t)
    for st in STARTS[1:]:
        if 0 <= t - st < 0.12:
            a = 0.30 * (1 - (t - st) / 0.12)
            img = Image.blend(img, Image.new('RGB', img.size, (255, 255, 255)), a)
    return img.resize((W, H), Image.LANCZOS)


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
        os.rename(tmp, outfile); print('done', outfile)
    else:
        print('ffmpeg failed')


if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        preview([float(x) for x in sys.argv[3:]], sys.argv[2])
    else:
        full(sys.argv[2])

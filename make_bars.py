#!/usr/bin/env python3
"""PlainBytes Short: Myth - five bars don't mean fast internet. 720x1280, 30fps. Real-time scene timing."""
import math, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageChops
import template_chatgpt_video as T
import hook
from template_chatgpt_video import rr, ell, ln, poly, tx, tw, wrap, glow, eob, eo3, eio, clamp, lerp, prog

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'bars'
PAL = hook.pick_palette(SLUG)
BGC, INK, ACC, KEY, HI, HII = PAL['bg'], PAL['ink'], PAL['accent'], PAL['stamp'], PAL['hi'], PAL['hi_ink']
def mix(a, b, p): return tuple(int(a[i] + (b[i] - a[i]) * p) for i in range(3))
PANEL = mix(BGC, INK, 0.14); PANEL2 = mix(BGC, INK, 0.28)
SPK = (34, 36, 50); SPK_HI = (70, 74, 96)
GREEN = (30, 200, 110); AMBER = (255, 170, 20)
GOOD = GREEN if sum(BGC) > 380 and BGC[1] < 200 or True else GREEN

DUR = 23.6
# voice time: hook 0 | strength 2.11 | speed 3.86 | stadium 4.62 | 10k 6.63 | perfect 8.25 | shared 9.68 | capacity 10.99 | crawl 13.35 | one bar 16.18 | payoff 18.42 | not empty 20.48 | end 21.80
STARTS = [0, 2.11, 4.62, 8.25, 10.99, 13.35, 16.18, 18.42, 21.80]
TITLES = [(2.11, 3.86, "Bars = signal strength"), (3.86, 4.62, "NOT speed"), (4.62, 8.25, "Same door as everyone"),
          (8.25, 10.99, "The tower is shared"), (10.99, 13.35, "Speed = capacity left"),
          (13.35, 16.18, "Full bars, still slow"), (16.18, 18.42, "1 bar can fly"), (18.42, 21.80, "Close is not empty")]
SPANS = [(2.11, 3.62, "Bars only show signal strength.", {'signal', 'strength.'}),
         (3.86, 4.55, "Not speed.", {'speed.'}),
         (4.62, 8.1, "Picture standing right at a stadium door, with ten thousand other people.", {'stadium', 'door,', 'ten', 'thousand'}),
         (8.25, 10.8, "Your signal is perfect. But the tower is shared,", {'perfect.', 'shared,'}),
         (10.99, 13.0, "and speed is whatever capacity is left.", {'capacity', 'left.'}),
         (13.35, 16.0, "That's why full bars crawl at concerts and rush hour.", {'crawl', 'concerts', 'rush'}),
         (16.18, 18.15, "And one bar in a quiet spot can fly.", {'one', 'bar', 'fly.'}),
         (18.42, 20.3, "Five bars just mean you're near the tower.", {'near', 'tower.'}),
         (20.48, 21.6, "Not that it's empty.", {'empty.'}),
         (21.80, 22.7, "Follow PlainBytes.", {'PlainBytes.'})]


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
GREEN = (30, 200, 110); AMBER = (255, 170, 20)
SKIN = (255, 205, 150)

def bars_icon(d, x, y, n, sc=1.0, on=None, off=None, bw=22):
    """signal bars icon, left-bottom at (x,y); n bars lit out of 5"""
    on = on or ACC; off = off or mix(BGC, INK, 0.25)
    for i in range(5):
        h = (18 + i * 16) * sc
        x0 = x + i * (bw + 8) * sc
        rr(d, (x0, y - h, x0 + bw * sc, y), 5 * sc, fill=on if i < n else off)

def phone(d, cx, cy, sc=1.0, wob=0.0):
    cx += wob
    rr(d, (cx - 70 * sc, cy - 120 * sc, cx + 70 * sc, cy + 120 * sc), 22 * sc, fill=(30, 34, 54), outline=INK, w=4)
    rr(d, (cx - 58 * sc, cy - 98 * sc, cx + 58 * sc, cy + 100 * sc), 12 * sc, fill=(18, 20, 38))
    return cx

def tower(d, cx, cy, sc=1.0, t=0.0, waves_on=True):
    col = ACC
    ln(d, [(cx, cy - 120 * sc), (cx - 36 * sc, cy + 110 * sc)], INK, 6 * sc)
    ln(d, [(cx, cy - 120 * sc), (cx + 36 * sc, cy + 110 * sc)], INK, 6 * sc)
    for k in range(4):
        yy = cy - 60 * sc + k * 42 * sc; w = (8 + k * 8) * sc
        ln(d, [(cx - w, yy), (cx + w, yy + 26 * sc)], INK, 4 * sc)
        ln(d, [(cx + w, yy), (cx - w, yy + 26 * sc)], INK, 4 * sc)
    ell(d, cx, cy - 128 * sc, 9 * sc, fill=KEY)
    if waves_on:
        for i in range(3):
            ph = (t * 1.3 + i / 3) % 1.0
            r_ = (20 + ph * 70) * sc
            c = mix(BGC, col, 1 - ph)
            for side in (-1, 1):
                pts = [(cx + side * r_ * math.cos(math.radians(a_)), cy - 128 * sc + r_ * math.sin(math.radians(a_))) for a_ in range(-45, 46, 15)]
                ln(d, pts, c, 5 * sc)

def dot_person(d, x, y, r, col):
    ell(d, x, y - r * 1.3, r * 0.8, fill=col)
    rr(d, (x - r, y - r * 0.4, x + r, y + r * 1.3), r * 0.5, fill=col)

def gauge(d, cx, cy, r, val, col, w=18):
    """half-circle speedometer, val 0..1"""
    pts = [(cx + r * math.cos(math.radians(180 + a_)), cy + r * math.sin(math.radians(180 + a_))) for a_ in range(0, 181, 6)]
    ln(d, pts, mix(BGC, INK, 0.25), w)
    n = max(2, int(31 * val))
    ln(d, pts[:n], col, w)
    a_ = math.radians(180 + 180 * val)
    ln(d, [(cx, cy), (cx + (r - 24) * math.cos(a_), cy + (r - 24) * math.sin(a_))], INK, 8)
    ell(d, cx, cy, 12, fill=INK)

def cross(d, cx, cy, s, col, w=18):
    ln(d, [(cx - s, cy - s), (cx + s, cy + s)], col, w)
    ln(d, [(cx + s, cy - s), (cx - s, cy + s)], col, w)

def crowd(d, cx, cy, n, spread, t, col, seed=1, rad=13):
    import random
    rnd = random.Random(seed)
    for i in range(n):
        ang = rnd.random() * 6.283; rr_ = math.sqrt(rnd.random()) * spread
        x = cx + rr_ * math.cos(ang) * 1.5; y = cy + rr_ * math.sin(ang) * 0.9 + math.sin(t * 5 + i) * 2
        dot_person(d, x, y, rad, col)


# ---------- scenes ----------
def scene1(img, d, t, tl):
    hook.draw_hook(img, d, tl, "Five bars don't mean fast internet.", ["don't"], PAL, S, W, H)
    wob = math.sin(tl * 36) * 5 * max(0, 1 - tl / 0.5)
    cx = phone(d, 360, 725, 1.12, wob)
    # loading spinner on screen + 5 bars lit
    ang = tl * 7
    for k in range(10):
        a_ = ang + k * 0.628
        c = mix((18, 20, 38), INK, k / 10)
        ell(d, 360 + wob + 30 * math.cos(a_), 735 + 30 * math.sin(a_), 6, fill=c)
    bars_icon(d, 316 + wob, 650, 5, 0.65, on=GREEN, bw=14)
    tx(d, 360 + wob, 800, "0.4 Mbps", 28, AMBER)


def scene2(img, d, t, tl):
    # strength: tower sending waves to phone, bars fill up
    tower(d, 170, 560, 1.15, t)
    phone(d, 540, 600, 0.9)
    n = min(5, int(tl / 0.25))
    bars_icon(d, 492, 540, n, 0.6, on=GREEN, bw=16)
    tx(d, 540, 735, "strong signal", 26, INK)
    # "STRENGTH" label
    q = eob(tl / 0.35)
    rr(d, (170 - 90 * q, 780, 170 + 90 * q, 826), 14, fill=PANEL, outline=ACC, w=3)
    if q > 0.8: tx(d, 170, 803, "STRENGTH", 30, ACC)
    if tl > 1.75:
        q = eob((tl - 1.75) / 0.3)
        gauge(d, 540, 830, 55 * q, 0.15, mix(BGC, INK, 0.4), 10)
        cross(d, 540, 800, 32 * q, KEY, 11)


def scene3(img, d, t, tl):
    # stadium door with crowd
    rr(d, (90, 300, 630, 560), 20, fill=PANEL, outline=INK, w=4)
    tx(d, 360, 340, "STADIUM", 34, mix(INK, BGC, 0.2))
    rr(d, (320, 380, 400, 560), 12, fill=(12, 14, 30), outline=ACC, w=4)       # the one door
    # you
    dot_person(d, 360, 640, 20, ACC)
    tx(d, 360, 700, "YOU", 26, ACC)
    # crowd grows
    n = int(clamp(tl / 3.3) ** 1.2 * 70) if tl > 2.0 else int(clamp(tl / 2.0) * 10)
    crowd(d, 360, 730, n, 210, t, mix(INK, BGC, 0.35), seed=7, rad=10)
    dot_person(d, 360, 640, 20, ACC)
    if tl > 2.0:
        q = eob((tl - 2.0) / 0.35)
        bw = 220 * q
        rr(d, (360 - bw, 250 - 28 * q, 360 + bw, 250 + 28 * q), 18 * q, fill=KEY)
        if q > 0.8: tx(d, 360, 250, "10,000 people", 34, (255, 255, 255))


def scene4(img, d, t, tl):
    # tower with many phone links; your signal perfect
    tower(d, 360, 400, 1.0, t)
    import random
    rnd = random.Random(3)
    k = int(clamp(tl / 2.2) * 14) + 1
    for i in range(k):
        px = 70 + (i % 7) * 97; py = 650 + (i // 7) * 110
        pulse = 0.5 + 0.5 * math.sin(t * 5 + i)
        ln(d, [(360, 500), (px, py - 36)], mix(BGC, ACC if i else GREEN, 0.3 + 0.5 * pulse), 3)
        rr(d, (px - 24, py - 36, px + 24, py + 36), 8, fill=(30, 34, 54), outline=GREEN if i == 0 else INK, w=3)
    bars_icon(d, 60, 560, 5, 0.5, on=GREEN, bw=14)
    tx(d, 90, 585, "you", 26, GREEN)


def scene5(img, d, t, tl):
    # capacity pie: one pipe, many people
    x0, x1, y = 90, 630, 430
    rr(d, (x0, y - 60, x1, y + 60), 30, fill=PANEL, outline=INK, w=4)
    tx(d, 360, y - 110, "tower capacity", 32, INK)
    n = int(clamp(tl / 1.8) * 12) + 1
    wseg = (x1 - x0 - 24) / n
    for i in range(n):
        rr(d, (x0 + 12 + i * wseg + 3, y - 46, x0 + 12 + (i + 1) * wseg - 3, y + 46), 14, fill=GREEN if i == 0 else mix(ACC, BGC, 0.25 + 0.04 * (i % 3)))
    tx(d, 360, y + 120, f"{n} sharing = 1/{n} each", 36, KEY if n > 4 else INK)
    gauge(d, 360, 800, 110, clamp(1.0 / n * 1.6), AMBER if n > 3 else GREEN, 20)


def scene6(img, d, t, tl):
    # full bars but slow: concert + rush hour
    cx = phone(d, 360, 560, 1.15)
    bars_icon(d, 308, 470, 5, 0.65, on=GREEN, bw=15)
    ang = t * 7
    for k in range(10):
        a_ = ang + k * 0.628
        ell(d, 360 + 34 * math.cos(a_), 600 + 34 * math.sin(a_), 6, fill=mix((18, 20, 38), INK, k / 10))
    tx(d, 360, 720, "Buffering...", 34, INK)
    for i, (s, x) in enumerate((("CONCERT", 190), ("RUSH HOUR", 530))):
        if tl > 0.3 + i * 1.1:
            q = eob((tl - 0.3 - i * 1.1) / 0.3)
            w_ = (tw(s, 30) + 40) * q / 2
            rr(d, (x - w_, 800 - 30 * q, x + w_, 800 + 30 * q), 14, fill=KEY)
            if q > 0.8: tx(d, x, 800, s, 30, (255, 255, 255))


def scene7(img, d, t, tl):
    # one bar, empty field, fast
    cx = phone(d, 200, 560, 1.0)
    bars_icon(d, 156, 480, 1, 0.55, on=AMBER, bw=14)
    v = 0.55 + 0.45 * clamp(tl / 1.0)
    gauge(d, 480, 600, 120, v, GREEN, 22)
    q = eob((tl - 0.2) / 0.35)
    tx(d, 480, 680, "450 Mbps", 44 * q, GREEN)
    for i in range(4):
        x = 80 + i * 150
        ln(d, [(x, 790), (x + 18, 760)], mix(INK, BGC, 0.5), 5); ln(d, [(x + 18, 790), (x + 18, 755)], mix(INK, BGC, 0.5), 5)
    tx(d, 360, 830, "quiet spot", 28, mix(INK, BGC, 0.25))


def scene8(img, d, t, tl):
    tower(d, 190, 520, 1.1, t)
    bars_icon(d, 400, 420, 5, 0.8, on=GREEN, bw=18)
    tx(d, 470, 470, "near", 34, GREEN)
    if tl > 1.8:
        q = eob((tl - 1.8) / 0.35)
        crowd(d, 470, 680, int(60 * q), 140, t, mix(INK, BGC, 0.35), seed=11, rad=11)
        bw = 200 * q
        rr(d, (470 - bw / 2, 790 - 26 * q, 470 + bw / 2, 790 + 26 * q), 16, fill=KEY)
        if q > 0.8: tx(d, 470, 790, "not empty", 30, (255, 255, 255))


def endcard(img, d, t, tl):
    p = eob(tl / 0.35)
    d.rectangle((0, 0, W * S, H * S), fill=BGC)
    rr(d, (200 - 50 * p, 560 - 50 * p, 200 + 50 * p, 560 + 50 * p), 12 * p, fill=SPK if False else (30, 34, 54), outline=KEY, w=6)
    tx(d, 200, 562, "P", 62 * p, KEY)
    tx(d, 280, 560, "PlainBytes", 62 * p, INK, anchor='lm')
    tx(d, 360, 690, "tech explained simply", 32 * p, mix(INK, BGC, 0.25))


SCENES = [(0, 2.11, scene1), (2.11, 4.62, scene2), (4.62, 8.25, scene3), (8.25, 10.99, scene4),
          (10.99, 13.35, scene5), (13.35, 16.18, scene6), (16.18, 18.42, scene7), (18.42, 21.80, scene8)]


def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BGC)
    d = ImageDraw.Draw(img)
    if t >= 21.80:
        endcard(img, d, t, t - 21.80)
    else:
        for a, b, fn in SCENES:
            if a <= t < b:
                fn(img, d, t, t - a)
                break
        d = ImageDraw.Draw(img)
        if t >= 2.11:
            draw_title(d, t)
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

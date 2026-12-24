#!/usr/bin/env python3
"""PlainBytes Short: Myth - your smart speaker isn't recording everything. 720x1280, 30fps. Real-time scene timing."""
import math, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageChops
import template_chatgpt_video as T
import hook
from template_chatgpt_video import rr, ell, ln, poly, tx, tw, wrap, glow, eob, eo3, eio, clamp, lerp, prog

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'smartspeaker'
PAL = hook.pick_palette(SLUG)
BGC, INK, ACC, KEY, HI, HII = PAL['bg'], PAL['ink'], PAL['accent'], PAL['stamp'], PAL['hi'], PAL['hi_ink']
def mix(a, b, p): return tuple(int(a[i] + (b[i] - a[i]) * p) for i in range(3))
PANEL = mix(BGC, INK, 0.14); PANEL2 = mix(BGC, INK, 0.28)
SPK = (34, 36, 50); SPK_HI = (70, 74, 96)
GREEN = (30, 200, 110); AMBER = (255, 170, 20)
GOOD = GREEN if sum(BGC) > 380 and BGC[1] < 200 or True else GREEN

DUR = 27.6
# sentence starts (voice time): hook 0 | chip 2.52 | party 5.19 | until-then 10.06 | say-it 12.74 | mishear 16.24 | app 20.12 | payoff 22.67 | end card 26.05
STARTS = [0, 2.52, 5.19, 10.06, 12.74, 16.24, 20.12, 22.67, 26.05]
TITLES = [(2.52, 5.19, "Listens for ONE thing"), (5.19, 10.06, "Like hearing your name"),
          (10.06, 12.74, "Until then: nothing sent"), (12.74, 16.24, "Wake word → request goes up"),
          (16.24, 20.12, "It can mishear"), (20.12, 22.67, "You can delete clips")]
# caption spans (start, end, text, key words)
SPANS = [(2.52, 5.0, "A tiny chip just listens for one sound pattern: the wake word.", {'tiny', 'chip', 'wake', 'word.'}),
         (5.19, 9.88, "Like someone at a loud party ignoring everyone until they hear their own name.", {'ignoring', 'own', 'name.'}),
         (10.06, 12.55, "Until then, nothing is stored or sent to the cloud.", {'nothing', 'stored', 'sent'}),
         (12.74, 16.07, "Say it, and your request goes up, plus a split second before it.", {'request', 'split', 'second'}),
         (16.24, 19.95, "It can mishear, though. Similar sounds sometimes wake it by accident.", {'mishear,', 'accident.'}),
         (20.12, 22.5, "That's why the app lets you review and delete clips.", {'review', 'delete'}),
         (22.67, 25.83, "So it's not recording everything. It's just waiting for its name.", {'not', 'recording', 'waiting', 'name.'}),
         (26.05, 26.94, "Follow PlainBytes.", {'PlainBytes.'})]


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
def speaker(d, cx, cy, sc, t, ring=None, ring_amt=0.0, wob=0.0):
    cx += wob
    rr(d, (cx - 70 * sc, cy - 100 * sc, cx + 70 * sc, cy + 100 * sc), 34 * sc, fill=SPK, outline=INK, w=4 * sc)
    for r_ in range(5):
        for c_ in range(5):
            ell(d, cx - 40 * sc + c_ * 20 * sc, cy - 40 * sc + r_ * 18 * sc + 20 * sc, 3.2 * sc, fill=SPK_HI)
    col = ring or (70, 74, 96)
    rr(d, (cx - 66 * sc, cy - 98 * sc, cx + 66 * sc, cy - 80 * sc), 9 * sc, fill=mix(col, SPK, 1 - clamp(ring_amt)) if ring else SPK_HI)
    return cx


def waves(d, cx, cy, t, col, n=3, spread=1.0, base=95):
    for side in (-1, 1):
        for i in range(n):
            ph = (t * 1.6 + i / n) % 1.0
            r_ = base + ph * 70 * spread
            a_ = 1 - ph
            c = mix(BGC, col, a_ * 0.9)
            for k in range(-2, 3):
                ang = math.radians(k * 14)
                x0 = cx + side * r_ * math.cos(ang); y0 = cy + r_ * math.sin(ang)
                x1 = cx + side * (r_ + 1) * math.cos(ang + 0.06); y1 = cy + (r_ + 1) * math.sin(ang + 0.06)
                ln(d, [(x0, y0 - 5), (x1, y1 + 5)], c, 6, cap=True)


def cloud(d, cx, cy, sc, fill, outline=None):
    for dx, dy, r_ in ((-46, 8, 34), (-8, -14, 44), (36, 2, 38), (0, 18, 38)):
        ell(d, cx + dx * sc, cy + dy * sc, r_ * sc, fill=fill)
    rr(d, (cx - 80 * sc, cy + 6 * sc, cx + 74 * sc, cy + 50 * sc), 22 * sc, fill=fill)


def cross(d, cx, cy, s, col, w=18):
    ln(d, [(cx - s, cy - s), (cx + s, cy + s)], col, w)
    ln(d, [(cx + s, cy - s), (cx - s, cy + s)], col, w)


def wave_line(d, x0, x1, cy, t, amp, col, w=5, freq=0.09, speed=9.0, env=None):
    pts = []
    n = 70
    for i in range(n + 1):
        x = lerp(x0, x1, i / n)
        e = env(i / n) if env else 1.0
        y = cy + math.sin(x * freq + t * speed) * amp * e * (0.6 + 0.4 * math.sin(x * 0.037 + 1.3))
        pts.append((x, y))
    ln(d, pts, col, w)


def person(d, cx, cy, sc, face=1, ear_glow=0.0, t=0.0):
    ell(d, cx, cy - 70 * sc, 44 * sc, fill=(255, 205, 150), outline=INK, w=3)
    rr(d, (cx - 54 * sc, cy - 20 * sc, cx + 54 * sc, cy + 120 * sc), 30 * sc, fill=PANEL2, outline=INK, w=3)
    ell(d, cx + face * 44 * sc, cy - 68 * sc, 11 * sc, fill=mix((255, 205, 150), KEY, ear_glow))
    if ear_glow > 0.1:
        for k in range(3):
            r_ = (14 + k * 14 + (t * 40) % 14) * sc
            ln(d, [(cx + face * (44 + r_) * 1, cy - 68 * sc - 6), (cx + face * (44 + r_) * 1, cy - 68 * sc + 6)], KEY, 4 * sc)
    ell(d, cx - face * 14 * sc, cy - 74 * sc, 4.5 * sc, fill=INK)
    ln(d, [(cx - face * 22 * sc, cy - 52 * sc), (cx - face * 4 * sc, cy - 52 * sc)], INK, 4)


def bubble(d, box, tail, fill=None):
    fill = fill or PANEL
    rr(d, box, 22, fill=fill, outline=INK, w=3)
    x0, y0, x1, y1 = box
    bx = clamp(tail[0], x0 + 30, x1 - 30)
    poly(d, [(bx - 14, y1 - 2), (bx + 14, y1 - 2), tail], fill)


def chip(d, cx, cy, s, col):
    for i in (-1, 0, 1):
        ln(d, [(cx + i * 0.5 * s, cy - 0.62 * s), (cx + i * 0.5 * s, cy - 0.46 * s)], INK, 0.07 * s)
        ln(d, [(cx + i * 0.5 * s, cy + 0.46 * s), (cx + i * 0.5 * s, cy + 0.62 * s)], INK, 0.07 * s)
        ln(d, [(cx - 0.62 * s, cy + i * 0.5 * s), (cx - 0.46 * s, cy + i * 0.5 * s)], INK, 0.07 * s)
        ln(d, [(cx + 0.46 * s, cy + i * 0.5 * s), (cx + 0.62 * s, cy + i * 0.5 * s)], INK, 0.07 * s)
    rr(d, (cx - 0.46 * s, cy - 0.46 * s, cx + 0.46 * s, cy + 0.46 * s), 0.12 * s, fill=SPK, outline=col, w=0.07 * s)


# ---------- scenes ----------
def scene1(img, d, t, tl):
    hook.draw_hook(img, d, tl, "Your smart speaker isn't recording everything.", ["isn't"], PAL, S, W, H)
    wob = math.sin(tl * 38) * 5 * max(0, 1 - tl / 0.5)
    pul = 0.5 + 0.5 * math.sin(tl * 6)
    cx = 360
    waves(d, cx, 722, tl, KEY if sum(BGC) < 300 else INK, spread=0.9, base=100)
    speaker(d, cx, 722, 1.0, tl, ring=AMBER, ring_amt=0.5 + 0.5 * pul, wob=wob)
    # REC badge, struck through at 1.2s
    bx, by = 560, 640
    rr(d, (bx - 62, by - 24, bx + 62, by + 24), 14, fill=SPK, outline=INK, w=3)
    on = (int(tl * 3) % 2 == 0) or tl > 1.2
    ell(d, bx - 34, by, 10, fill=(255, 40, 50) if on else mix(SPK, (255, 40, 50), 0.3))
    tx(d, bx + 10, by + 1, "REC", 26, (255, 255, 255))
    if tl > 1.2:
        p = eob((tl - 1.2) / 0.3)
        ln(d, [(bx - 70 * p, by + 26 * p), (bx + 70 * p, by - 26 * p)], KEY, 9)


def scene2(img, d, t, tl):
    speaker(d, 360, 560, 1.7, t, ring=None, wob=0)
    # cut-away chip overlay
    p = eob((tl - 0.1) / 0.4)
    if p > 0:
        rr(d, (360 - 150 * p, 520 - 110 * p, 360 + 150 * p, 520 + 110 * p), 26 * p, fill=BGC, outline=INK, w=4)
        chip(d, 360, 510, 130 * p, ACC if sum(ACC) > 150 else KEY)
        if p > 0.9:
            tx(d, 360, 510, "WAKE", 22, INK)
            tx(d, 360, 534, "WORD", 22, INK)
    if tl > 0.5:
        env = lambda u: clamp(u * 3) * (1 if u < 0.99 else 0)
        wave_line(d, 40, 190, 800, t, 40, INK, 6, env=lambda u: 1)
        ln(d, [(200, 800), (265, 800)], PANEL2, 4)
    if tl > 1.4:
        q = eob((tl - 1.4) / 0.35)
        rr(d, (200 - 10 * q, 750, 520 + 10 * q, 750 + 100 * q), 24, fill=PANEL, outline=KEY, w=4)
        if q > 0.8:
            tx(d, 360, 800, "1 pattern only", 40, INK)


def scene3(img, d, t, tl):
    person(d, 545, 560, 1.15, face=-1, ear_glow=eo3((tl - 3.0) / 0.3) if tl > 3.0 else 0, t=t)
    blahs = [("blah blah", 150, 330), ("so anyway…", 250, 450), ("lol", 110, 570), ("blah", 270, 690)]
    for i, (s, x, y) in enumerate(blahs):
        q = eob((tl - i * 0.35) / 0.35)
        if q <= 0: continue
        drift = (math.sin(t * 2 + i) * 5)
        w_ = tw(s, 30) + 44
        gray = tl > 3.0
        fillc = mix(PANEL, BGC, 0.6) if gray else PANEL
        rr(d, (x - w_ / 2 * q, y - 30 * q + drift, x + w_ / 2 * q, y + 30 * q + drift), 22 * q, fill=fillc, outline=mix(INK, BGC, 0.5 if gray else 0), w=3)
        if q > 0.7: tx(d, x, y + drift, s, 30, mix(INK, BGC, 0.6 if gray else 0))
    if 1.9 < tl < 3.0:
        tx(d, 545, 395 + math.sin(t * 5) * 4, "…", 60, INK)
    if tl > 3.0:
        q = eob((tl - 3.0) / 0.35)
        wob = math.sin(t * 24) * 3 * max(0, 1 - (tl - 3.0) / 0.5)
        bw = 230 * q
        rr(d, (330 - bw / 2 + wob, 410 - 48 * q, 330 + bw / 2 + wob, 410 + 48 * q), 28 * q, fill=KEY, outline=INK, w=4)
        if q > 0.7: tx(d, 330 + wob, 410, "Hey, Sam!", 40, (255, 255, 255) if sum(KEY) < 600 else INK)
        poly(d, [(430 + wob, 440), (470 + wob, 440), (505, 490)], KEY)


def scene4(img, d, t, tl):
    speaker(d, 150, 520, 1.1, t, wob=0)
    # audio dots flowing right and dying at the gate
    for i in range(10):
        ph = ((t * 0.7 + i / 10) % 1.0)
        x = lerp(240, 395, ph); y = 520 + math.sin(i * 2.1 + t * 6) * 30
        r_ = 9 * (1 - ph)
        ell(d, x, y, max(1, r_), fill=INK)
    ln(d, [(405, 430), (405, 610)], KEY, 8)
    cl = eo3(tl / 0.4)
    cloud(d, 560, 520, 1.1 * cl, PANEL)
    if tl > 1.3:
        q = eob((tl - 1.3) / 0.35)
        cross(d, 560, 520, 70 * q, KEY, 20)
    if tl > 0.8:
        q = eob((tl - 0.8) / 0.3)
        tx(d, 405, 665, "stays here", 36 * q, INK)


def scene5(img, d, t, tl):
    pulse = 0.5 + 0.5 * math.sin(tl * 9)
    speaker(d, 170, 560, 1.1, t, ring=GREEN, ring_amt=0.6 + 0.4 * pulse)
    if tl < 1.2:
        q = eob(tl / 0.3)
        bubble(d, (60, 300, 310, 372), (150, 440))
        if q > 0.6: tx(d, 185, 336, "wake word!", 34, INK)
    # waveform strip with 'split second before' band
    stripy = 770
    rr(d, (40, stripy - 46, 680, stripy + 46), 18, fill=PANEL)
    xm = 470
    if tl > 0.6:
        wave_line(d, 60, 660, stripy, t, 26, mix(INK, BGC, 0.55), 5, freq=0.12, speed=8)
    if tl > 1.9:
        q = eob((tl - 1.9) / 0.4)
        rr(d, (xm - 120 * q, stripy - 46, xm, stripy + 46), 12, fill=mix(PANEL, GREEN, 0.5))
        wave_line(d, xm - 120 * q, xm + 190, stripy, t, 26, INK, 6, freq=0.12, speed=8)
        ln(d, [(xm, stripy - 60), (xm, stripy + 60)], KEY, 6)
        if q > 0.8:
            tx(d, xm - 60, stripy + 78, "split second", 28, INK)
    # packet flies up to the cloud
    cloud(d, 540, 400, 1.0, PANEL, None)
    if tl > 0.7:
        ph = clamp((tl - 0.7) / 1.0)
        px = lerp(260, 520, eio(ph)); py = lerp(540, 410, eio(ph)) - math.sin(ph * math.pi) * 60
        rr(d, (px - 24, py - 18, px + 24, py + 18), 8, fill=GREEN, outline=INK, w=3)
        tx(d, px, py, "♪", 26, (255, 255, 255))
    if tl > 1.7:
        tx(d, 540, 400, "✓", 60 * eob((tl - 1.7) / 0.3), GREEN)


def scene6(img, d, t, tl):
    on = tl > 2.0
    speaker(d, 360, 540, 1.1, t, ring=AMBER if on else None, ring_amt=0.5 + 0.5 * (0.5 + 0.5 * math.sin(tl * 12)) if on else 0)
    # two near-identical waveforms
    q1 = eob(tl / 0.35)
    rr(d, (40, 290, 330, 360), 18 * q1, fill=PANEL, outline=INK, w=3)
    wave_line(d, 60, 310, 325, 0.4, 20, INK, 5, freq=0.11, speed=0)
    tx(d, 185, 270, "wake word", 28, INK)
    if tl > 0.9:
        q2 = eob((tl - 0.9) / 0.35)
        rr(d, (390, 290, 680, 360), 18 * q2, fill=PANEL, outline=KEY, w=3)
        wave_line(d, 410, 660, 325, 0.55, 20, KEY, 5, freq=0.11, speed=0)
        tx(d, 535, 270, "similar sound", 28, INK)
    if tl > 1.7:
        q = eob((tl - 1.7) / 0.3)
        tx(d, 360, 330, "≈", 76 * q, INK)
    if on:
        q = eob((tl - 2.0) / 0.35)
        wob = math.sin(tl * 26) * 4 * max(0, 1 - (tl - 2.0) / 0.6)
        tx(d, 360 + wob, 770, "oops!", 70 * q, KEY, stroke=0)


def scene7(img, d, t, tl):
    x0, y0, x1, y1 = 150, 250, 570, 790
    rr(d, (x0, y0, x1, y1), 44, fill=SPK, outline=INK, w=5)
    rr(d, (x0 + 14, y0 + 14, x1 - 14, y1 - 14), 32, fill=BGC)
    tx(d, 360, y0 + 62, "Voice history", 34, INK)
    rows = ["Today 8:02", "Today 7:15", "Mon 21:40"]
    for i, s in enumerate(rows):
        dismissed = (i == 0 and tl > 1.0) or (i == 1 and tl > 1.7)
        slide = 0.0
        if dismissed:
            slide = eio((tl - (1.0 if i == 0 else 1.7)) / 0.35)
        if slide >= 1: continue
        yy = y0 + 150 + i * 120
        xo = slide * 420
        rr(d, (x0 + 34 + xo, yy - 42, x1 - 34 + xo, yy + 42), 18, fill=PANEL, outline=INK, w=3)
        tx(d, x0 + 56 + xo, yy - 12, s, 26, INK, anchor='lm')
        wave_line(d, x0 + 56 + xo, x0 + 200 + xo, yy + 18, 0.3, 9, mix(INK, BGC, 0.4), 4, freq=0.2, speed=0)
        rr(d, (x1 - 100 + xo, yy - 26, x1 - 50 + xo, yy + 26), 12, fill=KEY)
        tx(d, x1 - 75 + xo, yy, "🗑" if False else "✕", 30, (255, 255, 255))


def scene8(img, d, t, tl):
    breathe = 0.5 + 0.5 * math.sin(tl * 3)
    speaker(d, 360, 600, 1.45, t, ring=ACC if sum(ACC) > 150 else KEY, ring_amt=0.25 + 0.5 * breathe)
    # struck-through REC badge from the hook
    bx, by = 360, 330
    rr(d, (bx - 130, by - 40, bx + 130, by + 40), 20, fill=SPK, outline=INK, w=3)
    ell(d, bx - 85, by, 13, fill=(255, 40, 50))
    tx(d, bx + 20, by + 1, "REC", 44, (255, 255, 255))
    q = eob(tl / 0.4)
    ln(d, [(bx - 140 * q, by + 44 * q), (bx + 140 * q, by - 44 * q)], KEY, 12)
    if tl > 1.7:
        p = eob((tl - 1.7) / 0.4)
        dots = int((tl - 1.7) * 3) % 4
        bubble(d, (170, 770, 550, 842), (330, 880))
        tx(d, 360, 806, "waiting" + "." * dots, 40 * p, INK)


def endcard(img, d, t, tl):
    p = eob(tl / 0.35)
    d.rectangle((0, 0, W * S, H * S), fill=BGC)
    chip(d, 200, 560, 100 * p, KEY)
    tx(d, 200, 562, "P", 62 * p, KEY)
    tx(d, 280, 560, "PlainBytes", 62 * p, INK, anchor='lm')
    tx(d, 360, 690, "tech explained simply", 32 * p, mix(INK, BGC, 0.25))


SCENES = [(0, 2.52, scene1), (2.52, 5.19, scene2), (5.19, 10.06, scene3), (10.06, 12.74, scene4),
          (12.74, 16.24, scene5), (16.24, 20.12, scene6), (20.12, 22.67, scene7), (22.67, 26.05, scene8)]


def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BGC)
    d = ImageDraw.Draw(img)
    if t >= 26.05:
        endcard(img, d, t, t - 26.05)
    else:
        for a, b, fn in SCENES:
            if a <= t < b:
                fn(img, d, t, t - a)
                break
        d = ImageDraw.Draw(img)
        if t >= 2.5:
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

#!/usr/bin/env python3
"""PlainBytes Short: Myth - deleting a file doesn't erase it. 720x1280, 30fps. Real-time scene timing."""
import math, os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageChops
import template_chatgpt_video as T
import hook
from template_chatgpt_video import rr, ell, ln, poly, tx, tw, wrap, glow, eob, eo3, eio, clamp, lerp, prog

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'delete'
PAL = hook.pick_palette(SLUG)
BGC, INK, ACC, KEY, HI, HII = PAL['bg'], PAL['ink'], PAL['accent'], PAL['stamp'], PAL['hi'], PAL['hi_ink']
def mix(a, b, p): return tuple(int(a[i] + (b[i] - a[i]) * p) for i in range(3))
PANEL = mix(BGC, INK, 0.14); PANEL2 = mix(BGC, INK, 0.28)
SPK = (34, 36, 50); SPK_HI = (70, 74, 96)
GREEN = (30, 200, 110); AMBER = (255, 170, 20)
GOOD = GREEN if sum(BGC) > 380 and BGC[1] < 200 or True else GREEN

DUR = 28.4
STARTS = [0, 1.98, 4.33, 7.42, 9.02, 13.37, 16.28, 19.46, 23.11, 26.505]
TITLES = [(1.98, 4.33, "Delete = forget the spot"), (4.33, 7.42, "Toss the catalog card"), (7.42, 9.02, "Book still on the shelf"),
          (9.02, 12.0, "Marked free, not wiped"), (12.0, 13.37, "Overwritten = gone"), (13.37, 16.28, "Recovery tools find it"),
          (16.28, 19.46, "SSDs: it varies"), (19.46, 23.11, "Real privacy"), (23.11, 26.505, "Forgot the address")]
SPANS = [(1.98, 4.03, "Your computer just forgets where it put it.", {'forgets'}),
         (4.33, 7.12, "Picture a library that throws away the catalog card.", {'catalog', 'card.'}),
         (7.42, 8.72, "The book is still on the shelf.", {'still', 'shelf.'}),
         (9.02, 13.07, "The space is marked free, but your data stays until something new overwrites it.", {'free,', 'stays', 'overwrites'}),
         (13.37, 15.98, "Until then, recovery tools can often bring it back.", {'recovery', 'back.'}),
         (16.28, 19.16, "Newer SSDs may clean up sooner, but that varies.", {'SSDs', 'sooner,', 'varies.'}),
         (19.46, 22.81, "For private files, use encryption or a proper secure erase.", {'encryption', 'secure', 'erase.'}),
         (23.11, 24.95, "So delete only forgets the address.", {'forgets', 'address.'}),
         (25.1, 26.2, "It doesn't erase it.", {"doesn't", 'erase'}),
         (26.505, 27.45, "Follow PlainBytes.", {'PlainBytes.'})]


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
GREEN = (60, 220, 130); AMBER = (255, 170, 20)
DARKP = (14, 22, 70)

def file_icon(d, cx, cy, sc=1.0, col=None, label="", alpha_mix=0.0, lines=True):
    col = col or INK
    col = mix(col, BGC, alpha_mix)
    x0, y0, x1, y1 = cx - 46 * sc, cy - 60 * sc, cx + 46 * sc, cy + 60 * sc
    rr(d, (x0, y0, x1, y1), 8 * sc, fill=col)
    poly(d, [(x1 - 22 * sc, y0), (x1, y0 + 22 * sc), (x1 - 22 * sc, y0 + 22 * sc)], mix(col, BGC, 0.45))
    if lines:
        for i in range(4):
            ln(d, [(x0 + 12 * sc, y0 + (38 + i * 15) * sc), (x1 - (12 + (i % 2) * 14) * sc, y0 + (38 + i * 15) * sc)], mix(BGC, col, 0.35), 5 * sc)
    if label: tx(d, cx, y1 + 22 * sc, label, 24 * sc, INK)

def trash(d, cx, cy, sc=1.0, open_=0.0, col=None):
    col = col or ACC
    rr(d, (cx - 52 * sc, cy - 40 * sc, cx + 52 * sc, cy + 70 * sc), 10 * sc, fill=col)
    for k in (-24, 0, 24):
        ln(d, [(cx + k * sc, cy - 22 * sc), (cx + k * sc * 0.9, cy + 52 * sc)], mix(col, BGC, 0.5), 6 * sc)
    lift = 22 * sc * open_
    rr(d, (cx - 62 * sc, cy - 62 * sc - lift, cx + 62 * sc, cy - 44 * sc - lift), 8 * sc, fill=col)
    rr(d, (cx - 18 * sc, cy - 76 * sc - lift, cx + 18 * sc, cy - 62 * sc - lift), 6 * sc, fill=col)

def block(d, x, y, s, state, t=0.0, label=""):
    """state: 0 empty, 1 data, 2 freed (dashed, data faded), 3 new data"""
    if state == 1:
        rr(d, (x, y, x + s, y + s), 8, fill=ACC)
        for i in range(2): ln(d, [(x + 10, y + 16 + i * 16), (x + s - 12 - 8 * i, y + 16 + i * 16)], mix(ACC, BGC, 0.55), 4)
    elif state == 2:
        rr(d, (x, y, x + s, y + s), 8, fill=mix(BGC, ACC, 0.30), outline=ACC, w=3)
        for i in range(2): ln(d, [(x + 10, y + 16 + i * 16), (x + s - 12 - 8 * i, y + 16 + i * 16)], mix(BGC, ACC, 0.55), 4)
    elif state == 3:
        rr(d, (x, y, x + s, y + s), 8, fill=KEY)
        for i in range(2): ln(d, [(x + 10, y + 16 + i * 16), (x + s - 12 - 8 * i, y + 16 + i * 16)], (255, 255, 255), 4)
    else:
        rr(d, (x, y, x + s, y + s), 8, fill=mix(BGC, INK, 0.10), outline=mix(BGC, INK, 0.3), w=2)

def pill(d, cx, cy, s, size, fill, ink=(255, 255, 255), q=1.0):
    w_ = (tw(s, size) + 36) * q / 2
    rr(d, (cx - w_, cy - size * 0.85 * q, cx + w_, cy + size * 0.85 * q), 16, fill=fill)
    if q > 0.8: tx(d, cx, cy, s, size, ink)

def cardicon(d, cx, cy, sc=1.0, angle=0.0):
    rr(d, (cx - 80 * sc, cy - 50 * sc, cx + 80 * sc, cy + 50 * sc), 8 * sc, fill=(255, 250, 235))
    ln(d, [(cx - 60 * sc, cy - 20 * sc), (cx + 40 * sc, cy - 20 * sc)], (90, 90, 110), 5 * sc)
    ln(d, [(cx - 60 * sc, cy + 2 * sc), (cx + 60 * sc, cy + 2 * sc)], (150, 150, 170), 4 * sc)
    ln(d, [(cx - 60 * sc, cy + 22 * sc), (cx + 20 * sc, cy + 22 * sc)], (150, 150, 170), 4 * sc)

def magnifier(d, cx, cy, sc=1.0):
    ell(d, cx, cy, 44 * sc, outline=INK, w=8 * sc)
    ell(d, cx, cy, 40 * sc, fill=mix(BGC, INK, 0.18))
    ln(d, [(cx + 30 * sc, cy + 30 * sc), (cx + 68 * sc, cy + 68 * sc)], INK, 12 * sc)

def check(d, cx, cy, s, col):
    ln(d, [(cx - s, cy), (cx - s * 0.3, cy + s * 0.7), (cx + s, cy - s * 0.7)], col, s * 0.45)


# ---------- scenes ----------
def scene1(img, d, t, tl):
    hook.draw_hook(img, d, tl, "Deleting a file doesn't erase it.", ["doesn't"], PAL, S, W, H)
    # file slides into the bin; a ghost copy pops back out. Motion from frame 0.
    p = eio(tl / 1.0)
    open_ = clamp(1 - abs(tl - 0.8) / 0.5)
    trash(d, 510, 730, 1.6, open_ * 1.0)
    wob = math.sin(tl * 30) * 4 * (1 - p)
    fx = 190 + 320 * p + wob; fy = 700 + 30 * p - 90 * math.sin(p * math.pi)
    if tl < 1.05:
        file_icon(d, fx, fy, 1.5 - 0.8 * p)
    # ghost file hovers over the bin, still there
    if tl > 1.05:
        q = eob((tl - 1.05) / 0.4)
        gy = 650 - 10 * math.sin(tl * 6)
        file_icon(d, 230, 710, 1.4 * q, alpha_mix=0.0)
        tx(d, 230, 830, "still on the disk", 30, ACC)
        ln(d, [(300, 730), (420, 735)], mix(BGC, INK, 0.35), 5)


def scene2(img, d, t, tl):
    # index entry pointing to a block; entry gets crossed out, block stays
    rr(d, (90, 260, 630, 400), 18, fill=PANEL, outline=INK, w=3)
    tx(d, 360, 288, "FILE INDEX", 24, mix(INK, BGC, 0.3))
    q = eob(tl / 0.35)
    tx(d, 230, 345, "report.docx", 34, INK)
    ln(d, [(340, 345), (430, 345)], ACC, 6)
    poly(d, [(440, 345), (418, 330), (418, 360)], ACC)
    tx(d, 520, 345, "spot 7", 34, ACC)
    # blocks row
    x0 = 90
    for i in range(8):
        st = 1 if i in (6, 7) else 0
        if i == 6: st = 1
        block(d, x0 + i * 68, 560, 58, st if i != 7 else 0)
    tx(d, 90 + 6 * 68 + 29, 640, "spot 7", 24, ACC)
    # delete: strike the index entry after 0.8s
    if tl > 0.8:
        k = eo3((tl - 0.8) / 0.3)
        ln(d, [(150, 345), (150 + 440 * k, 345)], KEY, 10)
        if tl > 1.3:
            q2 = eob((tl - 1.3) / 0.35)
            pill(d, 360, 480, "entry gone", 28, KEY, q=q2)
    if tl > 1.55:
        q3 = eob((tl - 1.55) / 0.35)
        pill(d, 360, 720, "data still there", 30, GREEN, ink=(10, 25, 40), q=q3)


def scene3(img, d, t, tl):
    cy = 450 + 230 * eio(clamp((tl - 0.5) / 1.1)) ** 1.5
    cardicon(d, 360 + 40 * math.sin(tl * 3) * (1 - clamp((tl - 0.5) / 1.1)), cy if tl > 0.5 else 450, 1.0)
    if tl <= 0.5: pass
    trash(d, 360, 760, 1.2, clamp(1 - abs(tl - 1.5) / 0.6))
    # big X over card label
    tx(d, 360, 330, "CATALOG CARD", 34, INK)
    if tl > 1.9:
        q = eob((tl - 1.9) / 0.35)
        pill(d, 360, 590, "card is gone", 30, KEY, q=q)


def scene4(img, d, t, tl):
    # shelf with books, one highlighted, still there
    cols = [(255, 120, 90), (120, 200, 255), (255, 230, 120), (160, 255, 190), (230, 140, 255), (255, 170, 60), (140, 160, 255)]
    for row, y in enumerate((470, 700)):
        rr(d, (80, y, 640, y + 14), 5, fill=mix(BGC, INK, 0.45))
        for i, c in enumerate(cols):
            h = 130 + (i * 37 + row * 23) % 50
            x = 100 + i * 76
            hl = (row == 0 and i == 3)
            pulse = 1 + 0.06 * math.sin(tl * 12) if hl else 1
            rr(d, (x, y - h * pulse, x + 58, y), 6, fill=c, outline=INK if hl else None, w=5 if hl else 0)
    if tl > 0.35:
        q = eob((tl - 0.35) / 0.3)
        pill(d, 360, 800, "still there", 34, GREEN, ink=(10, 25, 40), q=q)
        ln(d, [(360, 770), (100 + 3 * 76 + 29, 470 - 160)], mix(INK, BGC, 0.2), 4)


def scene5(img, d, t, tl):
    cols, rows, s, gap = 6, 4, 76, 12
    x0 = (720 - (cols * s + (cols - 1) * gap)) / 2; y0 = 270
    freed = {(1, 1), (2, 1), (3, 1), (1, 2), (2, 2)}
    over = {(2, 1): 2.9, (1, 2): 3.5}   # overwritten at these tl times
    for r in range(rows):
        for c in range(cols):
            st = 1
            if (c, r) in freed and tl > 0.8:
                st = 2
            if (c, r) in over and tl > over[(c, r)]:
                st = 3
            bx = x0 + c * (s + gap); by = y0 + r * (s + gap)
            if st == 3 and tl - over[(c, r)] < 0.3:
                pop = eob((tl - over[(c, r)]) / 0.3)
                block(d, bx + s * (1 - pop) / 2, by + s * (1 - pop) / 2, s * pop, 3)
            else:
                block(d, bx, by, s, st)
    if tl > 0.9:
        q = eob((tl - 0.9) / 0.35)
        pill(d, 360, 660, "marked FREE", 32, ACC, ink=(17, 17, 17), q=q)
    if 0.9 < tl < 2.8:
        tx(d, 360, 730, "data is still inside", 28, mix(INK, BGC, 0.1))
    if tl > 2.9:
        q = eob((tl - 2.9) / 0.35)
        pill(d, 360, 730, "new data overwrites", 28, KEY, q=q)


def scene6(img, d, t, tl):
    cols, rows, s, gap = 6, 3, 76, 12
    x0 = (720 - (cols * s + (cols - 1) * gap)) / 2; y0 = 300
    sweep = clamp(tl / 1.8) * (cols * (s + gap))
    for r in range(rows):
        for c in range(cols):
            bx = x0 + c * (s + gap); by = y0 + r * (s + gap)
            found = (bx + s / 2 - x0) < sweep
            st = 2
            block(d, bx, by, s, st)
            if found:
                rr(d, (bx, by, bx + s, by + s), 8, outline=GREEN, w=5)
    mx = x0 + sweep; 
    magnifier(d, mx, y0 + 120 + 10 * math.sin(tl * 6), 1.1)
    if tl > 1.9:
        q = eob((tl - 1.9) / 0.35)
        pill(d, 360, 680, "RECOVERED", 38, GREEN, ink=(10, 25, 40), q=q)
        file_icon(d, 360, 790, 0.55 * q)


def scene7(img, d, t, tl):
    # SSD chip + TRIM + clock saying "varies"
    rr(d, (130, 330, 400, 520), 18, fill=DARKP, outline=INK, w=4)
    for i in range(7):
        ln(d, [(150 + i * 36, 520), (150 + i * 36, 548)], INK, 6)
    tx(d, 265, 395, "SSD", 56, INK)
    ln(d, [(160, 450), (370, 450)], mix(BGC, INK, 0.35), 5)
    # TRIM sweep
    sw = clamp((tl - 0.4) / 1.0)
    if tl > 0.4:
        rr(d, (140, 440, 140 + 250 * sw, 464), 8, fill=GREEN)
        pill(d, 265, 590, "TRIM cleans up", 28, GREEN, ink=(10, 25, 40), q=eob((tl - 0.6) / 0.3))
    # clock
    ell(d, 540, 430, 80, outline=INK, w=8); ell(d, 540, 430, 74, fill=mix(BGC, INK, 0.12))
    a_ = tl * 3.0
    ln(d, [(540, 430), (540 + 52 * math.sin(a_), 430 - 52 * math.cos(a_))], ACC, 8)
    ln(d, [(540, 430), (540 + 34 * math.sin(a_ / 8), 430 - 34 * math.cos(a_ / 8))], INK, 8)
    tx(d, 540, 550, "when? varies", 28, ACC)
    if tl > 1.7:
        q = eob((tl - 1.7) / 0.35)
        pill(d, 360, 720, "don't count on it", 32, KEY, q=q)


def scene8(img, d, t, tl):
    # file -> scrambled + lock; secure erase option
    p = clamp(tl / 0.9)
    file_icon(d, 210, 470, 1.15, lines=False)
    scr = "x9#k@Q!7"
    for i in range(4):
        y = 430 + i * 17
        if tl > 0.9:
            tx(d, 210, y + 8, scr[(i * 2):(i * 2) + 6], 18, mix(BGC, INK, 0.2))
        else:
            ln(d, [(170, y), (250 - (i % 2) * 14, y)], mix(BGC, INK, 0.45), 5)
    # lock
    if tl > 0.6:
        q = eob((tl - 0.6) / 0.35)
        lx, ly = 255, 540
        rr(d, (lx - 38 * q, ly - 28 * q, lx + 38 * q, ly + 34 * q), 8, fill=ACC)
        ln(d, [(lx - 20 * q, ly - 28 * q), (lx - 20 * q, ly - 54 * q), (lx + 20 * q, ly - 54 * q), (lx + 20 * q, ly - 28 * q)], ACC, 8)
    pill(d, 210, 650, "Encrypt it", 32, GREEN, ink=(10, 25, 40), q=eob((tl - 0.7) / 0.3))
    # secure erase: file overwritten by dots
    if tl > 1.6:
        q = eob((tl - 1.6) / 0.35)
        file_icon(d, 510, 470, 1.15 * q, alpha_mix=0.0, lines=False)
        for i in range(6):
            for j in range(4):
                if (i * 3 + j * 5) % 7 < clamp((tl - 1.9) / 1.2) * 8:
                    ell(d, 470 + i * 16, 440 + j * 22, 5, fill=BGC)
        pill(d, 510, 650, "Secure erase", 32, ACC, ink=(17, 17, 17), q=eob((tl - 1.8) / 0.3))


def scene9(img, d, t, tl):
    # callback: DELETE = forget the address, not ERASE
    q = eob(tl / 0.35)
    pill(d, 190, 380, "DELETE", 46, ACC, ink=(17, 17, 17), q=q)
    pill(d, 530, 380, "ERASE", 46, KEY, q=q)
    if tl > 0.5:
        k = eob((tl - 0.5) / 0.35)
        tx(d, 360, 380, "≠", 86 * k, INK)
    # address forgotten
    if tl > 1.2:
        rr(d, (130, 520, 590, 620), 18, fill=PANEL, outline=INK, w=3)
        tx(d, 280, 570, "address: spot 7", 30, INK)
        kk = eo3((tl - 1.6) / 0.35)
        ln(d, [(150, 570), (150 + 420 * kk, 570)], KEY, 9)
    if tl > 2.0:
        q2 = eob((tl - 2.0) / 0.35)
        file_icon(d, 360, 740, 0.7 * q2)
        tx(d, 360, 810, "still there", 28, GREEN)


def endcard(img, d, t, tl):
    p = eob(tl / 0.35)
    d.rectangle((0, 0, W * S, H * S), fill=BGC)
    rr(d, (200 - 50 * p, 560 - 50 * p, 200 + 50 * p, 560 + 50 * p), 12 * p, fill=(30, 34, 54), outline=KEY, w=6)
    tx(d, 200, 562, "P", 62 * p, KEY)
    tx(d, 280, 560, "PlainBytes", 62 * p, INK, anchor='lm')
    tx(d, 360, 690, "tech explained simply", 32 * p, mix(INK, BGC, 0.25))


SCENES = [(0, 1.98, scene1), (1.98, 4.33, scene2), (4.33, 7.42, scene3), (7.42, 9.02, scene4),
          (9.02, 13.37, scene5), (13.37, 16.28, scene6), (16.28, 19.46, scene7), (19.46, 23.11, scene8),
          (23.11, 26.505, scene9)]


def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BGC)
    d = ImageDraw.Draw(img)
    if t >= 26.505:
        endcard(img, d, t, t - 26.505)
        if t < 27.45:
            draw_caption(d, t)
    else:
        for a, b, fn in SCENES:
            if a <= t < b:
                fn(img, d, t, t - a)
                break
        d = ImageDraw.Draw(img)
        if t >= 1.98:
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

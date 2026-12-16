#!/usr/bin/env python3
"""PlainBytes Short: myth - closing your apps saves battery. 720x1280, 30fps. Hook card via hook.py, palette via pick_palette."""
import math, os, sys, re, json, subprocess
from PIL import Image, ImageDraw
import hook
import template_chatgpt_video as T
from template_chatgpt_video import S, W, H, FPS, rr, ell, ln, poly, tx, tw, F, clamp, lerp, eo3, eio, eob

SLUG = 'closeapps'
PAL = hook.pick_palette(SLUG)
INK, BGC, ACC, HI = PAL['ink'], PAL['bg'], PAL['accent'], PAL['hi']
GREEN = (0, 170, 110); WHITE = (255, 255, 255); PANEL = (226, 229, 238); ICE = (170, 220, 255)
TINT = tuple(int(BGC[i] * 0.9 + ACC[i] * 0.1) for i in range(3))
VO = json.load(open('voiceover_closeapps.wav.json'))
ST, EN, LINES = VO['starts'], VO['ends'], VO['lines']
DUR = 27.6
HOOK_TEXT = "Closing your apps doesn't save battery"
BOUNDS = [0, ST[1], ST[2], ST[3], ST[4], ST[5], ST[6], ST[7], ST[8], DUR + 1]
TITLES = [None, "Frozen, not running", "Swiping costs energy", "Pause vs restart", "Cold start = CPU work",
          "Android's app freezer", "The real drains", "Just don't", None]
KEY = {"freezes", "worse", "pausing", "restarting", "hard", "freezer", "drains", "bright", "don't", "refreshing"}

# ---- captions: 1-3 word chunks in real voiceover time ----
CAPS = []
for li, line in enumerate(LINES):
    if li in (0, 8): continue
    ws = line.split(); chunks = []
    i = 0
    while i < len(ws):
        n = 3 if len(ws) - i != 4 else 2
        chunks.append(ws[i:i + n]); i += n
    tot = sum(len(' '.join(c)) for c in chunks); t = ST[li]
    for c in chunks:
        dd = (EN[li] - ST[li]) * len(' '.join(c)) / tot
        CAPS.append((t, t + dd, c)); t += dd

def draw_caption(d, t):
    for a, b, ws in CAPS:
        if a <= t < b:
            off = 12 * (1 - eo3((t - a) / 0.12))
            sz = 46; sp = 15; total = sum(tw(w, sz * (1.08 if w.strip('.,').lower() in KEY else 1)) for w in ws) + sp * (len(ws) - 1)
            x = 360 - total / 2; y = 905 + off
            for w in ws:
                key = w.strip('.,').lower() in KEY
                tx(d, x, y, w, sz * (1.08 if key else 1), HI if key else INK, anchor='lm', stroke=8, sf=BGC)
                x += tw(w, sz * (1.08 if key else 1)) + sp
            return

def draw_title(d, t, idx):
    s = TITLES[idx]
    if not s: return
    tl = t - BOUNDS[idx]; p = eob(tl / 0.35)
    tx(d, 360, 118, s, 52 * (0.85 + 0.15 * p), INK, stroke=6, sf=BGC)
    bw = 150 * eo3(tl / 0.5)
    rr(d, (360 - bw / 2, 158, 360 + bw / 2, 166), 4, fill=HI)

# ---- props ----
APPC = [(255, 90, 90), (60, 160, 255), (80, 200, 120), (255, 180, 40), (170, 110, 255)]
def card(d, cx, cy, w, h, col, frozen=False, a=1.0):
    if w < 60 or h < 60: return
    rr(d, (cx - w / 2 + 5, cy - h / 2 + 7, cx + w / 2 + 5, cy + h / 2 + 7), 16, fill=(190, 194, 206))
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 16, fill=ICE if frozen else WHITE, outline=INK, w=3)
    rr(d, (cx - w / 2 + 12, cy - h / 2 + 12, cx + w / 2 - 12, cy - h / 2 + 12 + h * 0.22), 8, fill=col)
    for k in range(3):
        rr(d, (cx - w / 2 + 12, cy - h * 0.1 + k * h * 0.17, cx + w / 2 - 12 - (k == 2) * w * 0.3, cy - h * 0.1 + k * h * 0.17 + h * 0.08), 4, fill=(215, 218, 228))

def snow(d, cx, cy, r, col=ACC):
    for k in range(3):
        a = math.radians(k * 60 + 15)
        ln(d, [(cx - r * math.cos(a), cy - r * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))], col, max(3, r * 0.22))

def pop_tag(d, cx, cy, s, size, col, p, ink=WHITE):
    if p <= 0: return
    p = eob(p); w = tw(s, size * p) + 44 * p
    rr(d, (cx - w / 2, cy - 30 * p, cx + w / 2, cy + 30 * p), 30 * p, fill=col)
    tx(d, cx, cy, s, size * p, ink)

def battery(d, cx, cy, level, col, w=300, h=110):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 18, outline=INK, w=6, fill=WHITE)
    rr(d, (cx + w / 2, cy - h * 0.2, cx + w / 2 + 16, cy + h * 0.2), 5, fill=INK)
    if level > 0.01:
        rr(d, (cx - w / 2 + 10, cy - h / 2 + 10, cx - w / 2 + 10 + (w - 20) * level, cy + h / 2 - 10), 10, fill=col)

def cpu(d, cx, cy, s, col, glow_=0.0):
    for i in (-1, 0, 1):
        for k in (-1, 1):
            ln(d, [(cx + i * 0.5 * s, cy + k * 0.5 * s), (cx + i * 0.5 * s, cy + k * 0.68 * s)], INK, 0.08 * s)
            ln(d, [(cx + k * 0.5 * s, cy + i * 0.5 * s), (cx + k * 0.68 * s, cy + i * 0.5 * s)], INK, 0.08 * s)
    fill = tuple(int(col[j] * glow_ + 255 * (1 - glow_)) for j in range(3))
    rr(d, (cx - 0.5 * s, cy - 0.5 * s, cx + 0.5 * s, cy + 0.5 * s), 0.12 * s, fill=fill, outline=INK, w=0.07 * s)
    tx(d, cx, cy, 'CPU', 0.3 * s, INK)

def arc(d, cx, cy, r, a0, a1, col, w):
    d.arc([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], a0, a1, fill=col, width=round(w * S))

def arrow_head(d, x, y, ang, s, col):
    a = math.radians(ang)
    poly(d, [(x + s * math.cos(a), y + s * math.sin(a)), (x + s * math.cos(a + 2.5), y + s * math.sin(a + 2.5)), (x + s * math.cos(a - 2.5), y + s * math.sin(a - 2.5))], col)

def circ_arrow(d, cx, cy, r, rot, col, w):
    arc(d, cx, cy, r, rot, rot + 280, col, w)
    a = math.radians(rot + 280)
    arrow_head(d, cx + r * math.cos(a), cy + r * math.sin(a), rot + 280 + 90, w * 1.7, col)

def sun(d, cx, cy, r, t, col):
    for k in range(10):
        a = math.radians(k * 36 + t * 40)
        ln(d, [(cx + r * 1.35 * math.cos(a), cy + r * 1.35 * math.sin(a)), (cx + r * 1.8 * math.cos(a), cy + r * 1.8 * math.sin(a))], col, 8)
    ell(d, cx, cy, r, fill=col)

def phone_frame(d, cx, cy, w, h):
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 44, fill=(40, 42, 54))
    rr(d, (cx - w / 2 + 12, cy - h / 2 + 12, cx + w / 2 - 12, cy + h / 2 - 12), 34, fill=(236, 240, 250))

def bg(img, t):
    d = ImageDraw.Draw(img); d.rectangle((0, 0, W * S, H * S), fill=TINT)
    for k in range(3):
        cx = 360 + 330 * math.sin(t * 0.35 + k * 2.1); cy = 640 + 480 * math.cos(t * 0.27 + k * 1.7)
        ell(d, cx, cy, 190 + 40 * k, fill=tuple(int(TINT[j] * 0.93 + ACC[j] * 0.07) for j in range(3)))
    return d

# ---- scenes ----
def scene1(img, d, t, tl):
    hook.draw_hook(img, d, tl, HOOK_TEXT, ["doesn't"], PAL, S, W, H)
    xs = [150, 280, 410, 540]
    for i, x in enumerate(xs):
        sw = abs(math.sin(tl * 3.2 + i * 1.3))
        card(d, x, 735 - 70 * sw, 118, 230, APPC[i])
    if tl > 0.35:
        p = eob((tl - 0.45) / 0.3)
        ln(d, [(100, 620), (100 + 520 * p, 850)], HI, 16)
        ln(d, [(620, 620), (620 - 520 * p, 850)], HI, 16)
    return d

def scene2(img, d, t, tl):
    phone_frame(d, 360, 500, 330, 560)
    for i in range(3):
        a = 0.2 + i * 0.45
        if tl > a:
            p = eob((tl - a) / 0.35)
            card(d, 360, 520 - 40 + (i - 1) * 40 * p, 220 * p, 270 * p, APPC[i], frozen=tl > a + 0.5)
            if tl > a + 0.5: snow(d, 360 + 70 + i * 6, 410 + i * 40, 22 * eob((tl - a - 0.5) / 0.3))
    pop_tag(d, 360, 840, "~0% power used", 36, GREEN, (tl - 1.9) / 0.4)
    pop_tag(d, 360, 270, "saved in RAM", 30, ACC, (tl - 1.2) / 0.4)
    return d

def scene3(img, d, t, tl):
    p = eio(tl / 0.6)
    card(d, 360, 560 - 220 * p, 230, 290, APPC[1])
    if tl > 0.3: pop_tag(d, 360, 330, "swipe!", 34, HI, (tl - 0.3) / 0.3)
    lv = 0.85 - 0.5 * eio((tl - 0.6) / 1.0)
    battery(d, 360, 690, lv if tl > 0.5 else 0.85, HI if lv < 0.6 else GREEN)
    if tl > 1.0: pop_tag(d, 360, 810, "restart costs more", 32, HI, (tl - 1.0) / 0.35)
    return d

def scene4(img, d, t, tl):
    pa = eob((tl - 0.1) / 0.4)
    ell(d, 190, 450, 95 * pa, fill=GREEN)
    if pa > 0.3:
        rr(d, (160, 410, 180, 490), 5, fill=WHITE); rr(d, (200, 410, 220, 490), 5, fill=WHITE)
    tx(d, 190, 590, "pause", 36 * pa, INK)
    rr(d, (95, 640, 285, 670), 15, fill=PANEL); rr(d, (95, 640, 95 + 190 * 0.7, 670), 15, fill=GREEN)
    pb = eob((tl - 1.3) / 0.4)
    ell(d, 530, 450, 95 * pb, fill=HI)
    if pb > 0.3: circ_arrow(d, 530, 450, 40, tl * 300, WHITE, 11)
    tx(d, 530, 590, "restart level", 32 * pb, INK)
    rr(d, (435, 640, 625, 670), 15, fill=PANEL)
    if tl > 1.3:
        f = ((tl - 1.3) % 1.1) / 1.1
        rr(d, (435, 640, 435 + 190 * f, 670), 15, fill=HI)
    tx(d, 360, 450, "vs", 36 * pb, INK)
    if tl > 2.5: pop_tag(d, 360, 780, "waking beats rebuilding", 30, ACC, (tl - 2.5) / 0.4)
    return d

def scene5(img, d, t, tl):
    hot = 0.0
    if tl > 1.5: hot = 0.5 + 0.5 * abs(math.sin(tl * 9))
    cpu(d, 360, 400, 190, HI, hot)
    pa = eob((tl - 0.2) / 0.4)
    tx(d, 190, 640, "wake frozen app", 28 * pa, INK)
    rr(d, (90, 670, 630, 710), 20, fill=PANEL)
    rr(d, (90, 670, 90 + 540 * 0.12 * eio((tl - 0.3) / 0.5), 710), 20, fill=GREEN)
    if tl > 1.2:
        tx(d, 230, 760, "relaunch from scratch", 28 * eob((tl - 1.2) / 0.4), INK)
        rr(d, (90, 790, 630, 830), 20, fill=PANEL)
        rr(d, (90, 790, 90 + 540 * 0.95 * eio((tl - 1.4) / 1.6), 830), 20, fill=HI)
    return d

def scene6(img, d, t, tl):
    p = eob(tl / 0.5)
    rr(d, (360 - 150 * p, 440 - 120 * p, 360 + 150 * p, 440 + 120 * p), 30, fill=ICE, outline=ACC, w=5)
    for i in range(3):
        a = 0.35 + i * 0.35
        if tl > a:
            q = eob((tl - a) / 0.3)
            rr(d, (360 + (i - 1) * 90 - 32 * q, 440 - 32 * q, 360 + (i - 1) * 90 + 32 * q, 440 + 32 * q), 12, fill=APPC[i])
    if tl > 1.4: snow(d, 490, 350, 26 * eob((tl - 1.4) / 0.3))
    if tl > 1.6:
        cpu(d, 360, 740, 120 * eob((tl - 1.6) / 0.4), HI, 0.0)
        pop_tag(d, 360, 840, "CPU: 0%", 30, GREEN, (tl - 2.4) / 0.4)
    return d

def scene7(img, d, t, tl):
    for cx, a in ((190, 0.1), (530, 1.5)):
        p = eob((tl - a) / 0.4)
        if p > 0:
            rr(d, (cx - 150 * p, 330 - 20 * p, cx + 150 * p, 690 + 0 * p), 28, fill=WHITE, outline=INK, w=4)
    if tl > 0.1:
        sun(d, 190, 480, 50, tl, (255, 190, 0))
        tx(d, 190, 610, "bright\nscreen".split()[0], 34, INK); tx(d, 190, 650, "screen", 34, INK)
    if tl > 1.5:
        circ_arrow(d, 530, 480, 55, tl * -250, ACC, 14)
        tx(d, 530, 610, "background", 32, INK); tx(d, 530, 650, "refresh", 32, INK)
    pop_tag(d, 360, 780, "dim it, limit it", 32, GREEN, (tl - 2.8) / 0.4)
    return d

def scene8(img, d, t, tl):
    phone_frame(d, 360, 480, 300, 500)
    for i in range(3):
        card(d, 360, 480 + (i - 1) * 30, 200, 250, APPC[i], frozen=True)
    if tl > 0.3:
        p = eob((tl - 0.3) / 0.35)
        ln(d, [(360, 560), (360, 560 - 130 * p)], ACC, 12); arrow_head(d, 360, 430 - 130 * p + 130, -90, 30 * p, ACC)
        ell(d, 360, 480, 150 * p, outline=HI, w=18)
        ln(d, [(360 - 106 * p, 480 - 106 * p), (360 + 106 * p, 480 + 106 * p)], HI, 18)
    if tl > 1.4: pop_tag(d, 360, 800, "just don't.", 56, HI, (tl - 1.4) / 0.4)
    return d

def scene9(img, d, t, tl):
    p = eob(tl / 0.4)
    T.chip_logo(d, 360, 480, 130 * p)
    tx(d, 360, 640, "PlainBytes", 64 * p, INK, kind='p')
    pop_tag(d, 360, 760, "Follow", 36, HI, (tl - 0.5) / 0.3)
    return d

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8, scene9]

def render_frame(tn):
    idx = max(i for i in range(len(SCENES)) if tn >= BOUNDS[i])
    img = Image.new('RGB', (W * S, H * S))
    d = ImageDraw.Draw(img) if idx == 0 else bg(img, tn)
    tl = tn - BOUNDS[idx]
    r = SCENES[idx](img, d, tn, tl)
    if r is not None: d = r
    if idx > 0:
        draw_title(d, tn, idx)
        if idx < 8: draw_caption(d, tn)
        if tl < 0.15:
            img = Image.blend(img, Image.new('RGB', img.size, WHITE), 0.3 * (1 - tl / 0.15))
    return img.reduce(S)

def preview(times, out):
    os.makedirs(out, exist_ok=True)
    for t in times: render_frame(t).save(f"{out}/f_{t:05.2f}.png")

def full(outfile):
    tmp = outfile.replace('.mp4', '_tmp.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-an', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(render_frame(i / FPS).tobytes())
        if i % 150 == 0: print('frame', i, '/', n, flush=True)
    p.stdin.close()
    if p.wait() == 0: os.rename(tmp, outfile); print('done', outfile)
    else: print('ffmpeg failed')

if __name__ == '__main__':
    if sys.argv[1] == 'preview': preview([float(x) for x in sys.argv[3:]], sys.argv[2])
    else: full(sys.argv[2])

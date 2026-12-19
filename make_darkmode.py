#!/usr/bin/env python3
"""PlainBytes Short: Myth - Dark mode barely saves any battery. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_darkmode.py preview outdir t1 t2 ... | python3 make_darkmode.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 30.13
DUR = 31.0
SLUG = 'darkmode'
PAL = hook.pick_palette(SLUG)
BG, INK, HI, HIINK, STAMPC = PAL['bg'], PAL['ink'], PAL['hi'], PAL['hi_ink'], PAL['stamp']
WHITE = (255, 255, 255); LIT = (255, 226, 60); BLK = (14, 18, 24); RED = STAMPC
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

# ---------- props ----------
def moon(d, cx, cy, r, col=LIT, bg=BLK):
    ell(d, cx, cy, r, fill=col); ell(d, cx + r * 0.45, cy - r * 0.25, r * 0.85, fill=bg)

def sun(d, cx, cy, r, col=LIT, rot=0.0):
    ell(d, cx, cy, r * 0.55, fill=col)
    for i in range(8):
        a = rot + i * math.pi / 4
        ln(d, [(cx + math.cos(a) * r * 0.75, cy + math.sin(a) * r * 0.75), (cx + math.cos(a) * r, cy + math.sin(a) * r)], col, max(2, r * 0.12))

def battery(d, cx, cy, sc, level, col=INK, fillcol=LIT):
    w, h = 300 * sc, 150 * sc
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 24 * sc, outline=col, w=12 * sc)
    rr(d, (cx + w / 2 + 4 * sc, cy - 30 * sc, cx + w / 2 + 26 * sc, cy + 30 * sc), 8 * sc, fill=col)
    iw = (w - 36 * sc) * clamp(level)
    if iw > 4: rr(d, (cx - w / 2 + 18 * sc, cy - h / 2 + 18 * sc, cx - w / 2 + 18 * sc + iw, cy + h / 2 - 18 * sc), 12 * sc, fill=fillcol)

def slider(d, cx, cy, wd, v, col=INK):
    rr(d, (cx - wd / 2, cy - 9, cx + wd / 2, cy + 9), 9, fill=mix(BG, INK, 0.25))
    rr(d, (cx - wd / 2, cy - 9, cx - wd / 2 + wd * v, cy + 9), 9, fill=col)
    ell(d, cx - wd / 2 + wd * v, cy, 24, fill=WHITE, outline=INK, w=6)

def pixel_grid(d, x0, y0, cols, rows, cell, state, off_fn):
    """state: fn(i,j)-> color"""
    for j in range(rows):
        for i in range(cols):
            c = state(i, j)
            rr(d, (x0 + i * cell + 2, y0 + j * cell + 2, x0 + (i + 1) * cell - 2, y0 + (j + 1) * cell - 2), 7, fill=c)

# ---------- captions ----------
SENT = [
    (0.00, 1.89, "Dark mode barely saves any battery.", {'barely'}),
    (2.07, 5.85, "Only OLED screens save power, because black pixels simply switch off.", {'oled', 'black', 'off'}),
    (6.04, 8.27, "LCD screens use one big backlight, so black is still fully lit.", {'lcd', 'backlight', 'lit'}),
    (8.43, 13.65, "Even on OLED, Purdue researchers measured just three to nine percent at normal brightness.", {'purdue', 'three', 'nine', 'percent'}),
    (13.81, 17.78, "Only at full brightness did it reach about forty percent.", {'full', 'forty', 'percent'}),
    (17.94, 22.17, "Think of OLED as a million tiny lamps, and LCD as one ceiling light.", {'million', 'lamps', 'ceiling'}),
    (22.32, 25.27, "Turning your brightness down usually helps more than any theme.", {'brightness', 'down', 'more'}),
    (25.43, 27.35, "So dark mode barely saves battery.", {'barely'}),
    (27.52, 28.91, "Use it because you like it.", {'like'}),
    (29.09, 30.13, "Follow PlainBytes.", {'plainbytes'}),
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
    if t >= 30.2: return
    for a, b, ws, kw in CAPS:
        if a <= t < b + 0.15:
            off = 12 * (1 - eo3((t - a) / 0.12))
            size = 54
            sp = tw(' ', size); total = sum(tw(w, size) for w in ws) + sp * (len(ws) - 1)
            x = 360 - total / 2; y = 905 + off
            for w in ws:
                ww = tw(w, size); key = w.lower().strip(".,?!:") in kw
                if key:
                    rr(d, (x - 8, y - 38, x + ww + 8, y + 38), 12, fill=HI)
                    tx(d, x, y, w, size, HIINK, 'lm')
                else:
                    d.text((x * S, y * S), w, font=F(size), fill=WHITE, anchor='lm', stroke_width=round(7 * S), stroke_fill=BLK)
                x += ww + sp
            return

TITLES = [(2.07, 6.04, "OLED: black = off"), (6.04, 8.43, "LCD: always backlit"), (8.43, 13.81, "Purdue study"),
          (13.81, 17.94, "Full brightness"), (17.94, 22.32, "Lamps vs ceiling light"), (22.32, 25.43, "Dim it instead"),
          (25.43, 29.09, "Just a style choice")]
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
    hook.draw_hook(img, d, t, "Dark mode barely saves any battery", ["barely"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    cx = 360 + math.sin(t * 13) * 7; cy = 725 + math.sin(t * 8) * 5
    sc = 1.0 + 0.03 * math.sin(t * 9)
    battery(d, cx, cy, 1.15 * sc, 0.88 - 0.05 * math.sin(t * 6), INK, LIT)
    moon(d, cx, cy, 50 * sc, INK, LIT)
    # tiny flash bolt-ish sparkles from frame 0
    for k in range(3):
        a = t * 4 + k * 2.1
        ell(d, cx + math.cos(a) * 215, cy + math.sin(a * 1.3) * 90, 6, fill=WHITE)
    return d

def oled_state(t):
    # pixel grid 10x8; "dark mode" mask: most pixels black, a few lines of text lit
    lit_mask = lambda i, j: (j in (1, 2) and 1 <= i <= 6) or (j == 4 and 1 <= i <= 8) or (j == 6 and 1 <= i <= 4)
    def fn(i, j):
        wave = 3.6 + (i + j) * 0.09   # off-wave start per pixel
        if lit_mask(i, j): return LIT
        return WHITE if t < wave else BLK
    return fn

def scene_oled(img, d, t):
    cell = 56; x0 = 360 - 5 * cell; y0 = 300
    rr(d, (x0 - 16, y0 - 16, x0 + 10 * cell + 16, y0 + 8 * cell + 16), 24, fill=BLK)
    pixel_grid(d, x0, y0, 10, 8, cell, oled_state(t), None)
    if t > 2.5:
        label(d, 360, 800, "OLED", 40 * pop(t, 2.5) + 0.01, INK, BG)
    if t > 4.6:
        q = pop(t, 4.6)
        label(d, 360, 245, "BLACK = OFF = 0 power", 34 * q + 0.01, LIT, BLK)
    return d

def scene_lcd(img, d, t):
    cell = 56; x0 = 360 - 5 * cell; y0 = 300
    # backlight glow behind a panel: black pixels still lit
    rr(d, (x0 - 16, y0 - 16, x0 + 10 * cell + 16, y0 + 8 * cell + 16), 24, fill=mix(BLK, LIT, 0.55 + 0.05 * math.sin(t * 8)))
    lit_mask = lambda i, j: (j in (1, 2) and 1 <= i <= 6) or (j == 4 and 1 <= i <= 8) or (j == 6 and 1 <= i <= 4)
    pixel_grid(d, x0, y0, 10, 8, cell, lambda i, j: LIT if lit_mask(i, j) else mix(BLK, LIT, 0.35), None)
    # bulb strip below
    rr(d, (x0 - 16, y0 + 8 * cell + 30, x0 + 10 * cell + 16, y0 + 8 * cell + 52), 11, fill=LIT)
    label(d, 360, 800, "LCD", 40 * pop(t, 6.2) + 0.01, INK, BG)
    if t > 7.18:
        label(d, 360, 245, "BLACK IS STILL LIT", 34 * pop(t, 7.18) + 0.01, RED, WHITE)
    return d

def scene_purdue(img, d, t):
    tl = t - 8.43
    # slider at normal (~40%) brightness with sun
    if t > 8.6:
        p = pop(t, 8.6)
        sun(d, 190, 340, 46 * p + 0.01, LIT, t * 0.8)
        slider(d, 430, 340, 330, 0.4, INK)
        tx(d, 360, 410, "normal brightness", 34, INK)
    if t > 10.0:
        p = pop(t, 10.0)
        label(d, 360, 235, "Purdue · MobiSys 2021", 30 * p + 0.01, INK, BG)
    if t > 11.0:
        p = pop(t, 11.0)
        v = int(3 + 6 * clamp((t - 11.2) / 1.0))
        tx(d, 360, 590, f"3–9%", 190 * p + 0.01, INK)
        tx(d, 360, 720, "battery saved", 40 * p + 0.01, INK)
        rr(d, (140, 770, 580, 800), 14, fill=mix(BG, INK, 0.2))
        rr(d, (140, 770, 140 + 440 * 0.09 * eo3((t - 11.2) / 1.0), 800), 14, fill=LIT)
    return d

def scene_full(img, d, t):
    tl = t - 13.81
    v = lerp(0.4, 1.0, eo3(tl / 1.0))
    sun(d, 190, 340, 46 + 14 * v, LIT, t * 1.4)
    slider(d, 430, 340, 330, v, INK)
    tx(d, 360, 410, "FULL brightness", 34, INK)
    if t > 15.0:
        p = pop(t, 15.0)
        tx(d, 360, 590, "~40%", 190 * p + 0.01, INK)
        tx(d, 360, 720, "battery saved", 40 * p + 0.01, INK)
        rr(d, (140, 770, 580, 800), 14, fill=mix(BG, INK, 0.2))
        rr(d, (140, 770, 140 + 440 * 0.4 * eo3((t - 15.0) / 1.2), 800), 14, fill=LIT)
    if t > 16.6:
        label(d, 360, 235, "...but who runs 100%?", 30 * pop(t, 16.6) + 0.01, RED, WHITE)
    return d

def scene_lamps(img, d, t):
    tl = t - 17.94
    # left: many tiny lamps (some off), right: one big ceiling light with switch
    rr(d, (50, 290, 340, 620), 24, fill=BLK)
    for j in range(5):
        for i in range(4):
            on = ((i * 3 + j * 5 + int(t * 3)) % 4 != 0) if t > 19.4 else True
            ell(d, 95 + i * 68, 335 + j * 62, 18, fill=LIT if on else mix(BLK, WHITE, 0.15))
    tx(d, 195, 665, "OLED", 38, INK); tx(d, 195, 710, "tiny lamps", 30, INK)
    if t > 20.2:
        p = pop(t, 20.2)
        rr(d, (380, 290, 670, 620), 24, fill=mix(BLK, LIT, 0.55))
        ln(d, [(525, 290), (525, 340)], INK, 6)
        ell(d, 525, 395, 52 * p + 0.01, fill=LIT)
        for k in range(7):
            a = math.pi * (0.1 + k * 0.8 / 6)
            ln(d, [(525 + math.cos(a) * 66, 395 + math.sin(a) * 66), (525 + math.cos(a) * 100, 395 + math.sin(a) * 100)], LIT, 5, cap=False)
        tx(d, 525, 665, "LCD", 38, INK); tx(d, 525, 710, "one ceiling light", 30, INK)
    return d

def scene_dim(img, d, t):
    tl = t - 22.32
    v = lerp(1.0, 0.3, eo3((tl - 0.3) / 1.6))
    sun(d, 190, 380, 38 + 26 * v, LIT, t * 0.9)
    slider(d, 430, 380, 330, v, INK)
    battery(d, 360, 590, 1.0, 0.45 + 0.4 * (1 - v) / 0.7 * clamp(tl / 2.0), INK, LIT)
    if t > 23.3:
        label(d, 360, 760, "DIM IT ↓", 44 * pop(t, 23.3) + 0.01, HI, HIINK, padx=28)
    return d

def scene_payoff(img, d, t):
    tl = t - 25.43
    cx, cy = 360, 520
    ell(d, cx, cy, 150, fill=BLK)
    moon(d, cx - 10, cy, 96 * (1 + 0.03 * math.sin(tl * 6)), LIT, BLK)
    if t < 27.5:
        q = pop(t, 25.5)
        label(d, 360, 760, "BARELY", 56 * q + 0.01, RED, WHITE, padx=30)
    else:
        q = pop(t, 27.55)
        # heart
        hx, hy, hs = 360, 760, 1.0 * q + 0.01
        ell(d, hx - 22 * hs, hy - 10 * hs, 24 * hs, fill=RED); ell(d, hx + 22 * hs, hy - 10 * hs, 24 * hs, fill=RED)
        poly(d, [(hx - 44 * hs, hy - 2 * hs), (hx + 44 * hs, hy - 2 * hs), (hx, hy + 46 * hs)], RED)
        label(d, 360, 690, "USE IT BECAUSE YOU LIKE IT", 28 * q + 0.01, INK, BG)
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
    p = pop(t, 29.09, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [2.07, 6.04, 8.43, 13.81, 17.94, 22.32, 25.43, 29.09]
def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 2.07: d = scene_hook(img, d, t)
    else:
        if t < 6.04: d = scene_oled(img, d, t)
        elif t < 8.43: d = scene_lcd(img, d, t)
        elif t < 13.81: d = scene_purdue(img, d, t)
        elif t < 17.94: d = scene_full(img, d, t)
        elif t < 22.32: d = scene_lamps(img, d, t)
        elif t < 25.43: d = scene_dim(img, d, t)
        elif t < 29.09: d = scene_payoff(img, d, t)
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

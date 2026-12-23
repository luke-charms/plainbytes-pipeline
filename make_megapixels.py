#!/usr/bin/env python3
"""PlainBytes Short: Myth - More megapixels do not mean better photos. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_megapixels.py preview outdir t1 t2 ... | python3 make_megapixels.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 29.63
DUR = 30.4
SLUG = 'megapixels'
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




def phone(d, cx, cy, wd=420, ht=560, screen=(244, 245, 250)):
    if wd < 30 or ht < 30: return
    rr(d, (cx - wd / 2, cy - ht / 2, cx + wd / 2, cy + ht / 2), wd * 0.1, fill=(24, 26, 34))
    rr(d, (cx - wd / 2 + 12, cy - ht / 2 + 12, cx + wd / 2 - 12, cy + ht / 2 - 12), wd * 0.08, fill=screen)
# ---------- props ----------
GREEN = (20, 160, 90); YEL = (255, 205, 40); DROP = (30, 100, 255); GREY = (120, 130, 140)

def photo(d, cx, cy, sz, i=0, dark=0.0, noise=0.0, seed=0):
    tile = [(255, 120, 90), (80, 170, 255), (255, 200, 60), (190, 130, 255)][i % 4]
    c = mix(tile, (20, 20, 30), dark)
    rr(d, (cx - sz / 2, cy - sz / 2, cx + sz / 2, cy + sz / 2), sz * 0.12, fill=c)
    poly(d, [(cx - sz * 0.32, cy + sz * 0.28), (cx - sz * 0.05, cy - sz * 0.12), (cx + sz * 0.12, cy + sz * 0.28)], mix((255, 255, 255), (20, 20, 30), dark))
    ell(d, cx + sz * 0.22, cy - sz * 0.22, sz * 0.07, fill=mix((255, 255, 255), (20, 20, 30), dark))
    if noise > 0:
        import random
        rnd = random.Random(seed + int(noise * 10))
        for _ in range(int(60 * noise)):
            x = cx + (rnd.random() - 0.5) * sz * 0.94; y = cy + (rnd.random() - 0.5) * sz * 0.94
            g = rnd.choice([(255, 255, 255), (30, 30, 40), (255, 80, 80), (80, 255, 120)])
            ell(d, x, y, max(1.5, sz * 0.018), fill=g)

def lens(d, cx, cy, sc, jx=0.0, jy=0.0):
    ell(d, cx, cy, 70 * sc, fill=(70, 74, 88)); ell(d, cx, cy, 54 * sc, fill=(30, 32, 40))
    ell(d, cx + jx, cy + jy, 30 * sc, fill=(40, 70, 140)); ell(d, cx + jx - 9 * sc, cy + jy - 9 * sc, 8 * sc, fill=(190, 215, 255))

def grid(d, cx, cy, size, n, col, gap=0.12, a=1.0):
    cell = size / n
    for i in range(n):
        for j in range(n):
            x = cx - size / 2 + cell * (i + 0.5); y = cy - size / 2 + cell * (j + 0.5)
            h = cell * (1 - gap) / 2
            rr(d, (x - h, y - h, x + h, y + h), cell * 0.12, fill=col)

def bucket(d, cx, cy, sc, fill=0.0, col=INK):
    w_top, w_bot, h = 46 * sc, 32 * sc, 56 * sc
    poly(d, [(cx - w_top, cy - h / 2), (cx + w_top, cy - h / 2), (cx + w_bot, cy + h / 2), (cx - w_bot, cy + h / 2)], mix(BG, (255, 255, 255), 0.55))
    if fill > 0:
        fy = cy + h / 2 - h * clamp(fill)
        wl = w_bot + (w_top - w_bot) * clamp(fill)
        poly(d, [(cx - wl, fy), (cx + wl, fy), (cx + w_bot, cy + h / 2), (cx - w_bot, cy + h / 2)], DROP)
    ln(d, [(cx - w_top, cy - h / 2), (cx - w_bot, cy + h / 2), (cx + w_bot, cy + h / 2), (cx + w_top, cy - h / 2)], col, 5 * sc, cap=False)
    ln(d, [(cx - w_top, cy - h / 2), (cx + w_top, cy - h / 2)], col, 6 * sc)

def rain(d, x0, x1, ytop, ybot, t, n=14, col=DROP, speed=1.6):
    for k in range(n):
        px = x0 + (x1 - x0) * ((k * 0.61803) % 1.0)
        p = (t * speed + k * 0.37) % 1.0
        y = ytop + (ybot - ytop) * p
        ln(d, [(px, y), (px - 4, y + 22)], col, 5)

def stat(d, cx, cy, s, size, fill=INK, ink=BG): label(d, cx, cy, s, size, fill, ink, 26)

def cross(d, cx, cy, sc, col=(235, 40, 60)):
    ln(d, [(cx - 30 * sc, cy - 30 * sc), (cx + 30 * sc, cy + 30 * sc)], col, 12 * sc)
    ln(d, [(cx + 30 * sc, cy - 30 * sc), (cx - 30 * sc, cy + 30 * sc)], col, 12 * sc)

def check(d, cx, cy, sc, col=GREEN):
    ln(d, [(cx - 28 * sc, cy), (cx - 8 * sc, cy + 24 * sc), (cx + 32 * sc, cy - 26 * sc)], col, 13 * sc)

# ---------- captions ----------
LINES = [
    (0.00, 2.25, "More megapixels don't mean better photos.", {"don't", 'better'}),
    (2.55, 5.38, "Samsung makes a two hundred megapixel phone sensor.", {'two', 'hundred', 'megapixel'}),
    (5.68, 10.61, "Its best trick is merging sixteen pixels into one, for a twelve and a half megapixel photo.", {'merging', 'sixteen', 'one,', 'twelve', 'half'}),
    (10.91, 12.93, "Why? Pixels are like buckets in the rain.", {'buckets', 'rain.'}),
    (13.23, 16.55, "Tiny buckets catch few drops, so dark photos look grainy.", {'tiny', 'few', 'grainy.'}),
    (16.85, 20.27, "Merge sixteen into one big bucket, and you catch far more light.", {'big', 'bucket,', 'more', 'light.'}),
    (20.57, 24.25, "So a bigger pixel count only means more dots, not better dots.", {'dots,', 'not', 'better'}),
    (24.55, 28.37, "So when a phone brags about megapixels, check the pixel size instead.", {'megapixels,', 'pixel', 'size'}),
    (28.67, 29.63, "Follow PlainBytes.", {'plainbytes.'}),
]
def build_caps():
    caps = []
    for a, b, s, kw in LINES[1:]:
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
    if t >= 28.67: return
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

TITLES = [(2.55, 5.68, "The 200MP sensor"), (5.68, 10.91, "16 pixels become 1"), (10.91, 13.23, "Pixels = buckets"),
          (13.23, 16.85, "Tiny pixels, little light"), (16.85, 20.57, "Big pixel, more light"), (20.57, 24.55, "More dots, not better"), (24.55, 28.67, "Myth busted")]
def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = pop(t, a)
            tx(d, 360, 110, s, 50 * (0.85 + 0.15 * p), INK)
            bw = 150 * eo3((t - a) / 0.4)
            rr(d, (360 - bw / 2, 150, 360 + bw / 2, 158), 4, fill=HI)
            return

# ---------- scenes ----------
def scene_hook(img, d, t):
    hook.draw_hook(img, d, t, "More megapixels don't mean better photos", ["don't"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    sh = math.sin(t * 22) * 4
    phone(d, 210 + sh, 725, 190, 260, (30, 34, 44))
    lens(d, 210 + sh, 700, 0.95, math.sin(t * 9) * 4, math.cos(t * 7) * 3)
    n = int(12 + 188 * eo3(t / 1.6))
    sc = 1.0 + 0.06 * math.sin(t * 14)
    label(d, 470, 700, f"{n} MP", 64 * sc, INK, WHITE, 24)
    if t > 1.1:
        p = pop(t, 1.1, 0.3)
        label(d, 470, 790, "= better?", 40 * p + 0.01, RED, WHITE, 22)
    return d

def scene_sensor(img, d, t):
    p = pop(t, 2.6, 0.45)
    rr(d, (150, 250, 570, 670), 26 * p, fill=INK)
    grid(d, 360, 460, 360 * p + 0.01, 14, mix(INK, (255, 255, 255), 0.35 + 0.25 * math.sin(t * 6)), 0.18)
    if t > 3.2: stat(d, 360, 740, "200 MP SENSOR", 40 * pop(t, 3.2) + 0.01, INK, BG)
    if t > 4.3: tx(d, 360, 790, "200,000,000 tiny pixels", 30 * pop(t, 4.3) + 0.01, INK)
    return d

def scene_merge(img, d, t):
    # 4x4 grid of tiny squares -> one big square
    s0 = 6.0; m = eo3((t - 7.9) / 0.7) if t > 7.9 else 0.0
    size = 300
    cx, cy = 360, 430
    cell = size / 4
    if m < 1:
        for i in range(4):
            for j in range(4):
                x = cx - size / 2 + cell * (i + 0.5); y = cy - size / 2 + cell * (j + 0.5)
                tt = s0 + 0.04 * (i + 4 * j)
                if t < tt: continue
                pp = pop(t, tt, 0.25)
                x = lerp(x, cx, m); y = lerp(y, cy, m)
                h = cell * 0.44 * pp * (1 - 0.1 * m) + 0.01
                rr(d, (x - h, y - h, x + h, y + h), 8, fill=mix(INK, (255, 255, 255), 0.3))
    if t > 6.9 and t < 7.9:
        lab = int(1 + 15 * clamp((t - 6.9) / 0.9))
        stat(d, 360, 640, f"{lab} pixels", 36, INK, BG)
    if m > 0.5:
        pp = pop(t, 8.4, 0.4)
        h = size * 0.5 * pp + 0.01
        rr(d, (cx - h, cy - h, cx + h, cy + h), 18, fill=YEL, outline=INK, w=6)
        tx(d, cx, cy, "1", 120 * pp + 0.01, INK)
    if t > 8.8: stat(d, 360, 660, "16 pixels = 1 pixel", 40 * pop(t, 8.8) + 0.01, INK, BG)
    if t > 9.8:
        p = pop(t, 9.8)
        stat(d, 360, 745, "12.5 MP photo", 44 * p + 0.01, GREEN, WHITE)
    return d

def scene_bucket(img, d, t):
    rain(d, 90, 630, 230, 560, t, 16)
    p = pop(t, 11.0)
    bucket(d, 360, 640, 2.0 * p + 0.01, 0.15 + 0.5 * clamp((t - 11.4) / 1.5))
    if t > 12.0: tx(d, 360, 780, "pixel = bucket for light", 32 * pop(t, 12.0) + 0.01, INK)
    return d

def scene_tiny(img, d, t):
    xs = [110 + i * 83 for i in range(7)]
    rain(d, 80, 640, 230, 500, t, 18)
    for k, x in enumerate(xs):
        t0 = 13.3 + 0.1 * k
        if t >= t0:
            bucket(d, x, 560, 0.62 * pop(t, t0, 0.3) + 0.01, 0.12 + 0.1 * math.sin(t * 3 + k) ** 2)
    if t > 14.4:
        p = pop(t, 14.4)
        photo(d, 215, 720, 150 * p + 0.01, 0, dark=0.55, noise=1.0, seed=int(t * 12))
        label(d, 455, 720, "GRAINY", 40 * p + 0.01, RED, WHITE, 22)
    if t > 15.5: cross(d, 215, 720, 1.3 * pop(t, 15.5, 0.3) + 0.01)
    return d

def scene_big(img, d, t):
    rain(d, 150, 570, 230, 520, t, 14)
    fill = clamp((t - 17.0) / 2.2)
    bucket(d, 360, 590, 3.0 * pop(t, 16.9) + 0.01, 0.1 + 0.85 * fill)
    if t > 18.2: stat(d, 360, 790, "MORE LIGHT", 40 * pop(t, 18.2) + 0.01, GREEN, WHITE)
    if t > 19.3:
        p = pop(t, 19.3)
        photo(d, 560, 790, 120 * p + 0.01, 1)
    return d

def scene_dots(img, d, t):
    pl = pop(t, 20.7)
    tx(d, 190, 270, "more dots", 34 * pl + 0.01, INK)
    photo(d, 190, 440, 270 * pl + 0.01, 0, dark=0.35, noise=1.2, seed=int(t * 10))
    if t > 21.6:
        p = pop(t, 21.6)
        tx(d, 530, 270, "bigger pixels", 34 * p + 0.01, INK)
        photo(d, 530, 440, 270 * p + 0.01, 0)
    if t > 22.4: cross(d, 190, 640, 1.2 * pop(t, 22.4, 0.3) + 0.01)
    if t > 23.0: check(d, 530, 640, 1.3 * pop(t, 23.0, 0.3) + 0.01)
    if t > 23.6: stat(d, 360, 760, "dots are not quality", 34 * pop(t, 23.6) + 0.01, INK, BG)
    return d

def scene_payoff(img, d, t):
    sh = math.sin(t * 6) * 2
    phone(d, 220 + sh, 460, 240, 330, (30, 34, 44))
    lens(d, 220 + sh, 430, 1.15, 0, 0)
    p = pop(t, 24.7)
    stat(d, 470, 380, "200 MP", 40 * p + 0.01, GREY, WHITE)
    cross(d, 600, 380, 0.6 * pop(t, 25.0, 0.3) + 0.01)
    if t > 25.6:
        p2 = pop(t, 25.6)
        tx(d, 400, 520, "pixel size", 44 * p2 + 0.01, INK, 'lm')
        ell(d, 400 + 60, 600, 40 * p2 + 0.01, fill=YEL, outline=INK, w=6)
        ell(d, 400 + 200, 600, 12 * p2 + 0.01, fill=GREY)
    if t > 26.8: stat(d, 360, 740, "BIGGER = BETTER LIGHT", 34 * pop(t, 26.8) + 0.01, GREEN, WHITE)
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
    p = pop(t, 28.67, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [2.55, 5.68, 10.91, 13.23, 16.85, 20.57, 24.55, 28.67]
def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 2.55: d = scene_hook(img, d, t)
    else:
        if t < 5.68: d = scene_sensor(img, d, t)
        elif t < 10.91: d = scene_merge(img, d, t)
        elif t < 13.23: d = scene_bucket(img, d, t)
        elif t < 16.85: d = scene_tiny(img, d, t)
        elif t < 20.57: d = scene_big(img, d, t)
        elif t < 24.55: d = scene_dots(img, d, t)
        elif t < 28.67: d = scene_payoff(img, d, t)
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

#!/usr/bin/env python3
"""PlainBytes Short: Myth - Incognito mode doesn't hide you. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_incognito.py preview outdir t1 t2 ... | python3 make_incognito.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 30.50
DUR = 31.3
SLUG = 'incognito'
PAL = hook.pick_palette(SLUG)
BG, INK, HI, HIINK, ACC, STAMPC = PAL['bg'], PAL['ink'], PAL['hi'], PAL['hi_ink'], PAL['accent'], PAL['stamp']
WHITE = (255, 255, 255)
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
SOFT = mix(BG, INK, 0.12)      # subtle panel
MID = mix(BG, INK, 0.35)
INTER = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'


@lru_cache(maxsize=None)
def F(size): return ImageFont.truetype(INTER, max(1, int(round(size * S))))
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def eo3(t): t = clamp(t); return 1 - (1 - t) ** 3
def eob(t, s=1.70158): t = clamp(t); return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
def prog(t, a, dur): return clamp((t - a) / dur)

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
def pop(t, a, dur=0.35): return eob((t - a) / dur)

# ---------- props ----------
def incognito_icon(d, cx, cy, sc, col=INK, bgc=BG):
    """hat + glasses (generic spy-hat icon)"""
    rr(d, (cx - 70 * sc, cy - 95 * sc, cx + 70 * sc, cy - 20 * sc), 22 * sc, fill=col)
    rr(d, (cx - 70 * sc, cy - 45 * sc, cx + 70 * sc, cy - 28 * sc), 0, fill=bgc)
    rr(d, (cx - 70 * sc, cy - 40 * sc, cx + 70 * sc, cy - 28 * sc), 0, fill=col)
    ell(d, cx, cy - 22 * sc, 112 * sc, 17 * sc, fill=col)
    for sx in (-1, 1):
        ell(d, cx + sx * 40 * sc, cy + 38 * sc, 32 * sc, fill=col)
        ell(d, cx + sx * 40 * sc, cy + 38 * sc, 18 * sc, fill=bgc)
    ln(d, [(cx - 12 * sc, cy + 30 * sc), (cx + 12 * sc, cy + 30 * sc)], col, 7 * sc)

def eye(d, cx, cy, sc, t=0.0, col=INK, bgc=WHITE):
    ell(d, cx, cy, 30 * sc, 20 * sc, fill=bgc, outline=col, w=4 * sc)
    ell(d, cx + math.sin(t * 3) * 6 * sc, cy, 10 * sc, fill=col)

def label(d, cx, cy, s, size, fill=INK, ink=BG, padx=22, padh=None):
    w = tw(s, size) + 2 * padx; h = padh or size * 1.5
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 3, fill=fill)
    tx(d, cx, cy, s, size, ink)

def browser(d, cx, cy, sc=1.0, incog=True, shake=0.0):
    x0, y0, x1, y1 = cx - 250 * sc + shake, cy - 150 * sc, cx + 250 * sc + shake, cy + 150 * sc
    rr(d, (x0, y0, x1, y1), 26 * sc, fill=INK)
    rr(d, (x0 + 14 * sc, y0 + 14 * sc, x1 - 14 * sc, y1 - 14 * sc), 18 * sc, fill=BG)
    rr(d, (x0 + 14 * sc, y0 + 14 * sc, x1 - 14 * sc, y0 + 74 * sc), 18 * sc, fill=INK)
    rr(d, (x0 + 14 * sc, y0 + 50 * sc, x1 - 14 * sc, y0 + 74 * sc), 0, fill=INK)
    for i in range(3): ell(d, x0 + (40 + i * 26) * sc, y0 + 44 * sc, 7 * sc, fill=[STAMPC, HI if HI != INK else MID, MID][i])
    rr(d, (x0 + 150 * sc, y0 + 28 * sc, x1 - 30 * sc, y0 + 60 * sc), 14 * sc, fill=mix(INK, BG, 0.25))
    if incog: incognito_icon(d, cx + shake, cy + 28 * sc, 0.42 * sc, BG, INK) if False else incognito_icon(d, cx + shake, cy + 38 * sc, 0.55 * sc, INK, BG)
    return x0, y0, x1, y1

# ---------- captions (real voiceover time) ----------
SENT = [  # (start, end, text, keyword-set)
    (0.00, 1.76, "Incognito mode doesn't hide you.", {'hide'}),
    (1.94, 3.27, "Your browser just forgets.", {'forgets'}),
    (3.44, 7.21, "Websites, your employer, and your internet provider can still see everything.", {'see', 'everything'}),
    (7.41, 8.90, "It's like shredding your own receipts.", {'shredding', 'receipts'}),
    (9.09, 10.60, "The store still keeps its copy.", {'copy'}),
    (10.79, 15.46, "Incognito only skips your history and cookies on this device, once you close the window.", {'history', 'cookies', 'device'}),
    (15.65, 19.00, "Google's own warning says it won't change how websites collect data.", {'warning', 'collect'}),
    (19.32, 22.28, "Sign in to any account, and your visit is tied to you again.", {'tied'}),
    (22.47, 23.53, "So what's it good for?", {'good'}),
    (23.72, 25.62, "Hiding gift shopping from your family.", {'gift', 'family'}),
    (25.81, 27.25, "Next time you go incognito, remember:", {'remember'}),
    (27.43, 29.30, "only your device forgets.", {'device', 'forgets'}),
    (29.50, 30.45, "Follow PlainBytes.", {'plainbytes'}),
]

def build_caps():
    caps = []
    for a, b, s, kw in SENT[1:]:
        words = s.split()
        chunks, cur = [], []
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
            caps.append((t0, t0 + dt, c, kw)); t0 += dt
    return caps
CAPS = build_caps()

def draw_caption(d, t):
    if t >= 29.45: return
    for a, b, ws, kw in CAPS:
        if a <= t < b:
            off = 12 * (1 - eo3((t - a) / 0.12))
            size = 54
            sp = tw(' ', size); total = sum(tw(w, size) for w in ws) + sp * (len(ws) - 1)
            x = 360 - total / 2; y = 905 + off
            for w in ws:
                ww = tw(w, size); key = w.lower().strip(".,?!:'").replace("'s", '') in kw or w.lower().strip(".,?!:") in kw
                if key:
                    rr(d, (x - 8, y - 38, x + ww + 8, y + 38), 12, fill=HI)
                    tx(d, x, y, w, size, HIINK, 'lm')
                else:
                    d.text((x * S, y * S), w, font=F(size), fill=INK, anchor='lm', stroke_width=round(6 * S), stroke_fill=BG)
                x += ww + sp
            return

TITLES = [(1.94, 7.30, "Still visible"), (7.41, 10.7, "Local vs. their copy"), (10.79, 15.5, "Only this device forgets"),
          (15.65, 19.1, "Chrome's own warning"), (19.32, 22.4, "Signed in = tracked"), (22.47, 25.7, "Its real use"),
          (25.81, 29.4, "Remember")]
def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = pop(t, a)
            tx(d, 360, 110, s, 52 * (0.85 + 0.15 * p), INK)
            bw = 150 * eo3((t - a) / 0.4)
            rr(d, (360 - bw / 2, 150, 360 + bw / 2, 158), 4, fill=STAMPC)
            return

# ---------- scenes (t = real time, tl = time in scene) ----------
def scene_hook(img, d, t):
    hook.draw_hook(img, d, t, "Incognito mode doesn't hide you", ["doesn't"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    # moving hat icon: bounce + peek glasses; tilts
    x0, y0, x1, y1 = hook.OBJECT_BOX
    cx = 360 + math.sin(t * 9) * 14; cy = 740 + math.sin(t * 13) * 10
    sc = 1.55 + 0.05 * math.sin(t * 10)
    incognito_icon(d, cx, cy, sc, INK, BG)
    if t > 0.9:  # eyes pop in lenses
        p = pop(t, 0.9)
        for sx in (-1, 1):
            ell(d, cx + sx * 40 * sc, cy + 38 * sc, 14 * sc * p, fill=WHITE)
            ell(d, cx + sx * 40 * sc + math.sin(t * 6) * 4, cy + 38 * sc, 6 * sc * p, fill=INK)
    return d

def scene_visible(img, d, t):
    tl = t - 1.94
    shake = math.sin(tl * 30) * 2 if tl < 0.6 else 0
    cx, cy = 360, 400
    browser(d, cx, cy, 1.0, True, shake)
    # watchers appear at 3.44, 4.7, 5.9
    items = [("Websites", 3.44, 120, 790), ("Employer", 4.65, 360, 790), ("Provider", 5.85, 600, 790)]
    for name, a, x, y in items:
        if t >= a:
            p = pop(t, a)
            # eye above, dashed line to browser
            ln(d, [(x, y - 110), (cx + (x - cx) * 0.35, cy + 150)], MID, 5, cap=False)
            eye(d, x, y - 80, 1.5 * p + 0.01, t)
            label(d, x, y + 10, name, 30 * p + 0.01, INK, BG)
    if t > 6.3:  # everything stamp flash
        p = pop(t, 6.3, 0.3)
        rr(d, (60, 560 - 0, 660, 560), 0)
        label(d, 360, 620, "SEES EVERYTHING", 44 * p + 0.01, STAMPC, WHITE)
    return d

def scene_receipts(img, d, t):
    tl = t - 7.41
    # left: receipt going through shredder; right: store with copy
    # shredder
    rr(d, (80, 420, 330, 500), 18, fill=INK)
    rr(d, (110, 438, 300, 452), 6, fill=BG)
    # receipt feeding down
    prog_ = clamp(tl / 1.2)
    ry = lerp(250, 440, eo3(prog_)) if tl < 1.3 else 440
    if tl < 1.3:
        rr(d, (140, ry - 150, 270, ry), 6, fill=WHITE, outline=INK, w=3)
        for i in range(5): ln(d, [(155, ry - 130 + i * 24), (255 - (i % 2) * 40, ry - 130 + i * 24)], MID, 4, cap=False)
    # shreds falling
    if tl > 0.6:
        for i in range(9):
            ph = clamp((tl - 0.6 - i * 0.08) / 1.0)
            ex = 120 + i * 20; ey = 500 + 200 * ph * ph
            rr(d, (ex, ey, ex + 9, ey + 44), 2, fill=WHITE, outline=INK, w=2)
    tx(d, 205, 780, "your copy", 32, INK)
    # store
    sx = 520
    if tl > 1.7:
        p = pop(t, 7.41 + 1.7)
        rr(d, (sx - 110 * p, 440 - 130 * p, sx + 110 * p, 440 + 130 * p), 18 * p, fill=INK)
        poly(d, [(sx - 130 * p, 440 - 130 * p), (sx + 130 * p, 440 - 130 * p), (sx + 110 * p, 440 - 175 * p), (sx - 110 * p, 440 - 175 * p)], STAMPC)
        rr(d, (sx - 46 * p, 440 - 60 * p, sx + 46 * p, 440 + 100 * p), 8 * p, fill=BG)
    if tl > 2.1:  # keeps its copy
        p = pop(t, 7.41 + 2.1)
        rr(d, (sx - 52 * p, 520 - 70 * p, sx + 52 * p, 520 + 70 * p), 6, fill=WHITE, outline=STAMPC, w=4)
        for i in range(4): ln(d, [(sx - 34 * p, 490 - 0 + i * 22 * p), (sx + 34 * p, 490 + i * 22 * p)], MID, 4, cap=False)
        tx(d, sx, 780, "their copy", 32, INK)
    return d

def scene_device(img, d, t):
    tl = t - 10.79
    # phone/browser window with history list that vanishes at window close (~13.9)
    cx, cy = 360, 470
    closed = t > 13.9
    # history rows
    rr(d, (110, 270, 610, 690), 28, fill=INK)
    rr(d, (126, 286, 594, 674), 18, fill=BG)
    rows = [("History", 11.1), ("Cookies", 11.9), ("Form data", 12.7)]
    for i, (name, a) in enumerate(rows):
        y = 350 + i * 100
        gone = t > 13.9 + i * 0.18
        if t >= a:
            p = pop(t, a)
            if not gone:
                rr(d, (160, y - 36, 560, y + 36), 14, fill=SOFT, outline=INK, w=3)
                tx(d, 190, y, name, 36 * p + 0.01, INK, 'lm')
                tx(d, 530, y, "✓" if False else "saved", 24, MID, 'rm')
            else:
                q = clamp((t - 13.9 - i * 0.18) / 0.35)
                rr(d, (160, y - 36, 560, y + 36), 14, outline=MID, w=3)
                tx(d, 190, y, name, 36, MID, 'lm')
                ln(d, [(185, y), (185 + tw(name, 36) + 10, y)], STAMPC, 6 * q + 0.1)
    if closed:
        p = pop(t, 13.9)
        ell(d, 585, 270, 36 * p, fill=STAMPC)
        ln(d, [(570, 255), (600, 285)], WHITE, 7 * p + 0.1); ln(d, [(600, 255), (570, 285)], WHITE, 7 * p + 0.1)
    tx(d, 360, 740, "wiped when you close it" if closed else "saved on this device" if t > 12.7 else "", 34, INK)
    return d

def scene_warning(img, d, t):
    tl = t - 15.65
    p = pop(t, 15.65, 0.45)
    box = (60, 300 + (1 - p) * 40, 660, 640 + (1 - p) * 40)
    rr(d, box, 30, fill=INK)
    tx(d, 360, 360, "Chrome's Incognito warning", 28, mix(INK, BG, 0.65))
    quote = ["\u201cThis won't change how", "data is collected by", "websites you visit\u201d"]
    n = int(sum(len(q) for q in quote) * clamp((t - 16.0) / 2.2))
    y = 450; left = n
    for q in quote:
        s = q[:max(0, left)]; left -= len(q)
        tx(d, 100, y, s, 40, BG, 'lm'); y += 62
    if t > 18.0:
        label(d, 360, 720, "NOT A SHIELD", 44 * pop(t, 18.0) + 0.01, STAMPC, WHITE)
    return d

def scene_signin(img, d, t):
    tl = t - 19.32
    # profile card
    cx = 360
    # avatar
    p = pop(t, 19.4)
    rr(d, (150, 300, 570, 460), 28 * p, fill=INK)
    ell(d, 230, 380, 42 * p, fill=BG); ell(d, 230, 366, 16 * p, fill=INK)
    poly(d, [(200, 405), (260, 405), (240, 390), (220, 390)], INK) if False else None
    tx(d, 300, 360, "You", 40 * p + 0.01, BG, 'lm'); tx(d, 300, 410, "signed in", 28 * p + 0.01, mix(INK, BG, 0.6), 'lm')
    # visits dropping in then linking to you
    visits = [("shop.com", 20.1), ("news.com", 20.7), ("video.com", 21.3)]
    for i, (s, a) in enumerate(visits):
        y = 600 + i * 70
        if t >= a:
            q = pop(t, a)
            lab_x = 360
            rr(d, (190, y - 28, 530, y + 28), 14, fill=SOFT, outline=INK, w=3)
            tx(d, 210, y, s, 30 * q + 0.01, INK, 'lm')
            if t > a + 0.35:
                r = clamp((t - a - 0.35) / 0.4)
                ln(d, [(530, y), (590, y), (590, 460 + (y - 460) * (1 - eo3(r)))], STAMPC, 5, cap=False)
    return d

def scene_gift(img, d, t):
    tl = t - 22.47
    # question mark moment, then gift hidden behind hat
    cx, cy = 360, 520
    if t < 23.55:
        q = pop(t, 22.47)
        tx(d, 360, 500, "?", 300 * q + 0.01, INK)
    else:
        # gift box
        p = pop(t, 23.72)
        rr(d, (250, 500, 470, 700), 16, fill=STAMPC)
        rr(d, (250, 500, 470, 560), 12, fill=INK)
        rr(d, (338, 500, 382, 700), 0, fill=WHITE)
        ln(d, [(360, 500), (320, 450), (360, 470), (400, 450), (360, 500)], INK, 8)
        # hat covers gift at 24.4
        if t > 24.4:
            r = pop(t, 24.4, 0.45)
            incognito_icon(d, 360, 500 - (1 - r) * 200 + 60, 1.4, INK, BG)
        # family eyes
        for i, x in enumerate((110, 610)):
            if t > 24.0 + i * 0.3:
                eye(d, x, 560, 1.4 * pop(t, 24.0 + i * 0.3) + 0.01, t)
                tx(d, x, 630, "family", 28, INK)
        if t > 24.9:
            label(d, 360, 770, "HIDDEN", 40 * pop(t, 24.9) + 0.01, INK, BG)
    return d

def scene_payoff(img, d, t):
    tl = t - 25.81
    cx, cy = 360, 480
    # hat (device forgets) with eyes still watching around
    incognito_icon(d, cx, cy, 1.2, INK, BG)
    if t > 26.2:
        for i, (x, y) in enumerate(((110, 330), (610, 330), (110, 620), (610, 620))):
            if t > 26.2 + i * 0.25:
                eye(d, x, y, 1.2 * pop(t, 26.2 + i * 0.25) + 0.01, t)
                ln(d, [(x + (60 if x < 360 else -60), y), (cx + (60 if x < 360 else -60) * 0.9, cy)], MID, 4, cap=False) if False else None
    if t > 27.43:
        p = pop(t, 27.43)
        label(d, 360, 740, "ONLY YOUR DEVICE FORGETS", 34 * p + 0.01, HI, HIINK, padx=26)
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
    p = pop(t, 29.5, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [1.94, 7.41, 10.79, 15.65, 19.32, 22.47, 25.81, 29.5]

def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 1.94:
        d = scene_hook(img, d, t)
    else:
        # beat flash bar for variety
        if t < 7.41: d = scene_visible(img, d, t)
        elif t < 10.79: d = scene_receipts(img, d, t)
        elif t < 15.65: d = scene_device(img, d, t)
        elif t < 19.32: d = scene_warning(img, d, t)
        elif t < 22.47: d = scene_signin(img, d, t)
        elif t < 25.81: d = scene_gift(img, d, t)
        elif t < 29.5: d = scene_payoff(img, d, t)
        else: d = scene_end(img, d, t)
        draw_title(d, t)
        draw_caption(d, t)
    # quick colour flash on cuts
    for c in CUTS:
        if 0 <= t - c < 0.12:
            a = 0.3 * (1 - (t - c) / 0.12)
            img = Image.blend(img, Image.new('RGB', img.size, WHITE), a)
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

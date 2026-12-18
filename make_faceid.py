#!/usr/bin/env python3
"""PlainBytes Short: Myth - Face ID isn't a photo of your face. 720x1280, 30fps. Frames piped to ffmpeg.
Usage: python3 make_faceid.py preview outdir t1 t2 ... | python3 make_faceid.py full out.mp4"""
import math, os, sys, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook

W, H, S, FPS = 720, 1280, 2, 30
VO = 28.98
DUR = 29.8
SLUG = 'faceid'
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
DARK = STAMPC
YEL = ACC
def label(d, cx, cy, s, size, fill=INK, ink=BG, padx=22, padh=None):
    w = tw(s, size) + 2 * padx; h = padh or size * 1.5
    rr(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 3, fill=fill)
    tx(d, cx, cy, s, size, ink)

def face(d, cx, cy, sc, col=INK, w=7, smile=True):
    ell(d, cx, cy, 100 * sc, 125 * sc, outline=col, w=w * sc)
    for sx in (-1, 1): ell(d, cx + sx * 38 * sc, cy - 22 * sc, 9 * sc, fill=col)
    ln(d, [(cx, cy - 8 * sc), (cx - 8 * sc, cy + 25 * sc), (cx + 8 * sc, cy + 25 * sc)], col, 5 * sc)
    if smile: ln(d, [(cx - 36 * sc, cy + 62 * sc), (cx, cy + 76 * sc), (cx + 36 * sc, cy + 62 * sc)], col, 6 * sc)

def face_pts(cx, cy, sc, nx=11, ny=13):
    pts = []
    for j in range(ny):
        for i in range(nx):
            u = (i / (nx - 1)) * 2 - 1; v = (j / (ny - 1)) * 2 - 1
            if u * u + v * v <= 1.0: pts.append((cx + u * 100 * sc, cy + v * 125 * sc, u, v))
    return pts

def phone(d, cx, cy, sc=1.0, notch=True):
    rr(d, (cx - 70 * sc, cy - 130 * sc, cx + 70 * sc, cy + 130 * sc), 26 * sc, fill=DARK)
    rr(d, (cx - 60 * sc, cy - 120 * sc, cx + 60 * sc, cy + 120 * sc), 18 * sc, fill=mix(BG, INK, 0.2))
    if notch: rr(d, (cx - 26 * sc, cy - 120 * sc, cx + 26 * sc, cy - 100 * sc), 9 * sc, fill=DARK)

def lock(d, cx, cy, sc, col=YEL):
    rr(d, (cx - 26 * sc, cy - 4 * sc, cx + 26 * sc, cy + 36 * sc), 7 * sc, fill=col)
    d.arc([(cx - 17 * sc) * S, (cy - 36 * sc) * S, (cx + 17 * sc) * S, (cy + 6 * sc) * S], 180, 360, fill=col, width=round(7 * sc * S))
    ln(d, [(cx - 15 * sc, cy - 14 * sc), (cx - 15 * sc, cy - 2 * sc)], col, 7 * sc, cap=False)
    ln(d, [(cx + 15 * sc, cy - 14 * sc), (cx + 15 * sc, cy - 2 * sc)], col, 7 * sc, cap=False)

def cloud(d, cx, cy, sc, col=INK):
    for dx, dy, r in ((-40, 8, 30), (0, -8, 42), (42, 8, 30)): ell(d, cx + dx * sc, cy + dy * sc, r * sc, fill=col)
    rr(d, (cx - 66 * sc, cy + 8 * sc, cx + 70 * sc, cy + 38 * sc), 12 * sc, fill=col)

def xmark(d, cx, cy, sc, col=DARK, w=14):
    ln(d, [(cx - 40 * sc, cy - 40 * sc), (cx + 40 * sc, cy + 40 * sc)], col, w * sc)
    ln(d, [(cx + 40 * sc, cy - 40 * sc), (cx - 40 * sc, cy + 40 * sc)], col, w * sc)

# ---------- captions (real voiceover time) ----------
SENT = [
    (0.00, 1.82, "Face ID isn't a photo of your face.", {'photo'}),
    (2.00, 4.75, "Your phone shoots thousands of invisible dots at you, and measures where each one lands.", {'thousands', 'invisible', 'dots'}),
    (4.96, 7.97, "That builds a depth map, like a tiny sculpture of your face.", {'depth', 'map', 'sculpture'}),
    (8.15, 11.98, "An infrared camera adds one more view, so it even works in total darkness.", {'infrared', 'darkness'}),
    (12.20, 13.99, "Then a chip called the Secure Enclave turns it all into math.", {'Secure', 'Enclave', 'math'}),
    (14.18, 17.05, "That math stays encrypted on your phone.", {'encrypted', 'phone'}),
    (17.28, 20.81, "It never leaves the device, and it's never backed up.", {'never', 'device', 'backed'}),
    (20.97, 23.40, "It's like a key mold, not a key photo.", {'mold', 'photo'}),
    (23.60, 27.03, "So no, Face ID isn't a photo of your face.", {'isn\'t', 'photo'}),
    (27.20, 27.80, "It's a shape.", {'shape'}),
    (28.02, 28.98, "Follow PlainBytes.", {'plainbytes'}),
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
    if t >= 28.0: return
    for a, b, ws, kw in CAPS:
        if a <= t < b + (0.15 if b < 28 else 0):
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
                    d.text((x * S, y * S), w, font=F(size), fill=INK, anchor='lm', stroke_width=round(6 * S), stroke_fill=DARK)
                x += ww + sp
            return

TITLES = [(2.00, 4.96, "Invisible dots"), (4.96, 8.15, "A depth map"), (8.15, 12.2, "Infrared view"),
          (12.2, 14.18, "Secure Enclave"), (14.18, 20.97, "Stays on your phone"), (20.97, 23.6, "Mold, not photo"),
          (23.6, 28.0, "A shape")]
def draw_title(d, t):
    for a, b, s in TITLES:
        if a <= t < b:
            p = pop(t, a)
            tx(d, 360, 110, s, 52 * (0.85 + 0.15 * p), INK)
            bw = 150 * eo3((t - a) / 0.4)
            rr(d, (360 - bw / 2, 150, 360 + bw / 2, 158), 4, fill=YEL)
            return

# ---------- scenes ----------
def scene_hook(img, d, t):
    hook.draw_hook(img, d, t, "Face ID isn't a photo of your face", ["isn't"], PAL, S, W, H)
    d = ImageDraw.Draw(img)
    cx = 360 + math.sin(t * 11) * 8; cy = 735 + math.sin(t * 7) * 6
    sc = 1.0 + 0.04 * math.sin(t * 9)
    face(d, cx, cy, sc, INK, 8)
    # scanning dots flash from frame 0
    for (x, y, u, v) in face_pts(cx, cy, sc, 9, 11):
        if (int(t * 12) + int((u + v) * 5)) % 3 == 0: ell(d, x, y, 5, fill=YEL)
    sy = cy - 125 * sc + ((t * 1.6) % 1.0) * 250 * sc
    ln(d, [(cx - 110 * sc, sy), (cx + 110 * sc, sy)], YEL, 6, cap=False)
    return d

def scene_dots(img, d, t):
    tl = t - 2.0
    phone(d, 360, 340, 0.62)
    cx, cy, sc = 360, 640, 0.95
    face(d, cx, cy, sc, mix(BG, INK, 0.55), 5, smile=False)
    pts = face_pts(cx, cy, sc, 13, 15)
    n = int(len(pts) * clamp(tl / 1.8))
    for k, (x, y, u, v) in enumerate(pts[:n]):
        if k % 9 == 0 and k > n - 30: ln(d, [(360, 420), (x, y)], mix(BG, YEL, 0.5), 2, cap=False)
        ell(d, x, y, 5.5, fill=YEL)
    if t > 3.4:
        label(d, 360, 800, "~ thousands of dots", 32 * pop(t, 3.4) + 0.01, DARK, WHITE)
    return d

def scene_depth(img, d, t):
    tl = t - 4.96
    cx, cy = 360, 520
    p = eo3(tl / 1.0)
    # contour rings of a depth map: nose is closest (bright), edges far (dark)
    for k in range(9, -1, -1):
        r = k / 9
        col = mix(DARK, YEL, 1 - r) if True else INK
        ell(d, cx, cy + (r - 0.6) * 0 + 14 * (1 - r), 100 * (0.15 + 0.85 * r) * p + 1, 125 * (0.15 + 0.85 * r) * p + 1, fill=col)
    for sx in (-1, 1): ell(d, cx + sx * 38, cy - 22, 7, fill=DARK)
    # tiny sculpture: wobble mesh lines
    if t > 6.2:
        q = pop(t, 6.2)
        for j in range(-5, 6):
            yy = cy + j * 22
            wv = 100 * math.sqrt(max(0, 1 - (j * 22 / 125) ** 2))
            ln(d, [(cx - wv * q, yy + math.sin(tl * 4 + j) * 3), (cx + wv * q, yy + math.sin(tl * 4 + j + 1) * 3)], INK, 2.5, cap=False)
        label(d, 360, 760, "DEPTH MAP", 40 * q + 0.01, DARK, WHITE)
    return d

def scene_ir(img, d, t):
    tl = t - 8.15
    dark = clamp((t - 10.0) / 0.8)
    rr(d, (0, 0, W, H), 0, fill=mix(BG, DARK, 0.75 * dark))
    # camera
    cx = 130
    ell(d, cx, 470, 58, fill=DARK); ell(d, cx, 470, 38, fill=mix(BG, INK, 0.3)); ell(d, cx, 470, 14, fill=YEL if int(t * 6) % 2 == 0 else INK)
    tx(d, cx, 560, "IR camera", 26, INK)
    # beam
    for i in range(7):
        ph = (tl * 1.4 + i / 7) % 1.0
        x = cx + 70 + ph * 270
        ell(d, x, 470 + math.sin(i * 2) * 25 * ph, 6, fill=YEL)
    face(d, 520, 470, 0.9, YEL if dark > 0.5 else INK, 7, smile=False)
    if t > 9.8:
        p = pop(t, 9.8)
        # moon
        ell(d, 330, 250, 36 * p + 0.01, fill=WHITE)
        ell(d, 346, 240, 32 * p + 0.01, fill=mix(BG, DARK, 0.75 * dark))
        label(d, 360, 740, "WORKS IN THE DARK", 38 * p + 0.01, YEL, DARK)
    return d

def scene_enclave(img, d, t):
    tl = t - 12.2
    cx, cy = 360, 500
    p = pop(t, 12.2)
    for i in (-2, -1, 0, 1, 2):
        ln(d, [(cx + i * 36, cy - 118 * p), (cx + i * 36, cy - 90 * p)], INK, 7 * p + 0.1)
        ln(d, [(cx + i * 36, cy + 90 * p), (cx + i * 36, cy + 118 * p)], INK, 7 * p + 0.1)
        ln(d, [(cx - 118 * p, cy + i * 36), (cx - 90 * p, cy + i * 36)], INK, 7 * p + 0.1)
        ln(d, [(cx + 90 * p, cy + i * 36), (cx + 118 * p, cy + i * 36)], INK, 7 * p + 0.1)
    rr(d, (cx - 90 * p, cy - 90 * p, cx + 90 * p, cy + 90 * p), 18, fill=DARK)
    lock(d, cx, cy + 4, 1.3 * p, YEL)
    # digits stream in
    for i in range(10):
        ph = (tl * 0.9 + i * 0.1) % 1.0
        s = "".join("01"[(i * 7 + int(tl * 8) + k) % 2] for k in range(4))
        tx(d, 80 + ph * 220, 300 + (i % 5) * 52 + 200, s, 28, YEL if i % 2 else INK)
    if t > 13.0:
        label(d, 360, 740, "face → math", 40 * pop(t, 13.0) + 0.01, DARK, WHITE)
    return d

def scene_stays(img, d, t):
    tl = t - 14.18
    phone(d, 220, 500, 1.15)
    lock(d, 220, 520, 1.5, YEL)
    tx(d, 220, 700, "encrypted", 28, INK)
    # cloud on the right
    if t > 17.28:
        p = pop(t, 17.28)
        cloud(d, 520, 440, 1.2 * p + 0.01, INK)
        # data tries to leave and bounces at 18.2
        ph = clamp((t - 17.6) / 1.0)
        bx = 300 + 140 * (math.sin(ph * math.pi) if ph < 1 else 0) * 0.8
        if 17.6 < t < 18.9: ell(d, bx + 40, 470, 12, fill=YEL)
        if t > 18.2: xmark(d, 380, 470, 0.8 * pop(t, 18.2) + 0.01, DARK, 14)
        if t > 19.3:
            label(d, 520, 600, "never backed up", 28 * pop(t, 19.3) + 0.01, DARK, WHITE)
    return d

def scene_key(img, d, t):
    tl = t - 20.97
    # mold block with key-shaped cavity (left), photo (right, crossed)
    p = pop(t, 21.0)
    rr(d, (80, 330, 320, 620), 20, fill=DARK)
    kx, ky = 200, 470
    ell(d, kx - 50, ky, 36, fill=BG); rr(d, (kx - 30, ky - 9, kx + 80, ky + 9), 0, fill=BG)
    for i in range(3): rr(d, (kx + 25 + i * 20, ky + 9, kx + 38 + i * 20, ky + 34 - (i % 2) * 8), 0, fill=BG)
    tx(d, 200, 680, "mold", 34 * p + 0.01, INK)
    if t > 21.9:
        q = pop(t, 21.9)
        rr(d, (400, 350, 640, 590), 14, fill=WHITE, outline=DARK, w=8)
        face(d, 520, 465, 0.55 * q + 0.01, DARK, 7)
        tx(d, 520, 680, "photo", 34 * q + 0.01, INK)
        if t > 22.5: xmark(d, 520, 470, 1.6 * pop(t, 22.5) + 0.01, STAMPC if STAMPC != DARK else YEL, 16)
    return d

def scene_payoff(img, d, t):
    tl = t - 23.6
    cx, cy = 360, 500
    if t < 24.9:
        p = pop(t, 23.7)
        rr(d, (cx - 120, cy - 150, cx + 120, cy + 150), 14, fill=WHITE, outline=DARK, w=8)
        face(d, cx, cy, 0.7 * p + 0.01, DARK, 7)
        if t > 24.3: xmark(d, cx, cy, 2.0 * pop(t, 24.3) + 0.01, YEL, 18)
    else:
        q = pop(t, 24.9)
        # contour shape pulsing
        for k in range(9, -1, -1):
            r = k / 9
            ell(d, cx, cy + 14 * (1 - r), (100 * (0.15 + 0.85 * r)) * q * (1 + 0.02 * math.sin(tl * 6)) + 1, (125 * (0.15 + 0.85 * r)) * q + 1, fill=mix(DARK, YEL, 1 - r))
        if t > 27.2: label(d, 360, 770, "IT'S A SHAPE", 46 * pop(t, 27.2) + 0.01, HI, HIINK, padx=28)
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
    p = pop(t, 28.02, 0.4)
    logo(d, 220, 760, 62 * p + 0.01)
    tx(d, 290, 760, "PlainBytes", 56 * p + 0.01, INK, 'lm')
    return d

CUTS = [2.0, 4.96, 8.15, 12.2, 14.18, 20.97, 23.6, 28.02]

def render_frame(t, idx=0):
    img = Image.new('RGB', (W * S, H * S), BG)
    d = ImageDraw.Draw(img)
    if t < 2.0: d = scene_hook(img, d, t)
    else:
        if t < 4.96: d = scene_dots(img, d, t)
        elif t < 8.15: d = scene_depth(img, d, t)
        elif t < 12.2: d = scene_ir(img, d, t)
        elif t < 14.18: d = scene_enclave(img, d, t)
        elif t < 20.97: d = scene_stays(img, d, t)
        elif t < 23.6: d = scene_key(img, d, t)
        elif t < 28.02: d = scene_payoff(img, d, t)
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

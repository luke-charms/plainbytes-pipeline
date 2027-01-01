#!/usr/bin/env python3
"""PlainBytes Short: Myth - Bluetooth version doesn't decide sound. 720x1280 30fps.
Usage: python3 -I make_btver.py preview DIR t1 t2 ... | python3 -I make_btver.py render out_silent.mp4"""
import math, os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import hook

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'btver'
PAL = hook.pick_palette(SLUG)
VO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voiceover_btver.wav.json')))
ST, EN = VO['starts'], VO['ends']
DUR = round(EN[-1] + 0.9, 2)
WHITE = (255, 255, 255); DARK = (17, 17, 17); GREY = (176, 184, 190); LGREY = (225, 230, 233)
RED = (235, 60, 60); GREEN = (40, 190, 90); YEL = (255, 214, 10); BLUE = (40, 110, 255)
FAV = [(235, 60, 60), (40, 110, 255), (255, 170, 0), (40, 190, 90), (150, 80, 230), (0, 180, 200)]
INTER = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
_fc = {}
def F(sz):
    k = max(1, int(sz * S))
    if k not in _fc: _fc[k] = ImageFont.truetype(INTER, k)
    return _fc[k]
def cl(x, a=0., b=1.): return max(a, min(b, x))
def pr(t, a, d): return cl((t - a) / d)
def eob(t, s=1.70158):
    t = cl(t) - 1; return 1 + (s + 1) * t ** 3 + s * t ** 2
def rr(d, b, r, fill=None, outline=None, w=0):
    d.rounded_rectangle([b[0] * S, b[1] * S, b[2] * S, b[3] * S], radius=max(0, r * S), fill=fill, outline=outline, width=round(w * S))
def ell(d, cx, cy, rx, ry=None, fill=None, outline=None, w=0):
    ry = rx if ry is None else ry
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill, outline=outline, width=round(w * S))
def ln(d, pts, fill, w):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, round(w * S)), joint='curve')
def T(d, x, y, s, sz, fill=WHITE, anchor='mm'):
    d.text((x * S, y * S), s, font=F(sz), fill=fill, anchor=anchor)
def tw(s, sz): return F(sz).getlength(s) / S

def label(d, x, y, s, t0, t, sz=40, fill=None, ink=None):
    """pop-in label pill centred at x,y"""
    p = eob(pr(t, t0, .25))
    if p <= 0: return
    w = tw(s, sz * p) + 44 * p; h = sz * 1.5 * p
    rr(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), h / 2, fill=fill or DARK)
    T(d, x, y, s, sz * p, ink or WHITE)

def title(d, s):
    T(d, 360, 110, s, 54, PAL['ink'])

def zzz(d, x, y, t, sz=34):
    for i in range(3):
        ph = (t * 0.9 + i / 3) % 1
        T(d, x + ph * 26 + i * 6, y - ph * 60, 'z', sz * (0.6 + 0.4 * ph), (90, 100, 110))

def tab(d, x, y, w, h, i, asleep=False, active=False, t=0, wob=0):
    col = FAV[i % len(FAV)]
    fill = (233, 237, 240) if asleep else WHITE
    rr(d, (x, y + wob, x + w, y + h + wob), 8, fill=fill, outline=(BLUE if active else None), w=3)
    ell(d, x + w / 2, y + h / 2 + wob, min(w, h) * 0.22, fill=GREY if asleep else col)

def window(d, x0, y0, w, h, n, asleep=(), active=None, t=0, shake=0, body=None):
    wob = math.sin(t * 55) * shake
    x0 += wob
    rr(d, (x0, y0, x0 + w, y0 + h), 22, fill=WHITE, outline=DARK, w=4)
    rr(d, (x0, y0, x0 + w, y0 + 62), 22, fill=LGREY)
    d.rectangle([x0 * S, (y0 + 36) * S, (x0 + w) * S, (y0 + 62) * S], fill=LGREY)
    gap = 5; tw_ = (w - 24 - gap * (n - 1)) / n
    for i in range(n):
        tab(d, x0 + 12 + i * (tw_ + gap), y0 + 14, tw_, 44, i, asleep=(i in asleep), active=(i == active))
    return x0

def membar(d, x, y, w, frac, t=0, pulse=False):
    rr(d, (x, y, x + w, y + 44), 12, fill=LGREY, outline=DARK, w=3)
    f = frac * (1 + (0.03 * math.sin(t * 14) if pulse else 0))
    if f > 0.02: rr(d, (x + 4, y + 4, x + 4 + (w - 8) * cl(f), y + 40), 9, fill=RED if frac > .5 else GREEN)
    T(d, x - 12, y + 22, 'MEMORY', 24, DARK, 'rm')

def page(d, x0, y0, x1, y1, a=1.0):
    c = (int(255 - 60 * a), int(255 - 50 * a), int(255 - 40 * a))
    for i in range(5):
        yy = y0 + 20 + i * 34
        rr(d, (x0 + 20, yy, x1 - 20 - (i % 2) * 90, yy + 18), 8, fill=c)

def cursor(d, x, y, sz=1.0):
    pts = [(0, 0), (0, 34), (9, 26), (16, 40), (23, 37), (16, 24), (28, 24)]
    d.polygon([((x + px * sz) * S, (y + py * sz) * S) for px, py in pts], fill=DARK, outline=WHITE)


# ---------------- scenes (t = seconds since scene start) ----------------
def bg(d): d.rectangle((0, 0, W * S, H * S), fill=PAL['bg'])
def badge(d, x, y, s, sz=64, fill=None, ink=None, pulse=0.0):
    k = 1 + pulse
    w = tw(s, sz * k) + 56; h = sz * 1.6 * k
    rr(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), 22, fill=fill or DARK); T(d, x, y, s, sz * k, ink or WHITE)
def bt(d, x, y, r, col=WHITE):
    """Bluetooth rune in a circle"""
    ell(d, x, y, r, fill=BLUE)
    p = [(-.3, -.35), (.3, .3), (0, .55), (0, -.55), (.3, -.3), (-.3, .35)]
    ln(d, [(x + px * r * .9, y + py * r * .9) for px, py in p], col, max(3, r * .12))
def headphones(d, x, y, sc=1.0, t=0, bob=0):
    y += math.sin(t * 6) * bob
    d.arc([(x - 90 * sc) * S, (y - 110 * sc) * S, (x + 90 * sc) * S, (y + 70 * sc) * S], 180, 360, fill=DARK, width=int(14 * sc * S))
    rr(d, (x - 120 * sc, y - 20 * sc, x - 62 * sc, y + 70 * sc), 22 * sc, fill=DARK)
    rr(d, (x + 62 * sc, y - 20 * sc, x + 120 * sc, y + 70 * sc), 22 * sc, fill=DARK)
def phone_(d, x, y, sc=1.0, shake=0):
    x += shake
    rr(d, (x - 55 * sc, y - 95 * sc, x + 55 * sc, y + 95 * sc), 16 * sc, fill=DARK)
    rr(d, (x - 46 * sc, y - 82 * sc, x + 46 * sc, y + 78 * sc), 8 * sc, fill=(60, 72, 96))
def waves(d, x, y, t, n=3, col=None, dr=1):
    for i in range(n):
        ph = (t * 1.2 + i / n) % 1
        r = 20 + ph * 70; a = 1 - ph
        d.arc([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], -50 if dr > 0 else 130, 50 if dr > 0 else 230,
              fill=col or DARK, width=int(6 * S * (0.4 + a)))
def wave(d, x0, x1, y, amp, t, col, n=44, w=6):
    pts = [(x0 + (x1 - x0) * i / n, y + amp * math.sin(i * .9 + t * 9) * (0.4 + 0.6 * math.sin(i * .37 + 1))) for i in range(n + 1)]
    ln(d, pts, col, w)
def chip(d, x, y, s, fill, ink=WHITE, sz=36, pop=1.0):
    badge(d, x, y, s, sz * pop, fill, ink)

def sc_hook(img, d, t):
    hook.draw_hook(img, d, t, "Bluetooth 5.3 doesn't mean better sound", ["doesn't"], PAL, S, W, H)
    x0, y0, x1, y1 = hook.OBJECT_BOX
    cx, cy = 360, (y0 + y1) / 2 + 20
    headphones(d, cx, cy, 1.5, t, bob=4)
    bt(d, cx, cy + 5, 34)
    badge(d, 560, y0 + 35, '5.3', 66, PAL['hi'], PAL['hi_ink'], pulse=0.08 * math.sin(t * 9))
    waves(d, 150, cy + 10, t, 3, PAL['accent'], -1)

def sc_ver(img, d, t):
    bg(d); title(d, 'Just a version number')
    for i, v in enumerate(['5.0', '5.2', '5.3', '5.4']):
        p = eob(pr(t, i * 0.3, .3))
        if p > 0: badge(d, 200 + (i % 2) * 320, 340 + (i // 2) * 170, v, 70 * p, WHITE, DARK)
    label(d, 360, 720, 'Not a sound score', 1.4, t, 42, fill=RED)

def sc_codec(img, d, t):
    bg(d)
    p = eob(pr(t, 0, .3))
    T(d, 360, 480, 'CODEC', 150 * p, PAL['ink'])
    rr(d, (360 - 250 * p, 570, 360 + 250 * p, 590), 10, fill=PAL['accent'])
    label(d, 360, 690, 'the real decider', 0.45, t, 42)

def sc_squeeze(img, d, t):
    bg(d); title(d, 'The codec')
    phone_(d, 130, 470, 1.2)
    headphones(d, 590, 470, 1.0)
    # note blocks travel, shrink through the squeezer
    rr(d, (290, 390, 430, 550), 18, fill=DARK); T(d, 360, 470, 'CODEC', 30, WHITE)
    for k in range(5):
        ph = (t * 0.8 + k / 5) % 1
        x = 190 + ph * 340
        sz = 44 if x < 290 else 20 if x > 430 else 44 - 24 * (x - 290) / 140
        rr(d, (x - sz / 2, 470 - sz / 2, x + sz / 2, 470 + sz / 2), 6, fill=YEL if x < 290 else PAL['accent'])
    label(d, 360, 720, 'Squeezes music to send it', 0.4, t, 38)

def sc_both(img, d, t):
    bg(d); title(d, 'Both must match')
    phone_(d, 160, 470, 1.2); headphones(d, 560, 470, 1.0)
    p = eob(pr(t, .2, .3)); chip(d, 160, 650, 'AAC', BLUE, pop=p)
    p = eob(pr(t, .7, .3)); chip(d, 560, 650, 'AAC', BLUE, pop=p)
    if t > 1.3:
        p = eob(pr(t, 1.3, .3)); ln(d, [(310, 650), (360, 650)], GREEN, 10); ln(d, [(410, 650), (360, 650)], GREEN, 10)
        ell(d, 360, 650, 30 * p, fill=GREEN); ln(d, [(348, 650), (358, 662), (374, 638)], WHITE, 7)
    label(d, 360, 780, 'Same codec = it works', 1.6, t, 38, fill=GREEN, ink=DARK)

def sc_fall(img, d, t):
    bg(d); title(d, 'No match?')
    phone_(d, 160, 440, 1.2); headphones(d, 560, 440, 1.0)
    chip(d, 160, 610, 'LDAC', BLUE); chip(d, 560, 610, 'AAC', (150, 80, 230))
    if t > 0.5:
        p = eob(pr(t, 0.5, .3)); T(d, 360, 610, '≠', 80 * p, RED)
    if t > 1.5:
        p = eob(pr(t, 1.5, .35))
        rr(d, (360 - 190 * p, 710 - 60 * p, 360 + 190 * p, 710 + 60 * p), 24, fill=DARK)
        T(d, 360, 710, 'SBC', 70 * p, YEL)
        label(d, 360, 810, 'the basic fallback', 2.0, t, 36, fill=WHITE, ink=DARK)

def sc_basic(img, d, t):
    bg(d); title(d, 'Brand new, still basic')
    phone_(d, 360, 400, 1.3)
    badge(d, 360, 640, 'Bluetooth 5.3', 56, WHITE, DARK)
    for i in range(5):
        on = i < 2
        rr(d, (210 + i * 64, 790 - (i * 14 + 30), 250 + i * 64, 790), 8, fill=(PAL["accent"] if on else WHITE))
    label(d, 360, 835, 'Sound: basic', 0.8, t, 40, fill=RED)

def sc_feat(img, d, t):
    bg(d); title(d, 'Version = features')
    rr(d, (70, 260, 350, 700), 24, fill=WHITE, outline=DARK, w=4); T(d, 210, 310, 'VERSION', 38, DARK)
    for i, s in enumerate(['Range', 'Features']):
        p = eob(pr(t, 0.15 + i * .5, .3)); label(d, 210, 420 + i * 100, s, 0.15 + i * .5, t, 34, fill=BLUE)
    rr(d, (370, 260, 650, 700), 24, fill=DARK); T(d, 510, 310, 'CODEC', 38, YEL)

def sc_shape(img, d, t):
    bg(d); title(d, 'Codecs shape the sound')
    rr(d, (370, 260, 650, 700), 24, fill=DARK); T(d, 510, 310, 'CODEC', 38, YEL)
    rr(d, (70, 260, 350, 700), 24, fill=WHITE, outline=DARK, w=4); T(d, 210, 310, 'VERSION', 38, DARK)
    wave(d, 390, 630, 500, 90 * eob(pr(t, 0, .4)), t, YEL, w=7)
    label(d, 210, 500, 'range', 0.1, t, 34, fill=BLUE)

def sc_box(img, d, t):
    bg(d); title(d, 'Check the codec')
    shake = 4 * math.sin(t * 30) * (1 if t < 1.0 else 0.2)
    rr(d, (130 + shake, 270, 590 + shake, 560), 20, fill=WHITE, outline=DARK, w=5)
    T(d, 360 + shake, 370, 'BLUETOOTH 5.3', 46, DARK); T(d, 360 + shake, 450, '!!! NEW !!!', 44, RED)
    # magnifier lands on CODEC
    p = eob(pr(t, 1.2, .4))
    if p > 0:
        ell(d, 360, 700, 78 * p, fill=None, outline=DARK, w=10)
        ln(d, [(410, 750), (470, 810)], DARK, 12)
        T(d, 360, 700, 'CODEC?', 24 * p, PAL['ink'])
    label(d, 360, 830 if False else 650, 'Look inside the specs', 2.0, t, 36) if False else None

def sc_end(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=DARK)
    p = eob(pr(t, 0, .35))
    rr(d, (360 - 90 * p, 430 - 90 * p, 360 + 90 * p, 430 + 90 * p), 28 * p, fill=PAL['bg'])
    T(d, 360, 430, 'PB', 90 * p, DARK)
    T(d, 360, 600, 'PlainBytes', 72, WHITE)
    T(d, 360, 690, 'Follow PlainBytes', 40, PAL['bg'])

SCENES = [(0, ST[1], sc_hook), (ST[1], ST[2], sc_ver), (ST[2], ST[3], sc_codec), (ST[3], ST[4], sc_squeeze),
          (ST[4], ST[5], sc_both), (ST[5], ST[6], sc_fall), (ST[6], ST[7], sc_basic), (ST[7], ST[8], sc_feat),
          (ST[8], ST[9], sc_shape), (ST[9], ST[10], sc_box), (ST[10], 1e9, sc_end)]

# captions: auto-chunk each line (except the last) into <=3-word pieces over the spoken span
def build_caps():
    caps = []
    for i, line in enumerate(VO['lines'][:-1]):
        ws = line.split(); ch = [ws[j:j + 3] for j in range(0, len(ws), 3)]
        if len(ch) > 1 and len(ch[-1]) == 1: ch[-2:] = [ch[-2] + ch[-1]]
        tot = sum(len(' '.join(c)) for c in ch); a = ST[i]
        for c in ch:
            sp = (EN[i] - ST[i]) * len(' '.join(c)) / tot
            caps.append((a, a + sp, ' '.join(c))); a += sp
    return caps
CAPS = build_caps()

def caption(d, t):
    for a, b, s in CAPS:
        if a <= t < b + 0.12:
            words = s.upper().split(); key = max(words, key=len)
            sz = 54; wtot = sum(tw(w, sz) for w in words) + 16 * (len(words) - 1)
            while wtot > 580 and sz > 30:
                sz -= 2; wtot = sum(tw(w, sz) for w in words) + 16 * (len(words) - 1)
            rr(d, (360 - wtot / 2 - 26, 870, 360 + wtot / 2 + 26, 950), 20, fill=DARK)
            x = 360 - wtot / 2
            for w in words:
                T(d, x, 910, w, sz, YEL if w == key else WHITE, 'lm'); x += tw(w, sz) + 16
            return

def frame(t):
    img = Image.new('RGB', (W * S, H * S), PAL['bg']); d = ImageDraw.Draw(img)
    for a, b, fn in SCENES:
        if a <= t < b:
            fn(img, d, t - a); break
    if t < ST[10] - 0.05: caption(d, t)
    return img.resize((W, H), Image.LANCZOS)

if __name__ == '__main__':
    if sys.argv[1] == 'preview':
        os.makedirs(sys.argv[2], exist_ok=True)
        for t in sys.argv[3:]:
            frame(float(t)).save(f'{sys.argv[2]}/f_{float(t):05.2f}.png')
    else:
        out = sys.argv[2]; tmp = out.replace('.mp4', '_tmp.mp4')
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                              '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)):
            p.stdin.write(frame(i / FPS).tobytes())
        p.stdin.close(); p.wait(); os.rename(tmp, out); print('DUR', DUR)

#!/usr/bin/env python3
"""PlainBytes Short: Myth - inactive tabs aren't eating your memory. 720x1280 30fps.
Usage: python3 -I make_tabs.py preview DIR t1 t2 ... | python3 -I make_tabs.py render out_silent.mp4"""
import math, os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import hook

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'tabs'
PAL = hook.pick_palette(SLUG)
VO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voiceover_tabs.wav.json')))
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
def sc_hook(img, d, t):
    hook.draw_hook(img, d, t, "Your inactive tabs aren't eating your memory", ["aren't"], PAL, S, W, H)
    x0, y0, x1, y1 = hook.OBJECT_BOX
    shake = 5 * math.exp(-t * 0.8)
    y0 += 50
    wx = window(d, x0, y0, x1 - x0, y1 - y0, 12, t=t, shake=shake)
    page(d, x0, y0 + 70, x1, y1 - 50)
    membar(d, x0 + 130, y1 - 62, 380, 1.0, t, True)

def sc_sleep(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, 'Memory Saver')
    n = 12
    asleep = {i for i in range(n) if t > 0.25 + i * 0.1}
    window(d, 70, 260, 580, 330, n, asleep=asleep, t=t)
    page(d, 70, 330, 650, 590, 1 - len(asleep) / n)
    for i in sorted(asleep)[-4:]:
        zzz(d, 90 + i * 47, 285, t + i * .13, 28)
    membar(d, 200, 640, 400, 1 - len(asleep) / n * 0.85, t)
    label(d, 360, 760, 'Tabs fall asleep', 0.9, t, 42)

def sc_unload(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, 'Inactive tab')
    window(d, 70, 260, 580, 300, 6, asleep={2}, active=2, t=t)
    gone = pr(t, 1.7, 0.7)
    if gone < 1:
        page(d, 70, 330, 650, 560, 1 - gone)
    else:
        T(d, 360, 440, 'zzz', 64, GREY)
    label(d, 360, 660, 'Tab stays on screen', 0.15, t, 40) if t < 3.4 else None
    label(d, 360, 740, 'Page unloaded', 1.7, t, 40, fill=RED) if t < 3.4 else None
    if t > 3.4:
        for k in range(5):
            p = pr(t, 3.4 + k * 0.2, 0.9)
            if 0 < p < 1:
                x = 360 + (90 * k - 180) * (1 - p) + 0; y = 430 + p * 200
                rr(d, (x - 22, y - 14, x + 22, y + 14), 6, fill=GREEN)
        label(d, 360, 740, 'Memory back to your PC', 3.5, t, 38, fill=GREEN, ink=DARK) if t > 3.5 else None

def sc_shop(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, 'Like a shop')
    rr(d, (120, 250, 600, 700), 18, fill=WHITE, outline=DARK, w=5)
    rr(d, (100, 215, 620, 270), 14, fill=DARK); T(d, 360, 243, 'SHOP', 34, WHITE)
    for r in range(2):
        for c in range(3):
            k = r * 3 + c
            x = 150 + c * 148; y = 300 + r * 185
            on = t < 0.5 + k * 0.28
            rr(d, (x, y, x + 128, y + 160), 12, fill=(255, 226, 120) if on else (60, 66, 80), outline=DARK, w=3)
    label(d, 360, 780, 'Empty room = lights off', 0.4, t, 38) if t < 1.9 else label(d, 360, 780, 'Asleep tab = memory freed', 1.9, t, 38, fill=GREEN, ink=DARK)

def sc_reload(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, 'Click it')
    awake = t > 0.7
    window(d, 70, 260, 580, 300, 6, asleep=({2} if not awake else set()), active=2, t=t)
    if not awake:
        T(d, 360, 440, 'zzz', 64, GREY)
    elif t < 1.5:
        a = (t - 0.7) * 8
        for k in range(8):
            ang = a + k * math.pi / 4
            ell(d, 360 + 42 * math.cos(ang), 440 + 42 * math.sin(ang), 8 - k * .6, fill=BLUE)
    else:
        page(d, 70, 330, 650, 560, pr(t, 1.5, .3))
    cx = 250 + 18 * (1 - pr(t, 0.0, 0.6)) * 4; cy = 150 + 120 * pr(t, 0.0, 0.6)
    cursor(d, 70 + 12 + 2 * (580 - 24 - 25) / 6 + 25 - 18 + 0 * cx, 300 + 0 * cy + (1 - pr(t, 0, .6)) * 90)
    if 0.55 < t < 0.95: ell(d, 70 + 12 + 2 * 92 + 40, 300, 22 + (t - .55) * 90, fill=None, outline=BLUE, w=3)
    label(d, 360, 680, 'Reloads in a moment', 1.4, t, 40)

def sc_state(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, 'Same as you left it')
    rr(d, (90, 240, 630, 640), 22, fill=WHITE, outline=DARK, w=4)
    rr(d, (120, 280, 560, 350), 12, fill=LGREY, outline=DARK, w=3)
    msg = 'hello wor'; n = int(cl(t / 1.0) * len(msg))
    T(d, 140, 315, msg[:n] + ('|' if int(t * 3) % 2 == 0 else ''), 34, DARK, 'lm')
    for i in range(4):
        rr(d, (120, 390 + i * 50, 480 - (i % 2) * 70, 410 + i * 50), 8, fill=LGREY)
    rr(d, (592, 280, 608, 600), 8, fill=LGREY)
    ty = 300 + 120 * eob(pr(t, 0.3, .5))
    rr(d, (592, ty, 608, ty + 90), 8, fill=BLUE)
    label(d, 360, 720, 'Scroll spot saved', 0.5, t, 38, fill=GREEN, ink=DARK)
    label(d, 360, 800, 'Typed text saved', 1.5, t, 38, fill=GREEN, ink=DARK)

def sc_awake(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, 'The tab you use')
    window(d, 70, 260, 580, 300, 6, asleep={0, 1, 3, 4, 5}, active=2, t=t)
    page(d, 70, 330, 650, 560, 1)
    r = 14 + 8 * math.sin(t * 8)
    ell(d, 70 + 12 + 2 * 94 + 45, 282, 30 + r, fill=None, outline=BLUE, w=4)
    label(d, 360, 660, 'In use = stays awake', 0.2, t, 40, fill=BLUE)
    label(d, 360, 740, 'Others sleep', 1.1, t, 38)

def sc_forty(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=PAL['bg']); title(d, '40 tabs open')
    cols, rows = 8, 5
    for k in range(40):
        r, c = divmod(k, cols)
        x = 80 + c * 70; y = 270 + r * 80
        p = eob(pr(t, k * 0.02, 0.3))
        if p <= 0: continue
        asleep = t > 1.7 and k not in (3, 20)
        rr(d, (x + 35 - 30 * p, y + 28 - 24 * p, x + 35 + 30 * p, y + 28 + 24 * p), 8,
           fill=(233, 237, 240) if asleep else WHITE, outline=DARK, w=2)
        ell(d, x + 35, y + 28, 11 * p, fill=GREY if asleep else FAV[k % 6])
    if t > 1.7: label(d, 360, 720, 'Asleep, not eating memory', 1.7, t, 38, fill=GREEN, ink=DARK)
    label(d, 360, 720, 'Don\'t panic', 0.3, t, 42) if t <= 1.7 else None

def sc_end(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=DARK)
    p = eob(pr(t, 0, .35))
    rr(d, (360 - 90 * p, 430 - 90 * p, 360 + 90 * p, 430 + 90 * p), 28 * p, fill=PAL['bg'])
    T(d, 360, 430, 'PB', 90 * p, DARK)
    T(d, 360, 600, 'PlainBytes', 72, WHITE)
    T(d, 360, 690, 'Follow PlainBytes', 40, PAL['bg'])

SCENES = [(0, ST[1], sc_hook), (ST[1], ST[2], sc_sleep), (ST[2], ST[3], sc_unload), (ST[3], ST[4], sc_shop),
          (ST[4], ST[5], sc_reload), (ST[5], ST[6], sc_state), (ST[6], ST[7], sc_awake), (ST[7], ST[9], sc_forty),
          (ST[9], 1e9, sc_end)]

# captions: auto-chunk each line (except the last) into <=3-word pieces over the spoken span
def build_caps():
    caps = []
    for i, line in enumerate(VO['lines'][:-1]):
        ws = line.split(); ch = [ws[j:j + 3] for j in range(0, len(ws), 3)]
        if len(ch) > 1 and len(ch[-1]) == 1: ch[-2] += ch.pop()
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
    if t < ST[9] - 0.05: caption(d, t)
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

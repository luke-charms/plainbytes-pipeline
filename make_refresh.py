#!/usr/bin/env python3
"""PlainBytes Short: Myth - 120Hz screen isn't always 120Hz. 720x1280 30fps.
Usage: python3 -I make_refresh.py preview DIR t1 t2 ... | python3 -I make_refresh.py render out_silent.mp4"""
import math, os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import hook

W, H, S, FPS = 720, 1280, 2, 30
SLUG = 'refresh'
PAL = hook.pick_palette(SLUG)
VO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voiceover_refresh.wav.json')))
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
def phone_(d, x, y, sc=1.0, shake=0, screen=(60, 72, 96)):
    x += shake
    rr(d, (x - 70 * sc, y - 125 * sc, x + 70 * sc, y + 125 * sc), 20 * sc, fill=DARK)
    rr(d, (x - 60 * sc, y - 110 * sc, x + 60 * sc, y + 108 * sc), 10 * sc, fill=screen)
def hz(v): return f'{int(round(v))}Hz'
def scroller(d, x, y, sc, t, speed):
    """scrolling rows inside a phone screen (clipped by drawing within bounds)"""
    top, bot = y - 105 * sc, y + 103 * sc
    off = (t * speed) % 40
    for i in range(-1, 8):
        yy = top + i * 40 * sc + (off * sc)
        if yy < top or yy + 22 * sc > bot: continue
        rr(d, (x - 48 * sc, yy, x + 48 * sc - (i % 3) * 16 * sc, yy + 22 * sc), 8 * sc, fill=(200, 215, 240))
def flip(d, x, y, t, rate, n=6):
    """flipbook: stack of pages with one flipping"""
    for i in range(n):
        rr(d, (x - 120 + i * 3, y - 90 - i * 3, x + 120 + i * 3, y + 90 - i * 3), 12, fill=WHITE, outline=DARK, w=4)
    ph = (t * rate) % 1
    wdt = 240 * abs(math.cos(ph * math.pi))
    rr(d, (x + 120 - wdt + n * 3, y - 90 - n * 3, x + 120 + n * 3, y + 90 - n * 3), 12, fill=(255, 240, 150), outline=DARK, w=4)
def battery(d, x, y, frac, col):
    rr(d, (x - 150, y - 55, x + 150, y + 55), 20, fill=WHITE, outline=DARK, w=6)
    rr(d, (x + 150, y - 22, x + 172, y + 22), 6, fill=DARK)
    rr(d, (x - 138, y - 43, x - 138 + 276 * cl(frac), y + 43), 12, fill=col)
def zzz(d, x, y, t, sz=40):
    for i in range(3):
        ph = (t * 0.9 + i / 3) % 1
        T(d, x + ph * 30 + i * 8, y - ph * 70, 'z', sz * (0.6 + 0.4 * ph), DARK)

def sc_hook(img, d, t):
    hook.draw_hook(img, d, t, "Your 120Hz screen isn't always 120Hz", ["isn't"], PAL, S, W, H)
    x0, y0, x1, y1 = hook.OBJECT_BOX
    cx, cy = 360, (y0 + y1) / 2 + 20
    v = 120 if int(t * 5) % 2 == 0 else 10 + 110 * abs(math.sin(t * 4))
    phone_(d, cx - 150, cy, 1.05, shake=2 * math.sin(t * 40))
    scroller(d, cx - 150, cy, 1.05, t, 260)
    badge(d, cx + 120, cy - 40, hz(v), 70, PAL['hi'], PAL['hi_ink'], pulse=0.06 * math.sin(t * 12))
    rr(d, (cx + 20, cy + 40, cx + 220, cy + 70), 14, fill=PAL['accent'])
    rr(d, (cx + 20, cy + 40, cx + 20 + 200 * cl(v / 120), cy + 70), 14, fill=RED)

def sc_change(img, d, t):
    bg(d); title(d, 'It keeps changing')
    v = 65 + 55 * math.sin(t * 5)
    badge(d, 360, 430, hz(v), 120, WHITE, DARK)
    rr(d, (110, 600, 610, 640), 20, fill=WHITE, outline=DARK, w=4)
    rr(d, (114, 604, 114 + 492 * cl(v / 120), 636), 16, fill=RED)
    label(d, 360, 730, 'many times a second', 0.5, t, 40)

def sc_range(img, d, t):
    bg(d); title(d, 'Adaptive: 10 to 120Hz')
    # slider sweeps 10 -> 120 -> 10 -> 120 over the long scene
    ph = (t / 1.6) % 2; k = ph if ph < 1 else 2 - ph
    v = 10 + 110 * (0.5 - 0.5 * math.cos(k * math.pi))
    badge(d, 360, 360, hz(v), 110, WHITE, DARK)
    rr(d, (90, 520, 630, 570), 25, fill=WHITE, outline=DARK, w=5)
    rr(d, (96, 526, 96 + 528 * cl(v / 120), 564), 19, fill=PAL['accent'] if PAL['accent'] != DARK else RED)
    T(d, 90, 610, '10Hz', 32, DARK, 'lm'); T(d, 630, 610, '120Hz', 32, DARK, 'rm')
    label(d, 360, 720, "Apple's ProMotion", 1.6, t, 42, fill=BLUE)

def sc_fast(img, d, t):
    bg(d); title(d, 'Scroll fast')
    phone_(d, 200, 520, 1.5); scroller(d, 200, 520, 1.5, t, 700)
    badge(d, 500, 440, '120Hz', 84, RED, WHITE, pulse=0.05 * math.sin(t * 18))
    label(d, 500, 570, 'speeds up', 0.3, t, 40)

def sc_still(img, d, t):
    bg(d); title(d, 'Read a still page')
    phone_(d, 200, 520, 1.5)
    for i in range(6):
        rr(d, (200 - 72, 400 + i * 40, 200 + 72 - (i % 3) * 24, 424 + i * 40), 8, fill=(200, 215, 240))
    v = 120 - 110 * eob(pr(t, 0.1, 0.6))
    badge(d, 500, 440, hz(v), 84, GREEN, DARK)
    label(d, 500, 570, 'slows right down', 0.8, t, 40)

def sc_flipbook(img, d, t):
    bg(d); title(d, 'Like a flipbook')
    flip(d, 330, 520, t, 1.5)
    label(d, 360, 760, 'pages = refreshes', 0.6, t, 40)

def sc_flipfast(img, d, t):
    bg(d); title(d, 'Fast when it moves')
    fast = t < 1.0
    flip(d, 330, 520, t, 6 if fast else 0.8)
    label(d, 360, 760, 'motion = fast' if fast else 'still = slow', 0.05 if fast else 1.05, t, 40, fill=RED if fast else GREEN, ink=WHITE if fast else DARK)

def sc_power(img, d, t):
    bg(d); title(d, 'Fewer refreshes')
    battery(d, 360, 440, 0.35 + 0.5 * eob(pr(t, 0.3, 1.2)), GREEN)
    label(d, 360, 590, 'less power used', 0.8, t, 42, fill=DARK)
    badge(d, 360, 720, '10Hz', 60, WHITE, DARK)

def sc_both(img, d, t):
    bg(d); title(d, 'Smooth + longer battery')
    phone_(d, 200, 520, 1.3); scroller(d, 200, 520, 1.3, t, 400)
    battery(d, 490, 470, 0.95, GREEN)
    label(d, 360, 720, 'best of both', 0.9, t, 42, fill=BLUE)

def sc_slack(img, d, t):
    bg(d); title(d, 'Quietly slacking')
    phone_(d, 360, 500, 1.5, shake=0)
    zzz(d, 470, 380, t)
    badge(d, 360, 775, hz(10 + 5 * math.sin(t * 3)), 64, GREEN, DARK)

def sc_payoff(img, d, t):
    bg(d); title(d, 'Only when it has to be')
    on = int(t * 2.2) % 2 == 0
    badge(d, 360, 460, '120Hz' if on else '10Hz', 130, RED if on else GREEN, WHITE if on else DARK, pulse=0.03 * math.sin(t * 16))
    label(d, 360, 650, 'when you scroll' if on else 'when you read', 0.0, t, 40)

def sc_end(img, d, t):
    d.rectangle((0, 0, W * S, H * S), fill=DARK)
    p = eob(pr(t, 0, .35))
    rr(d, (360 - 90 * p, 430 - 90 * p, 360 + 90 * p, 430 + 90 * p), 28 * p, fill=PAL['bg'])
    T(d, 360, 430, 'PB', 90 * p, DARK)
    T(d, 360, 600, 'PlainBytes', 72, WHITE)
    T(d, 360, 690, 'Follow PlainBytes', 40, PAL['bg'])

SCENES = [(0, ST[1], sc_hook), (ST[1], ST[2], sc_change), (ST[2], ST[3], sc_range), (ST[3], ST[4], sc_fast),
          (ST[4], ST[5], sc_still), (ST[5], ST[6], sc_flipbook), (ST[6], ST[7], sc_flipfast), (ST[7], ST[8], sc_power),
          (ST[8], ST[9], sc_both), (ST[9], ST[10], sc_slack), (ST[10], ST[11], sc_payoff), (ST[11], 1e9, sc_end)]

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
    if t < ST[11] - 0.05: caption(d, t)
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

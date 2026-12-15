#!/usr/bin/env python3
"""PlainBytes opening hook card (retune, Dec 2026).

The first 0-2.5s decide whether a viewer swipes. Analytics (15 Dec 2026): the two hits (~1,045 views)
opened with a bold "you're wrong about this everyday thing" claim; the rest lost ~half the viewers
in the first 3 seconds on a dark, mostly empty first frame.

This module draws a loud, high-contrast hook card that is fully readable on FRAME 0
(no fade-in from an empty screen): a bright full-bleed palette background, the hook claim
in huge type with the key word highlighted, and a "MYTH" stamp that slams in at ~0.35s.
The topic object (phone, router, battery, ...) is drawn by the per-topic make_<slug>.py
inside OBJECT_BOX (y 590-860), on top of this card.

Usage inside make_<slug>.py (frames are drawn at supersample S, like the template):
    import hook
    PAL = hook.pick_palette(SLUG)                # rotates per topic, never the same brown
    def scene1(img, d, t, tl):
        hook.draw_hook(img, d, tl, "Airplane mode doesn't turn off your Wi-Fi", ["doesn't"], PAL, S, W, H)
        # ... draw the familiar object inside hook.OBJECT_BOX (y 590-860), give it motion from t=0
Preview check: python3 -I hook.py out.png  (renders a demo frame at t=0 and t=0.6 side by side)
"""
import hashlib, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

INTER = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'

# High-contrast palettes. bg = full-bleed hook background, ink = hook text, hi = highlight block
# behind the key word, hi_ink = key-word text, stamp = MYTH stamp colour, accent = props/lines.
PALETTES = {
    'electric': dict(bg=(255, 214, 10), ink=(17, 17, 17), hi=(17, 17, 17), hi_ink=(255, 214, 10), stamp=(230, 30, 50), accent=(17, 17, 17)),
    'cobalt':   dict(bg=(28, 76, 255), ink=(255, 255, 255), hi=(255, 230, 0), hi_ink=(17, 17, 17), stamp=(255, 60, 80), accent=(255, 230, 0)),
    'mint':     dict(bg=(0, 214, 160), ink=(10, 25, 30), hi=(10, 25, 30), hi_ink=(255, 255, 255), stamp=(230, 30, 50), accent=(10, 25, 30)),
    'hotpink':  dict(bg=(255, 46, 136), ink=(255, 255, 255), hi=(255, 255, 255), hi_ink=(255, 46, 136), stamp=(20, 20, 20), accent=(255, 240, 120)),
    'night':    dict(bg=(12, 14, 30), ink=(255, 255, 255), hi=(0, 229, 255), hi_ink=(12, 14, 30), stamp=(255, 60, 80), accent=(0, 229, 255)),
    'white':    dict(bg=(246, 246, 242), ink=(17, 17, 17), hi=(255, 70, 40), hi_ink=(255, 255, 255), stamp=(230, 30, 50), accent=(28, 76, 255)),
}
TEXT_TOP = 140          # hook text block starts here (no channel title during the hook)
OBJECT_BOX = (90, 590, 630, 860)   # where the per-topic object goes (x0, y0, x1, y1), unscaled px


def pick_palette(slug):
    """Deterministic per-topic palette so consecutive videos look different."""
    names = sorted(PALETTES)
    return PALETTES[names[int(hashlib.md5(slug.encode()).hexdigest(), 16) % len(names)]]


@lru_cache(maxsize=None)
def _F(px):
    return ImageFont.truetype(INTER, max(1, int(px)))


def _clamp(x): return max(0.0, min(1.0, x))
def _eob(t, s=1.70158):
    t = _clamp(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


def _layout(words, size, maxw, S, hl=frozenset()):
    f = _F(size * S); sp = f.getlength(' ') / S
    lines, cur, curw = [], [], 0.0
    for w in words:
        ww = f.getlength(w) / S + (20 if w.lower().strip('.,!?') in hl else 0)
        if cur and curw + sp + ww > maxw:
            lines.append((cur, curw)); cur, curw = [], 0.0
        curw += (sp if cur else 0) + ww; cur.append(w)
    if cur: lines.append((cur, curw))
    return lines, sp


def draw_hook(img, d, t, text, highlight, pal, S=2, W=720, H=1280, stamp=True, stamp_text='MYTH'):
    """Draw the hook card. t = seconds since the hook scene started (frame 0 => t=0)."""
    d.rectangle((0, 0, W * S, H * S), fill=pal['bg'])
    # hook text: huge, readable at t=0 (starts at 92% scale, settles to 100% by 0.3s)
    sc = 0.92 + 0.08 * _eob(t / 0.3)
    hl = {h.lower().strip('.,!?') for h in highlight}
    size = 78
    words = text.split()
    lines, sp = _layout(words, size, 640, S, hl)
    while len(lines) > 4 and size > 56:
        size -= 4; lines, sp = _layout(words, size, 640, S, hl)
    fs = size * sc; f = _F(fs * S); lh = fs * 1.18
    y = TEXT_TOP + lh / 2
    for ws, lw in lines:
        x = 360 - lw * sc / 2
        for w in ws:
            ww = f.getlength(w) / S
            if w.lower().strip('.,!?') in hl:
                pad = 10; x += pad
                d.rounded_rectangle(((x - pad) * S, (y - lh / 2 + 4) * S, (x + ww + pad) * S, (y + lh / 2 - 4) * S),
                                    radius=12 * S, fill=pal['hi'])
                d.text((x * S, y * S), w, font=f, fill=pal['hi_ink'], anchor='lm')
                x += pad
            else:
                d.text((x * S, y * S), w, font=f, fill=pal['ink'], anchor='lm')
            x += ww + sp * sc
        y += lh
    # MYTH stamp slams in at 0.35s, rotated, with overshoot
    if stamp and t >= 0.35:
        p = _eob((t - 0.35) / 0.25)
        ssz = 64 * (1.6 - 0.6 * p)
        sf = _F(ssz * S)
        tw = sf.getlength(stamp_text)
        pad = 18 * S
        layer = Image.new('RGBA', (int(tw + 2 * pad + 20 * S), int(ssz * S * 1.5 + 2 * pad)), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle((6 * S, 6 * S, layer.width - 6 * S, layer.height - 6 * S), radius=14 * S,
                             outline=pal['stamp'] + (255,), width=int(8 * S))
        ld.text((layer.width / 2, layer.height / 2), stamp_text, font=sf, fill=pal['stamp'] + (255,), anchor='mm')
        layer = layer.rotate(-12, expand=True, resample=Image.BICUBIC)
        cx, cy = 540 * S, (y + 45) * S
        img.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)
    return y  # bottom of the text block (unscaled px), handy for placing the object


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'hook_demo.png'
    S, W, H = 2, 720, 1280
    frames = []
    for i, (name, t) in enumerate((('electric', 0.0), ('cobalt', 0.6), ('night', 0.6))):
        img = Image.new('RGB', (W * S, H * S)); d = ImageDraw.Draw(img)
        draw_hook(img, d, t, "Airplane mode doesn't turn off your Wi-Fi", ["doesn't"], PALETTES[name], S, W, H)
        x0, y0, x1, y1 = OBJECT_BOX
        d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=20 * S, outline=PALETTES[name]['accent'], width=4 * S)
        frames.append(img.resize((W, H), Image.LANCZOS))
    sheet = Image.new('RGB', (W * len(frames), H))
    for i, f in enumerate(frames): sheet.paste(f, (i * W, 0))
    sheet.save(out)
    print('wrote', out)

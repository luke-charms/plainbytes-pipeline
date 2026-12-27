// Helpers for vertical Shorts (loaded when SIZE is taller than wide). Headline y 200-560, picture y 600-1300, captions y 1400, source y 1500.
// Below y 1540 the Shorts interface covers the screen. Beats named hook_* and cta get no captions.
const X = 540;
const HL = (s, p = 1, o = {}) => p > 0 && at(X, 380, .8 + .2 * back(p), 0, () => alpha(p * 4, () => tx(s, 0, 0, o.sz || 118, { max: 940, lh: 1.06, col: o.col })));
const hook = (s, o = {}) => tx(s, X, 400, o.sz || 136, { max: 960, lh: 1.04 });
const from = (s, p = 1) => alpha(p * .75, () => tx('Source: ' + s, X, 1500, 30, { w: 600 }));
const bars = (B, rows, max) => rows.forEach(([v, l, t0, col, dg = 1], i) => { const x = 330 + i * 420, p = out3(B.P(t0, .7)), y0 = 1210, h = 520; rr(x - 130, y0 - h, 260, h, 30, SOFT); rr(x - 130, y0 - h * v / max * p, 260, h * v / max * p, 30, col); tx(l, x, y0 + 52, 46); if (p > 0) tx(pct(v * p, dg), x, y0 - h * v / max * p - 62, 92); });
const pct = (v, d = 0) => v.toFixed(d) + '%';
// spoken words, a few at a time
globalThis.OVERLAY = (b, t) => { if (/^hook_|^cta$/.test(b.id)) return; const l = b.lines.filter(q => t >= q.start - .02).pop(); if (!l || t > l.end + .25) return;
  const ch = [], sum = l.words.reduce((a, w) => a + w[1] + 1, 0); let cur = null, a = 0; for (const [w, v] of l.words) { if (!cur || (cur.s + ' ' + w).length > 17 || /[.,?]$/.test(cur.s)) ch.push(cur = { s: w, a }); else cur.s += ' ' + w; a += v + 1; }
  const at_ = q => lerp(l.start, l.end, q.a / sum), k = ch.filter(q => t >= at_(q) - .02).pop() || ch[0], p = clamp((t - at_(k)) / .12); font(84, 800); const s = k.s.replace(/[.,]$/, '');
  at(X, 1400, .86 + .14 * out3(p), 0, () => { c.textAlign = 'center'; c.lineJoin = 'round'; c.strokeStyle = ink; c.lineWidth = 22; c.strokeText(s, 0, 30); c.fillStyle = white; c.fillText(s, 0, 30); }); };

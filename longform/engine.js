// PlainBytes long-form drawing kit (1920x1080 canvas). Every frame is a pure function of time, so any frame can be
// rendered on its own and the animation follows cues.json: re-voice the script and the picture re-syncs itself.
const [W, H] = globalThis.SIZE || [1920, 1080], TAU = Math.PI * 2;
let c, CUES, BG, INK, HI, SOFT, DARK;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, p) => a + (b - a) * p;
const out3 = p => 1 - (1 - clamp(p)) ** 3;
const io = p => { p = clamp(p); return p < .5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2; };
const back = p => { p = clamp(p) - 1; return 1 + 2.4 * p ** 3 + 1.4 * p ** 2; };
const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const PAL = { yellow: '#FFD60A', cobalt: '#1C4CFF', night: '#1A1247', pink: '#FF2E88', mint: '#00CE9C', orange: '#FF7A1A', red: '#E3202E', paper: '#EEF1FF',
  ink: '#14121F', white: '#FFFFFF', green: '#35D07F', ice: '#BFEBFF', grey: '#8C90A8', amber: '#FFB020' };

// ---- basics
function at(x, y, s, r, f) { if (s <= 0) return; c.save(); c.translate(x, y); if (r) c.rotate(r); c.scale(s, s); f(); c.restore(); }
function alpha(a, f) { if (a <= 0) return; c.save(); c.globalAlpha *= clamp(a); f(); c.restore(); }
function rr(x, y, w, h, r, fill, stroke, lw = 8) { if (w <= 0 || h <= 0) return; c.beginPath(); c.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2)); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.lineWidth = lw; c.stroke(); } }
function circ(x, y, r, fill, stroke, lw = 8) { if (r <= 0) return; c.beginPath(); c.arc(x, y, r, 0, TAU); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.lineWidth = lw; c.stroke(); } }
function ln(pts, col, lw = 8, close, fill) { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); if (close) c.closePath(); c.lineCap = c.lineJoin = 'round'; if (fill) { c.fillStyle = fill; c.fill(); } if (col) { c.strokeStyle = col; c.lineWidth = lw; c.stroke(); } }
function arrow(x0, y0, x1, y1, col, lw = 12, p = 1) { if (p <= 0) return; const X = lerp(x0, x1, p), Y = lerp(y0, y1, p), a = Math.atan2(y1 - y0, x1 - x0), h = lw * 2.6; ln([[x0, y0], [X, Y]], col, lw); ln([[X - h * Math.cos(a - .6), Y - h * Math.sin(a - .6)], [X, Y], [X - h * Math.cos(a + .6), Y - h * Math.sin(a + .6)]], col, lw); }
function font(sz, w = 800) { c.font = `${w} ${sz}px Inter`; c.letterSpacing = sz > 70 ? `${-sz * .022}px` : '0px'; }
function wrap(s, sz, max, w) { font(sz, w); const L = []; for (const para of String(s).split('\n')) { let cur = ''; for (const wd of para.split(' ')) { const n = cur ? cur + ' ' + wd : wd; if (max && cur && c.measureText(n).width > max) { L.push(cur); cur = wd; } else cur = n; } L.push(cur); } return L; }
function tx(s, x, y, sz, o = {}) { // y = vertical centre of the block
  const L = wrap(s, sz, o.max, o.w), lh = sz * (o.lh || 1.12); c.textAlign = o.a || 'center'; c.textBaseline = 'alphabetic'; c.fillStyle = o.col || INK;
  L.forEach((l, i) => c.fillText(l, x, y + (i - (L.length - 1) / 2) * lh + sz * .36)); return L.length * lh; }
function pop(s, x, y, sz, p, o = {}) { if (p <= 0) return; const b = back(p); alpha(p * 3, () => at(x, y, .7 + .3 * b, o.r || 0, () => tx(s, 0, 0, sz, o))); }
function tag(s, x, y, sz, p, o = {}) { if (p <= 0) return; font(sz, 800); const w = c.measureText(s).width + sz * 1.1, h = sz * 1.75; const ox = o.a === 'left' ? w / 2 : 0;
  at(x + ox, y, back(p), o.r || 0, () => { rr(-w / 2, -h / 2, w, h, o.rad ?? sz * .42, o.bg || INK); tx(s, 0, 0, sz, { col: o.col || '#fff' }); }); return w; }
function src(s, p) { alpha(out3(p) * .75, () => tx('Source: ' + s, 80, H - 58, 30, { a: 'left', w: 600 })); }
function head(s, p, o = {}) { alpha(p * 3, () => tx(s, W / 2, 128 + (1 - out3(p)) * 26, o.sz || 76, { max: 1500, col: o.col })); }

// ---- props
function face(x, y, s, mood, t, col = PAL.ink) { at(x, y, s, 0, () => {
  const blink = (t % 3.7) > 3.58 ? .12 : 1;
  if (mood === 'sleep') { for (const q of [-1, 1]) { c.beginPath(); c.arc(q * 34, -8, 14, .15 * Math.PI, .85 * Math.PI); c.strokeStyle = col; c.lineWidth = 8; c.lineCap = 'round'; c.stroke(); } }
  else if (mood === 'dead') for (const q of [-1, 1]) { ln([[q * 34 - 11, -19], [q * 34 + 11, 3]], col, 8); ln([[q * 34 + 11, -19], [q * 34 - 11, 3]], col, 8); }
  else for (const q of [-1, 1]) at(q * 34, -8, 1, 0, () => { c.scale(1, blink); circ(0, 0, 12, col); circ(4, -4, 4, '#fff'); });
  c.beginPath(); c.strokeStyle = col; c.lineWidth = 8; c.lineCap = 'round';
  if (mood === 'happy') c.arc(0, 12, 17, .1 * Math.PI, .9 * Math.PI); else if (mood === 'worry' || mood === 'dead') c.arc(0, 38, 17, 1.15 * Math.PI, 1.85 * Math.PI); else if (mood === 'wow') { c.ellipse(0, 26, 10, 13, 0, 0, TAU); c.fillStyle = col; c.fill(); } else if (mood === 'sleep') c.arc(0, 18, 9, .1 * Math.PI, .9 * Math.PI); else { c.moveTo(-14, 24); c.lineTo(14, 24); }
  c.stroke();
  if (mood === 'worry') { ln([[-48, -34], [-26, -40]], col, 7); ln([[48, -34], [26, -40]], col, 7); } }); }
const lvlCol = l => l > .5 ? PAL.green : l > .22 ? PAL.amber : '#FF4A4A';
// the channel mascot: a battery with a face
function bat(x, y, w, l, o = {}) { const h = o.h || w * .5, b = w * .035, r = h * .2; at(x, y, o.s ?? 1, o.r || 0, () => {
  rr(w / 2 + b * .2, -h * .2, w * .075, h * .4, b, o.frame || PAL.ink); rr(-w / 2, -h / 2, w, h, r, o.back || '#fff', o.frame || PAL.ink, b);
  const iw = w - b * 3.4; c.save(); c.beginPath(); c.roundRect(-w / 2 + b * 1.7, -h / 2 + b * 1.7, iw, h - b * 3.4, r * .6); c.clip(); c.fillStyle = o.col || lvlCol(l); c.fillRect(-w / 2 + b * 1.7, -h / 2, iw * clamp(l), h); c.restore();
  if (o.mood) face(0, 0, w / 300, o.mood, o.t || 0); if (o.label) tx(o.label, 0, 0, o.lsz || h * .4, { col: PAL.ink }); }); }
function phone(x, y, h, o = {}) { const w = h * .49, b = h * .022, r = h * .075; at(x, y, o.s ?? 1, o.r || 0, () => { rr(-w / 2 - b, -h / 2 - b, w + 2 * b, h + 2 * b, r + b, o.body || PAL.ink);
  c.save(); c.beginPath(); c.roundRect(-w / 2, -h / 2, w, h, r); c.clip(); c.fillStyle = o.bg || '#fff'; c.fillRect(-w / 2, -h / 2, w, h); if (o.draw) o.draw(w, h); c.restore(); rr(-w * .14, -h / 2 + h * .025, w * .28, h * .03, 99, o.body || PAL.ink); }); }
const APPC = ['#FF5A5F', '#2D9CFF', '#35D07F', '#FFB020', '#9B5CFF', '#14B8A6', '#FF7A1A', '#EC4899'];
function app(x, y, s, i, o = {}) { at(x, y, s / 100, 0, () => { rr(-50, -50, 100, 100, 24, o.col || APPC[i % 8]); const g = '#fff';
  if (i % 4 === 0) { rr(-28, -26, 56, 40, 12, g); ln([[-14, 8], [-18, 28], [4, 10]], null, 0, 1, g); } else if (i % 4 === 1) { circ(0, -8, 22, g); ln([[-18, 4], [0, 32], [18, 4]], null, 0, 1, g); circ(0, -8, 9, o.col || APPC[i % 8]); }
  else if (i % 4 === 2) { circ(-14, 18, 11, g); circ(18, 12, 11, g); ln([[-6, 18], [-6, -22], [26, -28], [26, 12]], g, 7); } else { rr(-28, -18, 56, 40, 10, g); circ(0, 2, 12, o.col || APPC[i % 8]); rr(-12, -26, 24, 12, 4, g); } }); }
function bolt(x, y, s, col = PAL.yellow, r = 0) { at(x, y, s / 100, r, () => ln([[12, -60], [-34, 10], [-4, 10], [-14, 60], [34, -12], [4, -12]], null, 0, 1, col)); }
function flame(x, y, s, t) { at(x, y, s / 100, 0, () => { for (const [k, col] of [[1, '#FF4A1C'], [.68, '#FF9A1F'], [.38, '#FFE27A']]) { const q = Math.sin(t * 9 + k * 5) * 7; c.beginPath(); c.moveTo(0, 62); c.bezierCurveTo(-62 * k, 62, -56 * k, 4, -20 * k, -30 * k + 20 * (1 - k)); c.bezierCurveTo(-18 * k, -8 * k, -4 * k, -10, q * k, 62 - 150 * k); c.bezierCurveTo(16 * k, -30 * k, 62 * k, 0, 52 * k, 34); c.bezierCurveTo(48 * k, 54, 26 * k, 62, 0, 62); c.fillStyle = col; c.fill(); } }); }
function sun(x, y, r, t, col = PAL.yellow) { for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + t * .25; ln([[x + Math.cos(a) * r * 1.3, y + Math.sin(a) * r * 1.3], [x + Math.cos(a) * r * 1.62, y + Math.sin(a) * r * 1.62]], col, r * .15); } circ(x, y, r, col); }
function moon(x, y, r, col = '#FFE9A8') { c.beginPath(); c.arc(x, y, r, .35 * Math.PI, 1.65 * Math.PI); c.bezierCurveTo(x - r * .25, y - r * .5, x - r * .25, y + r * .5, x + r * Math.cos(.35 * Math.PI), y + r * Math.sin(.35 * Math.PI)); c.fillStyle = col; c.fill(); }
function charger(x, y, s, o = {}) { at(x, y, s / 100, 0, () => { rr(-26, -74, 10, 34, 4, PAL.grey); rr(16, -74, 10, 34, 4, PAL.grey); rr(-50, -46, 100, 104, 20, o.col || '#fff', PAL.ink, 7); if (o.label) tx(o.label, 0, 6, o.lsz || 34, { col: PAL.ink }); else bolt(0, 6, 56, PAL.amber); }); }
function cable(pts, col = PAL.ink, lw = 12, flow, fcol = PAL.yellow) { c.beginPath(); c.moveTo(...pts[0]); c.bezierCurveTo(...pts[1], ...pts[2], ...pts[3]); c.strokeStyle = col; c.lineWidth = lw; c.lineCap = 'round'; c.stroke(); if (flow != null) for (let i = 0; i < 6; i++) { const u = (i / 6 + flow) % 1, v = 1 - u, q = k => v ** 3 * pts[0][k] + 3 * v * v * u * pts[1][k] + 3 * v * u * u * pts[2][k] + u ** 3 * pts[3][k]; circ(q(0), q(1), lw * .85, fcol); } }
function chip(x, y, s, col = PAL.ink, face_ = '#fff') { at(x, y, s / 100, 0, () => { for (let i = -1; i < 2; i++) { rr(i * 26 - 5, -66, 10, 132, 3, col); rr(-66, i * 26 - 5, 132, 10, 3, col); } rr(-48, -48, 96, 96, 16, col); rr(-24, -24, 48, 48, 8, face_); }); }
function pillow(x, y, w, col = '#fff', edge = '#D9DDF2') { const h = w * .34; c.beginPath(); c.moveTo(x - w / 2, y - h / 2); c.bezierCurveTo(x - w * .2, y - h * .85, x + w * .2, y - h * .85, x + w / 2, y - h / 2); c.bezierCurveTo(x + w * .44, y, x + w * .44, y, x + w / 2, y + h / 2); c.bezierCurveTo(x + w * .2, y + h * .72, x - w * .2, y + h * .72, x - w / 2, y + h / 2); c.bezierCurveTo(x - w * .44, y, x - w * .44, y, x - w / 2, y - h / 2); c.fillStyle = col; c.fill(); c.strokeStyle = edge; c.lineWidth = 8; c.stroke(); }
function thermo(x, y, h, p, col = '#FF4A1C') { rr(x - 34, y - h / 2, 68, h, 34, '#fff', PAL.ink, 9); circ(x, y + h / 2 + 20, 62, '#fff', PAL.ink, 9); circ(x, y + h / 2 + 20, 44, col); const f = (h - 30) * clamp(p); rr(x - 18, y + h / 2 - f, 36, f + 24, 18, col); }
function clockf(x, y, r, a, o = {}) { circ(x, y, r, o.bg || '#fff', PAL.ink, r * .09); for (let i = 0; i < 12; i++) { const q = i / 12 * TAU; ln([[x + Math.cos(q) * r * .76, y + Math.sin(q) * r * .76], [x + Math.cos(q) * r * .84, y + Math.sin(q) * r * .84]], PAL.ink, r * .05); } const m = a * 12; ln([[x, y], [x + Math.sin(a) * r * .45, y - Math.cos(a) * r * .45]], PAL.ink, r * .1); ln([[x, y], [x + Math.sin(m) * r * .66, y - Math.cos(m) * r * .66]], '#FF4A4A', r * .06); }
function cross(x, y, s, p, col = '#FF3B4E') { if (p <= 0) return; const a = clamp(p * 2), b = clamp(p * 2 - 1); ln([[x - s, y - s], [x - s + 2 * s * a, y - s + 2 * s * a]], col, s * .34); if (b) ln([[x + s, y - s], [x + s - 2 * s * b, y - s + 2 * s * b]], col, s * .34); }
function tick(x, y, s, p, col = PAL.green) { if (p <= 0) return; const q = clamp(p * 1.6); ln([[x - s, y], [x - s * .25, y + s * .7], ...(q > .4 ? [[lerp(x - s * .25, x + s, (q - .4) / .6), lerp(y + s * .7, y - s * .7, (q - .4) / .6)]] : [])], col, s * .32); }
function people(x, y, s, col) { circ(x, y - s * .55, s * .34, col); c.beginPath(); c.arc(x, y + s * .42, s * .5, Math.PI, 0); c.fillStyle = col; c.fill(); }
function zz(x, y, t, col = INK) { for (let i = 0; i < 3; i++) { const u = (t * .35 + i / 3) % 1; alpha(Math.sin(u * Math.PI), () => tx('z', x + u * 90 + Math.sin(u * 6) * 12, y - u * 150, 40 + u * 44, { col })); } }
const VERD = [['Forget it', PAL.green], ['Small effect', PAL.amber], ['Big deal', '#FF3B4E']];
function gauge(x, y, r, v, o = {}) { // v 0..1 needle
  for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(x, y, r, Math.PI * (1 + i / 3 + .012), Math.PI * (1 + (i + 1) / 3 - .012)); c.strokeStyle = VERD[i][1]; c.globalAlpha *= (o.lit != null && o.lit !== i) ? .35 : 1; c.lineWidth = r * .3; c.lineCap = 'butt'; c.stroke(); c.globalAlpha = 1; }
  const a = Math.PI * (1 + v); at(x, y, 1, a, () => ln([[0, -r * .055], [r * .84, 0], [0, r * .055]], null, 0, 1, o.col || INK)); circ(x, y, r * .1, o.col || INK); }

// ---- reusable full scenes
function mythCard(B, n, claim, art) { const p = B.P(B.b.start, .5), q = B.P(B.L(0) + 1.0, .4); // number first, then the claim
  at(560, 540, back(p), 0, () => art()); const nl = wrap(claim, 118, 800).length; alpha(clamp(p * 3), () => tx('Myth ' + n, 1004, 540 - nl * 63 - 62, 72, { a: 'left', col: HI }));
  alpha(q * 3, () => tx(claim, 1000 + (1 - out3(q)) * 60, 540, 118, { a: 'left', max: 800, lh: 1.06 })); }
function verdict(B, k, line, mood) { const p = B.P(B.b.start, .4), sp = B.P(B.L(0) + .55, .75), v = [1 / 6, .5, 5 / 6][k]; const wob = Math.sin(B.t * 6) * .006;
  at(560, 690, back(p), 0, () => gauge(0, 0, 330, lerp(.02, v, back(sp)) + wob, { lit: sp > .7 ? k : null }));
  if (globalThis.MASCOT) MASCOT(560, 900, 260 * out3(p), k, sp > .7 ? mood : 'flat', B.t); else bat(560, 900, 260, [.95, .62, .16][k], { mood: sp > .7 ? mood : 'flat', t: B.t, s: out3(p) });
  if (sp > .6) { pop(VERD[k][0], 1010, 480, 138, B.P(B.L(0) + 1.0, .35), { a: 'left' }); alpha(B.P(B.L(0) + 1.5, .4), () => tx(line, 1016, 645, 58, { a: 'left', max: 780, w: 700, lh: 1.25 })); } }

// ---- timeline
function setup(cues, SCENES, pal) { CUES = cues; const beats = []; for (const s of cues.sections) for (const b of s.beats) beats.push({ ...b, sec: s.id });
  beats.forEach((b, i) => { b.end = beats[i + 1] ? beats[i + 1].start : cues.duration; if (!SCENES[b.id]) throw 'no scene for ' + b.id; });
  const theme = id => { [BG, INK, HI, SOFT] = pal[id]; };
  const paint = (b, t) => { theme(b.sec); c.fillStyle = BG; c.fillRect(0, 0, W, H); };
  const draw = (b, t) => { theme(b.sec); const B = { t, b, lt: t - b.start, L: i => b.lines[i].start, E: i => b.lines[i].end, P: (t0, d = .45) => clamp((t - t0) / d), on: (i, dl = 0, d = .45) => clamp((t - b.lines[i].start - dl) / d),
    w: (i, s) => { const l = b.lines[i], k = l.text.toLowerCase().indexOf(s.toLowerCase()); if (k < 0) throw `"${s}" not in line ${i} of ${b.id}`; if (l.words) { let n = 0, a = 0, sum = 0; for (const [q, v] of l.words) { if (n < k) a += v + 1; n += q.length + 1; sum += v + 1; } return lerp(l.start, l.end, a / sum); } return lerp(l.start, l.end, k / l.text.length); } };
    const z = 1 + .022 * clamp((t - b.start) / (b.end - b.start)); c.save(); c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2); SCENES[b.id](B); c.restore(); };
  const chrome = (b, t) => { theme(b.sec); if (globalThis.OVERLAY) return OVERLAY(b, t); const m = /^m(\d)$/.exec(b.sec); if (!m) return; const s = cues.sections.find(q => q.id === b.sec), n = +m[1], e = cues.sections[cues.sections.indexOf(s) + 1].start; for (let i = 1; i <= 5; i++) { const x = W - 80 - (6 - i) * 62; rr(x, 1008, 50, 26, 8, null, INK, 5); const f = i < n ? 1 : i > n ? 0 : (t - s.start) / (e - s.start); if (f > 0) rr(x + 5, 1013, 40 * clamp(f), 16, 4, INK); } };
  return t => { t = Math.min(t, cues.duration - .001); let i = beats.findIndex(b => t < b.end); const b = beats[i], pr = beats[i - 1], k = (t - b.start) / .42; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1;
    if (pr && k < 1 && pr.sec === b.sec) { const e = io(k); paint(b, t); c.save(); c.translate(-W * e, 0); draw(pr, t); c.restore(); c.save(); c.translate(W * (1 - e), 0); draw(b, t); c.restore(); chrome(b, t); }
    else if (pr && k < 1.4 && pr.sec !== b.sec) { const e = io(k / 1.4); paint(pr, t); draw(pr, t); c.save(); c.beginPath(); c.arc(W / 2, H / 2, e * Math.hypot(W, H) * .53, 0, TAU); c.clip(); paint(b, t); draw(b, t); chrome(b, t); c.restore(); }
    else { paint(b, t); draw(b, t); chrome(b, t); } }; }

// Thumbnail variants, drawn with the same kit: node longform/thumbs.js longform/slow_phone OUT_DIR
const THUMBS = {
  A() { c.fillStyle = PAL.yellow; c.fillRect(0, 0, W, H); INK = PAL.ink; snail(1310, 640, 930, { mood: 'dead', bg: '#FF8A8A', t: 1 }); tx('Why so\nslow?', 80, 320, 235, { a: 'left', lh: 1 }); tag('5 myths', 80, 830, 130, 1, { a: 'left', r: -.05, bg: '#E3202E' }); },
  B() { c.fillStyle = PAL.pink; c.fillRect(0, 0, W, H); INK = PAL.white; phone(1420, 560, 980, { bg: '#FFE4EF', draw: () => { rr(-140, -140, 280, 280, 66, PAL.cobalt, PAL.ink, 12); broom(0, 10, 130, .15); } }); cross(1420, 560, 260, 1, PAL.ink); tx('Delete\nthis app', 80, 330, 240, { a: 'left', lh: 1 }); tag('slow phone?', 80, 780, 120, 1, { a: 'left', r: -.04, bg: PAL.yellow, col: PAL.ink }); } };

// Thumbnail variants, drawn with the same kit: node longform/thumbs.js longform/phone_privacy OUT_DIR
const THUMBS = {
  A() { c.fillStyle = PAL.yellow; c.fillRect(0, 0, W, H); INK = PAL.ink; tx('It’s not\nlistening', 80, 320, 225, { a: 'left', lh: 1 }); tag('it’s worse', 80, 800, 150, 1, { a: 'left', r: -.05, bg: '#E3202E' }); phone(1440, 560, 980, { bg: '#FFF7D1', draw: () => { mic(0, 0, 330, PAL.ink); cross(0, 0, 150, 1); } }); },
  B() { c.fillStyle = PAL.orange; c.fillRect(0, 0, W, H); INK = PAL.ink; dog(1450, 560, 700, { mood: 'wow', t: 1, perk: 1 }); tx('Is it\nlistening?', 80, 320, 205, { a: 'left', lh: 1 }); tag('17,000 apps checked', 80, 860, 84, 1, { a: 'left', r: -.04, bg: PAL.ink }); } };

// Thumbnail variants, drawn with the same kit: node longform/thumbs.js longform/battery_myths OUT_DIR
const THUMBS = {
  A() { c.fillStyle = PAL.yellow; c.fillRect(0, 0, W, H); INK = PAL.ink; bat(1330, 600, 940, .14, { mood: 'dead', r: -.1, h: 500 }); flame(1660, 230, 350, 2.1); tx('5 battery\nmyths', 80, 330, 230, { a: 'left', lh: 1 }); tag('tested', 80, 700, 150, 1, { a: 'left', r: -.05, bg: '#E3202E' }); },
  B() { c.fillStyle = PAL.red; c.fillRect(0, 0, W, H); INK = PAL.white; at(1290, 800, 1.05, 0, () => { rr(-640, 150, 1280, 80, 40, '#8E0F1A'); rr(120, 84, 520, 66, 26, PAL.ink); rr(150, 94, 460, 18, 9, '#FFE27A'); pillow(-20, 0, 900); }); flame(1330, 420, 420, 1.2); tx('What really\nkills it', 80, 300, 215, { a: 'left', lh: 1 }); bat(330, 800, 440, .1, { mood: 'worry' }); } };

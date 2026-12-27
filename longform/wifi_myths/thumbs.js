// Thumbnail variants, drawn with the same kit: node longform/thumbs.js longform/wifi_myths OUT_DIR
const THUMBS = {
  A() { c.fillStyle = PAL.cobalt; c.fillRect(0, 0, W, H); INK = PAL.white; router(1370, 770, 900, { mood: 'dead' }); bars5(1370, 250, 330, 5, PAL.yellow); tx('5 Wi-Fi\nmyths', 80, 330, 250, { a: 'left', lh: 1 }); tag('still slow?', 80, 720, 130, 1, { a: 'left', r: -.05, bg: PAL.yellow, col: PAL.ink }); },
  B() { c.fillStyle = PAL.red; c.fillRect(0, 0, W, H); INK = PAL.white; rr(860, 900, 1060, 60, 0, '#8E0F1A'); at(1610, 725, 1, 0, () => tank(0, 0, 520, 1.2)); router(1130, 810, 440, { mood: 'worry' }); tx("Don't put\nit here", 80, 300, 215, { a: 'left', lh: 1 }); arrow(520, 560, 850, 760, '#FFD60A', 44); } };

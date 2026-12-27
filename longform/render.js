// node longform/render.js VIDEO_DIR WORK_DIR frames t1 t2 ...   -> preview JPEGs in WORK_DIR/prev
// node longform/render.js VIDEO_DIR WORK_DIR full [workers=4]    -> WORK_DIR/silent.mp4 (1080p30)
const fs = require('fs'), path = require('path'), { spawn, execSync } = require('child_process');
let pw; try { pw = require('playwright'); } catch { pw = require(path.join(execSync('npm root -g').toString().trim(), 'playwright')); }
const [vid, work, mode, ...rest] = process.argv.slice(2), FPS = 30, SIZE = (process.env.SIZE || '1920x1080').split('x').map(Number);   // SIZE=1080x1920 for a Short
const cues = JSON.parse(fs.readFileSync(path.join(work, 'cues.json'))), I = '/usr/share/fonts/opentype/inter/Inter-';
const face = [[600, 'SemiBold'], [700, 'Bold'], [800, 'ExtraBold']].map(([w, n]) => `@font-face{font-family:Inter;font-weight:${w};src:url(data:font/otf;base64,${fs.readFileSync(I + n + '.otf').toString('base64')})}`).join('');
async function page(br) { const p = await br.newPage(); p.on('pageerror', e => { console.error('PAGE ERROR', e.message || e); process.exit(1); });
  await p.setContent(`<style>${face}</style><canvas id=c width=${SIZE[0]} height=${SIZE[1]}></canvas>`);
  await p.addScriptTag({ content: `globalThis.SIZE=[${SIZE}];` + fs.readFileSync(path.join(__dirname, 'engine.js'), 'utf8') + fs.readFileSync(path.join(__dirname, 'props.js'), 'utf8') + (SIZE[1] > SIZE[0] ? fs.readFileSync(path.join(__dirname, 'short.js'), 'utf8') : '') + fs.readFileSync(path.join(vid, 'scenes.js'), 'utf8') + ';window.boot=q=>{c=document.getElementById("c").getContext("2d",{alpha:false,willReadFrequently:true});window.draw=setup(q,SCENES,THEME)};window.shot=(t,k)=>{draw(t);return document.getElementById("c").toDataURL("image/jpeg",k)};' });
  await p.evaluate(async q => { await Promise.all([600, 700, 800].map(w => document.fonts.load(w + ' 40px Inter'))); boot(q); }, cues); return p; }
(async () => { const br = await pw.chromium.launch();
  if (mode === 'frames') { const p = await page(br); fs.mkdirSync(path.join(work, 'prev'), { recursive: true }); for (const t of rest) fs.writeFileSync(path.join(work, 'prev', String(Math.round(t * 100)).padStart(6, '0') + '.jpg'), Buffer.from((await p.evaluate(t => shot(t, .85), +t)).split(',')[1], 'base64')); }
  else { const N = Math.round(cues.duration * FPS), n = +(rest[0] || 4), parts = []; let done = 0; const t0 = Date.now();
    await Promise.all([...Array(n).keys()].map(async k => { const p = await page(br), a = Math.floor(N * k / n), b = Math.floor(N * (k + 1) / n), f = path.join(work, `part${k}.mp4`); parts[k] = f;
      const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', FPS, '-i', '-', '-vf', 'scale=in_range=full:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-tune', 'animation', '-g', 60, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-threads', 1, f], { stdio: ['pipe', 'inherit', 'inherit'] });
      for (let i = a; i < b; i++) { const buf = Buffer.from((await p.evaluate(t => shot(t, .93), i / FPS)).split(',')[1], 'base64'); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); if (++done % 1000 === 0) console.log(done + '/' + N, Math.round((Date.now() - t0) / 1000) + 's'); }
      ff.stdin.end(); const code = await new Promise(r => ff.on('close', r)); if (code) { console.error('ffmpeg failed'); process.exit(1); } }));
    fs.writeFileSync(path.join(work, 'parts.txt'), parts.map(f => `file '${path.resolve(f)}'`).join('\n')); execSync(`ffmpeg -v error -y -f concat -safe 0 -i ${path.join(work, 'parts.txt')} -c copy ${path.join(work, 'silent.mp4')}`); }
  await br.close(); })();

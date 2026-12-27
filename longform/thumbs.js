// node longform/thumbs.js VIDEO_DIR OUT_DIR -> 1280x720 thumbnail JPEGs
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');
let pw; try { pw = require('playwright'); } catch { pw = require(path.join(execSync('npm root -g').toString().trim(), 'playwright')); }
const [vid, out] = process.argv.slice(2), I = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf';
(async () => { const br = await pw.chromium.launch(), p = await br.newPage(); p.on('pageerror', e => { console.error(e); process.exit(1); });
  await p.setContent(`<style>@font-face{font-family:Inter;font-weight:800;src:url(data:font/otf;base64,${fs.readFileSync(I).toString('base64')})}</style><canvas id=c width=1920 height=1080></canvas>`);
  await p.addScriptTag({ content: fs.readFileSync(path.join(__dirname, 'engine.js'), 'utf8') + fs.readFileSync(path.join(__dirname, 'props.js'), 'utf8') + fs.readFileSync(path.join(vid, 'scenes.js'), 'utf8') + fs.readFileSync(path.join(vid, 'thumbs.js'), 'utf8') + ';window.go=async()=>{await document.fonts.load("800 40px Inter");const cv=document.getElementById("c"),o={};c=cv.getContext("2d");for(const k in THUMBS){c.setTransform(1,0,0,1,0,0);THUMBS[k]();const s=document.createElement("canvas");s.width=1280;s.height=720;const x=s.getContext("2d");x.imageSmoothingQuality="high";x.drawImage(cv,0,0,1280,720);o[k]=s.toDataURL("image/jpeg",.92)}return o};' });
  const r = await p.evaluate(() => go()); for (const k in r) fs.writeFileSync(path.join(out, `thumbnail_${k}.jpg`), Buffer.from(r[k].split(',')[1], 'base64')); await br.close(); })();

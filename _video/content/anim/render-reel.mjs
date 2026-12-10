import fs from 'node:fs';
import puppeteer from 'puppeteer-core';

const [,, htmlPath, jsonPath, outDir, fromArg, toArg] = process.argv;
const FROM = fromArg ? parseInt(fromArg, 10) : 0;
const TO = toArg ? parseInt(toArg, 10) : null;
const REEL = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
const FPS = REEL.meta?.fps || 30;
const W = REEL.meta?.width || 1080;
const H = REEL.meta?.height || 1920;

if (FROM === 0) { fs.rmSync(outDir, { recursive: true, force: true }); }
fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--font-render-hinting=none', '--allow-file-access-from-files']
});
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
await page.goto('file://' + htmlPath, { waitUntil: 'networkidle0' });
await page.evaluate(d => window.setReel(d), REEL);
await page.evaluate(() => document.fonts.ready);
// انتظر تحميل الصور
await page.evaluate(async () => {
  const imgs = [...document.images];
  await Promise.all(imgs.map(i => i.complete ? Promise.resolve() : new Promise(r => { i.onload = i.onerror = r; })));
});
await new Promise(r => setTimeout(r, 500));

const total = await page.evaluate(() => window.total());
const frames = Math.round(total * FPS);
console.log('duration', total.toFixed(2), 'frames', frames);
const end = TO === null ? frames : Math.min(TO, frames);
for (let f = FROM; f < end; f++) {
  await page.evaluate(t => window.render(t), f / FPS);
  await page.screenshot({ path: `${outDir}/${String(f).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 95 });
  if (f % 100 === 0) console.log('frame', f, '/', end);
}
await browser.close();
console.log('done', frames);

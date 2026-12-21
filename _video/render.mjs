#!/usr/bin/env node
/* مِداد motion template - renderer
   Usage:  node render.mjs <content.json> <out.mp4>
   Optional: --stills 0,60,180   dump those frames as PNG next to the mp4
             --keep-frames       keep the PNG frame dump
*/

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const CHROME = process.env.CHROME_PATH || '/usr/bin/google-chrome';

const argv = process.argv.slice(2);
const flags = new Set(argv.filter(a => a.startsWith('--')));
const positional = argv.filter(a => !a.startsWith('--'));
const stillsArg = (() => {
  const i = argv.indexOf('--stills');
  return i >= 0 ? argv[i + 1].split(',').map(Number) : [];
})();
const contentPath = path.resolve(ROOT, positional[0] || 'content/demo-vertical.json');
const outPath = path.resolve(ROOT, positional[1] || 'out/video.mp4');

const content = JSON.parse(fs.readFileSync(contentPath, 'utf8'));
const { width: W, height: H, fps: FPS } = content.meta;

/* ---- ffmpeg helpers ---- */
const run = (cmd, args) => new Promise((resolve, reject) => {
  const p = spawn(cmd, args, { stdio: ['ignore', 'pipe', 'pipe'] });
  let out = '', err = '';
  p.stdout.on('data', d => { out += d; });
  p.stderr.on('data', d => { err += d; });
  p.on('exit', c => c === 0 ? resolve({ out, err }) : reject(new Error(`${cmd} exit ${c}\n${err.slice(-1500)}`)));
});
const probeDur = async file => parseFloat((await run('ffprobe',
  ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file])).out.trim());
async function measureLoudness(file) {
  const { err } = await run('ffmpeg', ['-hide_banner', '-nostats', '-i', file,
    '-af', 'loudnorm=print_format=json', '-f', 'null', '-']);
  const a = err.lastIndexOf('{'), b = err.lastIndexOf('}');
  const d = JSON.parse(err.slice(a, b + 1));
  return { I: +d.input_i, TP: +d.input_tp, LRA: +d.input_lra };
}

/* ---- narration: measure each line, then stretch the scene it sits in ----
   content.audio.narration = [{ at: <beat index> | "end", file: "voice/s1.wav" }, ...]
   A line whose `at` is a beat index covers every beat up to the next line, so one
   line can sit under a run of quick cards. Only the scene that is short gets
   longer; the rest of the timeline never moves. */
const NARR = (content.audio && Array.isArray(content.audio.narration)) ? content.audio.narration : null;
const TAIL = content.audio && content.audio.tail != null ? content.audio.tail : 0.5;
const sumDur = (arr, from = 0, to = arr.length) => arr.slice(from, to).reduce((s, b) => s + b.duration, 0);

if (NARR) {
  for (const n of NARR) {
    const p = path.join(ROOT, n.file);
    if (!fs.existsSync(p)) throw new Error('narration file missing: ' + p);
    n.dur = await probeDur(p);
  }
  for (let k = 0; k < NARR.length; k++) {
    const n = NARR[k], next = NARR[k + 1];
    const need = n.dur + (n.tail != null ? n.tail : TAIL);
    if (n.at === 'end') {
      if (content.end.duration < need) content.end.duration = need;
      if (content.end.staticHold > content.end.duration - 1.5) {
        content.end.staticHold = Math.max(0.5, content.end.duration - 1.5);
      }
    } else {
      const from = n.at;
      const to = next ? (next.at === 'end' ? content.beats.length : next.at) : content.beats.length;
      const have = sumDur(content.beats, from, to);
      if (have < need && have > 0) {
        const k2 = need / have;
        for (let i = from; i < to; i++) content.beats[i].duration *= k2;
        console.log(`  line ${k + 1}: ${n.dur.toFixed(2)}s -> ${to - from} beat(s) stretched x${k2.toFixed(3)}`);
      }
    }
  }
  for (const n of NARR) {
    n.start = n.at === 'end' ? sumDur(content.beats) : sumDur(content.beats, 0, n.at);
  }
  console.log('narration at:', NARR.map(n => `${n.start.toFixed(2)}s/${n.dur.toFixed(2)}s`).join('  '));
}

/* ---- tiny static file server (fonts + svg need a real origin) ---- */
const MIME = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml',
  '.ttf': 'font/ttf', '.wav': 'audio/wav', '.png': 'image/png', '.json': 'application/json'
};
const server = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.split('?')[0]);
  const file = path.join(ROOT, rel);
  if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
    res.writeHead(404); res.end('not found'); return;
  }
  res.writeHead(200, { 'content-type': MIME[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const argVal = n => { const i = argv.indexOf(n); return i >= 0 ? argv[i + 1] : null; };
const frameDirArg = argVal('--frame-dir');
const frameDir = frameDirArg ? path.resolve(frameDirArg) : fs.mkdtempSync(path.join(os.tmpdir(), 'medad-frames-'));
if (frameDirArg) fs.mkdirSync(frameDir, { recursive: true });
fs.mkdirSync(path.dirname(outPath), { recursive: true });

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: [
    '--no-sandbox', '--disable-dev-shm-usage', '--hide-scrollbars',
    '--force-device-scale-factor=1', '--font-render-hinting=none',
    '--disable-font-subpixel-positioning', '--disable-lcd-text',
    '--disable-gpu', '--force-color-profile=srgb', '--mute-audio'
  ]
});

const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
await page.evaluateOnNewDocument(c => { window.__CONTENT = c; }, content);
page.on('console', m => console.log('  [page]', m.text()));
page.on('pageerror', e => console.error('  [page error]', e.message));

await page.goto(`http://127.0.0.1:${port}/src/scene.html`, { waitUntil: 'load' });
await page.waitForFunction('window.__ready === true', { timeout: 120000 });
const info = await page.evaluate(() => window.__info);
console.log('scene ready:', JSON.stringify(info));

if (!info.fontReady) throw new Error('Cairo did not load - refusing to render unshaped text');/* كارت خارج حدود الأمان أو داخل في مكان الكابشن: الرندر بيقف بدل ما يطلع فيديو بكارت مقصوص أو كارت واقع على اللوجو. لو الحالة مقصودة، شغّل بـ --allow-overflow. */if (info.overflow && info.overflow.length && !flags.has('--allow-overflow')) {  console.error('overflow:', JSON.stringify(info.overflow));  throw new Error('كارت خارج حدوده في ' + info.overflow.length + ' موضع — ظبط النص أو مكان الكارت (أو --allow-overflow)');}
if (!info.logoLoaded) throw new Error('logo did not load');

const crf = (() => { const i = argv.indexOf('--crf'); return i >= 0 ? Number(argv[i+1]) : 18; })();
const onlyArg = (() => { const i = argv.indexOf('--only'); return i >= 0 ? argv[i + 1].split(',').map(Number) : null; })();
if (onlyArg) {
  for (const n of onlyArg) {
    await page.evaluate(x => window.renderFrame(x), n);
    const dst = outPath.replace(/\.mp4$/, '-f' + n + '.png');
    await page.screenshot({ path: dst, type: 'png', captureBeyondViewport: false });
    console.log('still:', dst);
  }
  await browser.close(); server.close();
  fs.rmSync(frameDir, { recursive: true, force: true });
  process.exit(0);
}

const total = info.frames;
console.log(`rendering ${total} frames at ${W}x${H} ${FPS}fps (${info.total.toFixed(2)}s)`);

if (info.layout) {
  fs.writeFileSync(outPath.replace(/\.mp4$/, '.layout.json'), JSON.stringify(info.layout, null, 1));
  console.log('layout ->', outPath.replace(/\.mp4$/, '.layout.json'));
}

const audioOnly = flags.has('--audio-only');
const encodeOnly = flags.has('--encode-only');
const frameRange = argVal('--frames');            // "0-1100": dump only this slice, encode later
const f0 = frameRange ? Number(frameRange.split('-')[0]) : 0;
const f1 = frameRange ? Number(frameRange.split('-')[1]) : total - 1;

if (!audioOnly && !encodeOnly) {
  for (let f = f0; f <= Math.min(f1, total - 1); f++) {
    await page.evaluate(n => window.renderFrame(n), f);
    await page.screenshot({
      path: path.join(frameDir, 'f' + String(f).padStart(5, '0') + '.png'),
      type: 'png', captureBeyondViewport: false, optimizeForSpeed: true
    });
    if (f % 60 === 0) process.stdout.write(`  frame ${f}/${total}\n`);
  }

  for (const n of stillsArg) {
    const src = path.join(frameDir, 'f' + String(n).padStart(5, '0') + '.png');
    if (fs.existsSync(src)) {
      const dst = outPath.replace(/\.mp4$/, `-f${n}.png`);
      fs.copyFileSync(src, dst);
      console.log('still:', dst);
    }
  }
}

await browser.close();
server.close();

/* ---- audio ---- */
const dur = info.total;
const tmpAudio = fs.mkdtempSync(path.join(os.tmpdir(), 'medad-audio-'));
const musicPath = content.audio && content.audio.music ? path.join(ROOT, content.audio.music) : null;
const useMusic = musicPath && fs.existsSync(musicPath);
const vol = (content.audio && content.audio.volume != null) ? content.audio.volume : 0.5;
const args = ['-y', '-framerate', String(FPS), '-i', path.join(frameDir, 'f%05d.png')];
let audioPath = null;

if (NARR) {
  const UNDER = content.audio.underVoiceDb != null ? content.audio.underVoiceDb : 18;
  const DUCK = content.audio.duckDb != null ? content.audio.duckDb : 7;
  const TARGET = content.audio.targetLufs != null ? content.audio.targetLufs : -14;
  const TPMAX = content.audio.truePeak != null ? content.audio.truePeak : -1;
  const voice = path.join(tmpAudio, 'voice.wav');
  const bed = path.join(tmpAudio, 'bed.wav');
  const bedDucked = path.join(tmpAudio, 'bed-duck.wav');
  const mix = path.join(tmpAudio, 'mix.wav');

  // 1. measure the lines, then level them to a common loudness so no single line jumps out
  const lineL = [];
  for (const n of NARR) lineL.push((await measureLoudness(path.join(ROOT, n.file))).I);
  const sorted = [...lineL].sort((a, b) => a - b);
  const speech = sorted[Math.floor(sorted.length / 2)];
  const LEVEL = content.audio.levelLines !== false;
  NARR.forEach((n, i) => { n.gain = LEVEL ? speech - lineL[i] : 0; });
  if (LEVEL) console.log('  line leveling:', NARR.map((n, i) => `${i + 1}:${n.gain >= 0 ? '+' : ''}${n.gain.toFixed(1)}dB`).join('  '));

  // 2. voice track: every line dropped at its scene start
  const vIn = [], vFilt = [];
  NARR.forEach((n, i) => {
    vIn.push('-i', path.join(ROOT, n.file));
    const ms = Math.round(n.start * 1000);
    // fade قصير على طرفي كل مقطع: بيقتل الكليك عند نقط الوصل (زي فصل الجاك)
    const fade = 0.015;
    const segDur = n.dur || 0;
    const fadeOut = segDur > fade * 2 ? `,afade=t=out:st=${(segDur - fade).toFixed(3)}:d=${fade}` : '';
    vFilt.push(`[${i}:a]volume=${n.gain.toFixed(2)}dB,alimiter=limit=0.891:level=disabled,afade=t=in:st=0:d=${fade}${fadeOut},aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,adelay=${ms}|${ms}[v${i}]`);
  });
  const vMix = NARR.map((_, i) => `[v${i}]`).join('');
  await run('ffmpeg', ['-y', ...vIn, '-filter_complex',
    `${vFilt.join(';')};${vMix}amix=inputs=${NARR.length}:normalize=0:duration=longest,apad=whole_dur=${dur.toFixed(3)}[v]`,
    '-map', '[v]', '-t', dur.toFixed(3), '-c:a', 'pcm_s24le', voice]);

  // 2b. بدون موسيقى: الصوت لوحده بيتظبط على نفس المستوى وبنفس سقف القمة
  if (!useMusic) {
    const lim = Math.pow(10, (TPMAX - 1.2) / 20);
    audioPath = path.join(tmpAudio, 'final.wav');
    let gain = TARGET - (await measureLoudness(voice)).I;
    let fin;
    for (let pass = 0; pass < 2; pass++) {
      await run('ffmpeg', ['-y', '-i', voice, '-af',
        `volume=${gain.toFixed(2)}dB,alimiter=limit=${lim.toFixed(4)}:level=disabled`,
        '-c:a', 'pcm_s24le', audioPath]);
      fin = await measureLoudness(audioPath);
      const fix = Math.min(TARGET - fin.I, (TPMAX - 0.4) - fin.TP);
      if (Math.abs(fix) < 0.12) break;
      gain += fix;
    }
    console.log(`audio: voice only ${fin.I.toFixed(2)} LUFS, true peak ${fin.TP.toFixed(2)} dBTP`);
  }

  if (useMusic) {
  // 3. music bed trimmed to the video, faded at both ends
  await run('ffmpeg', ['-y', '-i', musicPath, '-t', dur.toFixed(3), '-af',
    `afade=t=in:st=0:d=1.2,afade=t=out:st=${Math.max(0, dur - 2).toFixed(2)}:d=2,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo`,
    '-c:a', 'pcm_s24le', bed]);
  const bedL = await measureLoudness(bed);
  const bedGain = (speech - UNDER) - bedL.I;

  // 4. duck the bed while a line is speaking: threshold sits 12 dB under the measured
  //    speech level, ratio is solved so the reduction lands on duckDb, release 400 ms so
  //    the bed is back up inside a short gap
  const OFF = DUCK <= 12 ? 12 : DUCK / (1 - 1 / 20);      // deeper ducks: threshold lower, ratio 20 (filter maximum)
  const thr = Math.pow(10, (speech - OFF) / 20);
  const ratio = DUCK <= 12 ? Math.min(20, 1 / (1 - DUCK / 12)) : 20;
  await run('ffmpeg', ['-y', '-i', bed, '-i', voice, '-filter_complex',
    `[0:a]volume=${bedGain.toFixed(2)}dB[m];[m][1:a]sidechaincompress=threshold=${thr.toFixed(5)}:ratio=${ratio.toFixed(2)}:attack=15:release=400:makeup=1[md]`,
    '-map', '[md]', '-c:a', 'pcm_s24le', bedDucked]);

  // 5. sum, then bring the finished mix to delivery loudness with a true-peak ceiling
  await run('ffmpeg', ['-y', '-i', voice, '-i', bedDucked, '-filter_complex',
    '[0:a][1:a]amix=inputs=2:normalize=0:duration=longest[a]',
    '-map', '[a]', '-t', dur.toFixed(3), '-c:a', 'pcm_s24le', mix]);
  const mixL = await measureLoudness(mix);
  const lim = Math.pow(10, (TPMAX - 1.2) / 20);   // sample-peak ceiling, true peak lands ~0.7 dB higher
  audioPath = path.join(tmpAudio, 'final.wav');
  let gain = TARGET - mixL.I;
  let fin;
  for (let pass = 0; pass < 2; pass++) {
    await run('ffmpeg', ['-y', '-i', mix, '-af',
      `volume=${gain.toFixed(2)}dB,alimiter=limit=${lim.toFixed(4)}:level=disabled`,
      '-c:a', 'pcm_s24le', audioPath]);
    fin = await measureLoudness(audioPath);
    const fix = Math.min(TARGET - fin.I, (TPMAX - 0.4) - fin.TP);
    if (Math.abs(fix) < 0.12) break;
    gain += fix;
  }
  if (mixL.TP + gain > TPMAX + 3) {
    console.log(`  ! limiter is working hard: peaks land ${(mixL.TP + gain - TPMAX).toFixed(1)} dB over the ceiling`);
  }
  console.log(`audio: speech ${speech.toFixed(1)} LUFS | bed ${bedL.I.toFixed(1)} -> ${(bedL.I + bedGain).toFixed(1)} LUFS (${UNDER} dB under voice) | mix ${mixL.I.toFixed(1)} -> ${fin.I.toFixed(2)} LUFS, true peak ${fin.TP.toFixed(2)} dBTP`);
}

  }  // end of music bed block

if (audioOnly) {
  if (audioPath) {
    const dst = outPath.replace(/\.mp4$/, '.wav');
    fs.copyFileSync(audioPath, dst);
    console.log('audio only ->', dst);
  }
  fs.rmSync(tmpAudio, { recursive: true, force: true });
  fs.rmSync(frameDir, { recursive: true, force: true });
  process.exit(0);
}

if (audioPath) args.push('-i', audioPath);
else if (useMusic) args.push('-i', musicPath);
args.push('-t', dur.toFixed(3));
if (audioPath) {
  args.push('-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000');
} else if (useMusic) {
  args.push('-filter_complex',
    `[1:a]volume=${vol},afade=t=in:st=0:d=1.2,afade=t=out:st=${(dur - 2.0).toFixed(2)}:d=2.0[a]`,
    '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000');
}
args.push('-c:v', 'libx264', '-preset', 'fast', '-crf', String(crf), '-pix_fmt', 'yuv420p',
  '-profile:v', 'high', '-movflags', '+faststart', '-r', String(FPS), outPath);

console.log('ffmpeg', args.join(' '));
await new Promise((resolve, reject) => {
  const ff = spawn('ffmpeg', args, { stdio: ['ignore', 'inherit', 'inherit'] });
  ff.on('exit', code => code === 0 ? resolve() : reject(new Error('ffmpeg exit ' + code)));
});

fs.rmSync(tmpAudio, { recursive: true, force: true });

if (!flags.has('--keep-frames') && !frameDirArg) fs.rmSync(frameDir, { recursive: true, force: true });
else console.log('frames kept in', frameDir);

console.log('wrote', outPath);

// Can GitHub's machines (no graphics card) render the aquarium? Loads the live site, steps the simulation frame by frame
// (window.__aquarium.step), screenshots each frame, and reports frames per second of rendering. Saves a few sample frames.
import { chromium } from 'playwright';
const W = Number(process.env.W || 1920), H = Number(process.env.H || 1080), N = Number(process.env.N || 90);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: W, height: H } });
const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto('https://calmjellyfish.com/', { timeout: 120000 });
const t0 = Date.now();
while (!(await p.evaluate(() => window.__aquarium && window.__aquarium.wallTime && window.__aquarium.wallTime() > 0))) { if (Date.now() - t0 > 180000) break; await p.waitForTimeout(500); }
await p.addStyleTag({ content: '#hint,.hint,#status,button,.controls,#controls,#ui{display:none!important}' });
const info = await p.evaluate(() => ({ gpu: window.__aquarium.gpu, quality: window.__aquarium.quality(), gl: (() => { const c = document.createElement('canvas').getContext('webgl2'); const d = c && c.getExtension('WEBGL_debug_renderer_info'); return d ? c.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'n/a'; })() }));
console.log('renderer', JSON.stringify(info));
await p.waitForTimeout(12000);   // the opening
const s0 = Date.now();
for (let i = 0; i < N; i++) {
  await p.evaluate(() => window.__aquarium.step(1, 1 / 30));
  const buf = await p.screenshot({ type: 'jpeg', quality: 92 });
  if (i % 30 === 0) (await import('fs')).writeFileSync(`frame-${i}.jpg`, buf);
}
const sec = (Date.now() - s0) / 1000;
console.log(`${N} frames at ${W}x${H} in ${sec.toFixed(1)} s = ${(N / sec).toFixed(2)} frames/s; one hour at 30 fps would take ${(108000 / (N / sec) / 3600).toFixed(1)} machine-hours`);
console.log('errors', errs.slice(0, 5));
await b.close();

#!/usr/bin/env node
/* Open one page of the site in the cached headless Chromium, run steps, and take pictures.
 *
 *   node site/tools/snap.mjs /site/index.html --out /tmp/home.png
 *   node site/tools/snap.mjs /site/index.html --width 390 --height 844 --do "document.querySelector('button').click()" --wait 800 --out a.png --do "..." --out b.png
 *
 * Steps run in the order given: --init JS (before any script of the page), --do JS (in the page; a promise is awaited),
 * --wait ms, --seek seconds (a kit scene: window.__ust.seek), --out file.png (a picture; --full for the whole page).
 * Prints console errors, failed requests and the value of the last --do. Serves the repository root itself.
 * Needs only Node 22 and the Playwright browser cache; no npm packages.
 */
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync, existsSync, statSync, mkdtempSync, rmSync, readdirSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const argv = process.argv.slice(2);
const page = argv[0];
const steps = [];
let width = 1280, height = 800, full = false, quiet = false, origin = '';
for (let i = 1; i < argv.length; i++) {
  const a = argv[i], v = argv[i + 1];
  if (a === '--width') { width = Number(v); i++; } else if (a === '--height') { height = Number(v); i++; }
  else if (a === '--full') full = true; else if (a === '--quiet') quiet = true; else if (a === '--origin') { origin = v; i++; }
  else if (['--init', '--do', '--wait', '--seek', '--out', '--type', '--key'].includes(a)) { steps.push([a.slice(2), v]); i++; }
  else { console.error('unknown option ' + a); process.exit(2); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const CHROME = process.env.CHROME_BIN || (() => {
  const base = path.join(os.homedir(), 'Library/Caches/ms-playwright');
  const dir = readdirSync(base).filter((d) => d.startsWith('chromium_headless_shell-')).sort().pop();
  return path.join(base, dir, 'chrome-mac/headless_shell');
})();
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.wav': 'audio/wav', '.md': 'text/markdown; charset=utf-8' };
const missing = [];
const server = createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  let file = path.join(REPO, p);
  if (!file.startsWith(REPO)) { res.writeHead(403); return res.end(); }
  if (existsSync(file) && statSync(file).isDirectory()) file = path.join(file, 'index.html');
  if (!existsSync(file)) { missing.push(p); res.writeHead(404); return res.end('not found'); }
  const buf = readFileSync(file);
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Content-Length': buf.length });
  res.end(buf);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const ORIGIN = origin || 'http://127.0.0.1:' + server.address().port;      /* --origin: a server that is already running (the mock providers) */

const profile = mkdtempSync(path.join(os.tmpdir(), 'ust-snap-'));
const proc = spawn(CHROME, ['--headless', '--disable-gpu', '--hide-scrollbars', '--remote-debugging-port=0', '--user-data-dir=' + profile,
  '--autoplay-policy=no-user-gesture-required', '--mute-audio', '--disable-partial-raster', 'about:blank'], { stdio: 'ignore' });
let port = null;
for (let i = 0; i < 150 && !port; i++) { await sleep(100); try { port = Number(readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]) || null; } catch {} }
if (!port) { console.error('the browser did not start'); process.exit(2); }
let made = null;
for (let i = 0; i < 60 && !made; i++) { try { made = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json(); } catch { await sleep(100); } }
const ws = new WebSocket(made.webSocketDebuggerUrl); let id = 0; const waiting = new Map(); const problems = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
  else if (m.method === 'Runtime.exceptionThrown') problems.push('EXCEPTION ' + (m.params.exceptionDetails.exception && m.params.exceptionDetails.exception.description || m.params.exceptionDetails.text).split('\n').slice(0, 3).join(' | '));
  else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') problems.push('console.error ' + m.params.args.map((a) => a.value || a.description || '').join(' ').slice(0, 300));
  else if (m.method === 'Network.responseReceived' && m.params.response.status >= 400) problems.push('HTTP ' + m.params.response.status + ' ' + m.params.response.url.replace(ORIGIN, ''));
  else if (m.method === 'Network.loadingFailed' && !m.params.canceled) problems.push('FAILED ' + (m.params.errorText || '') + ' ' + (m.params.blockedReason || '')); };
await new Promise((r) => (ws.onopen = r));
const send = (method, params = {}) => { const my = ++id; ws.send(JSON.stringify({ id: my, method, params }));
  return new Promise((r) => waiting.set(my, r)).then((m) => { if (m.error) throw new Error(method + ': ' + m.error.message); return m.result; }); };
const evaluate = async (expression) => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) return 'THROWN: ' + (r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text); return r.result ? r.result.value : undefined; };
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
for (const [kind, v] of steps) if (kind === 'init') await send('Page.addScriptToEvaluateOnNewDocument', { source: v });
const loaded = new Promise((r) => { const prev = ws.onmessage; ws.onmessage = (ev) => { prev(ev); if (JSON.parse(ev.data).method === 'Page.loadEventFired') r(); }; });
await send('Page.navigate', { url: ORIGIN + page });
await Promise.race([loaded, sleep(15000)]);
await sleep(600);
let last;
for (const [kind, v] of steps) {
  if (kind === 'do') last = await evaluate(v);
  else if (kind === 'wait') await sleep(Number(v));
  else if (kind === 'seek') { last = await evaluate(`(async () => { for (let i = 0; i < 100 && !window.__ust; i++) await new Promise(r => setTimeout(r, 100)); return window.__ust ? window.__ust.seek(${Number(v)}) : 'no scene'; })()`); await sleep(350); }
  else if (kind === 'type') await send('Input.insertText', { text: v });
  else if (kind === 'key') { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: v, code: v, windowsVirtualKeyCode: v === 'Enter' ? 13 : 0 }); await send('Input.dispatchKeyEvent', { type: 'keyUp', key: v, code: v }); }
  else if (kind === 'out') {
    let clip;
    if (full) { const m = await send('Page.getLayoutMetrics'); const h = Math.min(6000, Math.ceil(m.cssContentSize.height)); clip = { x: 0, y: 0, width, height: h, scale: 1 }; }
    const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: !!full, ...(clip ? { clip } : {}) });
    mkdirSync(path.dirname(path.resolve(v)), { recursive: true });
    writeFileSync(v, Buffer.from(shot.data, 'base64'));
    if (!quiet) console.log('wrote ' + v);
  }
}
if (last !== undefined) console.log('last value: ' + (typeof last === 'string' ? last : JSON.stringify(last)).slice(0, 2000));
for (const p of [...new Set(problems)]) console.log(p);
for (const p of [...new Set(missing)]) console.log('404 ' + p);
if (!problems.length && !missing.length && !quiet) console.log('no errors');
ws.close(); proc.kill(); server.close();
try { rmSync(profile, { recursive: true, force: true }); } catch {}
process.exit(0);

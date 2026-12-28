const cv = document.getElementById('c'), video = document.createElement('video'); video.muted = true;
let S = {}, eng, crop = null, frame = null, grid = null, box = null, busy = false, coarse = 0, gen = 0, count = 0, tick = performance.now(), ready = false, live = false, lastRun = 0, looks = 0;
const worker = new Worker('gridworker.js');
sg.onSettings(s => { if (s.native !== S.native) { grid = box = null; looks = 0; } S = s; draw(); });
sg.onRect(({ crop: c, frame: f }) => { if (!crop || !c || c.w !== crop.w || c.h !== crop.h) { grid = box = null; looks = 0; gen++; } crop = c; frame = f; draw(); });
cv.addEventListener('webglcontextlost', () => sg.fail('The graphics driver reset. Switch the filter on again.'));
// The game's area inside the captured frame
function area() {
  const W = video.videoWidth, H = video.videoHeight;
  if (!crop) return { x: 0, y: 0, w: W, h: H };
  if (S.capture !== 'window' && Math.abs(W - frame.w) < 3) { const x = Math.max(0, crop.x), y = Math.max(0, crop.y); return { x, y, w: Math.min(W, crop.x + crop.w) - x, h: Math.min(H, crop.y + crop.h) - y }; }
  if (S.capture !== 'window') { const k = W / frame.w; return { x: crop.x * k, y: crop.y * k, w: crop.w * k, h: crop.h * k }; }
  // window capture includes the title bar and side borders
  const side = Math.max(0, Math.round((W - crop.w) / 2)); return { x: side, y: Math.max(0, H - crop.h - side), w: Math.min(W, crop.w), h: Math.min(H, crop.h) };
}
function manual() { const m = /^(\d+)\s*[x×]\s*(\d+)$/i.exec(S.native || ''); return m && +m[1] >= 64 && +m[2] >= 64 && +m[1] <= 1024 && +m[2] <= 1024 ? { nw: +m[1], nh: +m[2] } : null; }
function picture(a) {
  const m = manual();
  if (m) { const b = box || { mx: 0, my: 0 }; return { x: a.x + b.mx, y: a.y + b.my, w: a.w - 2 * b.mx, h: a.h - 2 * b.my, ...m }; }
  if (grid) return { x: a.x + grid.x, y: a.y + grid.y, w: grid.w, h: grid.h, nw: grid.nw, nh: grid.nh };
  const k = a.w <= 480 ? 1 : Math.max(1, Math.round(a.h / 240)); return { ...a, nw: Math.round(a.w / k), nh: Math.round(a.h / k), guess: k > 1 };
}
async function look() {
  if (busy || !ready) return; busy = true;
  try { const a = area(); const bmp = await createImageBitmap(video, Math.round(a.x), Math.round(a.y), Math.round(a.w), Math.round(a.h)); worker.postMessage({ bmp, id: gen }, [bmp]); } catch { busy = false; }
}
worker.onerror = () => { busy = false; };
worker.onmessage = ({ data: { id, grid: g, box: b } }) => {
  busy = false; if (id !== gen) return; looks++;
  if (b) box = box ? { mx: Math.min(box.mx, b.mx), my: Math.min(box.my, b.my) } : b;
  if (!g) return;
  if (!grid) { grid = g; return draw(); }
  const kx = g.w / g.nw, ox = grid.w / grid.nw, near = Math.abs(kx - ox) < .02 && Math.abs(g.h / g.nh - grid.h / grid.nh) < .02;
  const inside = g.x >= grid.x && g.y >= grid.y && g.x + g.w <= grid.x + grid.w && g.y + g.h <= grid.y + grid.h;
  if (near && inside) { coarse = 0; return; }              // dark scene, same grid: keep the full picture
  if (kx > ox + .02 && ++coarse < 5) return;               // chunky title screens shouldn't fool it
  coarse = 0; grid = g; draw();
};
const ASPECT = { '4:3': 4 / 3, '3:4': 3 / 4, '16:9': 16 / 9 };
function draw() {
  if (!ready || !eng || S.model === undefined || (crop && !frame)) return;
  const W = Math.round(innerWidth * devicePixelRatio), H = Math.round(innerHeight * devicePixelRatio);
  if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  const a = area(); if (a.w < 16 || a.h < 16) return;
  const p = picture(a); let d;
  if (S.layout === 'place' && crop) d = { x: p.x - a.x, y: p.y - a.y, w: p.w, h: p.h };
  else { const r = ASPECT[S.aspect] || p.w / p.h, w = Math.min(W, H * r), h = w / r; d = { x: Math.round((W - w) / 2), y: Math.round((H - h) / 2), w: Math.round(w), h: Math.round(h) }; }
  eng.run(p, d, S); at = performance.now(); globalThis.LAST = { p, d, a };
  if (!live) { live = true; sg.live(); }
}
// Never queue work the graphics card hasn't caught up with: skip to the newest frame instead of adding lag
let fence = null, t0 = 0, cost = 0, waiting = false;
function free() {
  if (!fence) return true; const gl = eng.gl, r = gl.clientWaitSync(fence, 0, 0);
  if (r === gl.TIMEOUT_EXPIRED) return false;
  gl.deleteSync(fence); fence = null; cost = cost * .9 + (performance.now() - t0) * .1; return true;
}
function render() {
  if (!free()) { if (!waiting) { waiting = true; setTimeout(() => { waiting = false; render(); }, 2); } return; }
  t0 = performance.now(); eng.upload(video); draw(); fence = eng.gl.fenceSync(eng.gl.SYNC_GPU_COMMANDS_COMPLETE, 0); eng.gl.flush(); count++;
}
// Smooth motion: between game frames, keep any pose change moving at the screen's own rate
let at = 0, shown = 0;
function between() {
  requestAnimationFrame(between); if (!eng || !globalThis.LAST || !(S.motion > 0) || performance.now() - at < 11 || !free()) return;
  if (eng.tick(LAST.d, S)) { at = performance.now(); shown++; fence = eng.gl.fenceSync(eng.gl.SYNC_GPU_COMMANDS_COMPLETE, 0); eng.gl.flush(); }
}
requestAnimationFrame(between);
function onFrame() { video.requestVideoFrameCallback(onFrame); ready = true; render(); if (!lastRun) { lastRun = 1; look(); } }
setInterval(look, 1500);
setInterval(() => {
  if (!ready || !globalThis.LAST) return; const n = performance.now(), fps = Math.round((count + shown) * 1000 / (n - tick)); count = shown = 0; tick = n; const { p } = LAST;
  sg.status(p.guess && looks > 2 ? `On, but I can't find the game's pixel grid. Set its original resolution below for a proper result. (${fps} fps)` : `On · ${p.nw}×${p.nh} → ${p.nw * 4}×${p.nh * 4} · ${fps} fps · ${Math.round(cost)} ms per frame${eng.noReal && S.model !== 'pixel' ? ' · realism is not supported by this graphics driver' : ''}`);
}, 1000);
async function begin() {
  eng = new Engine(cv, MODELS);
  const s = await navigator.mediaDevices.getDisplayMedia({ audio: false, video: { frameRate: { ideal: 60, max: 120 }, cursor: 'never' } });
  s.getVideoTracks()[0].onended = () => sg.fail('Windows stopped the capture. Switch the filter on again.');
  s.getVideoTracks()[0].contentHint = 'detail';
  video.srcObject = s; video.requestVideoFrameCallback(onFrame); await video.play();
}

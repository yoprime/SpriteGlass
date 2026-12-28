// Finds the game window and where its picture sits on the monitor (physical pixels).
const { screen } = require('electron');
let u32 = null;
if (process.platform === 'win32') {
  const koffi = require('koffi');
  const u = koffi.load('user32.dll');
  koffi.struct('RECT', { left: 'int32', top: 'int32', right: 'int32', bottom: 'int32' });
  koffi.struct('POINT', { x: 'int32', y: 'int32' });
  u32 = {
    fg: u.func('intptr_t __stdcall GetForegroundWindow()'),
    client: u.func('int __stdcall GetClientRect(intptr_t h, _Out_ RECT *r)'),
    toScreen: u.func('int __stdcall ClientToScreen(intptr_t h, _Inout_ POINT *p)'),
    isWin: u.func('int __stdcall IsWindow(intptr_t h)'),
    iconic: u.func('int __stdcall IsIconic(intptr_t h)'),
    setFg: u.func('int __stdcall SetForegroundWindow(intptr_t h)'),
    pid: u.func('uint32_t __stdcall GetWindowThreadProcessId(intptr_t h, _Out_ uint32_t *p)'),
  };
}
exports.foreground = () => {
  if (!u32) return null;
  const h = Number(u32.fg()); if (!h) return null;
  const p = [0]; u32.pid(h, p);
  return p[0] === process.pid ? null : h;      // never filter our own windows
};
exports.focus = h => { if (u32 && h) u32.setFg(h); };
// null = gone, {hidden:true} = minimised, otherwise client area
exports.rect = h => {
  if (!u32) return null;
  if (!u32.isWin(h)) return null;
  if (u32.iconic(h)) return { hidden: true };
  const r = {}, p = { x: 0, y: 0 };
  if (!u32.client(h, r) || !u32.toScreen(h, p)) return null;
  const w = r.right - r.left, hh = r.bottom - r.top;
  return w < 8 || hh < 8 ? { hidden: true } : { x: p.x, y: p.y, w, h: hh };
};
exports.isWindows = !!u32;
// Display that holds the middle of the rect, plus the rect relative to it.
exports.locate = r => {
  const c = { x: r.x + (r.w >> 1), y: r.y + (r.h >> 1), width: 1, height: 1 };
  const dip = u32 ? screen.screenToDipRect(null, c) : c;
  const d = screen.getDisplayMatching({ x: dip.x, y: dip.y, width: 1, height: 1 });
  const m = u32 ? screen.dipToScreenRect(null, d.bounds) : d.bounds;
  return { display: d, mon: m, rel: { x: r.x - m.x, y: r.y - m.y, w: r.w, h: r.h } };
};
exports.toDip = r => screen.screenToDipRect(null, { x: r.x, y: r.y, width: r.w, height: r.h });

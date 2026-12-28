const { app, BrowserWindow, Tray, Menu, globalShortcut, desktopCapturer, session, ipcMain, nativeImage } = require('electron');
const path = require('path'), fs = require('fs'), os = require('os');
const win = require('./win');
app.commandLine.appendSwitch('disable-backgrounding-occluded-windows');
app.commandLine.appendSwitch('disable-renderer-backgrounding');
app.commandLine.appendSwitch('force_high_performance_gpu');
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
if (!app.requestSingleInstanceLock()) app.quit();

const DEF = { v: 4, model: 'pixel', strength: 1, sharp: 0.5, grad: 0.8, real: 1, text: 1, lines: 1, ink: 1, weight: 0.5, form: 0.7, grain: 0.5, vintage: 0.5, motion: 0.4, restore: 1, clean: 0.7, refine: 0, edge: 0, tone: 0, glow: 0, shade: 0, focus: 0.5, light: 0.6, lightStyle: 'natural', scan: 0, layout: 'full', aspect: 'auto', native: 'auto', capture: 'screen', split: false, stats: true };
let S = { ...DEF }, panel, overlay, tray, demo, target = null, timer, source = null, quitting = false, status = 'Off', last = '';
const file = () => path.join(app.getPath('userData'), 'settings.json');
const send = (w, ...a) => { if (w && !w.isDestroyed()) w.webContents.send(...a); };
const say = t => { if (t !== status) { status = t; push(); } };
const push = () => send(panel, 'state', { s: S, on: !!target, title: target?.title || '', status });

function setStatusOff(msg) {
  clearInterval(timer); timer = null; target = null; last = '';
  if (overlay && !overlay.isDestroyed()) overlay.destroy();
  overlay = null; status = msg || 'Off'; push();
}

async function start(t) {                      // t: {hwnd, id, title}
  setStatusOff('Starting…');
  let r = null, loc = null;
  if (win.isWindows) {
    r = win.rect(t.hwnd);
    if (!r) return setStatusOff('That window has closed. Refresh the list and pick it again.');
    if (r.hidden) return setStatusOff('That window is minimised. Restore it, then try again.');
    loc = win.locate(r);
  } else { const { screen } = require('electron'); const d = screen.getPrimaryDisplay(); loc = { display: d, mon: d.bounds, rel: null }; }
  // Hiding a window from capture needs Windows 10 2004+; older versions must capture the game window itself
  const useWindow = S.capture === 'window' || !win.isWindows || Number(os.release().split('.')[2]) < 19041;
  const list = await desktopCapturer.getSources({ types: [useWindow ? 'window' : 'screen'], thumbnailSize: { width: 0, height: 0 } });
  source = useWindow ? list.find(x => x.id === t.id || (t.hwnd && x.id.split(':')[1] === String(t.hwnd)))
                     : list.find(x => x.display_id === String(loc.display.id)) || (list.length === 1 ? list[0] : null);
  if (!source) return setStatusOff("Windows wouldn't let me capture that. Try the other capture method under Advanced.");
  target = { ...t, title: t.title || source.name, displayId: loc.display.id, useWindow };
  const b = S.layout === 'place' && r ? win.toDip(r) : loc.display.bounds;
  overlay = new BrowserWindow({
    ...b, show: false, frame: false, backgroundColor: '#000000',
    focusable: false, skipTaskbar: true, resizable: false, movable: false, hasShadow: false, thickFrame: false, roundedCorners: false, enableLargerThanScreen: true,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), backgroundThrottling: false },
  });
  const me = overlay;
  overlay.setIgnoreMouseEvents(true);          // clicks go straight through to the game
  overlay.setAlwaysOnTop(true, 'screen-saver');
  overlay.webContents.on('render-process-gone', () => { if (overlay === me) setStatusOff('The filter crashed. Your graphics driver may have reset; try again.'); });
  await overlay.loadFile(path.join(__dirname, 'overlay.html'));
  if (overlay !== me) return;
  if (!useWindow) overlay.setContentProtection(true);   // hide the overlay from its own capture
  send(overlay, 'settings', S);
  overlay.webContents.executeJavaScript('begin()', true).catch(e => overlay === me && setStatusOff('Capture failed: ' + e.message));
  track(); timer = setInterval(track, 100);
  push();
}
function track() {
  if (!target || !overlay || overlay.isDestroyed()) return;
  if (!win.isWindows) { if (!last) { last = 'x'; send(overlay, 'rect', { crop: null, frame: null, place: null }); } return; }
  const r = win.rect(target.hwnd);
  if (!r) return setStatusOff('The game closed, so the filter switched off.');
  if (r.hidden) { if (overlay.isVisible()) overlay.hide(); return; }
  // Hide when another program is in front, so alt-tab works as normal
  const fg = win.foreground();
  const away = fg && fg !== target.hwnd;
  if (away) { if (overlay.isVisible()) overlay.hide(); return; }
  if (!overlay.isVisible() && target.live) reveal();
  const loc = win.locate(r);
  if (loc.display.id !== target.displayId) { const t = target; return void start(t); }
  const k = JSON.stringify([loc.rel, loc.mon]);
  if (k !== last) { last = k; if (S.layout === 'place') overlay.setBounds(win.toDip(r)); send(overlay, 'rect', { crop: loc.rel, frame: { w: loc.mon.width, h: loc.mon.height } }); }
}
function reveal() {
  overlay.showInactive(); overlay.setAlwaysOnTop(true, 'screen-saver');
  if (!target.useWindow) overlay.setContentProtection(true);
}
async function list() {
  const mine = [panel, overlay].filter(w => w && !w.isDestroyed()).map(w => w.getMediaSourceId());
  const l = await desktopCapturer.getSources({ types: ['window'], thumbnailSize: { width: 320, height: 200 } });
  return l.filter(x => !mine.includes(x.id) && x.name && !x.thumbnail.isEmpty())
          .map(x => ({ id: x.id, hwnd: Number(x.id.split(':')[1]), title: x.name, thumb: x.thumbnail.toDataURL() }));
}
function hotToggle() {
  if (target) return setStatusOff('Off');
  const h = win.foreground();
  if (h) start({ hwnd: h, id: `window:${h}:0`, title: '' }); else showPanel();
}
function set(p) {
  const restart = target && ['layout', 'capture'].some(k => k in p && p[k] !== S[k]);
  for (const k in p) if (k in DEF) S[k] = p[k];
  try { fs.writeFileSync(file(), JSON.stringify(S)); } catch {}
  send(overlay, 'settings', S); push();
  if (restart) start(target);
}
function showPanel() {
  if (panel && !panel.isDestroyed()) { panel.show(); panel.focus(); return; }
  panel = new BrowserWindow({ width: 460, height: 760, minWidth: 380, title: 'SpriteGlass', backgroundColor: '#15171c', autoHideMenuBar: true, icon: path.join(__dirname, 'icon.png'), webPreferences: { preload: path.join(__dirname, 'preload.js') } });
  panel.loadFile(path.join(__dirname, 'panel.html'));
  panel.on('close', e => { if (!quitting) { e.preventDefault(); panel.hide(); } });
}
function openDemo() {
  if (demo && !demo.isDestroyed()) return demo;
  demo = new BrowserWindow({ width: 768, height: 672, useContentSize: true, resizable: false, title: 'SpriteGlass test game', autoHideMenuBar: true, backgroundColor: '#000', webPreferences: { backgroundThrottling: false } });
  demo.loadFile(path.join(__dirname, 'demo.html'));
  return demo;
}
app.on('second-instance', showPanel);
app.on('window-all-closed', () => {});
app.on('before-quit', () => { quitting = true; });
app.whenReady().then(() => {
  try { const old = JSON.parse(fs.readFileSync(file(), 'utf8')); if (old.v === DEF.v) S = { ...DEF, ...old }; } catch {}
  session.defaultSession.setDisplayMediaRequestHandler((q, cb) => source ? cb({ video: source }) : cb({}));
  ipcMain.handle('list', list);
  ipcMain.handle('init', () => ({ s: S, on: !!target, title: target?.title || '', status, windows: win.isWindows }));
  ipcMain.on('start', (e, t) => { win.focus(t.hwnd); setTimeout(() => start(t), 150); });
  ipcMain.on('stop', () => setStatusOff('Off'));
  ipcMain.on('set', (e, p) => set(p));
  ipcMain.on('demo', () => openDemo());
  ipcMain.on('live', e => { if (target && overlay && e.sender === overlay.webContents && !target.live) { target.live = true; reveal(); } });
  ipcMain.on('status', (e, t) => { if (overlay && !overlay.isDestroyed() && e.sender === overlay.webContents) say(t); });
  ipcMain.on('fail', (e, t) => { if (overlay && !overlay.isDestroyed() && e.sender === overlay.webContents) setStatusOff(t); });
  const keys = { 'Alt+Shift+U': hotToggle, 'Alt+Shift+M': () => set({ model: S.model === 'pixel' ? 'art' : S.model === 'art' ? 'photo' : 'pixel' }), 'Alt+Shift+C': () => set({ split: !S.split }), 'Alt+Shift+S': () => set({ motion: S.motion > 0 ? 0 : 0.4 }), 'Alt+Shift+Q': () => app.quit() };
  for (const k in keys) if (!globalShortcut.register(k, keys[k])) console.warn('Hotkey already in use:', k);
  tray = new Tray(nativeImage.createFromPath(path.join(__dirname, 'icon.png')).resize({ width: 16, height: 16 }));
  tray.setToolTip('SpriteGlass'); tray.on('click', showPanel);
  tray.setContextMenu(Menu.buildFromTemplate([{ label: 'Open', click: showPanel }, { label: 'Filter off', click: () => setStatusOff('Off') }, { type: 'separator' }, { label: 'Quit', click: () => app.quit() }]));
  showPanel();
  if (process.env.SG_TEST) require(process.env.SG_TEST)({ openDemo, start, set, list, get overlay() { return overlay; }, get panel() { return panel; }, get status() { return status; } });
});
app.on('will-quit', () => globalShortcut.unregisterAll());

const { contextBridge, ipcRenderer: r } = require('electron');
const on = c => f => r.on(c, (e, x) => f(x));
contextBridge.exposeInMainWorld('sg', {
  init: () => r.invoke('init'), list: () => r.invoke('list'), start: t => r.send('start', t), stop: () => r.send('stop'), set: p => r.send('set', p), demo: () => r.send('demo'),
  live: () => r.send('live'), status: t => r.send('status', t), fail: t => r.send('fail', t),
  onState: on('state'), onSettings: on('settings'), onRect: on('rect'),
});

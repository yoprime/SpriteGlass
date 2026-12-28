importScripts('grid.js');
let c, g;
onmessage = ({ data: { bmp, id } }) => {
  if (!c || c.width !== bmp.width || c.height !== bmp.height) { c = new OffscreenCanvas(bmp.width, bmp.height); g = c.getContext('2d', { willReadFrequently: true }); }
  g.drawImage(bmp, 0, 0); bmp.close();
  const W = c.width, H = c.height, d = g.getImageData(0, 0, W, H).data;
  let x0 = W, x1 = -1, y0 = H, y1 = -1;
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) if (d[i] + d[i + 1] + d[i + 2] > 60) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  postMessage({ id, W, H, grid: detectGrid(d, W, H), box: x1 < 0 ? null : { mx: Math.min(x0, W - 1 - x1), my: Math.min(y0, H - 1 - y1) } });
};

// Works out a game's real pixel grid from an enlarged picture.
// data: RGBA, returns {x,y,w,h,nw,nh} (picture area inside the frame + native size) or null.
function detectGrid(d, W, H) {
  // Brightness only: screen capture blurs colour slightly, but keeps brightness sharp
  const cx = new Float64Array(W + 1), cy = new Float64Array(H + 1), Y = new Uint8Array(W * H);
  let x0 = W, x1 = -1, y0 = H, y1 = -1;
  for (let y = 0, i = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4, j++) {
    const v = Y[j] = (d[i] * 54 + d[i + 1] * 183 + d[i + 2] * 19) >> 8;
    if (v > 14) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (x) { const e = Math.abs(v - Y[j - 1]); if (e > 14) cx[x] += Math.min(e, 80); }
    if (y) { const e = Math.abs(v - Y[j - W]); if (e > 14) cy[y] += Math.min(e, 80); }
  }
  if (x1 - x0 < 60 || y1 - y0 < 60) return null;
  // Best grid for one axis: every colour change should land on a grid line.
  const axis = (c, L, lo, hi) => {
    let tot = 0, lines = 0; for (let i = 1; i < L; i++) { tot += c[i]; if (c[i] > 0) lines++; }
    if (!tot || lines < 12) return null;
    let best = null;
    const test = (o, len, n) => {          // o: offset, len: picture length, n: native count
      let s = 0; const k = len / n;
      for (let i = 0; i <= n; i++) { const p = Math.round(o + i * k); if (p > 0 && p < L) s += c[p]; }
      const cover = s / tot, chance = 1 / k, score = (cover - chance) / (1 - chance);
      if (cover > .93 && (!best || score > best.score + .004 || (score > best.score - .004 && k > best.k + .01))) best = { score, o, len, n, k };
    };
    for (let k = 2; k <= 12; k++) for (let p = 0; p < k; p++) {   // whole-number scales, any offset
      const a = p + Math.floor((lo - p) / k) * k, b = p + Math.ceil((hi + 1 - p) / k) * k;
      const s = Math.max(a, p), e = Math.min(b, p + Math.floor((L - p) / k) * k), n = Math.round((e - s) / k);
      if (n > 40) test(s, n * k, n);
    }
    if (!best) {                           // uneven stretch: programs round either way, so allow the pixel on both sides
      const m = Math.min(lo, L - 1 - hi), tries = m > 2 ? [...[0, 1, 2].map(j => [m + j, L - 2 * m - 2 * j]), [0, L]] : [[0, L]];
      for (const [o, len] of tries) for (let n = 120; !best && n <= Math.min(720, len / 2.15); n++) {   // smallest that fits wins
        let s = 0; const k = len / n;
        for (let i = 0; i <= n; i++) { const v = o + i * k, f = Math.floor(v + 1e-6), g = Math.ceil(v - 1e-6); if (f > 0) s += c[f]; if (g !== f && g < L) s += c[g]; }
        const cover = s / tot, chance = Math.min(.99, 2 / k), score = (cover - chance) / (1 - chance);
        if (cover > .97 && score > .8) best = { score, o, len, n, k };
      }
    }
    return best;
  };
  const a = axis(cx, W, x0, x1), b = axis(cy, H, y0, y1);
  if (!a || !b) return null;
  // Black edges: centred, tidy sizes only, so a dark scene can't shave the picture.
  const full = (g, L) => { if (Number.isInteger(g.k)) { const l = Math.floor(g.o / g.k), r = Math.floor((L - g.o - g.len) / g.k), t = Math.min(l, r); g.o -= (l - t) * g.k; g.len += (l - t + r - t) * g.k; g.n = Math.round(g.len / g.k); } return g; };
  full(a, W); full(b, H);
  return { x: a.o, y: b.o, w: a.len, h: b.len, nw: a.n, nh: b.n };
}
if (typeof module !== 'undefined') module.exports = { detectGrid };

// Finds a game's real pixels inside a screenshot: where the picture sits, and how many pixels it has.
export type Grid = { x: number; y: number; w: number; h: number; nw: number; nh: number; err: number };

const SIZES: [number, number][] = [
  [256, 200], [240, 200],   [256, 224], [256, 240], [256, 239], [240, 224], [256, 192], [256, 256], [240, 256], [320, 224], [320, 240], [320, 200], [320, 256], [288, 224], [304, 224], [384, 224], [400, 254], [336, 240], [352, 240], [368, 240], [384, 240], [320, 232], [256, 232],
  [160, 144], [240, 160], [160, 152], [160, 102], [224, 144], [224, 256], [224, 288], [240, 320], [224, 320], [224, 384], [256, 384], [384, 272], [280, 192], [292, 240], [348, 224], [264, 240], [399, 253], [395, 254], [512, 224], [512, 240],
];

export function findGrid(rgba: Uint8ClampedArray | Uint8Array, W: number, H: number): Grid | null {
  const Y = new Float32Array(W * H);
  for (let i = 0, j = 0; j < Y.length; i += 4, j++) Y[j] = rgba[i] * .3 + rgba[i + 1] * .5 + rgba[i + 2] * .2;
  // The same scattered test points for every guess, kept to the middle so bezels don't count
  const N = 5000, px = new Float32Array(N), py = new Float32Array(N); let r = 12345;
  const rnd = () => { r = (r + 0x6D2B79F5) | 0; let t = Math.imul(r ^ (r >>> 15), 1 | r); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  for (let i = 0; i < N; i++) { px[i] = .06 + .88 * rnd(); py[i] = .06 + .88 * rnd(); }
  const at = (x: number, y: number) => Y[(y < 0 ? 0 : y >= H ? H - 1 : y | 0) * W + (x < 0 ? 0 : x >= W ? W - 1 : x | 0)];

  // If the guess is right, every screen pixel matches the middle of the game pixel it belongs to
  const score = (x: number, y: number, w: number, h: number, nw: number, nh: number, n = N): number => {
    const kx = w / nw, ky = h / nh; let sharp = 0, act = 0, inner = 0; const tol = (k: number) => Math.abs(k - Math.round(k)) < .01 ? .3 : Math.min(.6, k * .16), rx = tol(kx), ry = tol(ky);
    const cell = (a: number, b: number) => at(x + ((a < 0 ? 0 : a >= nw ? nw - 1 : a) + .5) * kx, y + ((b < 0 ? 0 : b >= nh ? nh - 1 : b) + .5) * ky);
    for (let i = 0; i < n; i++) {
      const X = Math.floor(x + px[i] * w), Z = Math.floor(y + py[i] * h), v = at(X, Z), u = (X + .5 - x) / kx, t = (Z + .5 - y) / ky, a = Math.floor(u), b = Math.floor(t), c = cell(a, b);
      const edge = Math.min(u - a, 1 - (u - a)) * kx < rx || Math.min(t - b, 1 - (t - b)) * ky < ry;   // a border pixel can round either way
      const self = X === Math.floor(x + (a + .5) * kx) && Z === Math.floor(y + (b + .5) * ky);   // comparing the middle with itself proves nothing
      if (edge) sharp += .12 * Math.min(40, Math.abs(v - c)); else if (!self) { sharp += Math.min(40, Math.abs(v - c)); inner++; }
      act += Math.min(40, Math.abs(cell(a + 1, b) - c)) + Math.min(40, Math.abs(cell(a, b + 1) - c));
    }
    if (act / n < 1.2 || inner < n * .12) return 9;   // nothing to judge by: a black or plain screen
    return sharp * n / inner / act * 2;
  };

  const seen = new Set<string>(), all: Grid[] = [];
  const add = (w: number, h: number, nw: number, nh: number) => {
    w = Math.round(w); h = Math.round(h); if (w > W + 1 || h > H + 1 || w / nw < 1.8 || h / nh < 1.8) return;
    const x = Math.floor((W - w) / 2), y = Math.floor((H - h) / 2), key = [w, h, nw, nh].join(); if (seen.has(key)) return; seen.add(key);
    all.push({ x, y, w, h, nw, nh, err: score(x, y, w, h, nw, nh, 900) });
  };
  for (const [nw, nh] of SIZES) {
    const tall = nh > nw, heights = new Set<number>([H, Math.floor(H * .9)]); for (let k = 2; k * nh <= H; k++) heights.add(k * nh);
    for (const h of heights) for (const asp of [tall ? 3 / 4 : 4 / 3, nw / nh, nw / nh * 8 / 7, 16 / 9, W / H]) { const w = h * asp; add(w, h, nw, nh); if (w > W) add(W, W / asp, nw, nh); add(Math.round(w / nw) * nw, h, nw, nh); }
    add(W, H, nw, nh);
  }
  const exact = sharpGrid(Y, W, H);   // any size at all, but only when the scaling is razor sharp and nothing surrounds the game
  if (exact) all.push({ ...exact, err: score(exact.x, exact.y, exact.w, exact.h, exact.nw, exact.nh, 900) });
  all.sort((a, b) => a.err - b.err);
  // Sharpen the most promising guesses with small shifts and stretches. One per pixel size, so different sizes all get a chance
  const pick: Grid[] = [], used = new Set<string>(); for (const g of all) { const k = [(g.w / g.nw * 8) | 0, (g.h / g.nh * 8) | 0].join(); if (!used.has(k) && pick.length < 24) { used.add(k); pick.push(g); } }
  const fine = (g: Grid) => {
    let c = { ...g, err: score(g.x, g.y, g.w, g.h, g.nw, g.nh, 2000) };
    for (const s of [3, 1]) for (let again = true, k = 0; again && k < 5; k++) {
      again = false;
      for (const [dx, dy, dw, dh] of [[s, 0, 0, 0], [-s, 0, 0, 0], [0, s, 0, 0], [0, -s, 0, 0], [0, 0, s, 0], [0, 0, -s, 0], [0, 0, 0, s], [0, 0, 0, -s]]) {
        const e = score(c.x + dx, c.y + dy, c.w + dw, c.h + dh, c.nw, c.nh, 2000); if (e < c.err - .002) { c = { ...c, x: c.x + dx, y: c.y + dy, w: c.w + dw, h: c.h + dh, err: e }; again = true; }
      }
    }
    return { ...c, err: score(c.x, c.y, c.w, c.h, c.nw, c.nh) };
  };
  const good = pick.map(fine).sort((a, b) => a.err - b.err); if (!good.length || good[0].err > LIMIT) return null;
  // Finer grids fit too, so the largest pixels that still fit are the real ones
  const area = (g: Grid) => g.w / g.nw * g.h / g.nh, fits = good.filter(g => g.err <= Math.min(LIMIT, good[0].err + .03)).sort((a, b) => area(b) - area(a)), base = fits[0];
  // Any window onto the same pixels fits equally well: take the snuggest one that covers everything that isn't black, or failing that (a bezel) the biggest
  let x0 = W, x1 = 0, y0 = H, y1 = 0; for (let y = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, j++) if (Y[j] > 14) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  const covers = (g: Grid) => g.x <= x0 + 2 && g.y <= y0 + 2 && g.x + g.w >= x1 - 1 && g.y + g.h >= y1 - 1, size = (g: Grid) => Math.round(Math.log(g.w * g.h) * 60);
  const kx = base.w / base.nw, ky = base.h / base.nh, same = all.concat(good).filter(g => Math.abs(g.w / g.nw / kx - 1) < .004 && Math.abs(g.h / g.nh / ky - 1) < .004).map(g => ({ ...g, err: score(g.x, g.y, g.w, g.h, g.nw, g.nh) })).filter(g => g.err <= base.err + .02);
  const snug = same.filter(covers).sort((a, b) => size(a) - size(b) || a.err - b.err)[0], big = same.sort((a, b) => size(b) - size(a) || a.err - b.err)[0];
  return snug ?? big ?? base;
}
const LIMIT = .09;

type Axis = { score: number; o: number; len: number; n: number; k: number };
function sharpGrid(Y: Float32Array, W: number, H: number) {
  const cx = new Float64Array(W + 1), cy = new Float64Array(H + 1); let x0 = W, x1 = -1, y0 = H, y1 = -1;
  for (let y = 0, j = 0; y < H; y++) for (let x = 0; x < W; x++, j++) {
    const v = Y[j]; if (v > 14) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (x) { const e = Math.abs(v - Y[j - 1]); if (e > 14) cx[x] += Math.min(e, 80); }
    if (y) { const e = Math.abs(v - Y[j - W]); if (e > 14) cy[y] += Math.min(e, 80); }
  }
  if (x1 - x0 < 60 || y1 - y0 < 60) return null;
  // Best grid for one axis: every colour change should land on a grid line.
  const axis = (c: Float64Array, L: number, lo: number, hi: number) => {
    let tot = 0, lines = 0; for (let i = 1; i < L; i++) { tot += c[i]; if (c[i] > 0) lines++; }
    if (!tot || lines < 12) return null;
    let best: Axis | null = null;
    const test = (o: number, len: number, n: number) => {          // o: offset, len: picture length, n: native count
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
    return best as Axis | null;
  };
  const a = axis(cx, W, x0, x1), b = axis(cy, H, y0, y1);
  if (!a || !b) return null;
  // Black edges: centred, tidy sizes only, so a dark scene can't shave the picture.
  const full = (g: Axis, L: number) => { if (Number.isInteger(g.k)) { const l = Math.floor(g.o / g.k), r = Math.floor((L - g.o - g.len) / g.k), t = Math.min(l, r); g.o -= (l - t) * g.k; g.len += (l - t + r - t) * g.k; g.n = Math.round(g.len / g.k); } return g; };
  full(a, W); full(b, H);
  return { x: a.o, y: b.o, w: a.len, h: b.len, nw: a.n, nh: b.n };
}

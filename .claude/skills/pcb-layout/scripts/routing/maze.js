// Route nets one after another on a 0.05 mm grid (A*, 45 degree moves, vias). The plan decides order, layers and width.
//
// node maze.js board.geo.json plan.json out.json [fixed1.json ...]
//   board.geo.json  written by check_routes.py (pads); fixed*.json: route files whose copper must stay (see check_routes.py)
// Plan, lengths in mm:
// {"region": [x0, y0, x1, y1],                   search area, default whole board
//  "steps": [{"net": "VSYS",                     or a pin such as "U601.3"
//             "pins": ["U201.3", "C202.1"],      default: all pads of the net inside the region; also ["x,y,layer"] for a point
//             "width": 0.15, "layers": [1, 4], "via": [0.2, 0.5], "viaCost": 3, "maxVias": n (warning only),
//             "clear": 0.15, "layerCost": {"3": 2}, "avoid": [[x0, y0, x1, y1, cost]], "cross": true (may run over other copper areas)
//            },
//            {"net": "GND", "drop": true, "pins": [...], "width": 0.3, "maxLength": 2, "share": false}],
//                                               every pad (default: all SMD pads of the net) gets a short track and its own via to the plane
//                                               (GND: L2; other nets: their copper area on L3). share: may end at an existing via of the net
//             {"net": "GND", "stitch": 5, "layers": [1, 4]}     vias on a 5 mm raster and every 5 mm along the board edge, where there is
//                                               room on all layers and no other via of the net within half the pitch. Not inside "avoid": [[x0, y0, x1, y1]].
//                                               Use it as the last step
//  "rip": 6,                                    a net may push out nets routed by earlier steps (not ready-made or fixed copper); each net
//                                               is routed again at most this many times. Default 0: nothing is pushed out
//  "polish": 2,                                 afterwards every net made by the steps is taken out and routed again this many times: shorter, fewer vias
//  "tracks": [], "vias": [], "areas": [], "keepouts": []}      copied to the output before routing starts
// A net that cannot be connected is reported with the nets that are in the way. Exit code 1 if anything failed.
const fs = require('fs');
const [geoFile, planFile, outFile, ...fixedFiles] = process.argv.slice(2);
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const geo = read(geoFile), plan = read(planFile);
const G = 0.05, [X0, Y0, X1, Y1] = plan.region || [0, 0, 100, 80];
const NX = Math.round((X1 - X0) / G) + 1, NY = Math.round((Y1 - Y0) / G) + 1, N = NX * NY;
// Net names without the sheet path. "Net-(U101-EN/UVLO)" has a slash too and stays whole: U102 has the same ending
const short = (n) => { const s = n.startsWith('/') ? n.split('/').pop() : n; return { USB_DP: 'USB_D+', USB_DM: 'USB_D-' }[s] || s; };
const NODE = /^Net-\(U60[12][AB]-\+\)$/;
// Needed spacing between two nets; pad = one of the two is a pad
function spacing(a, b, base, pad) {
  let s = Math.max(base, 0.15);
  if (a === 'DCIN' || b === 'DCIN') s = Math.max(s, 0.2);
  if (NODE.test(a) || NODE.test(b)) s = Math.max(s, pad ? 0.2 : 0.3);
  if (/^USB_D[+-]$/.test(a) !== /^USB_D[+-]$/.test(b) && a !== 'GND' && b !== 'GND' && !pad) s = Math.max(s, 0.5);
  return s;
}
const pads = geo.pads.map(([ref, number, net, on, rings, hole, x, y]) => ({ id: `${ref}.${number}`, net: short(net) || `#${ref}.${number}`, on, ring: rings[0], hole, x, y }))
  .filter((p) => p.ring);
const pinNet = Object.fromEntries(pads.map((p) => [p.id, p.net]));
const known = new Set(pads.map((p) => p.net));
const netOf = (n) => { const s = pinNet[n] || short(n); if (!known.has(s)) throw new Error(`unknown net or pin: ${n} (names like Net-(U101-EN/UVLO) must be complete)`); return s; };
const copper = { tracks: [], vias: [], areas: [], keepouts: [] }, out = { tracks: [], vias: [], areas: [], keepouts: [] };
const add = (d, mine) => { for (const k in copper) for (const item of d[k] || []) { copper[k].push(item); if (mine) out[k].push(item); } };
fixedFiles.forEach((f) => add(read(f), false)); add(plan, true);

const segDist = (px, py, ax, ay, bx, by) => {
  const dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy, t = l ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l)) : 0;
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
};
// Signed distance to a polygon: negative inside
function polyDist(px, py, r) {
  let inside = false, d = 1e9;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [ax, ay] = r[i], [bx, by] = r[j];
    if ((ay > py) !== (by > py) && px < (bx - ax) * (py - ay) / (by - ay) + ax) inside = !inside;
    d = Math.min(d, segDist(px, py, ax, ay, bx, by));
  }
  return inside ? -d : d;
}
function cells(bx0, by0, bx1, by1, fn) {
  const i0 = Math.max(0, Math.ceil((bx0 - X0) / G - 1e-9)), i1 = Math.min(NX - 1, Math.floor((bx1 - X0) / G + 1e-9));
  const j0 = Math.max(0, Math.ceil((by0 - Y0) / G - 1e-9)), j1 = Math.min(NY - 1, Math.floor((by1 - Y0) / G + 1e-9));
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) fn(j * NX + i, X0 + i * G, Y0 + j * G);
}
const box = (r, m) => [Math.min(...r.map((p) => p[0])) - m, Math.min(...r.map((p) => p[1])) - m, Math.max(...r.map((p) => p[0])) + m, Math.max(...r.map((p) => p[1])) + m];
const REACH = 1.0;
for (const p of pads) {
  const idx = [], dist = [];
  let deep = 0;
  cells(...box(p.ring, REACH), (c, x, y) => { const d = polyDist(x, y, p.ring); if (d <= REACH) { idx.push(c); dist.push(d); deep = Math.min(deep, d); } });
  p.idx = Int32Array.from(idx); p.dist = Float32Array.from(dist); p.deep = deep;
}

// Everything on one layer (or all) as {net, layer, visit(limit, fn)}; fn gets each cell closer than limit
function shapes() {
  const list = [];
  for (const p of pads) for (const l of p.on) list.push({ net: p.net, layer: l, pad: true, visit: (m, fn) => { for (let k = 0; k < p.idx.length; k++) if (p.dist[k] < m) fn(p.idx[k], p.dist[k]); } });
  for (const track of copper.tracks) for (let k = 1; k < track[3].length; k++) {
    const [net, layer, w, pts] = track;
    const [a, b] = [pts[k - 1], pts[k]];
    list.push({ net: netOf(net), layer, routed: true, mine: track.mine, visit: (m, fn) => cells(...box([a, b], m + w / 2), (c, x, y) => { const d = segDist(x, y, ...a, ...b) - w / 2; if (d < m) fn(c, d); }) });
  }
  for (const via of copper.vias) for (const l of [1, 2, 3, 4]) {
    const [net, vx, vy, , dia] = via;
    list.push({ net: netOf(net), layer: l, routed: true, mine: via.mine, via: true, visit: (m, fn) => cells(vx - m - dia / 2, vy - m - dia / 2, vx + m + dia / 2, vy + m + dia / 2, (c, x, y) => { const d = Math.hypot(x - vx, y - vy) - dia / 2; if (d < m) fn(c, d); }) });
  }
  return list;
}
class Heap {
  constructor() { this.k = []; this.v = []; }
  push(key, val) { const { k, v } = this; let i = k.length; k.push(key); v.push(val); while (i) { const p = (i - 1) >> 1; if (k[p] <= key) break; k[i] = k[p]; v[i] = v[p]; i = p; } k[i] = key; v[i] = val; }
  pop() {
    const { k, v } = this, top = v[0], key = k.pop(), val = v.pop(), n = k.length;
    if (n) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && k[c + 1] < k[c]) c++; if (k[c] >= key) break; k[i] = k[c]; v[i] = v[c]; i = c; } k[i] = key; v[i] = val; }
    return top;
  }
}
const DIR = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];

// Obstacles that never change (pads, holes, edge, keepouts, ready-made and fixed copper), per width, spacing and via size.
// Cell value: 0 free, n > 0 only blocked for nets other than n, -1 blocked for all
const netId = {}, idOf = (net) => (netId[net] ||= Object.keys(netId).length + 1), special = (net) => (net === 'DCIN' || NODE.test(net) || /^USB_D[+-]$/.test(net) || net === 'GND' ? net : '');
const cache = new Map();
function fixedMap(net, width, base, hole, dia, step) {
  const key = [special(net), width, base, hole, dia, !!step.cross, !!step.viaInPad].join();
  if (cache.has(key)) return cache.get(key);
  const on = [0, 1, 2, 3, 4].map((l) => (l ? new Int16Array(N) : null)), via = new Int16Array(N), small = 0.001;
  const put = (a, c, id) => { a[c] = a[c] === 0 || a[c] === id ? id : -1; };
  for (const s of shapes()) {
    if (s.mine) continue;
    const id = idOf(s.net), gap = spacing(net === s.net ? '' : net, s.net, base, s.pad);
    s.visit(gap + width / 2 - small, (c) => put(on[s.layer], c, id));
    s.visit(gap + dia / 2 - small, (c) => put(via, c, id));
    if ((s.pad && !step.viaInPad) || s.via) s.visit(dia / 2 + 0.05, (c) => { via[c] = -1; });                      // no via in a pad or on a via
  }
  for (const p of pads) if (p.hole) cells(p.x - 4, p.y - 4, p.x + 4, p.y + 4, (c, x, y) => {                      // 0.3 mm hole to hole, 0.28 mm hole to track
    const d = Math.hypot(x - p.x, y - p.y) - p.hole / 2;
    if (d < 0.3 + hole / 2) via[c] = -1;
    if (d < 0.28 + width / 2) for (let l = 1; l <= 4; l++) put(on[l], c, idOf(p.net));
  });
  for (const [aNet, layer, , pts] of copper.areas) {
    const id = idOf(netOf(aNet));
    if (netOf(aNet) === 'GND' || layer === 2 || layer === 3 || step.cross) continue;
    cells(...box(pts, 1), (c, x, y) => { const d = polyDist(x, y, pts); if (d < base + width / 2) put(on[layer], c, id); if (d < base + dia / 2) put(via, c, id); });
  }
  for (const [layers, pts, what] of copper.keepouts) if (what === 'all') cells(...box(pts, 1), (c, x, y) => {
    const d = polyDist(x, y, pts);
    if (d < width / 2) layers.forEach((l) => { on[l][c] = -1; });
    if (d < dia / 2) via[c] = -1;
  });
  cells(X0, Y0, X1, Y1, (c, x, y) => {
    const d = Math.min(x, y, 100 - x, 80 - y);
    if (d < width / 2 + 0.3) for (let l = 1; l <= 4; l++) on[l][c] = -1;
    if (d < dia / 2 + 0.3) via[c] = -1;
  });
  cache.set(key, { on, via });
  return cache.get(key);
}
const pool = [], hist = {}, histVia = new Float32Array(N);
let used = 0;
const take = (Type, value = 0) => { const k = pool.findIndex((a, i) => i >= used && a instanceof Type); if (k < 0) pool.splice(used, 0, new Type(N)); else pool.splice(used, 0, pool.splice(k, 1)[0]); return pool[used++].fill(value); };
function route(step) {
  used = 0;
  const net = netOf(step.net), width = step.width || 0.15, layers = step.layers || [1, 4], L = layers.length, [hole, dia] = step.via || [0.2, 0.5];
  const base = step.clear || 0.15, viaCost = step.viaCost ?? 3, small = 0.001;
  const fixed = fixedMap(net, width, base, hole, dia, step), id = idOf(net), hard = layers.map((l) => fixed.on[l]), hardVia = fixed.via;
  const blocked = (li, c) => hard[li][c] !== 0 && hard[li][c] !== id;
  // soft: copper of an earlier step (can be pushed out). softVia: the same for vias, 2 = via of this net
  const soft = layers.map(() => take(Uint8Array)), softVia = take(Uint8Array), owner = layers.map(() => take(Int32Array)), ownerVia = take(Int32Array);
  const noVia = (c) => (hardVia[c] !== 0 && hardVia[c] !== id) || softVia[c] === 2;
  const factor = layers.map((l) => (step.layerCost || {})[l] || 1), extra = step.avoid ? take(Float32Array, 1) : null;
  const list = shapes(), names = [...new Set(list.map((s) => s.net))];
  for (const s of list) if (s.mine) {
    const li = layers.indexOf(s.layer), n = names.indexOf(s.net);
    if (s.net === net) { if (s.via) s.visit(dia / 2 + 0.05, (c) => { softVia[c] = 2; }); continue; }
    if (li >= 0) s.visit(spacing(net, s.net, base) + width / 2 - small, (c) => { soft[li][c] = 1; owner[li][c] = n; });
    s.visit(spacing(net, s.net, base) + dia / 2 - small, (c) => { if (softVia[c] !== 2) { softVia[c] = 1; ownerVia[c] = n; } });
  }
  for (const [ax0, ay0, ax1, ay1, cost] of step.avoid || []) cells(ax0, ay0, ax1, ay1, (c) => { extra[c] *= cost; });

  // Pieces of this net: pads, points, tracks, vias, areas; joined when they touch
  const piece = [], wanted = step.pins ? new Set(step.pins) : null;
  for (const p of pads) if (p.net === net && p.x > X0 && p.x < X1 && p.y > Y0 && p.y < Y1) {
    const limit = -Math.min(width / 2, -p.deep * 0.95), inner = [], all = [];
    for (let k = 0; k < p.idx.length; k++) { if (p.dist[k] <= limit + 1e-6) inner.push(p.idx[k]); if (p.dist[k] <= 0) all.push(p.idx[k]); }
    piece.push({ name: p.id, on: p.on, all, inner: inner.length ? inner : all, need: !wanted || wanted.has(p.id) });
  }
  for (const s of step.pins || []) if (/^[\d.]+,[\d.]+,\d$/.test(s)) {
    const [x, y, l] = s.split(',').map(Number), c = Math.round((y - Y0) / G) * NX + Math.round((x - X0) / G);
    piece.push({ name: s, on: [l], all: [c], inner: [c], need: true });
  }
  for (const s of list) if (s.net === net && !s.pad) { const all = [], inner = []; s.visit(0, (c, d) => { all.push(c); if (d < -0.02) inner.push(c); }); if (all.length) piece.push({ name: 'copper', on: [s.layer], all, inner: inner.length ? inner : all, via: s.via }); }
  copper.vias.filter((v) => netOf(v[0]) === net).forEach((v, k) => { const on = piece.filter((p) => p.via); for (let l = 1; l < 4; l++) on[4 * k + l]?.all.length && (on[4 * k + l].twin = on[4 * k]); });
  // A drop needs its own via even where a copper area on the same layer touches the pad
  for (const [aNet, layer, , pts] of copper.areas) if (netOf(aNet) === net && !step.drop) {
    const all = [], inner = [];
    cells(...box(pts, 0), (c, x, y) => { const d = polyDist(x, y, pts); if (d <= 0) all.push(c); if (d < -width / 2) inner.push(c); });
    piece.push({ name: `area L${layer}`, on: [layer], all, inner });
  }
  const parent = piece.map((_, i) => i), find = (i) => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  piece.forEach((p, i) => { if (p.twin) parent[find(i)] = find(piece.indexOf(p.twin)); });
  const mark = take(Int32Array);
  for (let l = 1; l <= 4; l++) {
    mark.fill(-1);
    piece.forEach((p, i) => { if (p.on.includes(l)) for (const c of p.all) { if (mark[c] < 0) mark[c] = i; else parent[find(i)] = find(mark[c]); } });
  }
  const missing = piece.filter((p) => !p.need).length && wanted ? [...wanted].filter((w) => !piece.some((p) => p.name === w)) : [];
  if (missing.length) return { net, error: `not found in the region: ${missing.join(', ')}` };

  if (step.drop || step.stitch) return drop();
  let length = 0, vias = 0;
  const g = layers.map(() => take(Float32Array)), from = layers.map(() => take(Int32Array)), target = layers.map(() => take(Int16Array)), closed = layers.map(() => take(Uint8Array));
  // Short track from every pad to a new via that lands in the plane of the net
  function drop() {
    const plane = net === 'GND' ? 2 : 3, ok = new Uint8Array(N), bad = [];
    let count = 0, longest = 0;
    const own = copper.areas.filter((a) => a[1] === plane).sort((a, b) => a[2] - b[2]);
    for (const [aNet, , , pts] of own) { const same = netOf(aNet) === net; cells(...box(pts, 1), (c, x, y) => { const d = polyDist(x, y, pts); if (same ? d < -dia / 2 : d < dia / 2 + 0.2) ok[c] = same ? 1 : 0; }); }
    for (const [on, pts] of copper.keepouts) if (on.includes(plane)) cells(...box(pts, 1), (c, x, y) => { if (polyDist(x, y, pts) < dia / 2) ok[c] = 0; });
    if (step.stitch) {
      const all = [...copper.vias.filter((v) => netOf(v[0]) === net).map((v) => [v[1], v[2]]), ...pads.filter((p) => p.net === net && p.hole).map((p) => [p.x, p.y])], want = [], q = step.stitch;
      const inX0 = Math.max(X0, 0), inY0 = Math.max(Y0, 0), inX1 = Math.min(X1, 100), inY1 = Math.min(Y1, 80);
      for (let x = inX0 + 0.9; x < inX1; x += q) want.push([x, inY0 + 0.9], [x, inY1 - 0.9]);
      for (let y = inY0 + 0.9; y < inY1; y += q) want.push([inX0 + 0.9, y], [inX1 - 0.9, y]);
      for (let y = inY0 + q; y < inY1 - q / 2; y += q) for (let x = inX0 + q; x < inX1 - q / 2; x += q) want.push([x, y]);
      for (const [x, y] of want) {
        if ((step.avoid || []).some((b) => x > b[0] && y > b[1] && x < b[2] && y < b[3])) continue;
        let best = null, near = q * 0.3;
        cells(x - near, y - near, x + near, y + near, (c, cx, cy) => { const d = Math.hypot(cx - x, cy - y); if (d < near && !noVia(c) && !softVia[c] && ok[c]) { near = d; best = [+cx.toFixed(3), +cy.toFixed(3)]; } });
        if (!best || all.some((v) => Math.hypot(v[0] - best[0], v[1] - best[1]) < q / 2)) continue;
        const v = [net, ...best, hole, dia]; v.mine = true; copper.vias.push(v); out.vias.push(v); all.push(best); count++;
      }
      return { net, length: 0, vias: count };
    }
    const cost = take(Float32Array, Infinity), back = take(Int32Array, -1);
    const holes = new Set(pads.filter((p) => p.net === net && p.hole).map((p) => p.id)), done = new Set();
    for (const p of piece.filter((q) => q.need && q.name.includes('.') && !q.name.startsWith('area'))) {
      const i = piece.indexOf(p), key = `${p.name}@${p.all[0]}`;
      if (holes.has(p.name) || done.has(key)) continue;
      done.add(key);
      if (piece.some((q, k) => q.via && find(k) === find(i))) continue;
      const heap = new Heap(), touched = [], l0 = layers.indexOf(p.on[0]);
      if (l0 < 0) continue;
      for (const c of p.inner) { cost[c] = 0; touched.push(c); heap.push(0, c); }
      let hit = -1;
      const shared = new Set(step.share ? piece.filter((q) => q.via && q.on.includes(p.on[0])).flatMap((q) => q.inner) : []);
      while (heap.k.length) {
        const c = heap.pop(), x = c % NX, y = (c / NX) | 0;
        if (cost[c] > (step.maxLength || 2)) break;
        if ((!noVia(c) && !softVia[c] && ok[c]) || shared.has(c)) { hit = c; break; }
        for (const [dx, dy] of DIR) {
          const nx = x + dx, ny = y + dy, n = ny * NX + nx;
          if (nx < 0 || ny < 0 || nx >= NX || ny >= NY || blocked(l0, n) || soft[l0][n]) continue;
          const k = cost[c] + G * (dx && dy ? 1.4142 : 1) + (back[c] >= 0 && n - c !== c - back[c] ? 0.03 : 0);
          if (k < cost[n] - 1e-6) { cost[n] = k; back[n] = c; touched.push(n); heap.push(k, n); }
        }
      }
      const clean = () => { for (const c of touched) { cost[c] = Infinity; back[c] = -1; } };
      if (hit < 0) { bad.push(p.name); clean(); continue; }
      const pt = (c) => [+(X0 + (c % NX) * G).toFixed(3), +(Y0 + ((c / NX) | 0) * G).toFixed(3)], run = [];
      for (let c = hit; c >= 0; c = back[c]) run.push(pt(c));
      const line = run.filter((q, k) => !k || k === run.length - 1 || (run[k + 1][0] - q[0]).toFixed(3) !== (q[0] - run[k - 1][0]).toFixed(3) || (run[k + 1][1] - q[1]).toFixed(3) !== (q[1] - run[k - 1][1]).toFixed(3));
      if (line.length > 1) { const t = [net, p.on[0], width, line.reverse()]; copper.tracks.push(t); out.tracks.push(t); }
      longest = Math.max(longest, cost[hit]);
      clean();
      if (!shared.has(hit)) {
        const [vx, vy] = pt(hit), v = [net, vx, vy, hole, dia]; copper.vias.push(v); out.vias.push(v); count++;
        cells(vx - dia, vy - dia, vx + dia, vy + dia, (c, x, y) => { if (Math.hypot(x - vx, y - vy) < dia + 0.05) softVia[c] = 2; });
      }
    }
    return bad.length ? { net, error: `no room for a via within ${step.maxLength || 2} mm of ${bad.join(', ')}`, blockedBy: 'see the drawing' } : { net, length: +longest.toFixed(2), vias: count, note: undefined };
  }
  let stuck = null;
  const pieceIn = (root) => piece.findIndex((p, i) => find(i) === root);
  // True when a pin can only reach a small pocket: then a search over the whole board is useless
  const enclosed = (root, mode) => {
    const seen = new Set(), stack = [];
    piece.forEach((p, i) => { if (find(i) === root) p.on.forEach((l) => { const li = layers.indexOf(l); if (li >= 0) for (const c of p.inner) { seen.add(li * N + c); stack.push(li * N + c); } }); });
    const limit = seen.size + 20000;
    while (stack.length) {
      if (seen.size > limit) return false;
      const s = stack.pop(), li = (s / N) | 0, c = s % N, x = c % NX, y = (c / NX) | 0;
      const go = (l, n) => { const k = l * N + n; if (!seen.has(k) && !blocked(l, n) && (mode || !soft[l][n])) { seen.add(k); stack.push(k); } };
      if (x) go(li, c - 1); if (x < NX - 1) go(li, c + 1); if (y) go(li, c - NX); if (y < NY - 1) go(li, c + NX);
      if (!noVia(c) && (mode || !softVia[c])) for (let o = 0; o < L; o++) if (o !== li) go(o, c);
    }
    return true;
  };
  const search = (mode) => {                                                      // 0 normal, 1 may cross copper of earlier steps
    const roots = [...new Set(piece.map((p, i) => (p.need ? find(i) : -1)).filter((r) => r >= 0))];
    if (roots.length < 2) return 'done';
    const pocket = roots.filter((r) => enclosed(r, mode));
    if (!mode) stuck = pocket.length ? pieceIn(pocket[0]) : null;                 // the pin that is closed in is the one to free
    if (pocket.length === 1 && roots.length === 2) return null;
    const heap = new Heap();
    target.forEach((a) => a.fill(0)); closed.forEach((a) => a.fill(0));
    g.forEach((a) => a.fill(Infinity)); from.forEach((a) => a.fill(-1));
    const start = pocket[0] ?? (mode && stuck !== null ? find(stuck) : roots[0]);   // from a pocket the search ends quickly when there is no way out
    let bx0 = 1e9, by0 = 1e9, bx1 = -1, by1 = -1;
    piece.forEach((p, i) => {
      const r = find(i);
      if (!roots.includes(r)) return;
      p.on.forEach((l) => {
        const li = layers.indexOf(l);
        if (li < 0) return;
        for (const c of p.inner) {
          if (r === start) { if (!g[li][c]) continue; g[li][c] = 0; heap.push(0, li * N + c); } else {
            target[li][c] = 1; const x = c % NX, y = (c / NX) | 0; bx0 = Math.min(bx0, x); bx1 = Math.max(bx1, x); by0 = Math.min(by0, y); by1 = Math.max(by1, y);
          }
        }
      });
    });
    const h = (x, y) => { const dx = Math.max(0, bx0 - x, x - bx1), dy = Math.max(0, by0 - y, y - by1); return G * (Math.max(dx, dy) + 0.4142 * Math.min(dx, dy)); };
    while (heap.k.length) {
      const s = heap.pop(), li = (s / N) | 0, c = s % N, x = c % NX, y = (c / NX) | 0;
      if (closed[li][c]) continue;
      closed[li][c] = 1;
      if (target[li][c]) return { li, c };
      const prev = from[li][c], pd = prev >= 0 && ((prev / N) | 0) === li ? c - (prev % N) : 0;
      for (const [dx, dy] of DIR) {
        const nx = x + dx, ny = y + dy;
        if (nx < 0 || ny < 0 || nx >= NX || ny >= NY) continue;
        const n = ny * NX + nx;
        if (closed[li][n] || blocked(li, n) || (soft[li][n] && !mode)) continue;
        const cost = g[li][c] + G * (dx && dy ? 1.4142 : 1) * factor[li] * (extra ? extra[n] : 1) * (soft[li][n] ? 20 : 1) * (1 + (hist[layers[li]]?.[n] || 0)) + (pd && n - c !== pd ? 0.03 : 0);
        if (cost < g[li][n] - 1e-6) { g[li][n] = cost; from[li][n] = s; heap.push(cost + h(nx, ny), li * N + n); }
      }
      if (!noVia(c) && (mode || !softVia[c])) for (let o = 0; o < L; o++) if (o !== li && !closed[o][c] && !blocked(o, c) && (mode || !soft[o][c])) {
        const cost = g[li][c] + viaCost + (softVia[c] ? 6 : 0) + histVia[c];
        if (cost < g[o][c] - 1e-6) { g[o][c] = cost; from[o][c] = s; heap.push(cost + h(x, y), o * N + c); }
      }
    }
    return null;
  };
  for (;;) {
    let hit = search(0);
    if (hit === 'done') break;
    if (!hit) {
      const open = [...new Set(piece.map((p, i) => (p.need ? find(i) : -1)).filter((r) => r >= 0))].map((r) => piece.filter((p, i) => find(i) === r && p.need).map((p) => p.name).join('+'));
      const pushable = plan.rip && (hit = search(1)), way = new Set();
      if (!pushable) hit = search(1);
      if (hit) for (let s = hit.li * N + hit.c, next; s >= 0; s = next) {
        const l = (s / N) | 0, c = s % N;
        next = from[l][c];
        if (soft[l][c]) { way.add(names[owner[l][c]]); if (pushable) (hist[layers[l]] ||= new Float32Array(N))[c] += 0.7; }
        if (next >= 0 && ((next / N) | 0) !== l && softVia[c] === 1) { way.add(names[ownerVia[c]]); if (pushable) cells(X0 + (c % NX) * G - 0.3, Y0 + ((c / NX) | 0) * G - 0.3, X0 + (c % NX) * G + 0.3, Y0 + ((c / NX) | 0) * G + 0.3, (k) => { histVia[k] += 1.5; }); }
      }
      return { net, pushable: !!pushable, error: `cannot connect ${open.join(' | ')}`, blockedBy: hit ? [...way] : 'fixed copper, pads, keepouts, board edge or copper areas' };
    }
    const path = [];
    for (let s = hit.li * N + hit.c; s >= 0; s = from[(s / N) | 0][s % N]) path.push(s);
    path.reverse();
    const pt = (s) => [+(X0 + (s % N % NX) * G).toFixed(3), +(Y0 + ((s % N / NX) | 0) * G).toFixed(3)];
    let run = [pt(path[0])], li = (path[0] / N) | 0;
    const made = [], flush = () => {
      const line = run.filter((p, i) => !i || i === run.length - 1 || (run[i + 1][0] - p[0]).toFixed(3) !== (p[0] - run[i - 1][0]).toFixed(3) || (run[i + 1][1] - p[1]).toFixed(3) !== (p[1] - run[i - 1][1]).toFixed(3));
      if (line.length > 1) { const t = [net, layers[li], width, line]; t.mine = true; copper.tracks.push(t); out.tracks.push(t); made.push(li); for (let i = 1; i < line.length; i++) length += Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]); }
    };
    const onLayer = layers.map(() => []);
    for (let i = 0; i < path.length; i++) {
      const nl = (path[i] / N) | 0;
      if (nl !== li) {
        flush(); const v = [net, ...pt(path[i]), hole, dia]; v.mine = true; copper.vias.push(v); out.vias.push(v); vias++; run = []; li = nl;
        cells(v[1] - dia / 2 - 0.3, v[2] - dia / 2 - 0.3, v[1] + dia / 2 + 0.3, v[2] + dia / 2 + 0.3, (c, x, y) => { if (Math.hypot(x - v[1], y - v[2]) < dia + 0.05) softVia[c] = 2; });
      }
      if (i) run.push(pt(path[i])); onLayer[nl].push(path[i] % N);
    }
    flush();
    // The new path joins the pieces at both ends
    const a = piece.findIndex((p) => p.on.includes(layers[(path[0] / N) | 0]) && p.inner.includes(path[0] % N));
    const b = piece.findIndex((p, i) => find(i) !== find(a) && p.on.includes(layers[hit.li]) && p.inner.includes(hit.c));
    parent[find(b)] = find(a);
    onLayer.forEach((list2, l) => { if (list2.length) { piece.push({ name: 'copper', on: [layers[l]], all: list2, inner: list2 }); parent.push(find(a)); } });
  }
  return { net, length: +length.toFixed(2), vias, note: step.maxVias !== undefined && vias > step.maxVias ? `more than ${step.maxVias} vias` : undefined };
}

// Copper of a failed or pushed out net is removed again
const remove = (net) => { for (const d of [copper, out]) for (const k of ['tracks', 'vias']) d[k] = d[k].filter((i) => !(i.mine && i[0] === net)); };
const queue = [...(plan.steps || [])], results = new Map(), rips = {}, stepsOf = (net) => (plan.steps || []).filter((s) => !s.drop && !s.stitch && netOf(s.net) === net);
let guard = 40 * queue.length;
while (queue.length && guard--) {
  const step = queue.shift(), r = route(step);
  if (process.argv.includes('--progress') || process.env.MAZE_LOG) process.stderr.write(`${(performance.now() / 1000).toFixed(0)} s ${r.net} ${r.error ? 'waits: ' + [].concat(r.blockedBy) : `${r.length} mm ${r.vias} vias`}, ${queue.length} left\n`);
  const key = step.drop || step.stitch ? step : (plan.steps || []).indexOf(step);
  results.set(key, r);
  if (!r.error || !r.pushable) continue;
  const mine = netOf(step.net), way = [].concat(r.blockedBy);
  rips[mine] = (rips[mine] || 0) + 1;
  if (rips[mine] > plan.rip) continue;
  remove(mine); way.forEach(remove);
  const again = way.flatMap(stepsOf), own = stepsOf(mine);
  for (const s of [...own, ...again]) { const k = queue.indexOf(s); if (k >= 0) queue.splice(k, 1); }
  queue.unshift(...own, ...again);
}
// Nets routed early had to avoid nothing, nets routed late made detours around copper that may have moved since
const size = (net) => copper.vias.filter((v) => v.mine && v[0] === net).length * 3 + copper.tracks.filter((t) => t.mine && t[0] === net).reduce((n, t) => n + t[3].slice(1).reduce((m, p, i) => m + Math.hypot(p[0] - t[3][i][0], p[1] - t[3][i][1]), 0), 0);
for (const l in hist) hist[l].fill(0);
histVia.fill(0);
for (let round = 0; round < (plan.polish || 0); round++) {
  let before = 0, after = 0;
  const nets = [...new Set((plan.steps || []).filter((s) => !s.drop && !s.stitch).map((s) => netOf(s.net)))].filter((n) => size(n) > 0).sort((a, b) => size(b) - size(a));
  for (const net of nets) {
    const old = size(net), keep = [copper, out].map((d) => ({ tracks: d.tracks, vias: d.vias }));
    remove(net);
    const redo = stepsOf(net).map((s) => [s, route(s)]), now = size(net);
    if (redo.some(([, r]) => r.error) || now > old - 0.05) { Object.assign(copper, keep[0]); Object.assign(out, keep[1]); after += old; } else { redo.forEach(([s, r]) => results.set((plan.steps || []).indexOf(s), r)); after += now; }
    before += old;
  }
  console.log(`polish ${round + 1}: ${before.toFixed(0)} -> ${after.toFixed(0)} (mm + 3 per via)`);
}
let failed = 0;
for (const r of results.values()) {
  if (r.error) failed++;
  console.log(r.error ? `FAIL ${r.net}: ${r.error}; in the way: ${[].concat(r.blockedBy || []).join(', ')}` : `ok   ${r.net} ${r.length} mm, ${r.vias} vias${r.note ? ' WARNING ' + r.note : ''}`);
}
if (plan.rip) console.log('pushed out and routed again:', Object.values(rips).reduce((a, b) => a + b, 0));
fs.writeFileSync(outFile, '{\n' + Object.entries(out).map(([k, v]) => `"${k}": [\n${v.map((i) => JSON.stringify(i)).join(',\n')}\n]`).join(',\n') + '\n}\n');
console.log(`${(plan.steps || []).length - failed} of ${(plan.steps || []).length} steps routed -> ${outFile}`);
process.exit(failed ? 1 : 0);

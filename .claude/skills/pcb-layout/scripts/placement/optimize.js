// Automatic part placement by simulated annealing. The design intent (fixed parts, zones, "close to" pairs) is in intent.js.
//   node optimize.js geometry.json placement.json [--seed 1] [--seconds 45] [--core core.json] [--stage core]
// Two stages: "--stage core" packs only the analogue front end as tightly as possible; the second run gets that result
// with "--core" and places everything else around it. Results differ per seed: run about ten seeds in parallel, keep
// the lowest score that passes check_placement.py. Output: { "U801": [x_mm, y_mm, degrees CCW], ... }.
const fs = require('fs'), path = require('path');
const [geometryFile, outFile, ...rest] = process.argv.slice(2);
const option = (name, fallback) => { const i = rest.indexOf('--' + name); return i < 0 ? fallback : rest[i + 1]; };
const seconds = Number(option('seconds', 45)), coreFile = option('core'), coreStage = option('stage') === 'core';
const all = JSON.parse(fs.readFileSync(geometryFile, 'utf8'));
const intent = require(path.join(__dirname, 'intent.js'))(all);
const [W, H] = intent.board, EDGE = 0.4;                             // mm

let state = Number(option('seed', 1)) * 7919 + 1;                    // seeded generator, so a run can be repeated
const random = () => {
  state = (state + 0x6D2B79F5) | 0;
  let t = Math.imul(state ^ (state >>> 15), 1 | state);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

// Which parts take part, and which of them stay where they are
const names = Object.keys(all).filter((ref) => !coreStage || intent.isCore(ref)), N = names.length;
const index = Object.fromEntries(names.map((ref, i) => [ref, i]));
const fixed = Object.fromEntries(Object.entries(intent.fixed).filter(([ref]) => ref in index));
if (coreFile) for (const [ref, [x, y, deg]] of Object.entries(JSON.parse(fs.readFileSync(coreFile, 'utf8')))) fixed[ref] = [x, y, deg / 90];

// Boxes and pad offsets for the four rotations (quarter turns, counter-clockwise)
const turn = (x, y, r) => [[x, y], [-y, x], [-x, -y], [y, -x]][r];
const box = [], pad = [];
for (const ref of names) {
  const [x0, y0, x1, y1] = all[ref].box, m = intent.margin(ref);
  box.push([0, 1, 2, 3].map((r) => {
    const a = turn(x0, y0, r), b = turn(x1, y1, r);
    return [Math.min(a[0], b[0]) - m, Math.min(a[1], b[1]) - m, Math.max(a[0], b[0]) + m, Math.max(a[1], b[1]) + m];
  }));
  pad.push(all[ref].pads.map((p) => [0, 1, 2, 3].map((r) => turn(p[1], p[2], r))));
}
const area = box.map(([b]) => (b[2] - b[0]) * (b[3] - b[1]));

// Start: fixed parts in place, the rest at random inside their zone
const X = new Float64Array(N), Y = new Float64Array(N), R = new Int8Array(N), movable = [], zone = [];
names.forEach((ref, i) => {
  zone.push(intent.zone(ref) || [1, 1, W - 1, H - 1]);
  if (fixed[ref]) { [X[i], Y[i], R[i]] = fixed[ref]; return; }
  const [x0, y0, x1, y1] = zone[i];
  movable.push(i); X[i] = x0 + random() * (x1 - x0); Y[i] = y0 + random() * (y1 - y0); R[i] = Math.floor(random() * 4);
});

// Nets and pairs, plus a list per part so that a move only recalculates what it touches
const byNet = {}, nets = [], netsOf = names.map(() => []), pairs = [], pairsOf = names.map(() => []);
names.forEach((ref, i) => all[ref].pads.forEach((p, k) => { if (p[5] && p[5] !== 'GND') (byNet[p[5]] ||= []).push([i, k]); }));
for (const [name, pins] of Object.entries(byNet)) {
  if (pins.length < 2) continue;
  for (const i of new Set(pins.map((p) => p[0]))) netsOf[i].push(nets.length);
  nets.push({ pins, ...intent.net(name, pins.length) });
}
const locate = (pin) => { const [ref, number] = pin.split('.'); return [index[ref], all[ref].pads.findIndex((p) => p[0] === number)]; };
for (const [a, b, weight, free] of intent.pairs) {
  if (coreStage && !(a.split('.')[0] in index && b.split('.')[0] in index)) continue;
  const [i, k] = locate(a), [j, l] = locate(b);
  if (i === undefined || j === undefined || k < 0 || l < 0) throw new Error('no such pin: ' + a + ' or ' + b);
  for (const n of new Set([i, j])) pairsOf[n].push(pairs.length);
  pairs.push({ i, k, j, l, weight, free });
}
const at = (i, k) => { const q = pad[i][k][R[i]]; return [X[i] + q[0], Y[i] + q[1]]; };

// Cost terms
const treeLength = (points) => {                                     // shortest tree through all pads, for critical nets
  const distance = points.map(() => Infinity); let current = 0, total = 0;
  distance[0] = -1;
  for (let n = 1; n < points.length; n++) {
    let best = -1;
    for (let j = 0; j < points.length; j++) {
      if (distance[j] < 0) continue;
      distance[j] = Math.min(distance[j], Math.hypot(points[current][0] - points[j][0], points[current][1] - points[j][1]));
      if (best < 0 || distance[j] < distance[best]) best = j;
    }
    total += distance[best]; distance[best] = -1; current = best;
  }
  return total;
};
const netCost = ({ pins, weight, exact }) => {
  if (exact) return weight * treeLength(pins.map(([i, k]) => at(i, k)));
  let [x0, x1, y0, y1] = [1e9, -1e9, 1e9, -1e9];
  for (const [i, k] of pins) {
    const q = pad[i][k][R[i]], x = X[i] + q[0], y = Y[i] + q[1];
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  return weight * (x1 - x0 + y1 - y0);
};
const pairCost = ({ i, k, j, l, weight, free }) => {
  const a = at(i, k), b = at(j, l), d = Math.hypot(a[0] - b[0], a[1] - b[1]) - free;
  return d > 0 ? weight * (d + 0.08 * d * d) : 0;
};
const overlap = (i) => {
  const b = box[i][R[i]], x0 = X[i] + b[0], y0 = Y[i] + b[1], x1 = X[i] + b[2], y1 = Y[i] + b[3]; let sum = 0;
  for (let j = 0; j < N; j++) {
    if (j === i) continue;
    const c = box[j][R[j]], w = Math.min(x1, X[j] + c[2]) - Math.max(x0, X[j] + c[0]);
    if (w <= 0) continue;
    const h = Math.min(y1, Y[j] + c[3]) - Math.max(y0, Y[j] + c[1]);
    if (h > 0) sum += w * h + 0.3 * Math.min(w, h);
  }
  return sum;
};
const outside = (i) => {                                             // over the board edge (strong) or out of its zone (weak)
  const b = box[i][R[i]], z = zone[i], x = X[i], y = Y[i];
  const edge = Math.max(0, EDGE - x - b[0]) + Math.max(0, x + b[2] - W + EDGE) + Math.max(0, EDGE - y - b[1]) + Math.max(0, y + b[3] - H + EDGE);
  return 200 * edge + 6 * (Math.max(0, z[0] - x) + Math.max(0, x - z[2]) + Math.max(0, z[1] - y) + Math.max(0, y - z[3]));
};
let overlapWeight = 2;
const costAround = (i, j) => {
  let cost = outside(i) + overlapWeight * overlap(i);
  if (j >= 0) cost += outside(j) + overlapWeight * overlap(j);
  for (const n of j < 0 ? netsOf[i] : new Set([...netsOf[i], ...netsOf[j]])) cost += netCost(nets[n]);
  for (const n of j < 0 ? pairsOf[i] : new Set([...pairsOf[i], ...pairsOf[j]])) cost += pairCost(pairs[n]);
  return cost;
};

// Annealing: hot and overlapping at first, cold and strict at the end
const started = Date.now(), any = (list) => list[Math.floor(random() * list.length)], grid = (v) => Math.round(v * 20) / 20;
let temperature = 60, progress = 0;
for (let step = 0; ; step++) {
  if (step % 1024 === 0) {
    progress = (Date.now() - started) / 1000 / seconds;
    if (progress >= 1) break;
    temperature = 60 * (0.02 / 60) ** Math.min(1, progress / 0.92);
    overlapWeight = 2 * 1500 ** Math.min(1, progress / 0.75);
  }
  const i = any(movable), kind = random(), old = [X[i], Y[i], R[i]]; let j = -1, oldJ;
  if (kind < 0.12) {                                                 // swap two parts of similar size
    j = any(movable);
    if (j === i || Math.abs(area[i] - area[j]) > 0.5 * Math.max(area[i], area[j])) continue;
    oldJ = [X[j], Y[j], R[j]];
  }
  const before = costAround(i, j);
  if (j >= 0) {
    [X[i], Y[i], R[i]] = oldJ; [X[j], Y[j], R[j]] = old;
  } else if (kind < 0.3) {                                           // rotate
    R[i] = (R[i] + 1 + Math.floor(random() * 3)) % 4;
  } else if (kind < 0.42 && pairsOf[i].length) {                     // jump next to the pin it belongs to
    const p = pairs[any(pairsOf[i])], [x, y] = p.i === i ? at(p.j, p.l) : at(p.i, p.k);
    X[i] = x + (random() - 0.5) * 8; Y[i] = y + (random() - 0.5) * 8; R[i] = Math.floor(random() * 4);
  } else {                                                           // shift, by less and less
    const reach = Math.max(0.1, 30 * (1 - Math.min(1, progress / 0.9)) ** 2);
    X[i] += (random() * 2 - 1) * reach; Y[i] += (random() * 2 - 1) * reach;
  }
  X[i] = grid(X[i]); Y[i] = grid(Y[i]);
  const change = costAround(i, j) - before;
  if (change > 0 && random() >= Math.exp(-change / temperature)) {
    [X[i], Y[i], R[i]] = old;
    if (j >= 0) [X[j], Y[j], R[j]] = oldJ;
  }
}
const sum = (list, f) => list.reduce((total, item) => total + f(item), 0), overlaps = sum(movable, overlap);
const score = sum(nets, netCost) + sum(pairs, pairCost) + sum(movable, outside) + 300 * overlaps;
fs.writeFileSync(outFile, JSON.stringify(Object.fromEntries(names.map((ref, i) => [ref, [+X[i].toFixed(3), +Y[i].toFixed(3), R[i] * 90]]).sort())));
console.log(JSON.stringify({ outFile, score: Math.round(score), overlaps: +overlaps.toFixed(2) }));

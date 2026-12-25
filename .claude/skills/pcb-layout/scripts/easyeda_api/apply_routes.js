// Draw tracks, vias, copper areas and keepouts, then rebuild the copper. Offline session only.
// Do not run this file directly: routing/apply_routes.py puts the data in front (const DATA = {...}); it is too long for --args.
// DATA: { project, board, replace, copper: false = leave all copper alone, tracks: [[pin, layer, width, [[x, y], ...]]], vias: [[pin, x, y, hole, diameter]],
//         areas: [[pin, layer, priority, [[x, y], ...]]], keepouts: [[[layer, ...], [[x, y], ...], "pour" | "all", name]],
//         silk: null | { texts: [[text, x, y, rotation, size]], refs: { "U101": [x, y, rotation, size] | null = hidden } } }
// mm, origin = lower left board corner, y up, layers 1 top, 2 = L2, 3 = L3, 4 bottom. "pin" ("U101.6") names the net: imported nets have
// other names in EasyEDA than in KiCad.
const MIL = 1 / 0.0254, LAYER = { 1: 1, 2: 15, 3: 16, 4: 2 };
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
let current, pcb;
for (let i = 0; i < 90 && !pcb; i++) {
  current = await eda.dmt_Project.getCurrentProjectInfo();
  if (current) pcb = (await eda.dmt_Pcb.getAllPcbsInfo()).find((p) => p.name === DATA.board);
  if (!pcb) await new Promise((next) => setTimeout(next, 1000));
}
if (!pcb || current.friendlyName !== DATA.project) throw new Error('board not found in ' + DATA.project);
const tab = await eda.dmt_EditorControl.openDocument(pcb.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await eda.dmt_EditorControl.waitForDocumentReady(tab);

const KINDS = ['pcb_PrimitiveLine', 'pcb_PrimitiveVia', 'pcb_PrimitivePour', 'pcb_PrimitiveRegion'], result = { before: {}, after: {} };
if (DATA.copper) for (const kind of KINDS) {
  const ids = await eda[kind].getAllPrimitiveId();
  // The board outline is a polyline and stays. Footprint copper belongs to the components and is not listed here.
  const own = kind === 'pcb_PrimitiveLine' ? (await eda[kind].getAll()).filter((l) => [1, 2, 15, 16].includes(l.getState_Layer())).map((l) => l.getState_PrimitiveId()) : ids;
  result.before[kind] = own.length;
  if (own.length && !DATA.replace) throw new Error(`the board already has ${own.length} ${kind}; use --replace to draw them again`);
  for (let i = 0; i < own.length; i += 200) await eda[kind].delete(own.slice(i, i + 200));
}
const nets = {};
for (const part of await eda.pcb_PrimitiveComponent.getAll()) for (const pin of await part.getAllPins()) nets[`${part.getState_Designator()}.${pin.getState_PadNumber()}`] = pin.getState_Net();
const net = (pin) => { if (!nets[pin]) throw new Error('no net at pin ' + pin); return nets[pin]; };
const polygon = (points) => eda.pcb_MathPolygon.createPolygon([points[0][0] * MIL, points[0][1] * MIL, 'L', ...points.slice(1).flatMap(([x, y]) => [x * MIL, y * MIL]), points[0][0] * MIL, points[0][1] * MIL]);

for (const [layers, points, what, name] of DATA.keepouts) for (const l of layers) {
  if (!await eda.pcb_PrimitiveRegion.create(LAYER[l], polygon(points), what === 'all' ? [5, 6, 7, 8] : [6, 7, 8], name, 5, false)) throw new Error('keepout ' + name);
}
for (const [pin, x, y, hole, diameter] of DATA.vias) if (!await eda.pcb_PrimitiveVia.create(net(pin), x * MIL, y * MIL, hole * MIL, diameter * MIL)) throw new Error('via at ' + [x, y]);
let segments = 0;
for (const [pin, layer, width, points] of DATA.tracks) for (let i = 1; i < points.length; i++) {
  if (!await eda.pcb_PrimitiveLine.create(net(pin), LAYER[layer], ...points[i - 1].map((v) => v * MIL), ...points[i].map((v) => v * MIL), width * MIL, false)) throw new Error('track at ' + points[i]);
  segments++;
}
// Our priority: higher wins. EasyEDA: 0 = poured first = wins; create them in that order
const order = [...DATA.areas].sort((a, b) => b[2] - a[2]), used = {};
for (const [pin, layer, , points] of order) {
  const priority = used[layer] = (used[layer] ?? -1) + 1;
  if (!await eda.pcb_PrimitivePour.create(net(pin), LAYER[layer], polygon(points), 'solid', false, `${pin} L${layer} ${priority}`, priority, 0.15 * MIL, false)) throw new Error('area at ' + pin);
}
if (DATA.copper) result.poured = (await eda.pcb_PrimitivePour.rebuildAllCopperRegions()).length;
for (const kind of KINDS) result.after[kind] = (await eda[kind].getAllPrimitiveId()).length;
result.asked = { segments, vias: DATA.vias.length, areas: DATA.areas.length, keepouts: DATA.keepouts.reduce((n, k) => n + k[0].length, 0) };
result.pours = (await eda.pcb_PrimitivePour.getAll()).map((p) => [p.getState_Net(), p.getState_Layer(), p.getState_PourPriority(), p.getState_PourName()]);
if (DATA.silk) {
  // Top silkscreen = layer 3; 0.15 mm line, alignment 5 = centre. Font size is not letter height, see placement/silkscreen.py
  const style = (size) => ({ fontSize: size * MIL, lineWidth: 0.15 * MIL }), old = await eda.pcb_PrimitiveString.getAll(3);
  if (old.length) await eda.pcb_PrimitiveString.delete(old.map((s) => s.getState_PrimitiveId()));
  for (const [text, x, y, r, size] of DATA.silk.texts) {
    if (!await eda.pcb_PrimitiveString.create(3, x * MIL, y * MIL, text, 'default', size * MIL, 0.15 * MIL, 5, r, false, 0, false, false)) throw new Error('text ' + text);
  }
  const seen = new Set();
  for (const a of await eda.pcb_PrimitiveAttribute.getAll()) {
    const place = a.getState_Key() === 'Designator' ? DATA.silk.refs[a.getState_Value()] : undefined;
    if (place === undefined) continue;
    seen.add(a.getState_Value());
    const change = place ? { x: place[0] * MIL, y: place[1] * MIL, rotation: place[2], alignMode: 5, valueVisible: true, ...style(place[3]) } : { valueVisible: false };
    if (!await eda.pcb_PrimitiveAttribute.modify(a.getState_PrimitiveId(), change)) throw new Error('reference ' + a.getState_Value());
  }
  const lost = Object.keys(DATA.silk.refs).filter((r) => !seen.has(r));
  if (lost.length) throw new Error('no reference attribute: ' + lost);
  result.silk = { texts: DATA.silk.texts.length, references: seen.size, hidden: Object.values(DATA.silk.refs).filter((p) => !p).length };
}
result.saved = await eda.pcb_Document.save(pcb.uuid);
return result;

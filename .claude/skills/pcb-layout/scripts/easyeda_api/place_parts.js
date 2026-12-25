// Move parts to the positions of a placement file and read every pad back.
// args: { project, board, placement: { "U801": [x_mm, y_mm, degrees CCW], ... }, lock: ["J501", ...], drc: false }
// Offline session only. Origin (0,0) = lower left board corner, y up; positions are footprint origins, all on Top.
// placement {} only reads the pads back. Compare the result with scripts/check_placement.py.
const { project, board, placement, lock = [], drc = false } = __CLI__.args, MIL = 1 / 0.0254;
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
let current, pcb;                                                  // both are undefined until the project has loaded
for (let i = 0; i < 90 && !pcb; i++) {
  current = await eda.dmt_Project.getCurrentProjectInfo();
  if (current) pcb = (await eda.dmt_Pcb.getAllPcbsInfo()).find((p) => p.name === board);
  if (!pcb) await new Promise((next) => setTimeout(next, 1000));
}
if (!pcb || current.friendlyName !== project) throw new Error('board not found in ' + project);
const tab = await eda.dmt_EditorControl.openDocument(pcb.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const check = (ok, what) => { if (!ok) throw new Error('failed: ' + what); };

const parts = await eda.pcb_PrimitiveComponent.getAll();
const byRef = Object.fromEntries(parts.map((part) => [part.getState_Designator(), part]));
const missing = Object.keys(placement).filter((ref) => !byRef[ref]);
check(!missing.length, 'parts not on the board: ' + missing);
for (const [ref, [x, y, rotation]] of Object.entries(placement)) {
  check(await eda.pcb_PrimitiveComponent.modify(byRef[ref].getState_PrimitiveId(),
    { x: x * MIL, y: y * MIL, rotation, primitiveLock: lock.includes(ref) }), 'moving ' + ref);
}
const saved = Object.keys(placement).length ? await eda.pcb_Document.save(pcb.uuid) : null;

// Read back from the editor, in mm
const pads = [];
for (const part of await eda.pcb_PrimitiveComponent.getAll()) {
  for (const pin of await part.getAllPins()) {
    pads.push([part.getState_Designator(), pin.getState_PadNumber(), +(pin.getState_X() / MIL).toFixed(3),
      +(pin.getState_Y() / MIL).toFixed(3), pin.getState_Net() || '']);
  }
}
let violations = null;
if (drc) {
  violations = {};
  for (const v of (await eda.pcb_Drc.checkDetailed()).violations) (violations[v.errorType] ||= []).push(v);
}
return { saved, pads, violations };

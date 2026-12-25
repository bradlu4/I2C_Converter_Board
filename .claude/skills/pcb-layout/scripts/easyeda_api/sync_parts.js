// Write the part number, value and BOM flag of every part after the KiCad import, which gets them wrong on the PCB.
// args: { project, board, parts: "C:/.../parts.json", what: "sch" | "pcb", seconds: 40 }   Offline session only.
// Only differing parts are changed. If "left" is not 0 when the time is up, run it again.
const { project, board, parts, what, seconds = 40 } = __CLI__.args, start = Date.now();
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
let current;                                                       // undefined until the project has been opened
for (let i = 0; i < 20 && !(current = await eda.dmt_Project.getCurrentProjectInfo()); i++) await new Promise((next) => setTimeout(next, 1000));
if (!current) throw new Error('no project is open in this session');
if (current.friendlyName !== project) throw new Error('wrong project: ' + current.friendlyName);
const file = await eda.sys_FileSystem.readFileFromFileSystem(parts);
if (!file) throw new Error("cannot read " + parts + "; EasyEDA reads only below its own projects folder");
const want = JSON.parse(await file.text());
const show = async (uuid) => {
  const tab = await eda.dmt_EditorControl.openDocument(uuid);
  await eda.dmt_EditorControl.activateDocument(tab);
  await eda.dmt_EditorControl.waitForDocumentReady(tab);
};
const isRight = (c, w, all) => c.getState_AddIntoBom() === w.addIntoBom && (!all || (
  (c.getState_SupplierId() || '') === w.supplierId && (c.getState_ManufacturerId() || '') === w.manufacturerId &&
  (c.getState_Manufacturer() || '') === w.manufacturer &&
  Object.entries(w.other).every(([k, v]) => (c.getState_OtherProperty()[k] || '') === v)));
// The project reports "ready" a few seconds before its documents are listed
let pcb;
for (let i = 0; i < 90 && !pcb; i++) {
  pcb = (await eda.dmt_Pcb.getAllPcbsInfo()).find((p) => p.name === board);
  if (!pcb) await new Promise((next) => setTimeout(next, 1000));
}
if (!pcb) throw new Error('not found: ' + board);
const report = { changed: 0, left: 0, wrong: [], unknown: [], saved: [] };
const sync = async (api, components, all) => {
  let changed = 0;
  for (const c of components) {
    const ref = c.getState_Designator(), w = want[ref], id = c.getState_PrimitiveId();
    if (!w) { report.unknown.push(ref); continue; }
    if (isRight(c, w, all)) continue;
    if (Date.now() - start > seconds * 1000) { report.left++; continue; }
    const { other, ...fixed } = w;
    // Read back every time: writing a new manufacturer part clears the supplier part, a second write then sets it
    let right = false;
    for (let attempt = 0; attempt < 3 && !right; attempt++) {
      await api.modify(id, all ? { ...fixed, otherProperty: other } : { addIntoBom: w.addIntoBom });
      right = isRight(await api.get(id), w, all);
    }
    if (!right) report.wrong.push(ref);
    changed++;
  }
  report.changed += changed;
  return changed;
};
// Schematic: the importer keeps the fields right there, only the BOM flag is lost
for (const page of what === 'sch' ? await eda.dmt_Schematic.getAllSchematicPagesInfo() : []) {
  await show(page.uuid);
  if (await sync(eda.sch_PrimitiveComponent, await eda.sch_PrimitiveComponent.getAll('part', false), false)) {
    report.saved.push([page.name, await eda.sch_Document.save()]);
  }
}
if (what === 'pcb') await show(pcb.uuid);
if (what === 'pcb' && await sync(eda.pcb_PrimitiveComponent, await eda.pcb_PrimitiveComponent.getAll(), true)) {
  report.saved.push([board, await eda.pcb_Document.save(pcb.uuid)]);
}
return report;

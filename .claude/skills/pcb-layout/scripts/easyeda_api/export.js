// Save local check files; nothing is uploaded or ordered.
// args: { project, board, dir: "C:/...", what: "sch" | "pcb" | "bom" | "gerber" | "pnp" }   "board" is also the root sheet name.
const { project, board, dir, what } = __CLI__.args;
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
let current;                                                       // undefined until the project has been opened
for (let i = 0; i < 90 && !(current = await eda.dmt_Project.getCurrentProjectInfo()); i++) await new Promise((next) => setTimeout(next, 1000));
if (!current) throw new Error('no project is open in this session');
if (current.friendlyName !== project) throw new Error('wrong project: ' + current.friendlyName);
// The project reports "ready" a few seconds before its documents are listed
let doc;
for (let i = 0; i < 90 && !doc; i++) {
  const list = what === 'sch' ? await eda.dmt_Schematic.getAllSchematicPagesInfo() : await eda.dmt_Pcb.getAllPcbsInfo();
  doc = list.find((d) => d.name === board);
  if (!doc) await new Promise((next) => setTimeout(next, 1000));
}
if (!doc) throw new Error('not found: ' + board);
const tab = await eda.dmt_EditorControl.openDocument(doc.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const save = async (name, data) => {
  const file = typeof data === 'string' ? new File([data], name) : data;
  if (!file || !file.size) throw new Error('empty export: ' + name);
  await eda.sys_FileSystem.saveFileToFileSystem(dir + '/' + name, file, undefined, true);
  return [name, file.size];
};
if (what === 'sch') return [await save('sch.net', await eda.sch_Netlist.getNetlist('Protel2'))];
if (what === 'pcb') return [await save('pcb.net', await eda.pcb_Net.getNetlist('Protel2'))];
if (what === 'gerber') return [await save('gerber.zip', await eda.pcb_ManufactureData.getGerberFile('gerber'))];
// Default BOM: it already leaves out parts with "Add into BOM = no". The includeValue filter works the wrong way round in 4.1.140.
if (what === 'bom') return [await save('bom.csv', await eda.pcb_ManufactureData.getBomFile('bom', 'csv'))];
// Placement: UTF-16, tab separated (not a comma CSV)
if (what === 'pnp') return [await save('pnp.csv', await eda.pcb_ManufactureData.getPickAndPlaceFile('pnp', 'csv', 'mm'))];
throw new Error('unknown export: ' + what);

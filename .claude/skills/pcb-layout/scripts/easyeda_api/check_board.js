// Design rule check of the open board; nothing is changed. args: { project, board, limit }
// Returns the number of messages per type and the first ones of each type.
const { project, board, limit = 8 } = __CLI__.args;
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
let current, pcb;
for (let i = 0; i < 90 && !pcb; i++) {
  current = await eda.dmt_Project.getCurrentProjectInfo();
  if (current) pcb = (await eda.dmt_Pcb.getAllPcbsInfo()).find((p) => p.name === board);
  if (!pcb) await new Promise((next) => setTimeout(next, 1000));
}
if (!pcb || current.friendlyName !== project) throw new Error('board not found in ' + project);
const tab = await eda.dmt_EditorControl.openDocument(pcb.uuid);
await eda.dmt_EditorControl.activateDocument(tab);
await eda.dmt_EditorControl.waitForDocumentReady(tab);
const found = {}, count = {};
for (const v of (await eda.pcb_Drc.checkDetailed()).violations) {
  count[v.errorType] = (count[v.errorType] || 0) + 1;
  if ((found[v.errorType] ||= []).length < limit) found[v.errorType].push(v);
}
return { count, found };

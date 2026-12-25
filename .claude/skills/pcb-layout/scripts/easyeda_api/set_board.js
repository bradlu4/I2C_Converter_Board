// Set the outline, 4 copper layers and all design rules (values: references/easyeda-flow.md, section 3).
// args: { project, board, width: 100, height: 80 }   Offline session only. Overwrites the board's rules; nets must have
// their final EasyEDA names (update the PCB from the schematic first). Origin (0,0) = lower left corner of the board.
const { project, board, width = 100, height = 80 } = __CLI__.args, MIL = 1 / 0.0254;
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

// Outline (layer 11) and layers
for (const line of await eda.pcb_PrimitivePolyline.getAll()) {
  if (line.getState_Layer() === 11) await eda.pcb_PrimitivePolyline.delete(line.getState_PrimitiveId());
}
const [w, h] = [width * MIL, height * MIL];
const outline = eda.pcb_MathPolygon.createPolygon(['R', 0, h, w, h, 0, 0]);
check(await eda.pcb_PrimitivePolyline.create('', 11, outline, 4, true), 'outline');
check(await eda.pcb_Layer.setTheNumberOfCopperLayers(4), 'layer count');
await eda.pcb_Layer.modifyLayer(15, { name: 'L2_GND' });
await eda.pcb_Layer.modifyLayer(16, { name: 'L3_PWR' });

// Named rules, copied from the default of the same kind
const { config } = await eda.pcb_Drc.getCurrentRuleConfiguration(), copy = (o) => JSON.parse(JSON.stringify(o));
const one = (group) => Object.values(group).find((r) => r.isSetDefault);
const add = (group, name, change) => {
  const rule = copy(one(group));
  Object.assign(rule, { editName: name, isSetDefault: false });
  change(rule);
  group[name] = rule;
};
// Spacing table order: track, SMD pad, TH pad, SMD/TH test point, via, fill, copper zone, slot, line, text, outline (+ hole row)
// SMD pads: the gap between pins is given by the footprints, and a track that leaves a pin has the same gap to the next pin
// (USB socket and MCU 0.2 mm, op-amps 0.22 mm). So pad to pad keeps the default, and pad to anything else gets its own value
const spacing = (rule, d, pad) => {
  for (const t of Object.values(rule.tables)) t.content = t.content.map((row, r) => row.map((v, c) => (r === 1 && c === 1 ? v : Math.max(v, r === 1 || c === 1 ? pad : d))));
};
const safe = one(config.Spacing['Safe Spacing']);
for (const t of Object.values(safe.tables)) {
  t.content = t.content.map((row, r) => row.map((v, c) => {
    if (r === 11 || c === 11) return 0.3;                          // copper to board edge
    if (r === 7 || c === 7) return r === 12 ? 0.254 : 0.2;         // copper zone
    if (r === 12) return 0.2;                                      // holes
    if (r === 1 && c === 1) return 0.15;                           // fine-pitch parts, fab limit
    return 0.127;
  }));
}
for (const [name, d, pad] of [['DCIN', 0.2, 0.2], ['AFE_NODE', 0.3, 0.2], ['USB', 0.15, 0.15]]) add(config.Spacing['Safe Spacing'], name, (r) => spacing(r, d, pad));
// USB: 0.5 mm to other signals but not to GND cannot be written here, because a spacing rule sees every other net. KiCad's DRC checks it
// Copper areas: thermal spokes for GND, direct connection for power (spokes do not fit the narrow pads of the converters and eFuses)
const Zone = config.Plane['Copper Zone'], direct = (model) => { for (const d of Object.values(model.data)) d.connectMode = 1; };
add(Zone, 'SOLID', (r) => { direct(r.form.singleLayerPadModel); direct(r.form.multiLayerPadModel); });
add(Zone, 'SOLID_SMD', (r) => direct(r.form.singleLayerPadModel));    // plug-in pads on L3 keep spokes, for soldering
const { Track, 'Differential Pair': Pair, 'Via Size': Via, 'Net Length Range': Length } = config.Physics;
const width3 = (rule, a, b, c) => { for (const d of Object.values(rule.form.data)) Object.assign(d, { minValue: a, defaultValue: b, maxValue: c }); };
width3(one(Track), 0.127, 0.15, 2.54);
for (const [name, ...v] of [['PWR', 0.5, 0.8, 5], ['RAIL', 0.2, 0.4, 5], ['USB', 0.235, 0.247, 0.26], ['AFE_NODE', 0.127, 0.15, 0.2]]) add(Track, name, (r) => width3(r, ...v));
// The KiCad importer swaps drill ("inner") and pad diameter ("outer"), so set every value
const via = (rule, drill, drillMin, pad, padMin) => Object.assign(rule.form, {
  viaOuterdiameterMin: padMin, viaOuterdiameterDefault: pad, viaOuterdiameterMax: 10,
  viaInnerdiameterMin: drillMin, viaInnerdiameterDefault: drill, viaInnerdiameterMax: 6.3 });
via(one(Via), 0.2, 0.2, 0.5, 0.45);
add(Via, 'PWR', (r) => via(r, 0.3, 0.3, 0.6, 0.6));
// USB is the only pair, and overwriteNetRules ignores a pair rule set per net, so change the default
((r) => {
  for (const d of Object.values(r.form.strokeWidthTables.data)) Object.assign(d, { minValue: 0.235, defaultValue: 0.247, maxValue: 0.26 });
  for (const d of Object.values(r.form.diffPairSpacingTables.data)) Object.assign(d, { minValue: 0.14, defaultValue: 0.152, maxValue: 0.165 });
  r.form.differentailPairLenTolerMax = 1;                          // the misspelt key is EasyEDA's own
})(one(Pair));
delete Pair.USB;
// EasyEDA counts the track inside the pads too: 10 mm here is about 6 mm outside the pads (check_placement.py has the 6 mm test)
add(Length, 'AFE_NODE', (r) => { r.form.netLengthMax = 10; });
check(await eda.pcb_Drc.overwriteCurrentRuleConfiguration(config), 'rules');

// Classes. AFE nodes are found by pin, because their automatic names change with every import
const nets = {}, all = await eda.pcb_PrimitiveComponent.getAll();
for (const c of all) for (const pad of c.getState_Pads() || []) nets[c.getState_Designator() + '.' + pad.padNumber] = pad.net;
const classes = {
  PWR: { nets: ['VBUS', 'VSYS'], Track: 'PWR', 'Copper Zone': 'SOLID', 'Via Size': 'PWR' },
  DCIN: { nets: ['DCIN'], Track: 'PWR', 'Copper Zone': 'SOLID', 'Via Size': 'PWR', 'Safe Spacing': 'DCIN' },
  RAIL: { nets: ['+3V3', 'V6', nets['L203.2'], '3V3_AFE', 'AFE_VEE', 'VDDA', 'VCCA', 'VCCB'], Track: 'RAIL', 'Copper Zone': 'SOLID_SMD' },
  AFE_NODE: { nets: ['U601.3', 'U601.5', 'U602.3', 'U602.5'].map((p) => nets[p]), Track: 'AFE_NODE', 'Safe Spacing': 'AFE_NODE', 'Net Length Range': 'AFE_NODE' },
  USB: { nets: ['USB_DP', 'USB_DM'], Track: 'USB', 'Safe Spacing': 'USB' },
};
const known = (await eda.pcb_Drc.getNetRules()).flatMap((r) => [r, ...(r.sub || [])]).filter((r) => r.type === 'net').map((r) => r.name);
classes.RAIL.nets = classes.RAIL.nets.concat(known.filter((n) => /VNEG_2V1$/.test(n)));
for (const old of await eda.pcb_Drc.getAllNetClasses()) await eda.pcb_Drc.deleteNetClass(old.name);
for (const old of await eda.pcb_Drc.getAllDifferentialPairs()) await eda.pcb_Drc.deleteDifferentialPair(old.name);
for (const [name, c] of Object.entries(classes)) {
  const unknown = c.nets.filter((n) => !known.some((k) => k.toUpperCase() === String(n).toUpperCase()));
  check(!unknown.length, 'nets of ' + name + ': ' + unknown);
  check(await eda.pcb_Drc.createNetClass(name, c.nets, null), 'class ' + name);
}
check(await eda.pcb_Drc.createDifferentialPair('USB', 'USB_DP', 'USB_DM'), 'differential pair');
// A rule must be set on the class and on each of its nets, otherwise the nets keep "default"
const rules = await eda.pcb_Drc.getNetRules();
const power = ['L201.1', 'L201.2', 'L202.1', 'L203.1', 'R101.2', 'U801.120'].map((p) => nets[p]);     // switch nodes, input damper, VCORE: no class
for (const entry of rules) for (const net of [entry, ...(entry.sub || [])]) if (net.type === 'net' && power.includes(net.name)) net['Copper Zone'] = 'SOLID';
for (const entry of rules) {
  if (entry.type === 'netClass' && classes[entry.name]) {
    const { nets: _, ...names } = classes[entry.name];
    for (const target of [entry, ...entry.sub]) Object.assign(target, names);
  }
}
check(await eda.pcb_Drc.overwriteNetRules(rules), 'net rules');
const used = {};
for (const entry of await eda.pcb_Drc.getNetRules()) {
  for (const net of [entry, ...(entry.sub || [])]) {
    const own = Object.entries(net).filter(([k, v]) => typeof v === 'string' && !['default', net.name, net.type].includes(v));
    if (own.length) used[net.type + ' ' + net.name] = Object.fromEntries(own);
  }
}
return { saved: await eda.pcb_Document.save(pcb.uuid), used };

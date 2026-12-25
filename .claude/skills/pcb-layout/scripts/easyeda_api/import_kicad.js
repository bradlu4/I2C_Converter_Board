// Import the KiCad package into the open project. args: { project: "<friendly name>", zip: "C:/.../x_kicad9.zip" }
// "Existing Project" is the only save mode that worked in 4.1.140: the local-path mode returns undefined and writes nothing.
const { project, zip } = __CLI__.args;
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
let current;                                                       // undefined until the project has been opened
for (let i = 0; i < 20 && !(current = await eda.dmt_Project.getCurrentProjectInfo()); i++) await new Promise((next) => setTimeout(next, 1000));
if (!current) throw new Error('no project is open in this session');
if (current.friendlyName !== project) throw new Error('wrong project: ' + current.friendlyName);
const file = await eda.sys_FileSystem.readFileFromFileSystem(zip);
const result = await eda.sys_FileManager.importProjectByProjectFile(file, 'KiCad',
  { importOption: 'ImportDocument', schematicObjectStyle: 'system', associateFootprint: true, associate3DModel: true, importFootprintNotesLayer: true },
  { operation: 'Existing Project', existingProjectUuid: current.uuid });
if (!result) throw new Error('import returned nothing');
return { imported: true, bytes: file.size };

// Create an empty local project (.eprj3 folder) for the KiCad import. args: { project: "<friendly name>" }
if (!eda.sys_Environment.isOfflineMode()) throw new Error('not an offline session');
return await eda.dmt_Project.createProject(__CLI__.args.project, undefined, undefined, undefined, undefined, undefined, 'eprj3');

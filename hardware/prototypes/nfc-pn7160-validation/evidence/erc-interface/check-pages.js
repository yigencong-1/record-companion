const expectedProject='cec94cd4c3e030ec513b687f2d4dfc97aa5782930656346f855680d737863ae9';
const results=[];
for (const uuid of ['f491049689531f10','e478054ed7185f2b','0555a131af835473']) {
  await eda.dmt_EditorControl.openDocument(uuid);
  const current=await eda.dmt_SelectControl.getCurrentDocumentInfo();
  if (current?.uuid!==uuid || current.documentType!==1 || current.parentProjectUuid!==expectedProject) throw Error('Unexpected target');
  const detailed=await eda.sch_Drc.check(true,false,true);
  const booleanResult=await eda.sch_Drc.check(true,false,false);
  results.push({current,detailed,booleanResult,detailKeys:Array.isArray(detailed)?detailed.map(x=>Object.keys(x)):null});
}
return {session:'49f5fe4a-88b5-46c8-b178-88a983988ca5',project:expectedProject,results,scope:'read-only API checks; no save or rule modification'};

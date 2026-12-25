const project='f048ee809305ae9a536ca02412f5b36009e3128187b8b10df921e2c704586f77';
async function select(uuid){
 await eda.dmt_EditorControl.openDocument(uuid);
 const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
 if(info?.uuid!==uuid||info.parentProjectUuid!==project)throw Error('Target mismatch: '+uuid);
 return info;
}
const pages=[];
for(const uuid of ['f491049689531f10','e478054ed7185f2b','0555a131af835473']){
 const info=await select(uuid);
 const c=await eda.sch_PrimitiveComponent.getAll();
 pages.push({info,wireCount:(await eda.sch_PrimitiveWire.getAll()).length,
  components:c.filter(x=>x.getState_Designator()).map(x=>({ref:x.getState_Designator(),name:x.getState_Name(),id:x.getState_PrimitiveId(),supplier:x.getState_SupplierId(),footprint:x.getState_Footprint(),properties:x.getState_OtherProperty()})),
  source:await eda.sys_FileManager.getDocumentSource(),
  footprints:await eda.sys_FileManager.getDocumentFootprintSources(),erc:await eda.sch_Drc.check(true,false,true)});
}
const pcbs=[];
for(const uuid of ['40a956c37debed6c','34ba33d1d53720c2']){
 const info=await select(uuid),components=[];
 for(const c of await eda.pcb_PrimitiveComponent.getAll())components.push({ref:c.getState_Designator(),id:c.getState_PrimitiveId(),footprint:c.getState_Footprint(),pads:(await c.getAllPins()).map(p=>({id:p.getState_PrimitiveId(),number:p.getState_PadNumber(),x:p.getState_X(),y:p.getState_Y(),shape:p.getState_Pad(),net:p.getState_Net()}))});
 pcbs.push({info,components,layers:await eda.pcb_Layer.getTheNumberOfCopperLayers(),source:await eda.sys_FileManager.getDocumentSource(),footprints:await eda.sys_FileManager.getDocumentFootprintSources(),drc:await eda.pcb_Drc.check(true,false,true)});
}
return {project,pages,pcbs};

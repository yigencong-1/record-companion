const pageIds=['f491049689531f10','e478054ed7185f2b','0555a131af835473'];
const pcbId='40a956c37debed6c';
const pages=[];
let projectUuid;
for(const uuid of pageIds){
 await eda.dmt_EditorControl.openDocument(uuid);
 const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
 if(info?.uuid!==uuid) throw Error('Document identity mismatch '+uuid);
 if(projectUuid && info.parentProjectUuid!==projectUuid) throw Error('Project mismatch');
 projectUuid=info.parentProjectUuid;
 const components=[];
 for(const c of await eda.sch_PrimitiveComponent.getAll()) if(c.getState_Designator()) components.push({ref:c.getState_Designator(),name:c.getState_Name(),supplier:c.getState_SupplierId(),manufacturer:c.getState_Manufacturer(),manufacturerId:c.getState_ManufacturerId(),footprint:c.getState_Footprint(),properties:c.getState_OtherProperty()});
 pages.push({info,components});
}
await eda.dmt_EditorControl.openDocument(pcbId);
const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(info?.uuid!==pcbId || info.parentProjectUuid!==projectUuid) throw Error('PCB identity mismatch');
const components=[];
for(const c of await eda.pcb_PrimitiveComponent.getAll()) components.push({ref:c.getState_Designator(),name:c.getState_Name(),supplier:c.getState_SupplierId(),manufacturer:c.getState_Manufacturer(),manufacturerId:c.getState_ManufacturerId(),footprint:c.getState_Footprint(),properties:c.getState_OtherProperty(),pads:(await c.getAllPins()).map(p=>({number:p.getState_PadNumber(),x:p.getState_X(),y:p.getState_Y(),shape:p.getState_Pad(),net:p.getState_Net()}))});
return {observed_at:new Date().toISOString(),read_only:true,checks_rerun:false,projectUuid,pages,pcb:{info,components}};

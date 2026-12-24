const project='5b88b9eed7aceee93640aa81ace2e153752690e9ae8bac8de373aae5db501217';
async function select(uuid){await eda.dmt_EditorControl.openDocument(uuid);const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();if(info?.uuid!==uuid||info.parentProjectUuid!==project)throw Error('Target mismatch: '+uuid);return info;}
const pages=[];
for(const uuid of ['f491049689531f10','e478054ed7185f2b','0555a131af835473']){
 const info=await select(uuid),components=[];
 for(const c of await eda.sch_PrimitiveComponent.getAll())if(c.getState_Designator())components.push({ref:c.getState_Designator(),name:c.getState_Name(),id:c.getState_PrimitiveId(),unique:c.getState_UniqueId(),supplier:c.getState_SupplierId(),manufacturer:c.getState_Manufacturer(),manufacturerId:c.getState_ManufacturerId(),footprint:c.getState_Footprint(),properties:c.getState_OtherProperty()});
 pages.push({info,components,wireCount:(await eda.sch_PrimitiveWire.getAll()).length,source:await eda.sys_FileManager.getDocumentSource(),erc:await eda.sch_Drc.check(true,false,true)});
}
const pcbs=[];
for(const uuid of ['40a956c37debed6c','34ba33d1d53720c2']){
 const info=await select(uuid),components=[];
 for(const c of await eda.pcb_PrimitiveComponent.getAll())components.push({ref:c.getState_Designator(),id:c.getState_PrimitiveId(),unique:c.getState_UniqueId(),name:c.getState_Name(),supplier:c.getState_SupplierId(),manufacturer:c.getState_Manufacturer(),manufacturerId:c.getState_ManufacturerId(),x:c.getState_X(),y:c.getState_Y(),rotation:c.getState_Rotation(),footprint:c.getState_Footprint(),properties:c.getState_OtherProperty(),pads:(await c.getAllPins()).map(p=>({id:p.getState_PrimitiveId(),number:p.getState_PadNumber(),x:p.getState_X(),y:p.getState_Y(),shape:p.getState_Pad(),net:p.getState_Net()}))});
 const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>({id:l.getState_PrimitiveId(),net:l.getState_Net(),layer:l.getState_Layer(),startX:l.getState_StartX(),startY:l.getState_StartY(),endX:l.getState_EndX(),endY:l.getState_EndY(),width:l.getState_LineWidth()}));
 const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>({id:v.getState_PrimitiveId(),net:v.getState_Net(),x:v.getState_X(),y:v.getState_Y(),holeDiameter:v.getState_HoleDiameter(),diameter:v.getState_Diameter()}));
 const fills=(await eda.pcb_PrimitiveFill.getAll()).map(f=>({id:f.getState_PrimitiveId(),net:f.getState_Net(),layer:f.getState_Layer(),mode:f.getState_FillMode(),polygon:f.getState_ComplexPolygon().getSource()}));
 pcbs.push({info,components,lines,vias,fills,layers:await eda.pcb_Layer.getTheNumberOfCopperLayers(),source:await eda.sys_FileManager.getDocumentSource(),drc:await eda.pcb_Drc.check(true,false,true)});
}
await select('f491049689531f10');
return {project,pages,pcbs,enet:await(await eda.sch_ManufactureData.getNetlistFile('B-final')).text()};

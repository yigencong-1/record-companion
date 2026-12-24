await eda.dmt_EditorControl.openDocument('f491049689531f10');
const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(info?.uuid!=='f491049689531f10'||info.parentProjectUuid!=='5b88b9eed7aceee93640aa81ace2e153752690e9ae8bac8de373aae5db501217')throw Error('Target mismatch');
return await eda.sch_ManufactureData.getPngFile('nfc-reader',{width:2400});

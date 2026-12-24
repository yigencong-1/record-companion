await eda.dmt_EditorControl.openDocument('f491049689531f10');
const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(info?.uuid!=='f491049689531f10'||info.parentProjectUuid!=='f048ee809305ae9a536ca02412f5b36009e3128187b8b10df921e2c704586f77')throw Error('Target mismatch');
return await eda.sch_ManufactureData.getPngFile('nfc-reader',{width:2400});

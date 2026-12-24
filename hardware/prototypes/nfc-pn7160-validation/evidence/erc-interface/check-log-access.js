const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (info?.parentProjectUuid!=='cec94cd4c3e030ec513b687f2d4dfc97aa5782930656346f855680d737863ae9'||info.documentType!==1) throw Error('Unexpected target');
const result=await eda.sch_Drc.check(true,true,true);
const logs=await eda.sys_Log.sort(['warn','error','fatalError']);
return {info,result,logs,note:'Official SYS_Log returns system Log panel, not schematic DRC log; check UI flag only in own headless session.'};

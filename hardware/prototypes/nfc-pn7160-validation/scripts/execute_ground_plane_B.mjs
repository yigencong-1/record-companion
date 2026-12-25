// Review mutation script and plan first; this runner performs the mutation.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [session,skillClient,planPath,outputPath,manifestArg]=process.argv.slice(2);
if(!session||!skillClient||!planPath||!outputPath)throw Error('Usage: node execute-ground-plane-B.mjs SESSION ABS_NATIVE_CLIENT_MJS ABS_GROUND_PLANE_JSON ABS_RESULT_JSON [ABS_B_L2_GND_MANIFEST_JSON]');
const {invoke}=await import(pathToFileURL(path.resolve(skillClient)).href);
const p=JSON.parse(await fs.readFile(planPath,'utf8'));
const manifestPath=manifestArg||path.join(path.dirname(planPath),'B_L2_GND.manifest.json');
try{await fs.access(manifestPath+'.pending.json');throw Error('Unresolved created Fill: inspect '+manifestPath+'.pending.json before another mutation');}catch(e){if(e.code!=='ENOENT')throw e;}
let old;try{old=JSON.parse(await fs.readFile(manifestPath,'utf8'));}catch(e){if(e.code!=='ENOENT')throw e;}
if(old&&(old.verified!==true||old.replacementComplete!==true))throw Error('Ownership manifest is not verified; inspect it before replacing copper');
let stage=0;
async function run(code){
 const n=++stage,stageFile=path.join(path.dirname(outputPath),'ground-plane-stage-'+String(n).padStart(3,'0')+'.js');
 await fs.writeFile(stageFile,code);
 let r;try{r=await invoke({session,code,timeoutMs:60000});}catch(e){r={ok:false,error:{name:e.name,message:e.message,code:e.code}};}
 if(!r.ok){
  const compact={stage:n,stageFile,codeLength:code.length,session,keys:Object.keys(r),ok:r.ok,exitCode:r.exitCode,error:r.error,message:r.message,stdout:typeof r.stdout==='string'?r.stdout.slice(0,6000):undefined,stderr:typeof r.stderr==='string'?r.stderr.slice(0,6000):undefined,logs:Array.isArray(r.logs)?r.logs.slice(-8):r.logs};
  await fs.writeFile(outputPath+'.failure.json',JSON.stringify(compact,null,2));throw Error(JSON.stringify(compact));
 }
 return r;
}
const script=await fs.readFile(path.join(path.dirname(planPath),'apply-ground-plane-B.js'),'utf8');
const newline=script.indexOf('\n');
if(!script.startsWith('const P=')||newline<0)throw Error('Expected self-contained apply script');
const input=JSON.parse(script.slice('const P='.length,newline).trim().replace(/;$/,''));
const pack=rings=>({scale:1000,rings:rings.map(r=>{const a=[r[0],r[1],...r.slice(3)].map(v=>{const q=Math.round(v*1000);if(Math.abs(q/1000-v)>1e-8)throw Error('Previous polygon exceeds supported precision');return q;});return a.map((v,i)=>i<2?v:v-a[i-2]);})});
if(old){input.previousOwnedFill={...old,polygonPacked:pack(old.complexPolygon)};delete input.previousOwnedFill.complexPolygon;}
const code='const P='+JSON.stringify(input)+';\n'+script.slice(newline+1);
if(code.length>28000)throw Error('Single invoke exceeds reviewed 28000 character limit: '+code.length);
const result=await run(code);
await fs.writeFile(outputPath,JSON.stringify(result,null,2));
if(!result.value?.primitiveId)throw Error('Missing official created Fill id');
const v=result.value,manifest={schema:1,owner:'B_L2_GND',projectUuid:p.projectUuid,documentUuid:p.documentUuid,primitiveId:v.primitiveId,layer:15,net:'GND',fillMode:0,complexPolygon:v.complexPolygon,verified:v.verified,replacementComplete:v.replacementComplete,saved:false};
await fs.writeFile(manifestPath+'.pending.json',JSON.stringify(manifest,null,2));
if(!v.verified||!v.replacementComplete)throw Error('Created Fill '+v.primitiveId+' needs review: '+v.error+'; see '+outputPath+' and pending manifest');
await fs.writeFile(manifestPath,JSON.stringify(manifest,null,2));
await fs.unlink(manifestPath+'.pending.json');
console.log(JSON.stringify({ok:result.ok,output:outputPath,primitiveId:result.value?.primitiveId}));

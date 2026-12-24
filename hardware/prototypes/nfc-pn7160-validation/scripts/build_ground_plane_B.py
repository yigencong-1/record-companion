"""Build RC07-B L2 copper offline; this script NEVER connects to EDA.

Inputs are official API readbacks. Output apply-ground-plane-B.js is an official
API script for the parent to review/execute. Polygon coordinates use integer
deltas and a local constant in one invoke call, within Windows argv limits.

Only known J1/J2 TH pads and through vias remove copper from L2. SMD pads and
tracks on other layers never cut this continuous reference plane. Ring winding
uses CCW outer/CW inner boundaries: holes work for SVG nonzero and evenodd rules.

This creates static solid Fill copper, not a dynamic Pour. Regenerate from new
official geometry and pad readbacks after any through-via, TH pad, board outline,
or L2 clearance change. Project UUID, PCB UUID, TH connector references and
45 x 32 mm board dimensions below intentionally target this RC07-B revision.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

MIL_MM = 0.0254
CORE = '40a956c37debed6c'
EXPECTED_PROJECT = '5b88b9eed7aceee93640aa81ace2e153752690e9ae8bac8de373aae5db501217'
TH_REFS = {'J1', 'J2'}
QUAD_SEGS = 8
COORD_SCALE = 1000


def load_readback(path: Path):
    j = json.loads(path.read_text(encoding='utf-8-sig'))
    if 'ok' in j and not j['ok']:
        raise ValueError(f'Failed API readback: {path}')
    return j.get('value', j)


def circle_cover(x, y, radius):
    # Circumscribed regular polygon: never underestimates a real circular pad.
    return Point(x, y).buffer(radius / math.cos(math.pi / (4 * QUAD_SEGS)), quad_segs=QUAD_SEGS)


def pad_copper_mm(pad, component_rotation):
    x, y = float(pad['x']) * MIL_MM, float(pad['y']) * MIL_MM
    shape = pad['shape']
    kind = str(shape[0]).upper()
    w, h = float(shape[1]) * MIL_MM, float(shape[2]) * MIL_MM
    if w <= 0 or h <= 0:
        raise ValueError(f'Invalid pad size: {pad}')
    # getState_Pad RECT 4th item is corner rounding, NOT rotation. Retaining
    # square corners is conservative for every rounded RECT pad.
    rotation = float(pad.get('rotation', component_rotation))
    if kind == 'RECT':
        copper = box(-w/2, -h/2, w/2, h/2)
    elif kind == 'ELLIPSE':
        copper = affinity.scale(circle_cover(0, 0, 1), w/2, h/2)
    elif kind == 'OVAL':
        if w >= h:
            copper = unary_union([circle_cover(-(w-h)/2, 0, h/2), circle_cover((w-h)/2, 0, h/2), box(-(w-h)/2, -h/2, (w-h)/2, h/2)])
        else:
            copper = unary_union([circle_cover(0, -(h-w)/2, w/2), circle_cover(0, (h-w)/2, w/2), box(-w/2, -(h-w)/2, w/2, (h-w)/2)])
    else:
        raise ValueError(f'Unsupported TH copper shape {kind}: {pad["id"]}; do not guess')
    return affinity.translate(affinity.rotate(copper, rotation, origin=(0, 0)), x, y)


def rounded_ring_mm(coords):
    # 0.001 mil is 0.0000254 mm, below the 0.003 mm guard.
    return [(round(x/MIL_MM, 3)*MIL_MM, round(y/MIL_MM, 3)*MIL_MM) for x, y in coords]


def ring_source(coords):
    xy = [(round(x/MIL_MM, 3), round(y/MIL_MM, 3)) for x, y in coords]
    return [xy[0][0], xy[0][1], 'L', *[v for pt in xy[1:] for v in pt]]


def build(geometry, readback, clearance=0.20, edge=0.50, guard=0.003):
    info = geometry['info']
    if info['uuid'] != CORE or info['parentProjectUuid'] != EXPECTED_PROJECT:
        raise ValueError('Geometry is not the checked RC07-B core target')
    core = next(p for p in readback['pcbs'] if p['info']['uuid'] == CORE)
    if core['info']['parentProjectUuid'] != EXPECTED_PROJECT or core['layers'] != 4:
        raise ValueError('Pad readback project/layer mismatch')
    if any(int(l['layer']) == 15 and l.get('net', '') != 'GND' for l in geometry['lines']):
        raise ValueError('L2 contains signal tracks; reject rather than cutting the reference plane')
    components = core['components']
    if {c['ref'] for c in components if c['ref'] in TH_REFS} != TH_REFS:
        raise ValueError('J1/J2 missing from current pad readback')
    # Quantize the outer rectangle inward, so coordinate serialization cannot
    # reduce the required board-edge inset by half a grid step.
    grid = MIL_MM / COORD_SCALE
    outer = box(math.ceil(edge/grid)*grid, math.ceil(edge/grid)*grid,
                math.floor((45-edge)/grid)*grid, math.floor((32-edge)/grid)*grid)
    objects = []
    gnd_copper = []
    th_guards = []
    for c in components:
        if c['ref'] not in TH_REFS:
            continue
        th_guards.append({k: c[k] for k in ['ref', 'id', 'x', 'y', 'rotation', 'pads']})
        for p in c['pads']:
            cp = pad_copper_mm(p, c['rotation'])
            row = {'kind': 'TH_PAD', 'id': p['id'], 'ref': c['ref'], 'pin': p['number'], 'net': p.get('net', ''), 'copper': cp}
            (gnd_copper if row['net'] == 'GND' else objects).append(row)
    seen = set()
    for v in geometry['vias']:
        if v['id'] in seen:
            raise ValueError('Duplicate via ID')
        seen.add(v['id'])
        d = float(v['diameter']) * MIL_MM
        cp = circle_cover(float(v['x']) * MIL_MM, float(v['y']) * MIL_MM, d/2)
        row = {'kind': 'THROUGH_VIA', 'id': v['id'], 'net': v.get('net', ''), 'copper': cp}
        (gnd_copper if row['net'] == 'GND' else objects).append(row)
    keepouts = [o['copper'].buffer(clearance+guard, quad_segs=QUAD_SEGS, join_style='round') for o in objects]
    plane = outer.difference(unary_union(keepouts)) if keepouts else outer
    if plane.geom_type != 'Polygon' or not plane.is_valid or plane.is_empty:
        raise ValueError(f'L2 ground is not one valid connected copper region: {plane.geom_type}')
    plane = orient(plane, sign=1.0)
    rounded = Polygon(rounded_ring_mm(plane.exterior.coords), [rounded_ring_mm(r.coords) for r in plane.interiors])
    if not rounded.is_valid:
        raise ValueError('Serialized polygon became invalid')
    distances = []
    for o in objects:
        distance = rounded.distance(o['copper'])
        distances.append({k: v for k, v in o.items() if k != 'copper'} | {'clearance_mm': round(distance, 8)})
        if distance < clearance - 1e-7:
            raise ValueError(f'Insufficient L2 clearance {o["id"]}: {distance}')
    contacts = []
    for o in gnd_copper:
        area = rounded.intersection(o['copper']).area
        contacts.append({k: v for k, v in o.items() if k != 'copper'} | {'overlap_mm2': round(area, 8)})
        if area <= 1e-6:
            raise ValueError(f'GND through copper has no area contact to continuous L2: {o["id"]}')
    if not outer.buffer(1e-7).covers(rounded):
        raise ValueError('Plane extends outside board-edge inset')
    rings = [ring_source(rounded.exterior.coords), *[ring_source(r.coords) for r in rounded.interiors]]
    return {
        'schema': 1, 'owner': 'B_L2_GND', 'projectUuid': EXPECTED_PROJECT, 'documentUuid': CORE,
        'layer': 15, 'net': 'GND', 'fillMode': 0, 'lineWidth': 0,
        'board_mm': [0, 0, 45, 32], 'board_edge_inset_mm': edge,
        'required_clearance_mm': clearance, 'rounding_guard_mm': guard,
        'actual_antipad_offset_mm': clearance+guard,
        'model_units': 'mm', 'api_units': 'mil', 'via_kind': 'through',
        'ring_winding': 'CCW outer, CW holes; valid for nonzero and evenodd SVG fill rules',
        'complexPolygon': rings,
        'expectedVias': geometry['vias'], 'expectedThroughComponents': th_guards,
        'audit': {'valid': rounded.is_valid, 'connected_regions': 1, 'holes': len(rounded.interiors),
                  'copper_area_mm2': round(rounded.area, 8), 'non_ground_objects': len(objects),
                  'through_pad_antipads': sum(o['kind'] == 'TH_PAD' for o in objects),
                  'through_via_antipads': sum(o['kind'] == 'THROUGH_VIA' for o in objects),
                  'smd_antipads': 0, 'l2_signal_tracks': 0,
                  'min_measured_clearance_mm': round(min((r['clearance_mm'] for r in distances), default=float('inf')), 8),
                  'ground_contacts': len(contacts), 'ground_contact_details': contacts,
                  'antipad_clearances': distances},
    }


def pack_polygon(rings):
    packed = []
    for ring in rings:
        coords = [ring[0], ring[1], *ring[3:]]
        ints = [round(v*COORD_SCALE) for v in coords]
        deltas = ints[:2] + [ints[i]-ints[i-2] for i in range(2, len(ints))]
        packed.append(deltas)
    return {'scale': COORD_SCALE, 'rings': packed}


def apply_payload(p):
    audit = {k: v for k, v in p['audit'].items() if k not in ['ground_contact_details', 'antipad_clearances']}
    return {k: p[k] for k in ['schema', 'owner', 'projectUuid', 'documentUuid', 'expectedVias', 'expectedThroughComponents']} | {'polygonPacked': pack_polygon(p['complexPolygon']), 'audit': audit}


APPLY_SCRIPT = r'''// Official API mutation script; all input is local to this single invocation.
if(!P||P.schema!==1)throw Error('Ground-plane input missing');
const unpack=p=>p.rings.map(a=>{let x=a[0],y=a[1];const r=[x/p.scale,y/p.scale,'L'];for(let i=2;i<a.length;i+=2){x+=a[i];y+=a[i+1];r.push(x/p.scale,y/p.scale);}return r;});
P.complexPolygon=unpack(P.polygonPacked);
if(P.previousOwnedFill)P.previousOwnedFill.complexPolygon=unpack(P.previousOwnedFill.polygonPacked);
await eda.dmt_EditorControl.openDocument(P.documentUuid);
const info=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(info?.uuid!==P.documentUuid||info.parentProjectUuid!==P.projectUuid||info.documentType!==3)throw Error('Wrong core PCB target');
if(await eda.pcb_Layer.getTheNumberOfCopperLayers()!==4)throw Error('Core is not four copper layers');
const near=(a,b,t=.055)=>Math.abs(a-b)<=t;
const vias=await eda.pcb_PrimitiveVia.getAll();
if(vias.length!==P.expectedVias.length)throw Error('Via count changed: regenerate plane after final routing');
const vm=new Map(vias.map(v=>[v.getState_PrimitiveId(),v]));
for(const e of P.expectedVias){const v=vm.get(e.id);if(!v||v.getState_Net()!==e.net||!near(v.getState_X(),e.x,1e-5)||!near(v.getState_Y(),e.y,1e-5)||!near(v.getState_Diameter(),e.diameter,1e-5)||!near(v.getState_HoleDiameter(),e.holeDiameter,1e-5))throw Error('Via changed '+e.id);}
const cs=await eda.pcb_PrimitiveComponent.getAll();
for(const e of P.expectedThroughComponents){
 const c=cs.find(c=>c.getState_PrimitiveId()===e.id);
 if(!c||c.getState_Designator()!==e.ref||!near(c.getState_X(),e.x)||!near(c.getState_Y(),e.y)||!near(c.getState_Rotation(),e.rotation))throw Error('TH component moved '+e.ref);
 const pads=await c.getAllPins();
 if(pads.length!==e.pads.length)throw Error('TH pin count changed '+e.ref);
 for(const p of e.pads){const q=pads.find(q=>q.getState_PrimitiveId()===p.id);if(!q||q.getState_Layer()!==12||q.getState_Net()!==p.net||!near(q.getState_X(),p.x)||!near(q.getState_Y(),p.y))throw Error('TH pad changed '+p.id);const s=q.getState_Pad();if(s[0]!==p.shape[0]||!near(s[1],p.shape[1])||!near(s[2],p.shape[2]))throw Error('TH pad shape changed '+p.id);}
}
for(const l of await eda.pcb_PrimitiveLine.getAll()){if(l.getState_Layer()===15&&l.getState_Net()!=='GND')throw Error('Unexpected signal track on L2');}
const old=P.previousOwnedFill;
const ringPoints=r=>{if(!Array.isArray(r)||r[2]!=='L'||(r.length-3)%2)throw Error('Unexpected polygon path format');const a=[r[0],r[1],...r.slice(3)];if(a.some(x=>typeof x!=='number'||!Number.isFinite(x)))throw Error('Invalid polygon coordinate');const out=[];for(let i=0;i<a.length;i+=2)out.push([a[i],a[i+1]]);if(out.length>1&&out[0][0]===out.at(-1)[0]&&out[0][1]===out.at(-1)[1])out.pop();return out;};
const sameRing=(ra,rb)=>{const a=ringPoints(ra),b=ringPoints(rb);if(a.length!==b.length)return false;const match=(p,q)=>near(p[0],q[0],.00001)&&near(p[1],q[1],.00001);for(let start=0;start<b.length;start++){if(!match(a[0],b[start]))continue;for(const dir of [1,-1]){if(a.every((p,i)=>match(p,b[(start+dir*i+b.length)%b.length])))return true;}}return false;};
const samePath=(a,b)=>{if(!Array.isArray(a)||!Array.isArray(b)||a.length!==b.length||!sameRing(a[0],b[0]))return false;const unused=b.slice(1);for(const r of a.slice(1)){const j=unused.findIndex(x=>sameRing(r,x));if(j<0)return false;unused.splice(j,1);}return unused.length===0;};
async function rawFill(id){const doc=await eda.sys_FileManager.getDocumentSource();if(typeof doc!=='string')throw Error('Unexpected PCB source type');for(const line of doc.split('\n')){if(!line.includes(id))continue;const k=line.indexOf('||');if(k<0)continue;const head=JSON.parse(line.slice(0,k));if(head.type==='FILL'&&head.id===id)return JSON.parse(line.slice(k+2).trim().replace(/\|$/,''));}throw Error('Fill source record absent '+id);}
const existing=await eda.pcb_PrimitiveFill.getAll(15);
if(existing.some(x=>!old||x.getState_PrimitiveId()!==old.primitiveId))throw Error('Unowned L2 Fill exists: inspect it; no arbitrary copper deletion');
if(old){
 if(old.owner!=='B_L2_GND'||old.projectUuid!==P.projectUuid||old.documentUuid!==P.documentUuid)throw Error('Ownership manifest targets another plane');
 const own=existing.find(x=>x.getState_PrimitiveId()===old.primitiveId);
 if(!own)throw Error('Owned Fill missing; audit manifest before proceeding');
 if(own.getState_Net()!=='GND'||own.getState_FillMode()!==0||!samePath((await rawFill(old.primitiveId)).path,old.complexPolygon))throw Error('Owned Fill manually changed; preserve and inspect');
}
const poly=eda.pcb_MathPolygon.createComplexPolygon(P.complexPolygon);
if(!poly)throw Error('Official API rejected complex polygon');
const f=await eda.pcb_PrimitiveFill.create(15,poly,'GND',0,0,false);
if(!f)throw Error('Official API did not create solid copper Fill');
const id=f.getState_PrimitiveId();
const result={info,owner:'B_L2_GND',primitiveId:id,previousPrimitiveId:old?.primitiveId,objectType:'Fill',layer:15,net:'GND',fillMode:0,verified:false,replacementComplete:false,offlineGeometryAudit:P.audit,saved:false,requires:'save, official DRC, source readback and persistence verification by parent'};
try{
 const r=await eda.pcb_PrimitiveFill.get(id),source=await rawFill(id);
 result.complexPolygon=source.path;result.ringCount=source.path?.length;
 if(!r||r.getState_Layer()!==15||r.getState_Net()!=='GND'||r.getState_FillMode()!==0||source.layerId!==15||source.netName!=='GND'||source.fillStyle!=='SOLID')throw Error('Fill metadata readback mismatch');
 if(!samePath(source.path,P.complexPolygon))throw Error('Complete source path does not match requested outer ring and holes');
 result.verified=true;
 if(old&&!await eda.pcb_PrimitiveFill.delete(old.primitiveId))throw Error('Prior owned Fill deletion failed');
 result.replacementComplete=true;
}catch(e){result.error=e.message;}
return result;
'''


RUNNER = r'''// Review mutation script and plan first; this runner performs the mutation.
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
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--geometry', type=Path, required=True)
    ap.add_argument('--readback', type=Path, required=True)
    ap.add_argument('--out-dir', type=Path, required=True)
    args = ap.parse_args()
    p = build(load_readback(args.geometry), load_readback(args.readback))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir/'ground-plane-B.json').write_text(json.dumps(p,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    code = 'const P='+json.dumps(apply_payload(p),ensure_ascii=False,separators=(',',':'))+';\n'+APPLY_SCRIPT
    if len(code) > 28000:
        raise ValueError(f'Single invoke too large: {len(code)} characters')
    (args.out_dir/'apply-ground-plane-B.js').write_text(code,encoding='utf8')
    (args.out_dir/'execute-ground-plane-B.mjs').write_text(RUNNER,encoding='utf8')
    (args.out_dir/'ground-plane-B-audit.json').write_text(json.dumps(p['audit'],ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in p['audit'].items() if k not in ['ground_contact_details','antipad_clearances']},ensure_ascii=False))


if __name__ == '__main__':
    main()

"""V3 static concept CAD. Python COM only; independent files, no V2 import side effects."""
from pathlib import Path
from contextlib import redirect_stdout
import ast
import json
import math
import sys
import time
import pythoncom
from win32com.client import VARIANT

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[3]
sys.path.insert(0, str(WORKSPACE / '.agents/skills/solidworks-automation/scripts'))
sys.stdout.reconfigure(encoding='utf-8')
from sw_session import SolidWorksSession
from sw_connect import create_empty_dispatch_variant, get_com_member, mm
from sw_part import sketch, sketch_rectangle, sketch_circle, sketch_line, sketch_arc, add_sketch_relation, extrude_boss, extrude_cut
from sw_appearance import set_document_appearance, verify_appearance
from sw_sketch_quality import fully_define_sketch, inspect_model_sketches, inspect_sketch
from sw_review import collect_geometry_measurements, run_review
from sw_measure import collect_mass_properties
from sw_assembly import add_component

# SW2026 installed swconst reflection: Equal=1, Tangent=8. These may alter close
# contours. Reuse the verified helper signature and readback with mask 1014.
import sw_sketch_quality as _sketch_quality
_quality_tree=ast.parse(Path(_sketch_quality.__file__).read_text(encoding='utf-8'))
_fully_node=next(n for n in _quality_tree.body if isinstance(n,ast.FunctionDef) and n.name=='fully_define_sketch')
for _node in ast.walk(_fully_node):
    if isinstance(_node,ast.Constant) and _node.value==1023: _node.value=1014
exec(compile(ast.Module(body=[_fully_node],type_ignores=[]),_sketch_quality.__file__,'exec'))

# Reuse only the verified contour function, without executing V2 module-level writes.
v2_source = WORKSPACE / 'local/engineering/mechanical/enclosure-concept-v2-20261009/build_concept.py'
tree = ast.parse(v2_source.read_text(encoding='utf-8'))
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'rounded_rectangle')
exec(compile(ast.Module(body=[node], type_ignores=[]), str(v2_source), 'exec'))

PARTS, EVIDENCE = ROOT / 'parts', ROOT / 'evidence'
COLORS = {'shell': '#EEEFEA', 'wall': '#DDDCD2', 'speaker': '#343B3B', 'black': '#252A2B', 'gold': '#DDB66D', 'board': '#329D71', 'battery': '#579AC4', 'metal': '#A6B1B2', 'screen': '#D7E5D1', 'reserve': '#DFA36A', 'grille': '#485052', 'acrylic': '#515D5F', 'diffuser': '#FFF0CD', 'antenna': '#C8A664'}
P = json.loads((ROOT / 'parameters.json').read_text(encoding='utf-8'))
SPECS = {}


def spec(name, kind, dims, color='shell', **extra):
    SPECS[name] = {'kind': kind, 'dims': dims, 'color': color, **extra}
    return name


for variant in ('baseline', 'compact'):
    w, d = P[variant]['width'], P[variant]['depth']
    c = w - 172
    spec(variant+'_floor_center', 'box', [c, d, 3], rect_holes=[{'x':35,'y':d/2-46.5,'w':76,'h':63}])
    spec(variant+'_floor_side', 'box', [86, 3, d])
    spec(variant+'_side', 'box', [3, 102, d-3])
    spec(variant+'_central_front', 'box', [c-2, 98, 3])
    spec(variant+'_rear_header', 'box', [c, 29, 3])
    spec(variant+'_rear_hatch', 'box', [c-8, 72, 3])
    spec(variant+'_rear_jamb', 'box', [4, 72, 3])
    spec(variant+'_bridge', 'recthole', [c-2, 40, 3, 3.2], 'shell', holes=[{'x': 15, 'y': 0, 'r': 3.2}])
    spec(variant+'_lid', 'deck', [w, d, 3, 5], 'acrylic', holes=[{'x': 15, 'y': d/2-85, 'r': 21}])
    spec(variant+'_rear_strip', 'box', [w-6, 3, d-181], 'acrylic')
    spec(variant+'_roof_side', 'box', [80, 3, 172])

spec('divider', 'box', [3, 102, 172], 'wall')
spec('baffle', 'recthole', [86, 98, 3, 31.5], holes=[{'x':0,'y':0,'r':31.5}]+[{'x':x,'y':y,'r':2.1} for x in (-23.82,23.82) for y in (-23.82,23.82)])
spec('speaker_flange', 'recthole', [69, 69, 3, 31], 'speaker', holes=[{'x':0,'y':0,'r':31}]+[{'x':x,'y':y,'r':2.1} for x in (-23.82,23.82) for y in (-23.82,23.82)])
spec('speaker_front_rim', 'ring', [37, 31, 1], 'speaker')
spec('speaker_cone', 'circle', [30, 2], 'black')
spec('speaker_surround', 'ring', [31,30,2], 'speaker')
spec('speaker_neck', 'circle', [31, 3], 'speaker')
spec('speaker_back_envelope', 'circle', [31, 32.4], 'speaker')
spec('speaker_terminal_envelope', 'box', [5, 4, 7], 'gold')
spec('speaker_fastener', 'circle', [1.8, 8], 'metal')
spec('grille', 'perforated', [38, 1], 'grille')
spec('rear_cell', 'box', [80, 98, 3])
spec('ledge', 'box', [4, 4, 172])
spec('frame_post', 'box', [6, 75, 8])
spec('bearing_holder', 'ring', [20, 9.6, 29])
spec('bearing_626', 'ring', [9.5, 3, 6], 'metal')
spec('thrust_seat', 'ring', [12, 3.2, 3], 'metal')
spec('thrust_F6_14M', 'ring', [7, 3, 5], 'metal')
spec('collar', 'ring', [5.5, 3.05, 3], 'metal')
spec('hub', 'ring', [8, 3.05, 12], 'metal')
spec('shaft_6mm', 'circle', [3, 75], 'metal')
spec('motor_1596_body', 'box', [12, 29.1, 10], 'reserve')
spec('motor_3mm_shaft', 'circle', [1.5, 10], 'metal')
spec('coupler_lower', 'ring', [5.5, 1.6, 12.5], 'metal')
spec('coupler_upper', 'ring', [5.5, 3.1, 12.5], 'metal')
spec('motor_shelf', 'box', [21, 3, 14])
spec('motor_side', 'box', [3, 29.1, 14])
spec('motor_leg', 'box', [4, 16, 14])
spec('carrier', 'ring', [64, 3.1, 2], 'metal')
spec('record', 'ring', [73, 3.1, 2], 'black')
spec('record_label', 'ring', [15, 3.1, .8], 'gold')
spec('light_base', 'ring', [78, 61, 2])
spec('light_inner_wall', 'ring', [64, 61, 15])
spec('light_outer_wall', 'ring', [78, 75, 15])
spec('diffuser', 'ring', [75, 64, 2], 'diffuser')
spec('led_install_band', 'ring', [73, 72, 14], 'antenna')
spec('battery_5035', 'box', [66.6,18.7,55.3], 'battery')
spec('battery_tray', 'box', [73,3,61])
spec('battery_side', 'box', [3,20,61])
spec('battery_bottom_hatch', 'box', [76,63,3])
spec('power_reserve', 'box', [56,20,85], 'reserve')
spec('mainboard_120_90', 'box', [120,4,90], 'board')
spec('board_post', 'box', [4,40,4])
spec('amp_DFR0954', 'box', [18,7.1,18], 'board')
spec('sd_SD3947', 'box', [36.25,12,23.25], 'board')
spec('nfc_PN7160', 'box', [26.937,5.5,20.066], 'board')
spec('front_screen_reserve', 'box', [77,34,1], 'screen')
spec('usb_fixed_reference', 'box', [12,7,3], 'metal')
spec('foot', 'circle', [8,4], 'black')
spec('flat_base', 'circle', [35,2])
spec('flat_rim', 'ring', [35,33,6.5], 'shell', notch=True)
spec('flat_window', 'circle', [33,1.5], 'diffuser')
spec('flat_antenna', 'box', [50,40,1.5], 'antenna')
spec('slot_floor', 'box', [64,3,17])
spec('slot_wall', 'box', [64,14,3])
spec('slot_antenna', 'box', [50,40,1.5], 'antenna')
spec('slot_reader_cover', 'box', [54,44,1.5], 'diffuser')
spec('thick_round', 'card', [25,3.5], 'black', profile='round')
spec('thick_birthday', 'card', [25,3.5], 'gold', profile='birthday')
spec('thin_window_round', 'card', [25,2.3], 'screen', profile='round')

# Physical half geometry for actual SW section previews; shared parameters with originals.
for original in ('bearing_holder','bearing_626','thrust_seat','thrust_F6_14M','collar','hub','coupler_lower','coupler_upper','light_base','light_inner_wall','light_outer_wall','diffuser','led_install_band','flat_base','flat_rim','flat_window','thick_round','thick_birthday','slot_floor','slot_wall','slot_reader_cover'):
    item = SPECS[original]
    spec(original+'_half', item['kind'], item['dims'], item['color'], **{k:v for k,v in item.items() if k not in ('kind','dims','color')}, half=True)
for original in ('flat_antenna','slot_antenna'):
    item=SPECS[original]
    spec(original+'_half',item['kind'],item['dims'],item['color'],half=True)
spec('thick_round_flat_half','card',[25,3.5],'black',profile='round',half=True,cut_positive=True)


def connect_endpoints(model, pieces):
    for i, a in enumerate(pieces):
        b = pieces[(i+1) % len(pieces)]
        model.ClearSelection2(True)
        p1, p2 = get_com_member(a,'GetEndPoint2'), get_com_member(b,'GetStartPoint2')
        if not p1.Select2(False,0) or not p2.Select2(True,0):
            raise RuntimeError('contour endpoint selection')
        add_sketch_relation(model,'sgCOINCIDENT')
    model.ClearSelection2(True)


def capsule(model, cy=18):
    a,r = 2.5,1.5
    pieces = [sketch_line(model,mm(-a),mm(cy-r),mm(a),mm(cy-r)),
              sketch_arc(model,mm(a),mm(cy),mm(a),mm(cy-r),mm(a),mm(cy+r),direction=1),
              sketch_line(model,mm(a),mm(cy+r),mm(-a),mm(cy+r)),
              sketch_arc(model,mm(-a),mm(cy),mm(-a),mm(cy+r),mm(-a),mm(cy-r),direction=1)]
    if not all(p is not None for p in pieces):
        raise RuntimeError('8x3 capsule creation')
    connect_endpoints(model,pieces)


def birthday_points():
    values = []
    for i in range(64):
        t = 2*math.pi*i/64
        u,v = math.cos(t),math.sin(t)
        candidates=[]
        for rx,ry,cy in ((164/7.48,163/7.48,-24/7.48),(25,166/7.48,21/7.48)):
            a = u*u/rx**2+v*v/ry**2
            b = -2*v*cy/ry**2
            c = cy*cy/ry**2-1
            candidates.append((-b+math.sqrt(b*b-4*a*c))/(2*a))
        r=max(candidates)
        values.append((r*u,r*v))
    return values


def draw_contour(model,item):
    kind,d = item['kind'],item['dims']
    if kind in ('box','recthole','deck'):
        if kind=='deck':
            rounded_rectangle(model,d[0],d[1],d[3])
        else:
            sketch_rectangle(model,0,0,mm(d[0]),mm(d[1]))
        for h in item.get('holes',[]):
            sketch_circle(model,mm(h['x']),mm(h['y']),mm(h['r']))
        for h in item.get('rect_holes',[]):
            sketch_rectangle(model,mm(h['x']),mm(h['y']),mm(h['w']),mm(h['h']))
        depth=d[2]
    elif kind=='card':
        if item['profile']=='birthday':
            pts=birthday_points()
            pieces=[sketch_line(model,mm(a[0]),mm(a[1]),mm(b[0]),mm(b[1])) for a,b in zip(pts,pts[1:]+pts[:1])]
            connect_endpoints(model,pieces)
        else:
            sketch_circle(model,0,0,mm(d[0]))
        capsule(model)
        depth=d[1]
    else:
        sketch_circle(model,0,0,mm(d[0]))
        if kind=='ring':
            sketch_circle(model,0,0,mm(d[1]))
        if kind=='perforated':
            for row in range(-3,4):
                for col in range(-3,4):
                    x,y=col*8,row*8
                    if math.hypot(x,y)<29:
                        sketch_circle(model,mm(x),mm(y),mm(2.7))
        depth=d[-1]
    return depth


def primitive(session,name,item):
    model=session.new_part()
    with sketch(model,'Front Plane') as ref:
        model.SketchManager.AddToDB=True
        try:
            depth=draw_contour(model,item)
        finally:
            model.SketchManager.AddToDB=False
        fully_define_sketch(model)
    f=extrude_boss(model,ref,mm(depth),direction=False)
    if f is None:
        raise RuntimeError('extrude failed: '+name)
    f.Name=name+'_extrusion'
    if item.get('notch'):
        with sketch(model,'Front Plane') as cut:
            model.SketchManager.AddToDB=True
            sketch_rectangle(model,mm(-34),0,mm(12),mm(14))
            model.SketchManager.AddToDB=False
            fully_define_sketch(model)
        f=extrude_cut(model,cut,mm(depth),direction=True)
        if f is None: raise RuntimeError('finger notch '+name)
        f.Name='finger_and_strap_release'
    if item.get('half'):
        with sketch(model,'Front Plane') as cut:
            model.SketchManager.AddToDB=True
            sketch_rectangle(model,mm(60 if item.get('cut_positive') else -60),0,mm(120),mm(240))
            model.SketchManager.AddToDB=False
            fully_define_sketch(model)
        f=extrude_cut(model,cut,mm(depth),direction=True)
        if f is None: raise RuntimeError('section half '+name)
        f.Name='actual_geometry_half_cut'
    if not set_document_appearance(model,COLORS[item['color']]):
        raise RuntimeError('appearance '+name)
    model.ForceRebuild3(False)
    path=PARTS/('v3_'+name+'.SLDPRT')
    if not session.save(model,str(path)): raise RuntimeError('save '+name)
    session.close(model)
    model=session.open(str(path),silent=True)
    quality=inspect_model_sketches(model)
    bodies=list(get_com_member(model,'GetBodies2',0,False) or [])
    mass=collect_mass_properties(model)
    geometry=collect_geometry_measurements(model)
    appearance=verify_appearance(model,COLORS[item['color']])
    bbox=list(get_com_member(model,'GetPartBox',True))
    if quality['status']!='pass' or len(bodies)!=1 or geometry.get('errors') or not mass.get('volume_mm3'):
        raise RuntimeError('part review '+name+': '+str({'quality':quality,'bodies':len(bodies),'mass_errors':mass['errors']}))
    if abs(bbox[2])>1e-6 or abs(bbox[5]-mm(depth))>1e-6:
        raise RuntimeError('extrusion direction '+name)
    expected=expected_volume(item)
    if expected is not None and abs(mass['volume_mm3']-expected)>max(.001,expected*1e-6):
        raise RuntimeError('native geometry changed from design '+name+': '+str([mass['volume_mm3'],expected]))
    evidence={'part':name,'spec':item,'body_count':len(bodies),'sketch_quality':quality,'geometry':geometry,'bbox_m':bbox,'volume_mm3':mass['volume_mm3'],'expected_volume_mm3':expected,'fully_define_relation_mask':1014,'appearance':appearance,'volume_source':'SW IMassProperty.Volume after save/reopen; mass is not a material validation'}
    session.close(model)
    return path,evidence


def expected_volume(item):
    k,d=item['kind'],item['dims']
    if k in ('box','recthole','deck'):
        area=d[0]*d[1]
        if k=='deck': area-=(4-math.pi)*d[3]**2
        area-=sum(math.pi*h['r']**2 for h in item.get('holes',[]))
        area-=sum(h['w']*h['h'] for h in item.get('rect_holes',[]))
        v=area*d[2]
    elif k=='ring':
        v=math.pi*(d[0]**2-d[1]**2)*d[2]
        if item.get('notch') and not item.get('half'): return None
    elif k=='circle': v=math.pi*d[0]**2*d[1]
    elif k=='perforated':
        n=sum(math.hypot(row*8,col*8)<29 for row in range(-3,4) for col in range(-3,4))
        v=math.pi*(d[0]**2-n*2.7**2)*d[1]
    elif k=='card':
        if item['profile']=='birthday':
            pts=birthday_points()
            area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1])))/2
        else: area=math.pi*d[0]**2
        v=(area-(5*3+math.pi*1.5**2))*d[1]
    else: return None
    return v*.5 if item.get('half') else v


def layout(variant='compact',slot=False,cutaway=False,profile='birthday'):
    w,d=P[variant]['width'],P[variant]['depth']; c=w-172
    items=[]
    def add(part,x,y,dep,angle=0,label=None,flip=False,role='physical'):
        items.append({'part':part,'position_mm':[x,y,dep],'rotation_x_rad':angle,'flip_local_xy':flip,'label':label or part,'role':role})
    add(variant+'_floor_center',0,0,d/2,math.pi/2)
    if not cutaway:
        add('battery_bottom_hatch',-35,0,46.5,math.pi/2)
    for side in (-1,1):
        sx=side*(c/2+43); stem='L' if side<0 else 'R'
        add(variant+'_floor_side',sx,1.5,0,label=stem+'_floor')
        add(variant+'_side',side*(w/2-1.5),54,3,label=stem+'_outer_wall')
        add('divider',side*(c/2+1.5),54,3,label=stem+'_sealed_divider')
        add('baffle',sx,52,0,label=stem+'_speaker_baffle')
        add('rear_cell',sx,52,175,label=stem+'_sealed_rear')
        add('speaker_flange',sx,52,-3,label=stem+'_69mm_flange')
        add('speaker_front_rim',sx,52,-4,label=stem+'_74mm_outer_rim')
        add('speaker_cone',sx,52,-2,label=stem+'_front_cone')
        add('speaker_surround',sx,52,-2,label=stem+'_surround_seal_placeholder')
        add('speaker_neck',sx,52,0,label=stem+'_baffle_neck')
        add('speaker_back_envelope',sx,52,3,label=stem+'_rear_body')
        for j,dx in enumerate((-20,20)):
            add('speaker_terminal_envelope',sx+dx,32,35.4,label=stem+'_terminal_'+str(j))
        for j,(dx,dy) in enumerate(((-23.82,-23.82),(-23.82,23.82),(23.82,-23.82),(23.82,23.82))):
            add('speaker_fastener',sx+dx,52+dy,-3,label=stem+'_fastener_'+str(j))
        for j,dx in enumerate((-38,38)):
            add('ledge',sx+dx,99,3,label=stem+'_top_ledge_'+str(j))
        if not cutaway:
            add(variant+'_roof_side',sx,102.5,3,label=stem+'_sealed_roof')
            add('grille',sx,52,-11,label=stem+'_separate_grille')
    add(variant+'_rear_header',0,90.5,d-3)
    for side in (-1,1): add(variant+'_rear_jamb',side*(c/2-2),40,d-3,label='rear_jamb_'+str(side))
    if not cutaway:
        add(variant+'_rear_hatch',0,40,d-3)
        add(variant+'_central_front',0,52,-3)
        add('front_screen_reserve',18,63,-4,role='assumed_device')
        add(variant+'_lid',0,105,d/2,math.pi/2)
    else:
        add(variant+'_rear_strip',0,106.5,181,label='removed_panels_cutaway_rear_strip')
    add('usb_fixed_reference',0,90,d,role='assumed_device')
    for sx in (-1,1):
        for dep in (67,93): add('frame_post',sx*(c/2-4),40.5,dep,label='bearing_frame_'+str(sx)+'_'+str(dep))
    add(variant+'_bridge',0,78,85,math.pi/2)
    for part,y in [('bearing_holder',81),('bearing_626',84),('bearing_626',102),('thrust_seat',110),('thrust_F6_14M',113),('collar',118),('hub',121),('carrier',133),('record',135),('record_label',137),('shaft_6mm',65),('coupler_lower',52),('coupler_upper',64.5)]:
        add(part,-15,y,85,math.pi/2,label=part+'_'+str(y))
    add('motor_1596_body',-15,36.55,80)
    add('motor_3mm_shaft',-15,51.1,85,math.pi/2)
    add('motor_shelf',-15,20.5,78)
    for dx in (-9,9): add('motor_side',-15+dx,36.55,78,label='motor_side_'+str(dx))
    for dx in (-8.5,8.5): add('motor_leg',-15+dx,11,78,label='motor_leg_'+str(dx))
    for part,y in [('light_base',108),('light_inner_wall',110),('light_outer_wall',110),('led_install_band',110),('diffuser',125)]:
        add(part,-15,y,85,math.pi/2)
    add('battery_tray',-35,10.5,17)
    for dx in (-35,35): add('battery_side',-35+dx,22,17,label='battery_side_'+str(dx))
    add('battery_5035',-35,21.35,20,role='reference_device')
    add('power_reserve',43,22,20,role='assumed_device')
    add('mainboard_120_90',0,45,102,role='assumed_device')
    for x in (-56,56):
        for dep in (110,186): add('board_post',x,23,dep,label='board_post_'+str(x)+'_'+str(dep))
    for x in (-50,50): add('amp_DFR0954',x,56.55,123,label='amp_'+str(x),role='reference_device')
    add('sd_SD3947',32,55,160,role='reference_device')
    add('nfc_PN7160',55,97.75,140,role='reference_device')
    for x in (-w/2+20,w/2-20):
        for dep in (20,d-20): add('foot',x,-4,dep,math.pi/2,label='foot_'+str(x)+'_'+str(dep))
    cardx=c/2+43; carddep=150
    if slot:
        add('slot_floor',cardx,109.5,141.5,label='slot_pedestal_to_fixed_deck')
        add('slot_floor',cardx,112.5,141.5)
        add('slot_wall',cardx,121,144.9,label='slot_front_wall')
        add('slot_wall',cardx,121,152.1,label='slot_rear_wall')
        add('slot_antenna',cardx,136,155.2,role='assumed_device')
        add('slot_reader_cover',cardx,136,156.7)
        add('thick_'+profile,cardx,139,148.25,label='3p5mm_card_envelope')
    else:
        add('flat_base',cardx,108,carddep,math.pi/2)
        add('flat_rim',cardx,110,carddep,math.pi/2)
        add('flat_antenna',cardx,110,carddep,math.pi/2,role='assumed_device')
        add('flat_window',cardx,111.5,carddep,math.pi/2)
        add('thick_'+profile,cardx,113,carddep,math.pi/2,label='3p5mm_card_envelope',flip=True)
    return items


def section_layout(which):
    base=layout()
    if which=='shaft_section':
        wanted={'bearing_holder','bearing_626','thrust_seat','thrust_F6_14M','collar','hub','shaft_6mm','coupler_lower','coupler_upper','motor_1596_body','motor_3mm_shaft','carrier','record','light_base','light_inner_wall','light_outer_wall','led_install_band','diffuser'}
        selected=[dict(i) for i in base if i['part'] in wanted]
    else:
        is_slot=which=='slot_dock_section'
        base=layout(slot=is_slot,profile='round')
        wanted={'slot_floor','slot_wall','slot_antenna','slot_reader_cover','thick_round'} if is_slot else {'flat_base','flat_rim','flat_window','flat_antenna','thick_round'}
        selected=[dict(i) for i in base if i['part'] in wanted]
    for i in selected:
        half=i['part']+'_half'
        if which=='flat_dock_section' and i['part']=='thick_round': half='thick_round_flat_half'
        if half in SPECS: i['part']=half
    return selected


def set_fixed(asm,component,fixed):
    asm.ClearSelection2(True)
    if not component.Select4(False,create_empty_dispatch_variant(),False): raise RuntimeError('select component')
    get_com_member(asm,'FixComponent' if fixed else 'UnfixComponent')
    asm.ClearSelection2(True)
    if bool(get_com_member(component,'IsFixed'))!=fixed: raise RuntimeError('fix readback')


def close_task_documents(session):
    owned=[]
    for doc in list(get_com_member(session.sw,'GetDocuments') or []):
        path=str(get_com_member(doc,'GetPathName') or '')
        if path and Path(path).resolve().is_relative_to(ROOT):
            if get_com_member(doc,'GetSaveFlag'):
                if not session.save(doc,path): raise RuntimeError('owned document save before close')
            owned.append((get_com_member(doc,'GetType'),path,get_com_member(doc,'GetTitle')))
    for kind,path,title in sorted(owned,key=lambda x:x[0]!=2):
        if session.sw.GetOpenDocumentByName(path) is not None: session.sw.CloseDoc(title)


def make_assembly(session,paths,name,items):
    path=ROOT/('record-companion_v3_'+name+'.SLDASM')
    asm=session.new_assembly()
    mu=get_com_member(session.sw,'GetMathUtility'); mu._FlagAsMethod('CreateTransform')
    placements=[]
    for index,item in enumerate(items):
        comp=add_component(asm,str(paths[item['part']]),sw=session.sw)
        if comp is None: raise RuntimeError('component '+item['label'])
        if get_com_member(comp,'IsFixed'): set_fixed(asm,comp,False)
        x,y,dep=[mm(v) for v in item['position_mm']]
        c,s=math.cos(item['rotation_x_rad']),math.sin(item['rotation_x_rad'])
        flip=-1 if item['flip_local_xy'] else 1
        packed=(-flip,0.,0.,0.,flip*c,flip*s,0.,s,-c,x,y,-dep,1.,0.,0.,0.)
        comp.Transform2=mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY|pythoncom.VT_R8,packed))
        comp.Name2=f'P{index+1:03d}_'+item['label']
        set_fixed(asm,comp,True)
        placements.append({**item,'transform':list(comp.Transform2.ArrayData),'file':paths[item['part']].name})
    asm.ForceRebuild3(False); asm.ViewZoomtofit2()
    if not session.save(asm,str(path)): raise RuntimeError('assembly save '+name)
    session.close(asm); close_task_documents(session)
    reopened=session.open(str(path),silent=True)
    comps=list(get_com_member(reopened,'GetComponents',True) or [])
    if len(comps)!=len(items) or not all(get_com_member(c,'IsFixed') for c in comps): raise RuntimeError('assembly count/fixed '+name)
    # Validate every saved transform and referenced part, independent of COM enumeration order.
    unmatched=list(comps)
    for expected in placements:
        candidates=[c for c in unmatched if Path(str(get_com_member(c,'GetPathName'))).name==expected['file']]
        if not candidates: raise RuntimeError('reference missing '+expected['label'])
        comp=min(candidates,key=lambda c:sum(abs(float(a)-float(b)) for a,b in zip(c.Transform2.ArrayData,expected['transform'])))
        unmatched.remove(comp)
        if max(abs(float(a)-float(b)) for a,b in zip(comp.Transform2.ArrayData,expected['transform']))>1e-7: raise RuntimeError('saved transform '+expected['label'])
    report,report_path=run_review(reopened,EVIDENCE,basename=name,views=('isometric','front','top','right'),expected_outputs=[path])
    result={'assembly':path.name,'component_count':len(comps),'placements':placements,'checks':report['checks'],'interference':report['interference'],'review_status':report.get('evaluation',{}).get('status'),'report':str(Path(report_path).relative_to(ROOT))}
    (EVIDENCE/(name+'_placements.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    session.close(reopened); close_task_documents(session)
    if not report['checks']['previews_not_blank'] or not report['checks']['feature_errors_absent'] or report['interference'].get('interference_count')!=0:
        raise RuntimeError('assembly review '+name+': '+str(report['interference'].get('interference_count')))
    return {k:v for k,v in result.items() if k!='placements'}


def main():
    for folder in (PARTS,EVIDENCE): folder.mkdir(parents=True,exist_ok=True)
    session=SolidWorksSession(version=2026,wait_seconds=45,visible=True,max_documents=180)
    close_task_documents(session)
    original=[{'path':str(get_com_member(doc,'GetPathName') or ''),'title':str(get_com_member(doc,'GetTitle')),'dirty':bool(get_com_member(doc,'GetSaveFlag'))} for doc in list(get_com_member(session.sw,'GetDocuments') or [])]
    snapshot=EVIDENCE/'original_documents.json'
    if not snapshot.exists(): snapshot.write_text(json.dumps(original,ensure_ascii=False,indent=2),encoding='utf-8')
    session.max_documents=len(original)+len(SPECS)+20
    cache_path=EVIDENCE/'parts.json'
    cache=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else []
    cached={i['part']:i for i in cache}
    reuse='--reuse-parts' in sys.argv
    refresh=set(next((a.split('=',1)[1] for a in sys.argv if a.startswith('--refresh=')), '').split(','))
    only=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--only=')),None)
    paths={}; evidence=[]
    with (EVIDENCE/'build.log').open('a',encoding='utf-8') as log:
        for index,(name,item) in enumerate(SPECS.items()):
            path=PARTS/('v3_'+name+'.SLDPRT')
            expected=expected_volume(item)
            cache_geometry_ok=name in cached and (expected is None or abs(cached[name]['volume_mm3']-expected)<=max(.001,expected*1e-6))
            if reuse and name not in refresh and cache_geometry_ok and cached[name]['spec']==item and path.exists():
                info=cached[name]
            else:
                with redirect_stdout(log): path,info=primitive(session,name,item)
                log.flush()
                print(f'PART {index+1}/{len(SPECS)} {name}',flush=True)
            paths[name]=path; evidence.append(info)
            cache_path.write_text(json.dumps(evidence+[v for k,v in cached.items() if k not in paths],ensure_ascii=False,indent=2),encoding='utf-8')
        if '--parts-only' in sys.argv: return
        variants={
            'baseline_flat_complete':layout('baseline',profile='round'),
            'compact_flat_complete':layout('compact',profile='birthday'),
            'compact_slot_complete':layout('compact',slot=True,profile='birthday'),
            'compact_flat_cutaway':layout('compact',cutaway=True,profile='birthday'),
            'compact_slot_cutaway':layout('compact',slot=True,cutaway=True,profile='birthday'),
            'shaft_section':section_layout('shaft_section'),
            'flat_dock_section':section_layout('flat_dock_section'),
            'slot_dock_section':section_layout('slot_dock_section'),
        }
        summaries={}
        out=EVIDENCE/'assemblies.json'
        if out.exists(): summaries=json.loads(out.read_text(encoding='utf-8'))
        for name,items in variants.items():
            if only and name!=only: continue
            print('ASSEMBLY '+name+' '+str(len(items))+' components',flush=True)
            session.sw.DocumentVisible(False,1)
            try:
                with redirect_stdout(log): summaries[name]=make_assembly(session,paths,name,items)
            finally:
                session.sw.DocumentVisible(True,1)
            out.write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding='utf-8')
            log.flush(); print('PASS '+name,flush=True)
    print('V3 CAD build complete.',flush=True)


if __name__=='__main__': main()

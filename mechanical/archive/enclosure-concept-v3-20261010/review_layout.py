"""Compute traceable layout screening from saved SW evidence; no functional claims."""
from pathlib import Path
import itertools
import json
import math

ROOT=Path(__file__).resolve().parent


def bbox_world(item,part):
    b=part['bbox_m']; t=item['transform']; pts=[]
    for x,y,z in itertools.product((b[0],b[3]),(b[1],b[4]),(b[2],b[5])):
        pts.append([1000*(t[0]*x+t[3]*y+t[6]*z+t[9]),1000*(t[1]*x+t[4]*y+t[7]*z+t[10]),-1000*(t[2]*x+t[5]*y+t[8]*z+t[11])])
    return [[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]


def overlap(a,b):
    return all(min(a[i][1],b[i][1])-max(a[i][0],b[i][0])>0.001 for i in range(3))


def main():
    p=json.loads((ROOT/'parameters.json').read_text(encoding='utf-8'))
    parts={i['part']:i for i in json.loads((ROOT/'evidence/parts.json').read_text(encoding='utf-8'))}
    volume=lambda n:parts[n]['volume_mm3']
    gross=math.prod(p['shared']['air_chamber'])
    terms=[{'name':'speaker_back_envelope','quantity':1,'volume_mm3_each':volume('speaker_back_envelope'),'fraction_inside_air':1},
           {'name':'speaker_terminal_envelope','quantity':2,'volume_mm3_each':volume('speaker_terminal_envelope'),'fraction_inside_air':1},
           {'name':'ledge','quantity':2,'volume_mm3_each':volume('ledge'),'fraction_inside_air':1},
           {'name':'speaker_fastener','quantity':4,'volume_mm3_each':volume('speaker_fastener'),'fraction_inside_air':2/8,'clip_note':'原生8mm长钉位于depth -3..5；原始空气depth 3..175，恒截面2mm在空气内。'}]
    deducted=sum(t['quantity']*t['volume_mm3_each']*t['fraction_inside_air'] for t in terms)
    acoustic={'air_size_mm':p['shared']['air_chamber'],'gross_volume_l_each':gross/1e6,'deductions':terms,'modeled_displacement_l_each':deducted/1e6,'remaining_after_modeled_displacement_l_each':(gross-deducted)/1e6,'actual_net_volume_l_each':None,
              'unknown_displacement':['真实驱动单元与圆柱占位的排量差','线束、护套、密封、接缝、最终紧固及额外支架'],
              'target_formula':'Vfinal = Vremaining - Dunknown; fill_to_target = Vremaining - Dunknown - Vtarget (must be nonnegative)',
              'boundary':'BRep排量来自每个零件保存重开后的IMassProperty.Volume；原始空气是壁内面限定的长方体。吸声棉不按实体填块扣减。模型的简化振膜/悬边只表达封闭通路，不证明实物密封。'}
    candidates={}; maintenance={}; sweeps={}
    for variant in ('baseline','compact'):
        w,d,h=(p[variant][k] for k in ('width','depth','height')); c=w-172; cardx=c/2+43
        candidates[variant]={'shell_mm':[w,d,h],'shell_box_l':w*d*h/1e6,'central_width_mm':c,'mainboard_mm':[120,4,90],'each_audio_air_mm':p['shared']['air_chamber'],'board_to_rear_inner_wall_mm':d-3-192}
        for mode in ('flat','slot'):
            anchor=[cardx,116.5,168] if mode=='flat' else [cardx,157,150]
            planar=math.hypot(anchor[0]+15,anchor[2]-85)
            r=p['shared']['sweep_radius_conservative']
            sweeps[variant+'_'+mode]={'anchor_x_height_depth_mm':anchor,'sweep_radius_mm':r,'disc_and_fixed_light_outer_radius_mm':78,'minimum_planar_clearance_mm':planar-r-78,'status':'clear_in_conservative_planar_screen' if planar-r-78>0 else 'needs_relayout','RF_status':'NOT_TESTED','boundary':'70mm长软带+扣具，以及15mm宽/6mm厚扣具形成70.47mm半径保守球。仅保证此理想包络未碰半径78的盘/灯圆柱；不等于RF安全距或真实运动通过。',
                                          '200mm_dependency':{'record_radius_mm':100,'assumed_light_frame_radius_mm':103,'clearance_mm':planar-r-103,'status':'reposition_dock_or_constrain_strap_required','note':'仅依赖筛查；200mm盘、光框103半径及同一布局不是已建装配。'}}
        if variant!='compact': continue
        data=json.loads((ROOT/'evidence/compact_flat_complete_placements.json').read_text(encoding='utf-8'))
        items=data['placements']
        envelopes={
            'mainboard_to_rear':{'bbox_mm':[[-60,60],[43,61],[102,d+100]],'exclude':{'mainboard_120_90','amp_DFR0954','sd_SD3947','compact_rear_hatch'},'operation':'先拔连接线、卸中央后盖及固定；含SD/功放高度的假设板组向后抽。连接器与工具空间尚待真实输入。'},
            'battery_tray_down':{'bbox_mm':[[-71.5,1.5],[-90,32],[17,78]],'exclude':{'battery_5035','battery_tray','battery_side','battery_bottom_hatch','compact_floor_center'},'operation':'机身抬起至少90mm；先拔电池线、卸底盖及托架固定；整组向下拆出。底框AABB覆盖开口，所以由原生76x63矩形孔与73x61托架尺寸另核。'},
            'rear_hatch_straight_out':{'bbox_mm':[[-c/2+4,c/2-4],[4,76],[d-3,d+30]],'exclude':{'compact_rear_hatch'},'operation':'下部中央维护盖向后退出30mm；上部固定Type-C不随盖移动。'},
            'usb_plug_and_bend':{'bbox_mm':[[-8,8],[85,97],[d+3,d+75]],'exclude':set(),'operation':'16x12插件截面、直插35mm及后方总75mm为维护占位假设；实际接头/弯线到手后重核。'},
        }
        for name,e in envelopes.items():
            hits=[]
            for item in items:
                if item['part'] in e['exclude']: continue
                if overlap(e['bbox_mm'],bbox_world(item,parts[item['part']])): hits.append(item['label'])
            maintenance[name]={'bbox_x_height_depth_mm':e['bbox_mm'],'operation':e['operation'],'excluded_moving_or_removed_parts':sorted(e['exclude']),'AABB_obstacle_candidates':hits,'status':'clear_in_layout_screen' if not hits else 'needs_geometry_review','actual_disassembly':'NOT_TESTED'}
    for key,value in sweeps.items():
        value['card_pose_assumption']='采用已保存固定装配的居中卡姿态；未覆盖卡在宽导向内平移、倾斜及卡座紧固变化。需在最终导向与真实取放中重核。'
    reduction=1-candidates['compact']['shell_box_l']/candidates['baseline']['shell_box_l']
    report={'status':'CAD_layout_screen_only','acoustic':acoustic,'candidates':candidates,'compact_shell_box_reduction_percent':reduction*100,'maintenance':maintenance,'card_and_clasp_sweeps':sweeps,
            'card_distance_chain':{'formula':'D=d_card+d_seat+g','d_card_mm':None,'flat_window_mm':1.5,'slot_wall_mm':3,'slot_card_face_to_wall_mm':.35,'antenna_placeholder_thickness_mm':1.5,'RF_status':'NOT_TESTED'},
            'static_clearances_mm':{'carrier_to_diffuser':6,'record_to_diffuser':8,'thick_card_to_slot_total':.7,'thin_window_to_slot_total':1.9,'bearing_outer_radial_candidate':.1,'shaft_to_bearing_nominal_radial':0,'note':'目录6mm轴承孔与6mm轴按名义相接；实际轴公差、轴承配合和座配合未冻结。'},
            'motion_stack':{'shaft_mm':[6,75],'bearing_centers_height_mm':[87,105],'motor_body_height_mm':[22,51.1],'motor_shaft_height_mm':[51.1,61.1],'coupler_height_mm':[52,77],'independent_shaft_height_mm':[65,140],'carrier_height_mm':[133,135],'record_height_mm':[135,137],'diffuser_height_mm':[125,127],'changes':'70mm轴增至75mm对照；承载盘4mm旧占位改2mm片材候选；金属承座/防脱/紧固细节尚未冻结。'},
            'test_limits':['没有实物声音、NFC、机械运动、受力、温升及拆装证据','固定装配零干涉只覆盖已建实体','主板/电源/天线/线缆/工具占位仍需准确输入','带原壳的声音对照路线不是本版密闭腔里的第二个封装']}
    (ROOT/'evidence/layout-screening.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'gross_l_each':gross/1e6,'modeled_remaining_l_each':(gross-deducted)/1e6,'compact_reduction_percent':reduction*100,'maintenance':{k:v['status'] for k,v in maintenance.items()},'sweep_minimum_mm':min(v['minimum_planar_clearance_mm'] for v in sweeps.values())},ensure_ascii=False))


if __name__=='__main__': main()

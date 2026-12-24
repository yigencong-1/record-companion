from pathlib import Path
from dataclasses import asdict
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[2]
SKILL = WORKSPACE / '.agents/skills/solidworks-automation'

PARAMETERS = {
    'status': 'candidate_layout_not_manufacturing_release',
    'units': 'mm',
    'baseline': {'width': 356, 'depth': 210, 'height': 108},
    'compact': {'width': 336, 'depth': 202, 'height': 108},
    'shared': {
        'wall': 3, 'air_chamber': [80, 98, 172],
        'mainboard_placeholder': [120, 4, 90],
        'battery_5035_reference': [66.6, 18.7, 55.3],
        'record_diameter': 146, 'record_thickness': 2,
        'carrier_diameter': 128, 'carrier_thickness': 2,
        'shaft_diameter': 6, 'shaft_length_candidate': 75,
        'shaft_axis_x': -15, 'shaft_axis_depth': 85,
        'bearings': '626ZZ x2: 6/19/6, center spacing 18',
        'thrust_bearing': 'F6-14M: 6/14/5',
        'motor_1596_body': [12, 29.1, 10], 'motor_shaft': [3, 10],
        'coupler_placeholder_length': 25,
        'light_install_height': 14, 'diffuser_radii': [64, 75],
        'diffuser_thickness': 2, 'carrier_to_diffuser_static_gap': 6,
        'thick_card_nominal': [2.92, 3.06], 'thick_card_envelope': 3.5,
        'thick_card_base_layers': [.5,.13,1.5,.13,.5],
        'thick_card_inner_gap_nominal': 1.76, 'thick_card_payload_max_nominal': 1.56,
        'thin_window_nominal': [1.92, 2.06], 'thin_window_envelope': 2.3,
        'card_max_width_height': [50, 50], 'card_internal_slot': [8, 3, 18],
        'dock_slot_candidate': 4.2, 'slot_total_clearance_to_envelope': 0.7,
        'flat_dock_outer_diameter': 70, 'flat_reader_window_diameter': 66,
        'battery_bottom_service_opening': [76,63],
        'soft_strap_width': 4, 'soft_strap_thickness': [0.4, 0.6],
        'free_strap_plus_clasp_length': 70,
        'sweep_radius_conservative': (70**2 + 7.5**2 + 3**2)**0.5,
        'nfc_module_reference': [26.937, 5.5, 20.066],
        'antenna_placeholder': [50, 40, 1.5],
    },
    'sources': {
        'charms': 'features/charms/README.md (2026-10-10)',
        'audio': 'features/audio/README.md: PLS-P830985 third-party mechanical drawing',
        'motion': 'features/lighting-motion/README.md: P1 and motor #1596',
        'power': 'features/power/README.md: #5035 and UPS HAT(D) board area',
        'nfc': 'features/records/README.md: PN7160 MINI V1',
        'birthday_profile': 'assets/concepts/charm-card-birthday.svg: union of two ellipses, scaled to 50x50',
    },
    'assumptions': [
        '机身尺寸仅作两候选对照；音质优先，未冻结成品。',
        '音腔净剩余体积只扣已建模 BRep；真实单元排量、密封及线束仍未知。',
        '120x90 主板、56x85x20 电源区、天线厚1.5及维护工具尺寸均为假设。',
        '沿用146盘径；承载盘改2mm片材对照，轴由70增至75mm以衔接本版轴向堆叠。',
        '电机只传扭；轴承及止推表达承力关系，未冻结锁环、金属座、联轴及紧固。',
        '3.5卡厚和4.2槽宽不是实测厚度或制造公差；薄读窗不是完整薄卡。',
        '生日轮廓是SVG外包络离散近似，未冻结加工轮廓。',
        '固定组件仅用于静态布局；本轮不模拟运动、声音、RF、温升或真实拆装。',
        '完整带壳声音路线保留原壳与通路；尺寸归属未核，不拿它塞入本版密闭音腔。',
    ],
}


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / 'parameters.json').write_text(json.dumps(PARAMETERS, ensure_ascii=False, indent=2), encoding='utf-8')
    plan = {
        'plan_version': 1, 'source_brief': '06结构与SW模型完善：复用Python COM，保留V1/V2；生成V3基准/紧凑、平放/插槽、完整/剖开和关键截面，纠正挂件厚度，并联合审阅音腔、轴支撑、柔光和维护。',
        'part_family': 'assembly', 'parameters': PARAMETERS,
        'features': [
            {'name': n, 'type': t, 'params': {}, 'required': True}
            for n, t in [('独立声学腔', 'extruded_contours'), ('圆/生日卡内部挂孔', 'through_slot'), ('直轴支撑与固定灯环', 'annular_extrusions'), ('可拆维护与两卡座', 'fixed_assembly'), ('关键轴向与卡座截面', 'cut_extrusion')]
        ],
        'operation_sequence': ['new_part', 'base_plate', 'through_holes', 'save_export_review'],
        'assumptions': PARAMETERS['assumptions'],
        'risk_register': [
            {'risk': '未知完整安装包络', 'mitigation': '明确占位来源，保留维护包络，真实输入到手后重核。'},
            {'risk': '将静态零干涉当功能通过', 'mitigation': 'CAD、包络筛查及实物未验证分别报告。'},
        ],
        'review_plan': {
            'expected_outputs': ['SLDPRT', 'SLDASM', 'actual_SW_previews', 'BRep_volume_evidence', 'layout_envelope_checks'],
            'views': ['isometric', 'front', 'top', 'right', 'shaft_section', 'flat_dock_section', 'slot_dock_section'],
            'checks': ['save_reopen', 'fully_defined_without_fix', 'single_body', 'component_references_transforms_fixed', 'interference', 'same_audio_and_mainboard_in_two_candidates', 'preview_visual_review'],
        },
    }
    schema_path = SKILL / 'subskills/solidworks-vibecad/schemas/design_plan.schema.json'
    import jsonschema
    jsonschema.validate(plan, json.loads(schema_path.read_text(encoding='utf-8')))
    (ROOT / 'design_plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    p = SKILL / 'apps/desktop/cad_workbench/engineering_orchestrator.py'
    spec = importlib.util.spec_from_file_location('enclosure_v3_orchestrator', p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    dag = asdict(mod.build_engineering_plan(plan['source_brief']))
    dag['task_scope'] = {'execute': ['requirements', 'part-modeling', 'holes-fillet-chamfer', 'assembly', 'review'], 'excluded': ['manufacturing_drawing', 'motion_simulation'], 'note': '通用DAG仅为路由资料；本任务授权候选布局实施，不增设总体审批或制造阶段。'}
    (ROOT / 'engineering_plan.json').write_text(json.dumps(dag, ensure_ascii=False, indent=2), encoding='utf-8')
    print('V3 parameters, schema-valid plan and scoped engineering DAG saved.')


if __name__ == '__main__':
    main()

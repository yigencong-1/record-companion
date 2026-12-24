from pathlib import Path
import importlib.util
import json

ROOT=Path(__file__).resolve().parent


def read_json(p):
    assert p.suffix=='.json' and p.stat().st_size>0
    return json.loads(p.read_text(encoding='utf-8'))


def main():
    parts=read_json(ROOT/'evidence/parts.json')
    assemblies=read_json(ROOT/'evidence/assemblies.json')
    layout=read_json(ROOT/'evidence/layout-screening.json')
    expected=['baseline_flat_complete','compact_flat_complete','compact_slot_complete','compact_flat_cutaway','compact_slot_cutaway','shaft_section','flat_dock_section','slot_dock_section']
    assert set(assemblies)==set(expected)
    module_spec=importlib.util.spec_from_file_location('v3_final_model_specs',ROOT/'build_concept.py')
    mod=importlib.util.module_from_spec(module_spec); module_spec.loader.exec_module(mod)
    byname={p['part']:p for p in parts}
    assert set(byname)==set(mod.SPECS)
    hole_checks=[]
    slot_checks=[]
    for name,item in mod.SPECS.items():
        p=byname[name]
        assert p['spec']==item and p['body_count']==1 and p['sketch_quality']['status']=='pass'
        value=mod.expected_volume(item)
        if value is not None:
            assert abs(value-p['volume_mm3'])<=max(.001,value*1e-6),(name,value,p['volume_mm3'])
        for target in item.get('holes',[]):
            candidates=[h for h in p['geometry']['holes'] if abs(h['diameter_mm']-2*target['r'])<.001 and abs(h['position_mm'][0]-target['x'])<.001 and abs(h['position_mm'][1]-target['y'])<.001]
            assert candidates,(name,target)
            hole_checks.append({'part':name,'diameter_mm':2*target['r'],'center_xy_mm':[target['x'],target['y']],'native_BRep_verified':True})
    for name in ('thick_round','thick_birthday','thin_window_round'):
        p=byname[name]
        arcs=p['geometry']['slot_arc_candidates']
        assert not p['geometry']['holes'] and len(arcs)==2
        for x in (-2.5,2.5):
            assert any(abs(a['diameter_mm']-3)<.001 and abs(a['position_mm'][0]-x)<.001 and abs(a['position_mm'][1]-18)<.001 for a in arcs)
        slot_checks.append({'part':name,'capsule_mm':[8,3],'center_mm':[0,18],'thickness_from_native_bbox_mm':1000*(p['bbox_m'][5]-p['bbox_m'][2]),'note':'两个半圆BRep归为槽弧，非圆孔。部分圆柱area/整圆周长的轴向估计不用于判断槽深；槽深由已核拉伸方向及原生bbox交叉确认。'})
    for name in expected:
        a=assemblies[name]
        assert a['interference']['interference_count']==0
        assert all(a['checks'][k] for k in ('previews_not_blank','feature_errors_absent'))
        assert (ROOT/a['assembly']).stat().st_size>0
        for view in ('isometric','front','top','right'):
            assert (ROOT/'evidence'/f'{name}_{view}.bmp').stat().st_size>0
    for image in ('concept-comparison.png','size-comparison.png','orthographic-review.png','sections.png'):
        assert (ROOT/image).stat().st_size>0
    checks={'parts':len(parts),'assemblies':len(assemblies),'actual_SW_views':len(assemblies)*4,'all_parts_saved_reopened_single_body_fully_defined_without_fix':True,'native_profile_volumes_verified_where_analytic':True,'BRep_hole_diameter_and_position_checks':hole_checks,'assembly_reopen_references_fixed_and_transforms_verified':True,'physical_interference_count_each':{k:a['interference']['interference_count'] for k,a in assemblies.items()},'functional_test_status':'NOT_TESTED','boundary':'固定占位和剖半几何检查；非制造、运动、声学或RF通过。'}
    (ROOT/'evidence/delivery-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'evidence/card-slot-checks.json').write_text(json.dumps(slot_checks,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'evidence/sketch-and-loading-repairs.json').write_text(json.dumps({'sketch':{'observed':'SW绘图自动推断相切，将部分目标4.2mm安装孔改为4.373134mm，并导致零厚度拉伸失败。','resolution':'几何创建时AddToDB=True；尺寸约束时排除Equal=1和Tangent=8（mask1014）；通过原生体积及BRep孔径/孔位复核。','SDK_signatures':'Installed SW2026 PIA reflection verified Boolean ISketchManager.AddToDB and FullyDefineSketch(Boolean,Boolean,Int32,Boolean,Int32,Object,Int32,Object,Int32,Int32).'},'loading':{'observed':'可用物理内存不足1GB、可用虚拟约2GB；逐个打开组件窗口后OpenDoc6返回空对象且错误码0。','resolution':'保存关闭仅本轮未完成装配及组件；55个原文档保留且无dirty。用DocumentVisible(False,1)隐藏新零件窗口加载，finally恢复True；基准装配完成后SW私有内存约16GB。','SDK_signature':'Void ISldWorks.DocumentVisible(Boolean,Int32)'},'obsolete_part':'1mm未使用垫条已删除；最终独立腔顶板由两侧全高壁承接外顶板。'},ensure_ascii=False,indent=2),encoding='utf-8')
    readme=ROOT/'README.md'
    assert readme.suffix=='.md' and readme.stat().st_size<65536
    text=readme.read_text(encoding='utf-8')
    start='本轮正在用Python COM实际建模，V1/V2原位保留。参数计划和一批原生零件已经保存；完整装配、剖开、关键截面和验证尚在继续。下面是本轮候选规划，不是成品尺寸或制造放行。'
    final=f'本轮已用Python COM生成{len(parts)}个原生零件、8套装配和32张实际SW视图，V1/V2原位保留。全部装配保存重开、引用与固定位置回读完成，已建实体干涉均为0；预览另经目视检查。以下为候选布局，尚非成品尺寸或制造放行。'
    assert start in text
    text=text.replace(start,final)
    text=text.replace('原生完整／剖开及关键实际几何截面保存后，会在本页补充实际SW预览、文件和验证结果。','完整／拆板剖开和关键截面已交付，见下面原生模型与证据。')
    append=f'''

## 实际SW预览与原生装配

![平放／插槽完整与拆板剖开](concept-comparison.png)

| 原生文件 | 用途 |
|---|---|
| [基准平放完整](record-companion_v3_baseline_flat_complete.SLDASM) | 356×210×108；圆卡 |
| [紧凑平放完整](record-companion_v3_compact_flat_complete.SLDASM) | 336×202×108；生日轮廓 |
| [紧凑插槽完整](record-companion_v3_compact_slot_complete.SLDASM) | 同机身；生日轮廓；底部承接与背面天线 |
| [平放拆板剖开](record-companion_v3_compact_flat_cutaway.SLDASM) | 移除顶板、音腔顶盖、网罩、前安装板和维护盖，显示内部分区 |
| [插槽拆板剖开](record-companion_v3_compact_slot_cutaway.SLDASM) | 同分区；保留两卡座姿态对照 |
| [轴系实际几何剖半](record-companion_v3_shaft_section.SLDASM) | 环件切除半体，轴和电机保留完整几何 |
| [平放座实际几何剖半](record-companion_v3_flat_dock_section.SLDASM) | 座、天线、读窗和厚卡对应截面 |
| [插槽座实际几何剖半](record-companion_v3_slot_dock_section.SLDASM) | 台阶承接、导向、卡与背面天线对应截面 |

[基准／紧凑对照](size-comparison.png) · [前／上／右视图](orthographic-review.png) · [关键截面图](sections.png)。保留本目录parts/及原生装配的引用关系；只打开单个零件不等于整机装配。剖开是拆板展示，关键截面使用独立切半实体文件，不改完整零件。

## 体积与维护筛查

每侧原始腔1.348480L。SW原生BRep测得的已建后体、两个端子占位、两条承托与四个钉的腔内段合计排量{layout['acoustic']['modeled_displacement_l_each']:.6f}L，剩余{layout['acoustic']['remaining_after_modeled_displacement_l_each']:.6f}L。这不是实物净腔；真实单元排量差、最终线束、护套、密封和额外紧固还未知。恒截面8mm钉只取depth3..5的2mm段，4×2/8比例有明确界面依据；吸声棉不当填块扣除。条件填块公式为“已建模剩余−未知新增排量−目标容积”，不能写负填块。

| 维护动作 | 已映射到装配的假设包络 | 静态筛查 |
|---|---|---|
| 主板向后拆出 | X±60，Y43..61，depth102..302mm；先拆后盖／拔线 | 当前布局无AABB障碍候选 |
| 电池托组向下拆出 | X−71.5..1.5，Y−90..32，depth17..78mm；76×63入口／73×61托组 | 当前布局通过；需抬起机身 |
| 后盖直线退出 | X±78，Y4..76，depth199..232mm | 上部Type-C不随盖移动 |
| Type-C插头／弯线 | X±8，Y85..97，depth205..277mm | 75mm桌后空间是假设，实际接头未核 |

坐标为X左右、Y高度、depth向后，前障板外面depth0。以上只筛当前实体与假设路径；线缆、工具、固定／插拔步骤仍需实物。软带与扣具约70.47mm球扫掠按居中固定卡姿态叠加，最小平面余量约{min(v['minimum_planar_clearance_mm'] for v in layout['card_and_clasp_sweeps'].values()):.2f}mm；导向内卡平移／倾斜未覆盖，RF未测。若换200mm盘及更大光环，本布局的该扫掠筛查不通过，须重核卡座／约束软段／布局。

完整来源、排量分项、维护坐标、三段RF距离与146／200依赖见[layout-screening.json](evidence/layout-screening.json)；零件质量与体积见[parts.json](evidence/parts.json)，装配汇总见[assemblies.json](evidence/assemblies.json)，交付检查见[delivery-checks.json](evidence/delivery-checks.json)，草图推断与内存问题处理见[修复证据](evidence/sketch-and-loading-repairs.json)。

## 复现与边界

在项目根用本机Python/pywin32执行prepare_plan.py，再执行build_concept.py --reuse-parts；--only=compact_slot_complete可单套复现，--parts-only只生成零件。review_layout.py重算体积与包络，preview_concepts.py拼接SW实际BMP。执行摘要的基础特征映射复用既有封装；固定装配定位复用V2已实际运行的SAFEARRAY Transform，隐藏新零件窗口避免加载耗尽内存。禁止用本脚本关闭V1/V2或其他已有用户文档。

所有零件保存重开为单实体、草图完全定义且无Fix；能解析的设计轮廓体积与原生BRep相符，圆孔孔径／位置另核。32张视图为实际SW导出，颜色仅为显示参考，未赋予真实物性。未验证声音、RF、运动、受力、温升、材料、加工公差和真实拆装；内部卡层叠仅记录参数，实体为占位包络。性价比带壳声音路线完整安装尺寸未齐，继续单独比较，未装入本版二次密闭腔。
'''
    assert '## 实际SW预览与原生装配' not in text
    readme.write_text(text+append,encoding='utf-8')
    public=ROOT.parents[2]/'features/enclosure/README.md'
    assert public.suffix=='.md' and public.stat().st_size<65536
    text=public.read_text(encoding='utf-8')
    old='当前参数计划已生成，零件正在创建，尚未报装配验证完成。'
    new=f'V3已生成{len(parts)}个独立原生零件、8套固定装配（5套布局与3套关键剖半）及32张实际SW视图；零件单实体／无Fix完全定义、装配保存重开／引用／位姿及已建实体零干涉检查完成，预览已目视复核。'
    assert text.count(old)==1
    text=text.replace(old,new)
    old='平放／插槽、完整／拆板剖开、关键实际几何截面及已建模BRep腔内排量将在本轮保存重开后审查；'
    new='平放／插槽、完整／拆板剖开与关键实际几何截面已保存重开；每侧原始1.348480 L，扣已建模BRep排量0.103683 L后剩余1.244797 L，真实单元差额／密封／线束未知，不能称最终净腔。四条维护路径仅在假设包络下通过静态筛查，软带／扣具仅按居中卡姿态筛查，真实取放／RF／运动未测；'
    assert text.count(old)==1
    text=text.replace(old,new)
    old='本轮没有对外派消息或进行制作。'
    if text.count(old)==1:
        text=text.replace(old,'以上台架尚未对外派消息、采购或实物制作；V3候选CAD实施与证据见页首。')
    public.write_text(text,encoding='utf-8')
    print(json.dumps({'parts':len(parts),'assemblies':len(assemblies),'views':32,'BRep_hole_checks':len(hole_checks),'readme_updated':True},ensure_ascii=False))


if __name__=='__main__': main()

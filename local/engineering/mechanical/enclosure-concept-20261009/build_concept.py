from pathlib import Path
from contextlib import redirect_stdout
import json
import math
import sys
import pythoncom
from win32com.client import VARIANT

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[3]
SKILL = WORKSPACE / ".agents/skills/solidworks-automation/scripts"
sys.path.insert(0, str(SKILL))
sys.stdout.reconfigure(encoding="utf-8")

from sw_session import SolidWorksSession
from sw_connect import create_empty_dispatch_variant, get_com_member, mm
from sw_part import sketch, sketch_rectangle, sketch_circle, extrude_boss, extrude_cut
from sw_assembly import add_component, build_transform_data_x
from sw_appearance import set_document_appearance, verify_appearance
from sw_sketch_quality import fully_define_sketch, inspect_model_sketches
from sw_review import collect_geometry_measurements, run_review

PARTS = ROOT / "parts"
EVIDENCE = ROOT / "evidence"
for folder in (PARTS, EVIDENCE):
    folder.mkdir(parents=True, exist_ok=True)

COLORS = {
    "shell": "#D8DEDB", "wall": "#ADC7B4", "speaker": "#303637",
    "black": "#202424", "gold": "#DAB76E", "board": "#299568",
    "battery": "#4A8FC0", "metal": "#9DA7A9", "screen": "#D8E7D4",
    "reserve": "#DEA96E", "grille": "#697475",
}

specs = {
    "floor": ("box", [320, 3, 170], "shell"),
    "side": ("box", [3, 94, 170], "shell"),
    "divider": ("box", [3, 94, 164], "wall"),
    "baffle": ("frame", [83, 94, 3, 32], "shell"),
    "front_center": ("box", [148, 94, 3], "shell"),
    "rear_side": ("box", [83, 94, 3], "shell"),
    "rear_header": ("box", [148, 17, 3], "shell"),
    "rear_sill": ("box", [148, 3, 3], "shell"),
    "rear_jamb": ("box", [4, 74, 3], "shell"),
    "rear_hatch": ("box", [140, 74, 3], "shell"),
    "lid": ("deck", [320, 170, 3, 12.5], "shell"),
    "cutaway_rear_roof": ("box", [320, 3, 65], "shell"),
    "board_placeholder": ("box", [120, 4, 90], "board"),
    "battery_reference_5035": ("box", [66.6, 18.7, 55.3], "battery"),
    "amplifier_reference": ("box", [18, 7.1, 18], "board"),
    "sd_install_placeholder": ("box", [36.25, 12, 23.25], "metal"),
    "bridge": ("box", [140, 3, 25], "metal"),
    "post": ("box", [6, 69, 8], "metal"),
    "motor_placeholder": ("circle", [12, 28], "metal"),
    "platter": ("circle", [75, 4], "metal"),
    "large_record": ("circle", [73, 2], "black"),
    "large_label": ("circle", [15, 0.8], "gold"),
    "speaker_front": ("circle", [32, 6], "speaker"),
    "speaker_back": ("circle", [20, 36], "metal"),
    "speaker_center": ("circle", [11, 1], "black"),
    "grille": ("box", [76, 76, 1.2], "grille"),
    "screen_placeholder": ("box", [75, 32, 3], "screen"),
    "controls_reserve": ("box", [35, 50, 3], "reserve"),
    "usb_reserve": ("box", [18, 8, 5], "reserve"),
    "flat_dock_floor": ("circle", [30, 2], "gold"),
    "flat_dock_rim": ("ring", [30, 26, 3], "gold"),
    "small_record": ("circle", [25, 3], "black"),
    "small_label": ("circle", [5, 0.8], "gold"),
    "hanger": ("ring", [4, 2.2, 1.5], "metal"),
    "slot_floor": ("box", [60, 4, 12], "gold"),
    "slot_rail": ("box", [60, 4, 4.1], "gold"),
    "slot_end": ("box", [7, 4, 3.8], "gold"),
}

plan = {
    "purpose": "SolidWorks结构关系粗模，非制造设计",
    "units": "mm",
    "axes": "布局参数为X左右/Y高度/depth向后；SolidWorks使用Z=-depth",
    "shell_placeholder_mm": [320, 170, 100],
    "wall_placeholder_mm": 3,
    "chamber_geometric_interior_mm": [80, 94, 164],
    "chamber_geometric_volume_l_each": 80 * 94 * 164 / 1e6,
    "net_chamber_volume_l_each": None,
    "assumptions": [
        "外壳、壁厚、大盘146mm和主板120x90mm均为可调整概念占位，不是已批准尺寸",
        "几何腔体未扣单元背部、固定与密封排量，不等于音频建议的净容积",
        "电池采用电源专项Adafruit5035外形参照，未批准该电池",
        "功放裸板资料18x18x7.1mm；SD安装高度12mm为假设，另需插拔/排针与线束",
        "左右单元直径64mm和背部40x36mm为示意，需准确机械图替换",
        "小卡直径50mm厚3mm和槽口3.8mm只作姿态对照，不作为卡座制造公差",
        "屏幕、控件、USB以包络块表达；不冻结控件数量、开窗或引脚",
        "组件固定为布局占位，未创建旋转配合、Motion、线缆、紧固孔或制造圆角",
    ],
    "review_plan": ["原生文件保存重开", "草图无Fix且完全定义", "几何包络/体积回读", "组件位姿和固定状态回读", "四视图及对应剖开图目视复核"],
    "parts": specs,
}
(ROOT / "parameters.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


def primitive(session, name, kind, dims, color):
    model = session.new_part()
    with sketch(model, "Front Plane") as ref:
        if kind in ("box", "frame", "deck"):
            sketch_rectangle(model, 0, 0, mm(dims[0]), mm(dims[1]))
            if kind == "frame":
                sketch_circle(model, 0, 0, mm(dims[3]))
            elif kind == "deck":
                sketch_circle(model, mm(25), mm(5), mm(dims[3]))
            depth = dims[2]
        else:
            sketch_circle(model, 0, 0, mm(dims[0]))
            if kind == "ring":
                sketch_circle(model, 0, 0, mm(dims[1]))
            depth = dims[-1]
        fully_define_sketch(model)
    feature = extrude_boss(model, ref, mm(depth), direction=False)
    if feature is None:
        raise RuntimeError(f"拉伸失败: {name}")
    feature.Name = name + "_extrusion"
    if name == "flat_dock_rim":
        with sketch(model, "Front Plane") as cut_ref:
            sketch_rectangle(model, mm(-28), 0, mm(10), mm(12))
            fully_define_sketch(model)
        notch = extrude_cut(model, cut_ref, mm(depth), direction=True)
        if notch is None:
            raise RuntimeError("浅座扣环/取放缺口失败")
        notch.Name = "finger_and_loop_clearance"
    if not set_document_appearance(model, COLORS[color]):
        raise RuntimeError(f"外观写入/回读失败: {name}")
    model.ForceRebuild3(False)
    path = PARTS / (name + ".SLDPRT")
    if not session.save(model, str(path)):
        raise RuntimeError(f"保存失败: {name}")
    session.close(model)
    reopened = session.open(str(path), silent=True)
    quality = inspect_model_sketches(reopened)
    geometry = collect_geometry_measurements(reopened)
    bodies = list(get_com_member(reopened, "GetBodies2", 0, False) or [])
    if quality["status"] != "pass" or len(bodies) != 1 or geometry.get("errors"):
        raise RuntimeError(f"零件重开检查失败: {name}, {quality}, {geometry.get('errors')}")
    box_values = list(get_com_member(reopened, "GetPartBox", True))
    if abs(box_values[2]) > 1e-6 or abs(box_values[5] - mm(depth)) > 1e-6:
        raise RuntimeError(f"零件拉伸方向错误: {name}: {box_values}")
    evidence = {
        "part": name, "sketch_quality": quality,
        "geometry": geometry, "body_count": len(bodies),
        "appearance": verify_appearance(reopened, COLORS[color]),
    }
    session.close(reopened)
    return path, evidence


def set_fixed(asm, component, fixed):
    asm.ClearSelection2(True)
    if not component.Select4(False, create_empty_dispatch_variant(), False):
        raise RuntimeError("无法选择布局组件")
    get_com_member(asm, "FixComponent" if fixed else "UnfixComponent")
    asm.ClearSelection2(True)
    if bool(get_com_member(component, "IsFixed")) != fixed:
        raise RuntimeError("组件固定状态回读不一致")


def layout_specs(slot, cutaway):
    items = []
    def add(label, part, x, y, z, angle=0):
        items.append({"label": label, "part": part, "position_mm": [x, y, z], "rotation_x_rad": angle})
    add("底板", "floor", 0, 1.5, 0)
    for side, sign in (("左", -1), ("右", 1)):
        add(side + "外壁", "side", sign * 158.5, 50, 0)
        add(side + "隔板", "divider", sign * 75.5, 50, 3)
        add(side + "前障板", "baffle", sign * 115.5, 50, 0)
        add(side + "音腔后壁", "rear_side", sign * 115.5, 50, 167)
        add(side + "扬声器前部示意", "speaker_front", sign * 115.5, 50, -3)
        add(side + "扬声器背部示意", "speaker_back", sign * 115.5, 50, 3)
        add(side + "扬声器中心示意", "speaker_center", sign * 115.5, 50, -4)
        if not cutaway:
            add(side + "格栅占位", "grille", sign * 115.5, 50, -5.2)
    if not cutaway:
        add("前面可换面板", "front_center", 0, 50, 0)
        add("屏幕占位", "screen_placeholder", -27, 62, -3)
        add("控件待定区域", "controls_reserve", 38, 50, -3)
    add("后部固定顶边", "rear_header", 0, 88.5, 167)
    add("后部固定底边", "rear_sill", 0, 4.5, 167)
    for sign in (-1, 1):
        add("后部固定侧边" + str(sign), "rear_jamb", sign * 72, 43, 167)
    if not cutaway:
        add("中央独立维护盖", "rear_hatch", 0, 43, 167)
        add("整机顶盖_轴部让位", "lid", 0, 97, 85, math.pi / 2)
    else:
        add("剖开保留后部腔顶", "cutaway_rear_roof", 0, 98.5, 105)
    add("电池外形参照_非选型", "battery_reference_5035", 0, 15.35, 55)
    add("成品主板包络待定", "board_placeholder", 0, 40, 40)
    add("存储板含排针平面参照", "sd_install_placeholder", 31, 49, 137)
    for sign in (-1, 1):
        add("功放裸板参照" + str(sign), "amplifier_reference", sign * 48, 47, 87)
        add("独立支撑柱" + str(sign), "post", sign * 66, 37.5, 76)
    add("转盘独立支撑横梁", "bridge", 0, 73.5, 67.5)
    add("电机包络待定", "motor_placeholder", -25, 75, 80, math.pi / 2)
    add("水平转盘示意", "platter", -25, 103, 80, math.pi / 2)
    add("水平大唱片", "large_record", -25, 107, 80, math.pi / 2)
    add("大唱片中心", "large_label", -25, 109, 80, math.pi / 2)
    add("USB接口保留区", "usb_reserve", 46, 88, 170)
    if slot:
        add("浅槽底板", "slot_floor", 120, 102, 120)
        add("浅槽前导向", "slot_rail", 120, 106, 120)
        add("浅槽后导向", "slot_rail", 120, 106, 127.9)
        for sign in (-1, 1):
            add("浅槽端止挡" + str(sign), "slot_end", 120 + sign * 26.5, 106, 124.1)
        add("插槽小挂件", "small_record", 120, 129.1, 124.4)
        add("插槽小挂件中心", "small_label", 120, 129.1, 123.6)
        add("插槽挂孔示意", "hanger", 120, 158.1, 124.4)
    else:
        add("浅座底板", "flat_dock_floor", 120, 100, 130, math.pi / 2)
        add("浅座围边", "flat_dock_rim", 120, 102, 130, math.pi / 2)
        add("平放小挂件", "small_record", 120, 102, 130, math.pi / 2)
        add("平放小挂件中心", "small_label", 120, 105, 130, math.pi / 2)
        add("平放挂孔示意", "hanger", 149, 103, 130, math.pi / 2)
    return items


def make_assembly(session, paths, slot, cutaway):
    name = ("slot" if slot else "flat") + ("_cutaway" if cutaway else "_complete")
    asm = session.new_assembly()
    math_utility = get_com_member(session.sw, "GetMathUtility")
    math_utility._FlagAsMethod("CreateTransform")
    layout = layout_specs(slot, cutaway)
    placements = []
    for index, item in enumerate(layout):
        comp = add_component(asm, str(paths[item["part"]]), sw=session.sw)
        if comp is None:
            raise RuntimeError("添加组件失败: " + item["label"])
        if get_com_member(comp, "IsFixed"):
            set_fixed(asm, comp, False)
        x, y, depth = [mm(v) for v in item["position_mm"]]
        pos = [x, y, -depth]
        # IMathUtility.CreateTransform(Object), verified against the local 2026 PIA.
        angle = item["rotation_x_rad"]
        c, s = math.cos(angle), math.sin(angle)
        packed = VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8,
                         (-1.0, 0.0, 0.0, 0.0, c, s, 0.0, s, -c,
                          *pos, 1.0, 0.0, 0.0, 0.0))
        transform_object = math_utility.CreateTransform(packed)
        if transform_object is None:
            raise RuntimeError("定位失败: " + item["label"])
        comp.Transform2 = transform_object
        comp.Name2 = f"P{index + 1:02d}_" + item["label"]
        set_fixed(asm, comp, True)
        transform = list(comp.Transform2.ArrayData)
        expected = pos
        if max(abs(transform[9 + axis] - expected[axis]) for axis in range(3)) > 1e-7:
            raise RuntimeError("位姿回读失败: " + item["label"])
        placements.append({**item, "transform": transform, "fixed": bool(get_com_member(comp, "IsFixed"))})
    asm.ForceRebuild3(False)
    asm.ViewZoomtofit2()
    path = ROOT / ("record-companion_" + name + ".SLDASM")
    if not session.save(asm, str(path)):
        raise RuntimeError("保存装配失败: " + name)
    session.close(asm)
    reopened = session.open(str(path), silent=True)
    components = list(get_com_member(reopened, "GetComponents", True) or [])
    if len(components) != len(layout) or not all(get_com_member(c, "IsFixed") for c in components):
        raise RuntimeError("保存重开后组件数量/固定状态不符: " + name)
    report, report_path = run_review(reopened, EVIDENCE, basename=name,
                                    views=("isometric", "front", "top", "right"), expected_outputs=[path])
    errors = [p for p in report.get("evaluation", {}).get("issues", []) if p.get("severity") == "fail"]
    if errors or not report["checks"]["previews_not_blank"] or not report["checks"]["feature_errors_absent"]:
        raise RuntimeError("装配自审查失败: " + name + " " + str(errors))
    result = {"assembly": path.name, "component_count": len(components),
              "placements": placements, "review_status": report.get("evaluation", {}).get("status"),
              "checks": report["checks"], "report": str(Path(report_path).relative_to(ROOT))}
    (EVIDENCE / (name + "_placements.json")).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    session.close(reopened)
    close_task_documents(session)
    return result


def close_task_documents(session):
    docs = list(get_com_member(session.sw, "GetDocuments") or [])
    owned = [doc for doc in docs if get_com_member(doc, "GetPathName")
             and Path(get_com_member(doc, "GetPathName")).resolve().is_relative_to(ROOT)]
    for doc in sorted(owned, key=lambda item: get_com_member(item, "GetType") != 2):
        session.sw.CloseDoc(get_com_member(doc, "GetTitle"))


def main():
    session = SolidWorksSession(version=2026, wait_seconds=45, visible=True, max_documents=80)
    original_docs = list(get_com_member(session.sw, "GetDocuments") or [])
    paths = {}
    parts_evidence = []
    previous_evidence = EVIDENCE / "parts.json"
    reuse = "--reuse-parts" in sys.argv and previous_evidence.exists()
    cached_parts = {item["part"]: item for item in json.loads(previous_evidence.read_text(encoding="utf-8"))} if reuse else {}
    with (EVIDENCE / "build.log").open("w", encoding="utf-8") as log:
        for name, (kind, dims, color) in specs.items():
            if reuse and name not in {"lid", "bridge", "post", "flat_dock_rim"}:
                path, info = PARTS / (name + ".SLDPRT"), cached_parts[name]
            else:
                with redirect_stdout(log):
                    path, info = primitive(session, name, kind, dims, color)
            paths[name] = path
            parts_evidence.append(info)
            print("零件保存重开检查: " + name, flush=True)
        (EVIDENCE / "parts.json").write_text(json.dumps(parts_evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        results = []
        for slot, cutaway in [(False, False), (True, False), (False, True), (True, True)]:
            with redirect_stdout(log):
                result = make_assembly(session, paths, slot, cutaway)
            results.append(result)
            print("装配与四视图完成: " + result["assembly"], flush=True)
        (EVIDENCE / "assemblies.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    close_task_documents(session)
    if "--open-model" in sys.argv:
        model = session.open(str(ROOT / "record-companion_slot_cutaway.SLDASM"), silent=True)
        model.ShowNamedView2("", 7)
        model.ViewZoomtofit2()
    print("粗模与审查完成；原有文档保留: " + str(len(original_docs)), flush=True)


if __name__ == "__main__":
    main()

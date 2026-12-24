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
from sw_part import sketch, sketch_rectangle, sketch_circle, sketch_line, sketch_arc, add_sketch_relation, extrude_boss, extrude_cut
from sw_assembly import add_component, build_transform_data_x
from sw_appearance import set_document_appearance, verify_appearance
from sw_sketch_quality import fully_define_sketch, inspect_model_sketches
from sw_review import collect_geometry_measurements, run_review

PARTS = ROOT / "parts"
EVIDENCE = ROOT / "evidence"
for folder in (PARTS, EVIDENCE):
    folder.mkdir(parents=True, exist_ok=True)

COLORS = {
    "shell": "#ECEEE9", "wall": "#ECEEE9", "speaker": "#303637",
    "black": "#202424", "gold": "#DAB76E", "board": "#299568",
    "battery": "#4A8FC0", "metal": "#9DA7A9", "screen": "#D8E7D4",
    "reserve": "#DEA96E", "grille": "#424A4B", "acrylic": "#51595A",
    "front": "#F4F3ED", "diffuser": "#FFF2D8", "channel": "#313A38",
}

specs = {
    "floor_center": ("box", [148, 3, 170], "shell"),
    "floor_side": ("box", [83, 3, 170], "shell"),
    "side": ("box", [3, 94, 170], "shell"),
    "divider": ("box", [3, 94, 164], "wall"),
    "baffle": ("frame", [83, 94, 3, 32], "shell"),
    "front_center": ("center_frame", [148, 94, 3], "shell"),
    "front_acrylic": ("front_panel", [314, 90, 3, 4], "front"),
    "rear_side": ("box", [83, 94, 3], "shell"),
    "rear_header": ("box", [148, 17, 3], "shell"),
    "rear_sill": ("box", [148, 3, 3], "shell"),
    "rear_jamb": ("box", [4, 74, 3], "shell"),
    "rear_hatch": ("box", [140, 74, 3], "shell"),
    "lid": ("rounded_deck", [320, 170, 3, 10, 5], "acrylic"),
    "cutaway_rear_roof": ("box", [320, 3, 65], "acrylic"),
    "top_ledge": ("box", [8, 5, 164], "shell"),
    "board_placeholder": ("box", [120, 4, 90], "board"),
    "battery_reference_5035": ("box", [66.6, 18.7, 55.3], "battery"),
    "amplifier_reference": ("box", [18, 7.1, 18], "board"),
    "sd_install_placeholder": ("box", [36.25, 12, 23.25], "metal"),
    "bridge": ("carrier", [140, 25, 3, 6], "shell"),
    "post": ("box", [6, 69, 8], "metal"),
    "motor_placeholder": ("box", [32, 14, 20], "metal"),
    "motor_cradle_base": ("box", [40, 4, 20], "shell"),
    "motor_cradle_side": ("box", [4, 21, 20], "shell"),
    "motor_shaft": ("circle", [3, 7], "metal"),
    "independent_shaft": ("circle", [3, 37], "metal"),
    "coupler": ("ring", [5, 3.1, 10], "gold"),
    "bearing_pedestal": ("ring", [14, 5.2, 3], "shell"),
    "bearing_holder": ("ring", [14, 8, 14], "shell"),
    "bearing_envelope": ("ring", [8, 3.1, 14], "metal"),
    "platter": ("circle", [64, 4], "metal"),
    "shaft_collar": ("ring", [4.5, 3, 3], "metal"),
    "platter_hub": ("ring", [8, 3, 14], "metal"),
    "large_record": ("circle", [73, 2], "black"),
    "large_label": ("circle", [15, 0.8], "gold"),
    "speaker_front": ("circle", [32, 6], "speaker"),
    "speaker_back": ("circle", [20, 36], "metal"),
    "speaker_center": ("circle", [11, 1], "black"),
    "grille": ("perforated", [33, 1.2], "grille"),
    "screen_placeholder": ("box", [75, 32, 3], "screen"),
    "controls_reserve": ("box", [28, 36, 3], "reserve"),
    "light_ring_frame": ("ring", [76, 61, 2], "channel"),
    "light_ring_diffuser": ("ring", [74, 64, 2], "diffuser"),
    "light_ring_shield": ("ring", [76, 74, 5], "channel"),
    "light_inner_shield": ("ring", [64, 61, 5], "channel"),
    "light_ring_board": ("ring", [73, 65, 1], "board"),
    "light_wire_guide": ("guide", [12, 12, 8], "channel"),
    "foot": ("circle", [6, 6], "channel"),
    "usb_reserve": ("box", [18, 8, 5], "reserve"),
    "flat_dock_floor": ("ring", [30, 22.5, 2], "shell"),
    "flat_reader_cover": ("circle", [30, 1], "shell"),
    "flat_dock_rim": ("ring", [30, 26, 3], "shell"),
    "reader_placeholder": ("box", [36, 23, 1.2], "board"),
    "small_record": ("circle", [25, 3], "black"),
    "small_label": ("circle", [5, 0.8], "gold"),
    "hanger": ("ring", [4, 2.2, 1.5], "metal"),
    "slot_floor": ("box", [60, 4, 12], "shell"),
    "slot_rail": ("box", [60, 4, 4.1], "shell"),
    "slot_end": ("box", [7, 4, 3.8], "shell"),
}

plan = {
    "purpose": "V2：打印框架＋亚克力板件的SolidWorks结构粗模，非制造设计",
    "units": "mm",
    "axes": "布局参数为X左右/Y高度/depth向后；SolidWorks使用Z=-depth",
    "shell_placeholder_mm": [320, 170, 100],
    "wall_placeholder_mm": 3,
    "chamber_geometric_interior_mm": [80, 94, 164],
    "chamber_geometric_volume_l_each": 80 * 94 * 164 / 1e6,
    "net_chamber_volume_l_each": None,
    "assumptions": [
        "外壳、壁厚、大盘146mm和主板120x90mm均为可调整概念占位，不是已批准尺寸",
        "几何腔体未扣单元、承托条、固定与密封排量，不等于音频建议的净容积",
        "电池采用电源专项Adafruit5035外形参照，未批准该电池",
        "功放裸板资料18x18x7.1mm；SD安装高度12mm为假设，另需插拔/排针与线束",
        "左右单元直径64mm和背部40x36mm为示意，需准确机械图替换",
        "小卡直径50mm厚3mm和槽口3.8mm只作姿态对照，不作为卡座制造公差",
        "屏幕、控件、USB以包络块表达；不冻结控件数量、开窗或引脚",
        "白色打印件、深灰顶板与唱片下方乳白柔光环是参考图试配色，不是最终配色或材料牌号",
        "环形灯槽内的灯板圆环是假设安装带，不是已选整圈PCB、LED数量或功耗",
        "柔光环与承载盘轴向间隙2mm、与唱片6mm，仅为粗模净空，盘跳动与混光未测",
        "轴肩/锁紧环和轮毂仅表达轴向定位候选，真实轴承轴向承载、紧固与摩擦未验证",
        "亚克力面板3mm和轮廓圆角4/5mm是粗模占位，不是加工厚度与公差",
        "圆形网罩孔仅表达出声通路，没有批准孔径、开孔率或声学效果",
        "轴承、轴、联轴和直角出轴电机均为占位，不对应已选型号或真实传动结构",
        "读卡包络36x23x1.2mm是假设，无真实天线读区与金属避让验证",
        "组件固定为布局占位；未创建旋转配合、Motion、线束、密封条、螺钉、嵌件或接缝公差",
    ],
    "material_intent": {
        "printed": "分块底座、侧框、音腔障板/隔板、承托条、卡座、灯槽与内部固定",
        "opaque_acrylic": "顶板与前面板，实际厚度待样片",
        "milky_acrylic": "唱片外缘下方固定柔光环，混光与均匀度未测",
        "appearance_only": True,
    },
    "review_plan": ["原生文件保存重开", "草图无Fix且完全定义", "几何包络/体积回读", "组件位姿和固定状态回读", "四视图及对应剖开图目视复核"],
    "parts": specs,
}
(ROOT / "parameters.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


def rounded_rectangle(model, width, height, radius):
    x, y, r = width / 2, height / 2, radius
    points = [(-x+r, -y, x-r, -y), (x, -y+r, x, y-r),
              (x-r, y, -x+r, y), (-x, y-r, -x, -y+r)]
    lines = []
    for values in points:
        segment = sketch_line(model, *[mm(v) for v in values])
        if segment is None:
            raise RuntimeError("圆角轮廓直线失败")
        lines.append(segment)
    arcs = [(x-r, -y+r, x-r, -y, x, -y+r),
            (x-r, y-r, x, y-r, x-r, y),
            (-x+r, y-r, -x+r, y, -x, y-r),
            (-x+r, -y+r, -x, -y+r, -x+r, -y)]
    for index, values in enumerate(arcs):
        arc = sketch_arc(model, *[mm(v) for v in values], direction=1)
        if arc is None:
            raise RuntimeError("圆角轮廓圆弧失败")
        pairs = [(get_com_member(arc, "GetStartPoint2"), get_com_member(lines[index], "GetEndPoint2")),
                 (get_com_member(arc, "GetEndPoint2"), get_com_member(lines[(index + 1) % 4], "GetStartPoint2"))]
        for arc_point, line_point in pairs:
            model.ClearSelection2(True)
            if not arc_point.Select2(False, 0) or not line_point.Select2(True, 0):
                raise RuntimeError("圆角端点选择失败")
            add_sketch_relation(model, "sgCOINCIDENT")
        model.ClearSelection2(True)


def front_openings(model, printed=False):
    opening_sizes = (80, 36, 32, 40, 74, 10) if printed else (77, 34, 30, 38, 70, 6)
    sw, sh, cw, ch, _lw, _lh = opening_sizes
    for cx, cy, width, height in [(27, 12, sw, sh), (-38, 8, cw, ch)]:
        sketch_rectangle(model, mm(cx), mm(cy), mm(width), mm(height))


def primitive(session, name, kind, dims, color):
    model = session.new_part()
    with sketch(model, "Front Plane") as ref:
        if kind in ("box", "frame", "center_frame", "guide"):
            sketch_rectangle(model, 0, 0, mm(dims[0]), mm(dims[1]))
            if kind == "frame":
                sketch_circle(model, 0, 0, mm(dims[3]))
            elif kind == "center_frame":
                front_openings(model, printed=True)
            elif kind == "guide":
                sketch_rectangle(model, 0, 0, mm(8), mm(8))
            depth = dims[2]
        elif kind in ("rounded_deck", "front_panel", "carrier"):
            if kind == "carrier":
                sketch_rectangle(model, 0, 0, mm(dims[0]), mm(dims[1]))
            else:
                rounded_rectangle(model, dims[0], dims[1], dims[-1])
            if kind == "front_panel":
                front_openings(model)
                for cx in (-115.5, 115.5):
                    sketch_circle(model, mm(cx), 0, mm(34))
            else:
                sketch_circle(model, mm(25), mm(5 if kind == "rounded_deck" else 0), mm(dims[3]))
                if kind == "rounded_deck":
                    sketch_circle(model, mm(-45), mm(5), mm(2))
            depth = dims[2]
        else:
            sketch_circle(model, 0, 0, mm(dims[0]))
            if kind == "ring":
                sketch_circle(model, 0, 0, mm(dims[1]))
            elif kind == "perforated":
                for row in range(-3, 4):
                    for col in range(-3, 4):
                        x, y = col * 7.5, row * 7.5
                        if math.hypot(x, y) <= 26:
                            sketch_circle(model, mm(x), mm(y), mm(2.6))
            depth = dims[-1]
        fully_define_sketch(model)
    feature = extrude_boss(model, ref, mm(depth), direction=False)
    if feature is None:
        raise RuntimeError(f"拉伸失败: {name}")
    feature.Name = name + "_extrusion"
    if name in {"flat_dock_rim", "light_ring_frame"}:
        with sketch(model, "Front Plane") as cut_ref:
            if name == "flat_dock_rim":
                sketch_rectangle(model, mm(-28), 0, mm(10), mm(12))
            else:
                sketch_circle(model, mm(-70), 0, mm(1.5))
            fully_define_sketch(model)
        notch = extrude_cut(model, cut_ref, mm(depth), direction=True)
        if notch is None:
            raise RuntimeError("卡座缺口或灯环导线口失败")
        notch.Name = "finger_and_loop_clearance" if name == "flat_dock_rim" else "fixed_led_wire_entry"
    if not set_document_appearance(model, COLORS[color]):
        raise RuntimeError(f"外观写入/回读失败: {name}")
    model.ForceRebuild3(False)
    path = PARTS / ("v2_" + name + ".SLDPRT")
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
    add("打印中央底座", "floor_center", 0, 1.5, 0)
    for side, sign in (("左", -1), ("右", 1)):
        add(side + "打印音腔底座", "floor_side", sign * 115.5, 1.5, 0)
        add(side + "打印侧壁", "side", sign * 158.5, 50, 0)
        add(side + "打印音腔隔板", "divider", sign * 75.5, 50, 3)
        add(side + "打印独立前障板", "baffle", sign * 115.5, 50, 0)
        add(side + "音腔后壁", "rear_side", sign * 115.5, 50, 167)
        add(side + "打印顶板承托条", "top_ledge", sign * 153, 94.5, 3)
        add(side + "扬声器前部示意", "speaker_front", sign * 115.5, 50, -3)
        add(side + "扬声器背部示意", "speaker_back", sign * 115.5, 50, 3)
        if not cutaway:
            add(side + "圆形网罩_孔仅示意", "grille", sign * 115.5, 50, -4.2)
        else:
            add(side + "扬声器中心示意", "speaker_center", sign * 115.5, 50, -4)
    add("打印中央前框", "front_center", 0, 50, 0)
    if not cutaway:
        add("白色亚克力前面板_试配色", "front_acrylic", 0, 50, -3)
        add("屏幕占位", "screen_placeholder", -27, 62, -3)
        add("控件待定区域", "controls_reserve", 38, 58, -3)
    add("后部固定顶边", "rear_header", 0, 88.5, 167)
    add("后部固定底边", "rear_sill", 0, 4.5, 167)
    for sign in (-1, 1):
        add("后部固定侧边" + str(sign), "rear_jamb", sign * 72, 43, 167)
    if not cutaway:
        add("中央独立维护盖", "rear_hatch", 0, 43, 167)
        add("深灰亚克力顶板_试配色", "lid", 0, 97, 85, math.pi / 2)
    else:
        add("剖开保留后部腔顶", "cutaway_rear_roof", 0, 98.5, 105)
    add("电池外形参照_非选型", "battery_reference_5035", 0, 15.35, 55)
    add("成品主板包络待定", "board_placeholder", 0, 40, 40)
    add("存储板含排针平面参照", "sd_install_placeholder", 31, 49, 137)
    for sign in (-1, 1):
        add("功放裸板参照" + str(sign), "amplifier_reference", sign * 50, 47, 110)
        add("独立支撑柱" + str(sign), "post", sign * 66, 37.5, 76)
        add("电机吊架侧边" + str(sign), "motor_cradle_side", -25 + sign * 18, 61.5, 70)
        for depth in (15, 155):
            add("脚垫占位" + str(sign) + "_" + str(depth), "foot", sign * 142, -6, depth, math.pi / 2)
    add("电机吊架底板", "motor_cradle_base", -25, 49, 70)
    add("电机与轴承共同可拆承力板", "bridge", 0, 72, 80, math.pi / 2)
    add("直角出轴电机包络_非选型", "motor_placeholder", -25, 58, 70)
    add("电机输出轴示意", "motor_shaft", -25, 65, 80, math.pi / 2)
    add("可拆联轴包络", "coupler", -25, 68, 80, math.pi / 2)
    add("轴承座安装底台", "bearing_pedestal", -25, 75, 80, math.pi / 2)
    add("独立轴承打印座", "bearing_holder", -25, 78, 80, math.pi / 2)
    add("金属轴承包络_非选型", "bearing_envelope", -25, 78, 80, math.pi / 2)
    add("独立金属承重轴", "independent_shaft", -25, 72, 80, math.pi / 2)
    add("轴向定位锁紧环包络", "shaft_collar", -25, 92, 80, math.pi / 2)
    add("承载盘轮毂包络", "platter_hub", -25, 95, 80, math.pi / 2)
    add("盘下固定打印环形灯槽底", "light_ring_frame", -25, 100, 80, math.pi / 2)
    add("盘下乳白亚克力柔光环", "light_ring_diffuser", -25, 105, 80, math.pi / 2)
    add("盘下外侧遮光边", "light_ring_shield", -25, 102, 80, math.pi / 2)
    add("盘下内侧遮光边", "light_inner_shield", -25, 102, 80, math.pi / 2)
    add("固定灯板安装带_非整圈BOM", "light_ring_board", -25, 102, 80, math.pi / 2)
    add("灯环导线固定通道预留", "light_wire_guide", 45, 85, 76)
    add("水平承载盘示意", "platter", -25, 109, 80, math.pi / 2)
    add("水平大唱片", "large_record", -25, 113, 80, math.pi / 2)
    add("大唱片中心", "large_label", -25, 115, 80, math.pi / 2)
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
        add("插槽读卡板假设包络", "reader_placeholder", 120, 129.1, 130)
    else:
        add("浅座底板", "flat_dock_floor", 120, 100, 130, math.pi / 2)
        add("平放读卡板假设包络", "reader_placeholder", 120, 100.2, 130, math.pi / 2)
        add("浅座非金属读卡盖", "flat_reader_cover", 120, 102, 130, math.pi / 2)
        add("浅座围边", "flat_dock_rim", 120, 103, 130, math.pi / 2)
        add("平放小挂件", "small_record", 120, 103, 130, math.pi / 2)
        add("平放小挂件中心", "small_label", 120, 106, 130, math.pi / 2)
        add("平放挂孔示意", "hanger", 149, 104, 130, math.pi / 2)
    return items


def make_assembly(session, paths, slot, cutaway):
    name = ("slot" if slot else "flat") + ("_cutaway" if cutaway else "_complete")
    path = ROOT / ("record-companion_v2_" + name + ".SLDASM")
    base = ROOT / "record-companion_v2_flat_complete.SLDASM"
    reuse_assembly = "--update-existing" in sys.argv and (path.exists() or base.exists())
    asm = session.open(str(path if path.exists() else base), silent=True) if reuse_assembly else session.new_assembly()
    remaining = list(get_com_member(asm, "GetComponents", True) or []) if reuse_assembly else []
    math_utility = get_com_member(session.sw, "GetMathUtility")
    math_utility._FlagAsMethod("CreateTransform")
    layout = layout_specs(slot, cutaway)
    placements = []
    for index, item in enumerate(layout):
        target_path = str(paths[item["part"]]).lower()
        candidates = [c for c in remaining if str(get_com_member(c, "GetPathName")).lower() == target_path]
        if candidates:
            expected_pos = [mm(item["position_mm"][0]), mm(item["position_mm"][1]), -mm(item["position_mm"][2])]
            comp = min(candidates, key=lambda c: sum((list(c.Transform2.ArrayData)[9+i]-expected_pos[i])**2 for i in range(3)))
            remaining.remove(comp)
        else:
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
    for comp in remaining:
        asm.ClearSelection2(True)
        if not comp.Select4(False, create_empty_dispatch_variant(), False):
            raise RuntimeError("无法选择变体中需移除的组件")
        if not asm.Extension.DeleteSelection2(0):
            raise RuntimeError("无法移除变体多余组件")
    asm.ClearSelection2(True)
    asm.ForceRebuild3(False)
    asm.ViewZoomtofit2()
    if not session.save(asm, str(path)):
        raise RuntimeError("保存装配失败: " + name)
    session.close(asm)
    close_task_documents(session)
    reopened = session.open(str(path), silent=True)
    components = list(get_com_member(reopened, "GetComponents", True) or [])
    if len(components) != len(layout) or not all(get_com_member(c, "IsFixed") for c in components):
        raise RuntimeError("保存重开后组件数量/固定状态不符: " + name)
    report, report_path = run_review(reopened, EVIDENCE, basename=name,
                                    views=("isometric", "front", "top", "right"), expected_outputs=[path])
    errors = [p for p in report.get("evaluation", {}).get("issues", []) if p.get("severity") == "fail"]
    if errors or not report["checks"]["previews_not_blank"] or not report["checks"]["feature_errors_absent"] or report["interference"].get("interference_count") != 0:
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
    owned = []
    for doc in docs:
        path = str(get_com_member(doc, "GetPathName") or "")
        if path and Path(path).resolve().is_relative_to(ROOT):
            owned.append((get_com_member(doc, "GetType"), path, get_com_member(doc, "GetTitle")))
    for _kind, path, title in sorted(owned, key=lambda item: item[0] != 2):
        if session.sw.GetOpenDocumentByName(path) is not None:
            session.sw.CloseDoc(title)


def main():
    session = SolidWorksSession(version=2026, wait_seconds=45, visible=True, max_documents=80)
    close_task_documents(session)
    original_docs = list(get_com_member(session.sw, "GetDocuments") or [])
    session.max_documents = len(original_docs) + len(specs) + 4
    paths = {}
    parts_evidence = []
    previous_evidence = EVIDENCE / "parts.json"
    reuse = "--reuse-parts" in sys.argv and previous_evidence.exists()
    refresh = set()
    for arg in sys.argv:
        if arg.startswith("--refresh="):
            refresh.update(arg.split("=", 1)[1].split(","))
    cached_parts = {item["part"]: item for item in json.loads(previous_evidence.read_text(encoding="utf-8"))} if reuse else {}
    with (EVIDENCE / "build.log").open("w", encoding="utf-8") as log:
        for name, (kind, dims, color) in specs.items():
            cached_path = PARTS / ("v2_" + name + ".SLDPRT")
            if reuse and name not in refresh and name in cached_parts and cached_path.exists():
                path, info = cached_path, cached_parts[name]
            else:
                with redirect_stdout(log):
                    path, info = primitive(session, name, kind, dims, color)
            paths[name] = path
            parts_evidence.append(info)
            (EVIDENCE / "parts.json").write_text(json.dumps(parts_evidence, ensure_ascii=False, indent=2), encoding="utf-8")
            print("零件保存重开检查: " + name, flush=True)
        (EVIDENCE / "parts.json").write_text(json.dumps(parts_evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        requested = None
        for arg in sys.argv:
            if arg.startswith("--only="):
                requested = arg.split("=", 1)[1]
        all_variants = [(False, False, "flat_complete"), (True, False, "slot_complete"),
                        (False, True, "flat_cutaway"), (True, True, "slot_cutaway")]
        variants = [item for item in all_variants if requested is None or item[2] == requested]
        if not variants:
            raise ValueError("--only 必须是 flat_complete、slot_complete、flat_cutaway 或 slot_cutaway")
        results = []
        for slot, cutaway, _variant_name in variants:
            with redirect_stdout(log):
                result = make_assembly(session, paths, slot, cutaway)
            results.append(result)
            print("装配与四视图完成: " + result["assembly"], flush=True)
        (EVIDENCE / "assemblies.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    close_task_documents(session)
    if "--open-model" in sys.argv:
        model = session.open(str(ROOT / "record-companion_v2_flat_complete.SLDASM"), silent=True)
        model.ShowNamedView2("", 7)
        model.ViewZoomtofit2()
    print("粗模与审查完成；原有文档保留: " + str(len(original_docs)), flush=True)


if __name__ == "__main__":
    main()

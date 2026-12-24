# SolidWorks 执行摘要

- 零件族: `assembly`
- 执行模式: `solidworks_com_serial`
- 单位策略: plan uses mm; SolidWorks API receives meters via sw_connect.mm()

## 步骤

1. `new_part` -> `sw_session.SolidWorksSession.new_part` [ready]
2. `base_plate` -> `sw_part.sketch_rectangle + sw_part.extrude_boss` [ready]
3. `through_holes` -> `sw_part.sketch_circle + extrude_cut` [ready]
4. `save_export_review` -> `session.save + session.export + sw_review.run_review` [ready]

## 特征门禁

- `独立声学腔` (extruded_contours), required=True
- `圆/生日卡内部挂孔` (through_slot), required=True
- `直轴支撑与固定灯环` (annular_extrusions), required=True
- `可拆维护与两卡座` (fixed_assembly), required=True
- `关键轴向与卡座截面` (cut_extrusion), required=True

## 停止条件

- SolidWorks preflight fails
- required base geometry feature returns None
- save/export output file missing or zero bytes
- review report marks previews blank

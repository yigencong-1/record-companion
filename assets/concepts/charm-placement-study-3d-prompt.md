# 挂件承接方案：三维概念图生成记录

日期：2026-10-08。按用户澄清，大唱片始终平放，仅比较小挂件平放浅座与插槽。

最终图：[修正版](charm-placement-study-3d-v2.png)。首次生成图作为编辑输入保留：[原始输入](charm-placement-study-3d.png)。

## 参数与证据范围

- 使用 imagegen Skill 的标准CLI，调用已配置上游 Image API；模型请求名为 gpt-image-2。
- 首次为 generate，随后为 edit；单张、high、PNG、no-augment，两次请求尺寸均为2048×1536，实际返回均为1536×1024 RGB PNG。请求名与参数不能单独证明上游内部模型身份。
- 已查看成图：四个视图的大唱片均水平；左侧挂件平放，右侧插入固定浅槽；剖视展示分侧音腔、中央电池/PCB概念区，底部展示更新与恢复入口。
- 局部编辑删除右音腔附近未经选型的识别小板和标注，补充槽下隔板；识别方案由唱片专项继续评估。
- 图像用于外观和空间关系审阅；组件形状、音腔容积/密封、接口、材料及装配尺寸均未实测，不作为成品CAD或装配证据。

## 原始生图提示词

```text
Use case: infographic-diagram with tangible photorealistic 3D industrial-design objects.
Asset type: Record Companion concept-review comparison sheet.
Primary request: A bright, clear, landscape four-panel 3D design board comparing TWO WAYS TO PLACE THE SMALL RECORD-SHAPED BAG CHARM on the same compact desktop digital music player. The LARGE ROTATING RECORD MUST LIE FLAT HORIZONTALLY IN EVERY PANEL, in both concepts. Do not make the large record vertical or tilted. Both main enclosures are low horizontal bodies with the same basic proportions, speakers, screen and controls. The only meaningful difference between columns is the small stationary charm and its cradle: LEFT is the small charm lying flat in a shallow stationary seat; RIGHT is the small charm inserted partway into a fixed shallow slot, with its upper portion exposed. The large rotating record stays horizontal in both. No upright stand for the large record.

Composition: Clean two-column, two-row comparison. Top row: complete exterior objects, left front three-quarter views. Bottom row: matching gentle cutaway views of the exact same two products, showing the internal compartments. Each object is complete and understandable, with generous separation. Above the columns use exact Chinese headings "挂件平放" and "挂件插槽". Row labels are "外观示意" and "内部剖视". Diagram title exactly "Record Companion｜挂件承接方案". A modest common bottom inset illustrates a USB-C opening and a separate opened maintenance hatch, labelled "外部更新入口" and "内部恢复入口". Keep the inset subordinate to the four main product views.

Backdrop and readability: EVENLY BRIGHT pale neutral studio background, soft daylight, contact shadows only beneath the objects. Dark charcoal text with excellent contrast across the entire board. Absolutely no dark gradient, black corners or vignette. All callouts and the footer are sharp and readable on the light background.
Materials and presentation: exploratory matte warm gray shell, charcoal speaker grilles, black decorative records, restrained tan rigid inner acoustic-box walls, muted blue battery placeholder, green PCB placeholder. These materials and colors are illustrative, not final manufacturing choices. Realistic seams, wall thickness and small nonslip feet. No numerical dimensions or ratings.

Shared architecture in ALL four panels: The two larger front-facing speaker grilles are at the left and right ends, with a wide monochrome reflective e-paper screen in the central region. On the front, exactly one large pressable rotary knob and exactly two small buttons. Show a curved return arrow "↶" on the left small button and a play/pause symbol "⏯" on the right; no next-track or previous-track icons. The e-paper is matte pale gray with black "09:41" and simple black playback/battery marks; it emits no light. On top, one large black decorative record rests FLAT on a supported horizontal rotating platter. A separate stationary small charm dock sits on the fixed top/front-right margin, clearly outside the large disc's rotation sweep. Do not put the small charm on the rotating record. The small charm is visibly smaller than the large platter and has a short closed hanging loop, physically clear of the rotating disc. The body is a digital music player, not a vinyl record player.

LEFT charm placement: The small record-shaped charm lies face-up flat in a shallow fixed circular recess. The charm is removable; provide a small finger-lift notch. Its short closed hanging loop rests in a distinct fixed groove or clearance zone beyond the platter sweep. Do not attach the charm recess to any rotating surface. Label the fixed recess "平放浅座" and the large platter "大唱片始终平放".
RIGHT charm placement: The SAME type of small charm is inserted by its lower edge into a narrow fixed shallow slot on the top/front-right margin, its upper half or more remaining visible and its hanging loop exposed for taking it out. The small charm may stand nearly upright in this slot, but the LARGE rotating record remains FLAT HORIZONTAL behind it. The slot is part of the fixed shell, not the platter. The slot does not extend into either speaker chamber. Provide a visible insertion guide/stop and leave finger clearance; no guessed numerical slot depth. Label the slot "挂件插槽" and the large horizontal platter "大唱片始终平放". Do not enlarge this small charm into a second large disc.

Cutaway anatomy, both columns: Clearly bounded independent left and right rigid acoustic chambers behind the two front speakers; do not put any battery, PCB, motor, identification electronics or service holes in these air volumes. The central service bay is separated by rigid partitions, contains one generic PCB placeholder and a flat battery low beneath it. A distinct upper central mounting zone supports the motor/platter, with the large record horizontal above it. The small stationary cradle/slot is supported by the fixed shell, separate from the moving platter. In the slot version, show its lower guide and optional generic identity-sensor candidate zone in the central fixed bay, without selecting NFC, contacts or optics. The maintenance hatch opens into the central electronics bay, with a recovery connector candidate visible. The external USB-C opening stays reachable without opening the hatch. Show plausible assembly relationships; cutaway covers can be omitted or translucent, while the chamber partitions remain unambiguous.

Sparse Chinese callouts: "左独立音腔", "右独立音腔", "PCB候选区", "电池候选区", "固定卡座", "转动与支撑区", "维护盖". Do not crowd the parts with labels. Footer verbatim: "概念示意｜非比例｜尺寸与装配待验证".
Constraints: All large discs are flat horizontally, and both bodies are low horizontal desktop forms. No vertical large disc, no large-disc upright support frame, no tonearm, stylus, gramophone horn, microphone, camera, antenna, extra buttons or knobs, logos, watermark, numerical capacities, component pin labels or performance claims. Preserve the difference between rotating large decorative record and stationary small removable bag charm. This is a 3D layout concept for review, not a manufactured CAD model or a verified fit.
```

## 局部修正提示词

```text
Use case: precise-object-edit.
Input image 1 is the edit target. Preserve the complete four-panel comparison board, both low horizontal main enclosures, all four LARGE horizontal records, the small charm flat in the left column and partially inserted in a fixed slot in the right column, all front controls and screens, perspectives, bright background, title, headings, all labels except the one specified below, battery/PCB candidate zones and bottom maintenance insets.
Change ONLY the small misleading detail in the lower-right cutaway panel: remove the small green identification-sensor board and its "身份识别候选区" callout/leader, currently depicted above/inside the right acoustic box. Do not depict a selected identification sensor at all. Instead show a plain shallow fixed mechanical guide pocket for the small charm's lower edge. Beneath that pocket, clearly show a solid sealed roof on the right speaker chamber, so the charm guide does not open into the acoustic cavity. Preserve the right speaker, separate acoustic walls, central PCB and battery. The guide pocket is supported by the fixed housing above the sealed acoustic boundary; it must not contact the rotating large platter. Keep all other geometry and all other labels exactly unchanged. No new text, dimensions, electronics or objects. All large records remain horizontal.
```

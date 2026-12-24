# B版实际证据

免费裸板交付包见 [`../fabrication/`](../fabrication/)。当前两款 ZIP 分别对应 4 层核心板和 2 层分离天线板；每款建议 5 片、单片出货，不含 SMT 或钢网。J1 系统库孔径为 0.8 mm，临时的内存改孔没有进入交付工程。

本页索引B版实际保存、关闭并重开后的官方API读回。原理图/PCB原生源码、ENET、BOM和图片已导出；文档身份与父工程身份核对通过。原理图图片来自官方PNG接口；PCB布线图为B版读回数据辅助绘制，图像审阅状态见综合结果。没有实物测试结果。

| 项目 | 实际结果 | 能证明的范围 |
|---|---|---|
|[B版原生读回](B-eda-readback.json)|3页、36器件、107条原理图线；核心4层/221线段/41过孔/1个L2 GND Fill；天线2层|身份、数据及保存持久化；不证明硬件或RF正确|
|[B版网表断言](B-netlist-check.json)|85 PASS / 0 FAIL|B版ENET的电源、接口、晶振和RF拓扑|
|[B版PCB焊盘赋网](B-pcb-net-map-check.json)|119个焊盘逐项一致，differences为空|赋网与原理图一致；实际软件连接另由DRC核对|
|[严格ERC原始返回](B-erc-summary.json)及[接口作用域核查](erc-interface/erc-interface-findings.md)|同一原理图1项warning，在3页重复返回；GUI已定位为27器件供应商属性匹配警告，致命0/错误0|ATTRMATCHCODE；[GUI原始证据](erc-interface/B-erc-ui-observation.json)与[27器件解释](erc-interface/B-erc-explanation.json)，具体差异键尚未逐项复核，不能称ERC通过|
|[B版核心DRC](B-core-drc.json)|严格检查result为空数组，软件零错|当前保存几何的软件间距、连接、物理规则和网表同步结果|
|[B版天线DRC](B-antenna-drc.json)|严格检查result为空数组，软件零错|软件几何/连接检查，不能证明阻抗或匹配|
|[电气与封装核对](../research/electrical-redesign-audit.md)|U1环序与原厂透明顶视图一致；B版关键17位号105项属性核对通过|准确初值与库属性一致；制造焊盘/焊膏、DC bias、RF功耗仍待验证|
|[B版初版BOM](../eda/B-bom-initial.csv)及[最终核对](B-bom-final-audit.json)|36位号、34装配、R10/11 DNP；612项属性核对及108项PCB getter核对通过，共720项；NotForOrder=true|原理图/PCB/CSV内部一致性；未完成供应商目录逐项核对。PCB层/3D/显示表达式不是工程内部采购差异，J1/J2采购规格待核|
|[PC诊断检查](pc-test-summary.json)|12 PASS，C++17警告按错误编译已完成，最终可执行文件复跑退出0|可移植逻辑测试；未编译MCU HAL、未上板|

27个器件的描述性属性和选型同步后与供应商标准属性不完全一致；现有证据未逐个取得供应商原始字段，不能断定全部差异仅来自Name。保留RF初值、R10/R11 DNP和已核候选，不自动标准化、换回旧料或删属性消警告。此警告属于供应商属性匹配检查，不推翻另行核验的Gerber几何；采购属性一致性仍待复核。历史BOM审计中的逐页警告措辞保留为原始记录，当前结论以本页和ERC解释证据为准。

核心板B版已重新布局并布线，L2=Inner1（EDA层15）有1个实体GND Fill、18个反焊孔；EP地连接在软件连接/网表层面核对通过。未新增独立TP焊盘，初测使用J1及C6/C8/C9现有焊盘，焊后可达性待核。软件DRC结果不能替代焊接、匹配、电流、AGC和读区实测。

B版已关闭并重开，图页UUID、父工程UUID、原生源码、层数与网络读回匹配。L2地铜包含静态Fill；移动通孔焊盘或过孔，以及改变钻孔/网络/间距后，必须重生成反焊孔与Fill并重跑DRC。

[综合结果](validation-summary.json)记录B版结果与待完成项。[B-P1接口页](B-schematic-page-1.png)、[B-P2电源与时钟页](B-schematic-page-2.png)、[B-P3射频页](B-schematic-page-3.png)为官方PNG接口导出；[B版PCB布线辅助预览](B-pcb-routed-preview.png)已按B版读回数据生成，文件非空且已完成目视QA，辅助图不能作为EDA截图或RF验证。

[B版ENET](../eda/B-pn7160-netlist.enet)、B版原生原理图/PCB源码及复现命令见[复现说明](../reproduce.md)。地平面复现材料见[ground-plane](ground-plane/)。现有无B前缀的原生读回、核心/天线DRC、网表检查、ERC摘要、封装局部检查与旧图片对应A版历史草案。A版107项未连接和1项网表错误已由B版实际零DRC结果替代；B版85项断言、119焊盘检查及同一原理图1项ERC warning均从B版重新核对。历史[B-erc-summary.json](B-erc-summary.json)保留三页调用的原始计数，当前计数解释与安装实现证据另存[erc-interface](erc-interface/)。

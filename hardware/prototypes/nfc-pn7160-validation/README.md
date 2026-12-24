# PN7160 裸芯片读卡器验证 B

本轮采用用户已确认的**分离读卡天线、4层核心板＋2层天线板**。PN7160、去耦、晶振和匹配器件自行焊接；挂件内的NTAG213购买成品标签后包装。B版已重新选型、布局和布线，保存、关闭并重开后的两板软件DRC均为零；同一原理图保留1项ERC warning，27位号的采购身份和目录共有属性已复核，真实硬件尚未测试。两款裸板各5片均已完成零元确认/支付：核心Y12与线圈Y13最终列表均为“下单完成”、￥0.00包邮，当次裸板列表待发货2单、无未付款裸板订单。线圈Y13明细厂审通过，市场审核时间为2026-10-11 04:37:29；排产和发货尚未证实。首轮接口用26 AWG导线，成品尺寸和最终主机GPIO未冻结。

裸板订单状态观察时间为 `2026-10-10T21:34:32.7870172Z`（UTC），以[脱敏订单记录](evidence/fabrication/jlc-orders.json)的 `observed_at` 为准。

```mermaid
flowchart LR
 H[主机：GPIO待分配] -->|I2C / IRQ / VEN| C[4层PN7160核心板]
 P[验证供电：5V与3.3V IO] --> C
 C --> M[可调射频匹配网络]
 M -->|成对连接线：包含在匹配测量中| A[2层分离线圈板]
 A <-->|13.56 MHz NFC-A| T[挂件内NTAG213]
 C -->|原始UID与健康证据| S[识别适配器：判定在位与真实离座]
```

## 当前交付

- [免费裸板打样包](fabrication/README.md)：4层核心板45×32 mm、2层线圈板44×44 mm，各5片，绿油OSP；两张EDA专用券分别抵30元和20元，两单均已零元确认/支付。[脱敏订单记录](evidence/fabrication/jlc-orders.json)记录两单状态；线圈Y13厂审通过。J1保留0.8mm焊孔，首轮焊线；线圈接头跨匝旁路已修正并从保存副本核实。
- [买什么、怎样开始自焊](fabrication/buy-and-solder.md)：装3套及返修备件，本次立创12种共475颗，商品57.09元＋顺丰特价运费8元，**65.09元已付款、备货中，尚未发货**；当前无可用免邮券。原含芯片190.04元订单已取消；U1的[淘宝4颗已加购物车](evidence/procurement/taobao-chip-cart-20261014.json)，16元/颗、商品合计64元，未下单、未付款，来源原装性未核实；3种历史同型号料先不补买、剩余未知。13pF缺货原件已核同值同封装村田替代；[采购CSV](evidence/procurement/parts-to-buy.csv)和[本次拆单付款证据](evidence/procurement/lcsc-split-order-20261014.json)记录当前数量与金额，[原三套结算记录](evidence/procurement/three-set-purchase.json)仅留历史。
- 本机 .eprj2 编辑数据库含账号表，保留在本机。仓库交接[当前原生图页源码与复现说明](reproduce.md)、最终BOM/网表/制造包，以及[历史导入包](eda/RC07-PN7160-Validation-B_backup/RC07-PN7160-Validation-B_2026-10-11-02-09.epro2)。历史包为2026-10-11 02:09快照，已仅脱敏用户元数据，非用户设计记录保持一致；本轮未在EDA重新导入，不把它当成后续最终PCB版本。
- [设计与布局约束](reader-carrier-design.md)、[官方设计输入](design-inputs.md)、[接口字段](interface-spec.json)。
- [B版初版BOM](eda/B-bom-initial.csv)：36个器件位号、34个首轮装配位号，R10/R11为DNP；[最终BOM核对](evidence/B-bom-final-audit.json)共720项工程内部检查通过。后续[采购核查](evidence/procurement/README.md)核180项采购字段和17种电子料号（含DNP），未发现本范围内阻止制板的料号或封装错配。初始BOM仍标为不可下单，购买用已核采购CSV；晶振和RF参数为首轮初值，J1/J2通用库号不用于商城采购。
- [B版检查结果](evidence/README.md)、[上电与实测计划](validation-plan.md)：85/85项网表断言和119/119个PCB焊盘赋网检查通过；两板严格DRC均返回空数组。严格ERC为同一原理图1项warning，在3页重复返回，已定位为27个器件的供应商属性匹配警告，见[GUI原始证据](evidence/erc-interface/B-erc-ui-observation.json)；原来的3项是逐页合计误读，见[接口作用域核查](evidence/erc-interface/erc-interface-findings.md)。采购身份及共有属性已核；描述性Name和U1.Value表达不同，未标准化，警告保留。软件检查不代表射频或实物通过。
- [B版原理图P1](evidence/B-schematic-page-1.png)、[P2](evidence/B-schematic-page-2.png)、[P3](evidence/B-schematic-page-3.png)、[B版PCB布线辅助预览](evidence/B-pcb-routed-preview.png)、[API复现入口](reproduce.md)。原理图由官方接口导出；PCB辅助图已按B版读回数据生成，文件非空并已完成目视QA，不能作为EDA截图或RF验证。
- [B版ENET](eda/B-pn7160-netlist.enet)与[原生文档源码说明](reproduce.md)已落地用于复核；现存A版文件属于历史草案证据。
- [地平面复现材料](evidence/ground-plane/)包含B版静态Fill计划、执行脚本、manifest、最终几何和重开审计；变更通孔焊盘/过孔或间距后必须重新生成。
- [NCI诊断源码](diagnostic/nci_diagnostic.hpp)、[PC测试](diagnostic/test_nci.cpp)、[使用说明](diagnostic/README.md)：12项PC测试通过，未接实物、未编译主机HAL。

布局参考[19e2k67的PN7160读卡器](https://oshwhub.com/19e2k67/nfc-pn7160-du-ka-qi-rfid-3-3v)，平台许可为GPL 3.0；[forlfs的RP2040项目](https://oshwhub.com/forlfs/rp2040-pn7160)为CC BY-NC-SA 4.0。采用公开图纸中的器件相对位置与连接思路，未直接导入作者原生工程。来源、版本与采用边界见[参考审核](research/oshw-reference-review.md)，实际选型与参数依据见[电气核对](research/electrical-redesign-audit.md)。

## 还需完成

线圈Y13厂审及零元确认/支付已完成，厂回复为5片、单片出货并提示排产截止时间；这不证明已经排产或发货。普通0.3mm钻孔要求仅有提交备注，没有单独的厂方明确回复。核心系统自动审单不等于人工CAM完成。B版未新增独立TP焊盘，初测使用J1和C6/C8/C9现有焊盘；实物焊后可达性需确认。硬件阶段需要晶振频偏/起振/驱动测量、reader-only配置确认、匹配网络调谐、电流/AGC/读区测试、HAL移植及真实上电/UID/取放测试。现成PN7160模块仅为可选对照。

L2地铜含18个反焊孔的静态Fill。移动通孔焊盘或过孔、改变钻孔/网络/间距后，必须重生成反焊孔与铜面并重跑DRC；当前零错仅对应已保存几何。

35mm、厚2.5–3.0mm只属于通用诊断挂件提案。产品V3卡50mm，厚封装名义2.92–3.06mm，3.5mm占位、4.2mm槽为候选；标签腔1.1mm仍是假设。分别记录完整卡厚和两个线圈之间的距离；按实物标签、胶、载片和翘曲核查`H_gap−H_load≥0.2mm`。

本工程与完整证据留本机。裸板Gerber已做CAM几何核验，两单均已提交并完成0元支付；线圈收银台含运费、税金和手续费均为0，未支付成功页提示的5元预存运费。准确采购清单已交付；1项ERC warning保留，核心人工CAM、排产/发货及硬件仍待核实。未提交或推送Git，未修改共享规划文件。

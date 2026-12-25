# B版设计输入与证据

用户决定（2026-10-10）：自行焊接PN7160裸芯片读卡器；NTAG213用成品标签；读卡器天线分离；核心4层＋线圈2层。只确认验证板结构和层数，没有冻结产品尺寸或授权下单。

| 资料 | 核实版本 | 使用页码（PDF页码） | 来源 |
|---|---|---|---|
|PN7160/PN7161数据手册|Rev4.2，2026-07-22|9订货；15–16引脚；25时钟；31RF；32–34上电；45电源；47时序；50VEN；57封装|[NXP](https://cache.nxp.com/docs/en/data-sheet/PN7160_PN7161.pdf)|
|AN12988硬件设计指南|Rev1.6，2025-05-07|4 HVQFN参考；7–11接口/晶振；14去耦；18–20 CFG2/PMU；21–22 RF布局|[NXP](https://cache.nxp.com/docs/en/application-note/AN12988.pdf)|
|AN13219天线与匹配|Rev1.6，2026-06-25|3–4参考几何；14–17测量；23–29匹配；36–38RX/AGC|[NXP](https://cache.nxp.com/docs/en/application-note/AN13219.pdf)|
|AN13218 RF设置|Rev1.4，2024-07-31|按匹配测量后使用；未冻结寄存器配置|[NXP](https://cache.nxp.com/docs/en/application-note/AN13218.pdf)|
|AN14518晶振设计指南|Rev6.0，2026-04-17|6负载公式；8 EVK寄生；14起振裕量；39–40布局；42 PN7160推荐料号|[NXP](https://cache.nxp.com/docs/en/application-note/AN14518.pdf)|
|NX2016SA系列数据表|2008F_NX2016SA_e，1页|电气表、引脚与推荐land|[NDK](https://www.ndk.com/images/products/catalog/c_NX2016SA_e.pdf)|
|UM11495用户手册|Rev1.8，2025-06-02|21–22 I2C/NCI收发；配置与诊断章节按专项使用|[NXP手册镜像](https://raw.githubusercontent.com/zerobinhi/NFC-RFID-Reader-Design/main/PN7160/datasheet/UM11495.pdf)|

官方www下载路径部分404，已注明cache.nxp.com实际来源；UM11495官方链接未取得，使用注明版本的镜像。下载的PDF在`sources/`，版权归NXP，随D097收入仓库，是否继续公开保存待仓库所有者决定；AN14518与NDK新增材料位置见[电气核对](research/electrical-redesign-audit.md)。嘉立创系统库符号/封装为候选库资料，不等于原厂审核。

开源参考为[19e2k67的PN7160读卡器](https://oshwhub.com/19e2k67/nfc-pn7160-du-ka-qi-rfid-3-3v)（平台详情API许可字段GPL 3.0）及[forlfs的RP2040项目](https://oshwhub.com/forlfs/rp2040-pn7160)（CC BY-NC-SA 4.0）。采用公开原理图、BOM、PCB预览中的连接/布局思路，未直接导入作者原生工程或驱动代码；两个项目许可分别记录。作者额外使用说明与平台许可字段分开保留。作者自述已打板不构成本项目硬件证据，参考匹配参数不能替代本板测量。见[参考审核](research/oshw-reference-review.md)。

| 项目 | 状态与结论 | 剩余工作 |
|---|---|---|
|HVQFN40引脚映射|按Rev4.2核验；旧库37脚误标已纠正，环序与透明顶视图一致；EP地连接软件核对通过|Pin1装配标记、库焊盘/焊膏和实物焊接复核|
|供电域|已核：26/27/31同内部核心域，14/18/22同TX域；外部IO独立|真实电源波形/电流，PMU配置文件审核|
|CFG2|5V输入＋3.3V IO为本轮技术建议|整机供电由总规划协调|
|时钟|Y1为NX2016SA-27.12MHZ-EXS00A-CS06346、CL10pF；C10/11为13pF、±1%、50V NP0初值|本板频偏、起振裕量、驱动及寄生；全范围频率/温漂核实|
|天线结构/层数|用户已确认分离、4＋2层|候选尺寸不冻结成品|
|参考线圈|40×40、4匝、0.4/0.3mm、35µm铜来自表1|本项目底层跨接、接线及壳体阻抗实测|
|RF匹配|160nH/330pF/68pF/100pF/2.7Ω已选准确器件；RF电容±1%、50V NP0，R6/7为C17952、1206、250mW|全部是首轮初值；测L/R/Q与寄生，定值，功耗/电流/AGC/读区测试|
|初版BOM|最终读回36位号、34装配、R10/11 DNP；原理图/PCB/CSV共612项属性及108项PCB getter检查无采购差异，共720项|J1/J2采购规格待核，RF/晶振数值为初值，全表不可下单|
|B版EDA|已保存重开；核心221线段/41过孔/1个L2 GND Fill，两板软件DRC零错；85网表断言、119焊盘赋网通过|每页1项ERC警告未解决；真实硬件未测|
|测量入口|未新增独立TP焊盘；J1及C6/C8/C9现有焊盘可作电源/接口测量入口|焊后可达性、短地探头和实际波形待核|
|RFdetector不使用脚|AN12988第4页HVQFN参考图将23/24/25悬空；本草案同样不连接|reader-only模式配置与本板行为仍待核，不由参考图推断实测通过|
|主机GPIO|未分配|交04资源审查；不依赖模块到货|
|机械边界|V3产品50mm卡；标签腔深度仍是假设|实物标签/胶/翘曲、金属和两线圈总距离|

资料、助手建议、用户决定和实物证据分别记录；EDA和PC测试不能替代真实硬件结果。

最终软件证据见[evidence/README.md](evidence/README.md)，逐器件BOM核对见[B-bom-final-audit.json](evidence/B-bom-final-audit.json)及[B-bom-getter-readback.json](evidence/B-bom-getter-readback.json)。L2地铜含18个反焊孔的静态Fill；移动通孔焊盘/过孔或改变钻孔、网络、间距后须重生成铜面并重跑DRC。

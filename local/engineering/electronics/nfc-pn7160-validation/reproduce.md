# B版通过官方CLI/API读取与复现

本机 .eprj2 编辑数据库含账号表，不随仓库发布。当前可编辑图页源码、网表、BOM和制造包见下表；历史 .epro2 导入包位于 eda/RC07-PN7160-Validation-B_backup/，仅脱敏用户元数据，本轮未重新导入验证。较早导入包不替代后续最终图页源和制造包。

历史本机副本曾保存、关闭并重开核对。对应最终原生源和读回证据为3页原理图、36器件、107连线，核心221线段、41过孔及1个L2地Fill，两板严格DRC均为空数组；原理图保留1项供应商属性ERC警告。这些结果来自原保存副本，不是本次整理后的EDA重新导入结果。



| B版交付文件 | 用途 |

|---|---|

|[B-01原理图源码](eda/B-01-native-sch.esch)、[B-02](eda/B-02-native-sch.esch)、[B-03](eda/B-03-native-sch.esch)|3页官方原生文档源码|

|[B核心PCB源码](eda/B-core-native.epcb)、[B天线PCB源码](eda/B-antenna-native.epcb)|两板原生文档源码|

|[B版ENET](eda/B-pn7160-netlist.enet)|网表断言与拓扑复核|

|[B版初版BOM](eda/B-bom-initial.csv)|准确初值候选、R10/11 DNP、不可下单|

|[B版读回](evidence/B-eda-readback.json)|原生数据、几何、网表和严格ERC/DRC读取|

|[ERC接口作用域核查](evidence/erc-interface/erc-interface-findings.md)|三页检查同一原理图，重复返回1项warning；接口只返回计数，GUI后来定位为27器件供应商属性匹配警告|

|[B版最终BOM核对](evidence/B-bom-final-audit.json)|36器件原理图/PCB/CSV工程内部一致性，共720项；未完成供应商目录逐项核对|

|[B版BOM getter读回](evidence/B-bom-getter-readback.json)|36个PCB `getState_AddIntoBom()`、SupplierPart和Value直接读回|

|[地平面最终审计](evidence/B-persistence-check.json)|L2 GND Fill重开、18孔、区域连通、静态Fill及最终DRC结果|



[GUI原始警告](evidence/erc-interface/B-erc-ui-observation.json)记录致命0、错误0、警告1、信息0；[解释与27器件列表](evidence/erc-interface/B-erc-explanation.json)区分工程文件一致性与供应商目录核对。未自动标准化器件或关闭规则。



以上B版文件已落地；原生数据和保存重开核对通过。无B前缀的既有材料为A版历史证据。



在项目根目录执行以下命令，每条均使用NoProfile和UTF-8。输出目录先在本任务临时批次内创建；示例中的`SESSION`须替换为当次查询的会话ID，不能沿用历史ID。



```powershell

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; node .agents/skills/easyeda-api/scripts/native-client.mjs status"

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; node .agents/skills/easyeda-api/scripts/native-client.mjs open --path '<LOCAL_PROJECT_DATABASE>'"

```



如果打开回执超时，先重新查询status，核实已创建的会话，不要重复打开。`getCurrentProjectInfo()`在本次环境中不能可靠返回；B版读取脚本通过`dmt_SelectControl.getCurrentDocumentInfo()`逐页核对文档UUID及父工程UUID。B版当前工程身份与A版不同；原文件若复制到新路径、迁移或重命名，工程UUID也可能变化。新编辑入口的工程与图页UUID须重新查询，下方既有读取/导出脚本不能直接套用交付副本的原UUID；需先独立核实新身份再调整目标保护，不能直接删掉保护或调用硬编码A身份的旧脚本。



```powershell

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; node .agents/skills/easyeda-api/scripts/native-client.mjs exec --session SESSION --file local/engineering/electronics/nfc-pn7160-validation/scripts/read_design_B.js --output <TASK_TEMP_DIRECTORY>/nfc-redesign-20261010/B-recheck.json"

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; node .agents/skills/easyeda-api/scripts/native-client.mjs exec --session SESSION --file local/engineering/electronics/nfc-pn7160-validation/scripts/export_netlist_B.js --binary <TASK_TEMP_DIRECTORY>/nfc-redesign-20261010/B-recheck.enet"

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; python -X utf8 local/engineering/electronics/nfc-pn7160-validation/scripts/check_netlist.py <TASK_TEMP_DIRECTORY>/nfc-redesign-20261010/B-recheck.enet --output <TASK_TEMP_DIRECTORY>/nfc-redesign-20261010/B-netlist-check.json"

```



B版读回脚本读取器件/焊盘/原理图连线/PCB线段/过孔/铜面/源码、层数并运行严格ERC/DRC，不修改电路。原理图连线、PCB线段和核心焊盘是不同统计；当前107条原理图连线、221条核心PCB线段、119个核心焊盘赋网检查不能混计。保留真实ERC警告和DRC错误，不关闭规则获取零错。结果已另存[B-core-drc.json](evidence/B-core-drc.json)、[B-antenna-drc.json](evidence/B-antenna-drc.json)、[B-netlist-check.json](evidence/B-netlist-check.json)、[B-pcb-net-map-check.json](evidence/B-pcb-net-map-check.json)及[B-erc-summary.json](evidence/B-erc-summary.json)。



```powershell

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; node .agents/skills/easyeda-api/scripts/native-client.mjs exec --session SESSION --file local/engineering/electronics/nfc-pn7160-validation/scripts/export_schematic_png_B.js --binary <TASK_TEMP_DIRECTORY>/nfc-redesign-20261010/B-schematic.zip"

```



此前PNG接口返回的二进制实际为含三张PNG的ZIP，不能按MIME直接认定文件类型。B版3张原理图PNG已经导出为`evidence/B-schematic-page-1.png`至`B-schematic-page-3.png`。复跑时检查实际文件头、解包并按页名保存；图像审阅状态见综合结果。此前V4.1.60字体探针表明`sch_PrimitiveAttribute.modify({fontSize:0.07})`在原生NET属性中写入约7；后续版本仍需据读回确认，不能只看传参。



PCB辅助图可脱离EDA，按B版保存读回中的板框、焊盘、线段、过孔和铜面再生成，需要本机Python及matplotlib。B版渲染脚本默认读取`evidence/B-eda-readback.json`，输出`evidence/B-pcb-routed-preview.png`；避免用固定读取A证据的旧渲染脚本。



```powershell

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; python -X utf8 local/engineering/electronics/nfc-pn7160-validation/scripts/render_redesign_B.py"

```



PCB辅助图已生成，属于读回数据绘图，不是EDA截图或RF模拟；文件非空并已由主Agent完成桌面目视QA。B版官方导出和保存重开读回已完成。



L2=Inner1（EDA层15）的GND铜面包含静态Fill及18个反焊孔。仅重新读取或运行图片渲染脚本不会自动重建地铜；移动通孔焊盘/过孔、改变钻孔/网络/间距后，必须重生成反焊孔/Fill、保存读回并重跑严格DRC，确认新的孔铜间距与连接。



地平面材料位于`evidence/ground-plane/`：`ground-plane-B.json`为几何计划，`apply-ground-plane-B.js`为官方API应用脚本，`execute-ground-plane-B.mjs`为分阶段执行器，`B_L2_GND.manifest.json`记录归属，`final-geometry-B.json`和`ground-plane-B-audit.json`记录最终几何与审计。原始plan坐标是保存前数据；若工程再次变化，必须用新的读回生成新plan，不能直接复用旧apply脚本。



PC诊断编译与测试入口见`diagnostic/README.md`。晶振和RF器件已有首轮准确候选，但数值仍需实际频偏、阻抗、功耗、电流、AGC和读区测量；J1/J2采购规格未定，BOM不可下单。真实上电与取放按`validation-plan.md`执行。



2026-10-11裸板打样输入见`fabrication/README.md`及`free-sample-manifest.json`。核心板保留已落盘系统库的0.8mm J1孔；一次API内存改孔导出过1.0mm文件，但磁盘副本重载仍为0.8mm，因此1.0mm中间文件未用于交付。天线3个对象的跨匝修正已保存，`evidence/fabrication/B-free-persisted-board-readback.json`记录新副本载入后的实际源码。最终核心Gerber从该副本导出，与原核心几何一致；制板ZIP删除重复Via钻孔子集及不适合作钢网的整窗GTP，保留原始官方ZIP便于复核。


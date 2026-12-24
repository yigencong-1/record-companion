# B 版 ERC 接口核查

检查时间：2026-10-11。只读检查最新磁盘工程的独立副本；未修改原理图、PCB、设计规则，未保存副本，未关闭其他人的会话。

## 已核结论

现有“每页 1 项 warning，共 3 项未解决”的说法不准确。三页属于同一原理图 `Schematic1`（UUID `448c6c5f80763b43`）。当前安装版本的 ERC 对当前原理图及其所有图页执行检查，切换三个图页分别调用接口，得到的是同一次检查范围的三个重复计数。能够确认的是 **Schematic1 严格检查有 1 条 warning**；后续GUI已定位为跨三页27个器件的供应商属性匹配警告，见下文。

独立副本的三次运行均返回 `[{"type":"warn","count":1}]`，严格布尔模式均返回 `false`。完整结果见 [check-pages.json](check-pages.json)。调用中的 `includeVerboseError=true` 确已传入；回执只有 `type/count`，没有规则名、警告文本、net 或关联图元。

## 当前安装实现为何无法返回详情

客户端为 `4.1.60.198f38ab`，`pro-api 0.3.38.25cc6d44`，`pro-ui 4.1.62.5e01457f`，`pro-sch 4.1.54.bfdf9a4d`。

- `api.js` 的 `SCH_Drc.check()` 把三个参数原样传给 `extensionApi.SCH_Drc.check`。
- `ui.js` 的 `BFt.check()` 调用 `jn("checkERC", userInterface)`，随后在详细模式下自行生成 `[{type:"fatalError",count:...},{type:"error",count:...},{type:"warn",count:...}]`。它没有返回底层警告文本或关联对象。参考文档中的 `ISCH_DrcError.rule/primitives` 与本安装实现不一致。
- `sch.js` 的 `_U()` / `sch-main.js` 的 `J8()` 从当前图页提取原理图范围前缀，检查其所有 `sheets`，而不是仅当前页；日志通过 `bottomBarLog` 发布到 `schDrcLog`。
- 官方 `SYS_Log.sort()` 读取普通 `Log` 面板，未提供 `schDrcLog` 参数。实际调用返回空数组，即使启用 ERC `userInterface=true` 也不取得 ERC 详情。见 [check-log-access.json](check-log-access.json)。

以上实现摘录及文件位置、字符偏移保存在 [installed-erc-implementation.json](installed-erc-implementation.json)。接口测试脚本为 [check-pages.js](check-pages.js)、[check-log-access.js](check-log-access.js)。

## 后续GUI定位结果与制板影响

主Agent随后在可见B编辑器运行 Design > Check DRC，并从结果面板取得[原始accessibility文字](B-erc-ui-observation.json)：**致命0、错误0、警告1、信息0**。唯一警告为“元件的属性与供应商编号不匹配。，建议使用器件标准化”，关联27个器件：U1、J1、R1–R5、Y1、C10–C11、L1–L2、J2、C18–C19、R6–R11、C12–C17。其余C1–C9未列入本条。

当前安装规则名为 **ATTRMATCHCODE**。只读源码显示该规则调用 dPe，再经 sch/getDeviceStandardizationWaitDeterminedRes 获取需标准化对象；所查前端只给出关联器件，未给出具体差异键。源码摘录、27器件当前Name/Value/MPN/SupplierPart/DNP见[结构化解释](B-erc-explanation.json)。

不少Name字段含功能或调谐状态描述，但尚未逐个取得供应商原始字段，不能把27项全部归为名称差异，也不能排除其他电气或采购字段差异。现有720项BOM PASS证明原理图、PCB、CSV内部一致性，不代替供应商目录逐项核对；历史BOM审计中的旧逐页警告措辞保留为原始记录。

已定位规则属于供应商属性匹配，不是悬空引脚或网络连接警告。它不推翻单独核验的PCB DRC及Gerber几何，但采购属性一致性仍待复核，严格ERC仍保留 **1条warning**。不自动标准化、替换器件或删掉描述属性消计数；保持R6/R7为2.7Ω/250mW/C17952（不恢复错误旧料C47782）、R10/R11 DNP、晶振与RF初值候选。真实硬件未测。

## 当时的最短人工定位步骤（后续已执行）

1. 在可见编辑器打开 B 工程的任意一页，运行“检查 DRC/ERC”。只需检查一次。
2. 打开底部“原理图 DRC/设计规则检查”结果面板并筛选“警告”。
3. 展开唯一的 warning，复制整条文字；点击其对象链接使编辑器定位，记录图页名称、器件位号与引脚/网络。可保存结果面板截图作为证据。

上述步骤后来已取得原始文本和27器件列表；后续工作是按位号核对供应商标准字段，再判断是否需要修正。不关闭规则或删掉对象消除计数。

## 会话范围

用户提供的 `69d82f81-396d-4f66-bb3a-545e9872dec5` 只读查询超时，未关闭该会话。实际核查使用自行创建的 headless 会话 `49f5fe4a-88b5-46c8-b178-88a983988ca5`，其工程副本为 `RC07-B-erc-readonly.eprj2`，工程 UUID `cec94cd4c3e030ec513b687f2d4dfc97aa5782930656346f855680d737863ae9`。

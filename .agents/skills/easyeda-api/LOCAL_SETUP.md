# Record Companion：嘉立创EDA项目级接入

## 安装范围

- 工作区：`<WORKSPACE>`；Skill：`.agents/skills/easyeda-api/`。
- 来源：只读资料库 `<REFERENCE_LIBRARY>/.agents/skills/easyeda-api` 的项目快照，上游版本 `1.1.28`。
- 保留410份入口、执行脚本、完整API参考、源码格式、扩展指南、`package.json`和锁文件。排除`node_modules/`、`.runtime/`、历史连接验证记录和旧工程；源目录不修改。
- 仅项目级实体副本，不创建全局Skill、目录联接、MCP配置或注册。项目级快照随仓库交接，运行缓存与机器配置不提交。
- 工程目标、会话、图页与设计约束都以本项目当次任务为准。上游参考中的STM32等示例仅用于说明API，不是本项目的主控或电路要求。

当前接入只安装并查询连接，不创建、打开、保存、修改或导出原理图/PCB。已有嘉立创会话属于当前客户端，不自动视为本项目工程。以后操作设计须先核对目标，并按独立硬件实现任务的范围执行。

## 调用入口

在本项目对话中使用`$easyeda-api`显式调用，也可按任务自动匹配。以实际加载的`SKILL.md`所在目录定位脚本，不依赖其他项目或历史会话。

从项目根目录直接查询连接：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; node '.agents/skills/easyeda-api/scripts/native-client.mjs' status"
```

优先设置任务进程的 LCEDA_EXECUTABLE；否则从 PATH 查找 lceda-pro.exe。脚本要求Node.js 18+，直接CLI不需要npm依赖或网关桥接。

## 官方CLI与本地工程

用同一PowerShell进程查询当前会话和已安装版本的API签名：

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$edaSkillRoot = (Resolve-Path '.agents/skills/easyeda-api').Path
node (Join-Path $edaSkillRoot 'scripts/native-client.mjs') status
node (Join-Path $edaSkillRoot 'scripts/native-client.mjs') doc api --class-name DMT_SelectControl --method-name getCurrentDocumentInfo
```

后续工程任务按用户指定的实际文件调用`open --path '<本次工程.eprj2绝对路径>'`。每次重新查询会话并读取`dmt_SelectControl.getCurrentDocumentInfo()`，核对工程UUID、文档UUID和类型后再操作；这里不保存可直接沿用的会话UUID。`.eprj2`为本地工作数据库，`.epro2`为导入工程包。

任务脚本与临时输出放`<TASK_TEMP_DIRECTORY>/<任务批次>/`。`exec --session '<查询得到的当前会话>' --file '<任务脚本绝对路径>' --output '<结果绝对路径>'`接受异步函数体，可使用`await eda...`和`return`，自动使用`--ext-uuid eda`。复杂任务可导入`native-client.mjs`的`invoke()`、`runCli()`、`report()`；API超时上限60000 ms。指定输出路径，避免把长结果落入Skill的`.runtime/`。

修改与导出遵循[SKILL.md](SKILL.md)的目标核对和验证规则；此处说明调用方式，不授予修改现有工程的权限。二进制结果用`--binary`落盘，不把Base64打印到终端。

## 普通在线窗口：按需启用

在线窗口使用官方Run API Gateway扩展并开启“允许外部交互”。本地CLI会话与在线窗口连接分别验证。本次未安装`ws`、未启动网关桥接；仅在实际需要在线API时，在本项目副本目录按锁文件安装：

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$edaSkillRoot = (Resolve-Path '.agents/skills/easyeda-api').Path
Push-Location $edaSkillRoot
try { npm.cmd ci --ignore-scripts --no-fund --no-audit } finally { Pop-Location }
& (Join-Path $edaSkillRoot 'scripts/windows-bridge.ps1') -Action start
node (Join-Path $edaSkillRoot 'scripts/codex-client.mjs') status
```

桥接监听`127.0.0.1:49620–49629`。只有窗口列表非空且`edaConnected`有效，才表示在线API连接可用；桥接启动成功本身不算编辑器连接通过。多窗口明确使用`--window '<当前窗口ID>'`。

发现已有桥接时先核对来源及使用状态，不重复启动或停止其他项目服务。仅对本项目新启动且确认不再使用的桥接运行同一`windows-bridge.ps1 -Action stop`。依赖和运行缓存仅由后续按需执行产生，不来自资料库复制。

## API使用注意

- 使用已安装版本的`doc api`核对签名、单位、异步返回和支持范围；`pcb_*`与`sch_*`对应不同文档类型。
- 原理图与PCB坐标单位不同，见入口说明；设计规则来自实际工程，不能套用参考示例。
- `getCurrentProjectInfo()`无法完成时，可结合当前文档`parentProjectUuid`与`getProjectInfo(uuid)`核实目标，不靠历史会话猜测。
- 保存回执与内存读回不证明持久化。后续修改需按范围保留恢复点，并在必要时重开核验；导出文件需检查实际类型、单位和有效内容。
- `doc api`使用类名，例如`DMT_EditorControl`，实际API实例为`eda.dmt_EditorControl`。长DRC和文件结果输出到任务目录，避免完整二进制日志。

## 本次验证：2026-10-09

Node.js `v24.14.1`；项目直接脚本`native-client.mjs status`退出码0，`ok=true`。官方CLI诊断`connected=true`、版本`4.1.60.198f38ab`、`versionMatch=true`、`resultChannel=true`；会话查询成功，发现1个`alive`会话。未操作该会话的设计内容，也未验证本项目电路或PCB。

使用桌面应用同版本Codex的独立只读进程调用`skills/list`，指定本工作区并设置`forceReload=true`：返回唯一`easyeda-api`入口，`scope=repo`、`enabled=true`，发现错误数0；Skill格式校验通过。桌面应用控制套接字本次不可连接，因此此项通过同版本独立进程验证，不代表当前已开始的模型轮次重新注入了技能列表。后续对话可显式调用；发现机制见[官方Skill文档](https://developers.openai.com/codex/skills/)。

410份安装文件中，408份与源文件内容一致，仅`LOCAL_SETUP.md`与`README.zh-Hans.md`调整了本项目说明；脚本、API/格式资料和两份package文件保留原内容，无目录联接。只读发现探针与必要结果保留在`<TASK_TEMP_DIRECTORY>/easyeda-install-20261009/`供复现；本次未启动在线桥接、注册MCP或修改任何原理图/PCB。

官方来源：[客户端CLI](https://github.com/easyeda/easyeda-client-cli)、[API Skill](https://github.com/easyeda/easyeda-api-skill)、[Run API Gateway](https://github.com/easyeda/eext-run-api-gateway)。

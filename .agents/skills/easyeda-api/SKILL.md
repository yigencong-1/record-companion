---
name: easyeda-api
description: 通过嘉立创EDA专业版官方CLI/API读取、修改原理图和PCB，管理符号、封装及工程，运行ERC/DRC并导出工程、BOM、Gerber和图片。用于实际操控嘉立创EDA或开发其扩展；无需MCP，不绑定特定板卡或工程。
license: MIT
metadata:
  author: JLCEDA
  upstream_version: "1.1.28"
  local_revision: "2026-10-09-cli"
  compatibility: Windows, Node.js 18+, 嘉立创EDA专业版；当前CLI已验证V4.1.60。
---

# 嘉立创EDA操作

先读 [LOCAL_SETUP.md](LOCAL_SETUP.md)，按 Skill 文件所在目录定位脚本；不要依赖当前项目的工作目录。优先使用官方 CLI/API。现有 MCP 适配器已删除，不注册或启动 MCP。普通在线窗口需要官方网关和桥接，本地 `.eprj2` 操作不需要它们。

## 连接与目标

- 本地工程：`scripts/native-client.mjs status` 查询当前会话。未打开时使用 `open --path`；回执异常先查会话，避免重复打开。查已安装客户端的 `doc api` 获取签名。
- 在线工程：需要时启动 `scripts/windows-bridge.ps1`，使用 `scripts/codex-client.mjs status` 查询窗口。桥接存活不代表编辑器已连接；多窗口明确指定 `--window`。
- 每次开始或客户端重启后重新查询会话、工程和图页。先读取 `dmt_SelectControl.getCurrentDocumentInfo()`，核对工程 UUID、文档 UUID 和类型，再操作。不得沿用其他项目的目标、会话、网络名或设计规则。
- 用用户指定的工程及交付路径。项目的一次性脚本和验证输出放在 `E:/tmp/<项目名>/<任务批次>/`；不在 Skill 目录放工程、凭据或任务文件。

## 操作与验证

1. 读取当前设计和约束。首次使用某个接口时核对完整签名、单位、返回值和异步行为；已安装版本的 `doc api` 优先于旧参考资料。
2. 修改前保留与变更相称的恢复点，异步方法使用 `await`。`pcb_*` 操作需要 PCB，`sch_*` 操作需要原理图。跨图页操作逐次激活并核对目标。
3. PCB 坐标单位为 mil：1 单位 = 0.0254 mm。原理图为 0.01 inch：1 单位 = 0.254 mm。不要混用；尺寸和制造规则取自当前工程，不套用历史板卡参数。
4. 执行后保存、读回、按变更运行 ERC/DRC 和几何/网络检查。需要证明持久化时关闭重开核对；`save: true` 或内存读回不能单独证明已落盘。源码提交只作用于已核实的当前图页。
5. 导出图片或二进制用 `--binary`，长 JSON 用 `--output`，避免输出 Base64。检查实际文件类型及非空结果：原理图 PNG 接口可能返回 ZIP，官方 BOM/CPL 可能是 UTF-16LE 的 Tab 分隔文件。
6. 区分已保存、软件检查通过和实板测试。保留真实警告及原因，不为得到零错误而关闭规则或清除供应商属性。

复杂操作可在任务 `.mjs` 中导入 `native-client.mjs` 的 `invoke()`、`runCli()`、`report()`，或 `gateway-client.mjs` 的 `runGateway()`；简单操作直接使用命令行。保留已有授权范围，操作能力仍由官方接口、账号和工程权限决定。

## 按任务查资料

| 任务 | 资料 |
| --- | --- |
| 查询模块和方法 | [API 索引](references/_index.md)、[签名速查](references/_quick-reference.md)，再读取相关 `classes/`、`interfaces/`、`enums/` |
| 直接分析或生成工程源码 | [格式索引](format/index.md)，按需读 `project/`、`schematic/`、`pcb/` |
| 开发嘉立创扩展 | `guide/`、`user-guide/`；[上游工作流参考](UPSTREAM_GUIDE.md) 中的类型和扩展模式按需使用 |

上游参考中的旧启动流程和历史连接记录不是当前执行入口。本技能仅安装在当前项目的 `.agents/skills/easyeda-api/`；自动匹配保持开启，用户也可用 `$easyeda-api` 显式调用。新项目需要另行安装项目副本，不建立全局入口或全局 MCP 注册。

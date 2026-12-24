# 嘉立创EDA API Skill

[English](README.md)

通过嘉立创EDA专业版官方 CLI/API 操作原理图、PCB、器件库和工程，不使用 MCP。操作规范见 [SKILL.md](SKILL.md)，Windows 接入与项目安装见 [LOCAL_SETUP.md](LOCAL_SETUP.md)。

本地 `.eprj2` 工程使用 `scripts/native-client.mjs`，需要 Node.js 18+ 及支持 CLI 的客户端。普通在线窗口另外需要官方 Run API Gateway 和按需桥接；只有桥接需要 `npm install --ignore-scripts --no-fund --no-audit` 安装 `ws`。

Skill 只安装在当前项目的 `.agents/skills/easyeda-api/`。新项目另行安装自己的副本，复制时排除 `node_modules/`、`.runtime/` 和项目历史材料；需要在线桥接时再安装 `ws`。不建立全局入口或 MCP 配置。操作时从实际 Skill 路径定位脚本，并重新核对目标工程和会话。

[完整 API 参考](references/_index.md)、[源码格式](format/index.md)和扩展开发指南保留，无需执行构建或打包命令。旧长篇工作流保留在 `UPSTREAM_GUIDE.md`，旧 README 在 `guide/upstream-readme.*.md`；它们是通用上游参考，不作为当前启动入口或项目设计约束。历史验证记录和旧工程未复制；本项目的安装范围及连接结果见 `LOCAL_SETUP.md`。

# Record Companion 项目约定

## 项目边界

- 本仓库是 Record Companion 的唯一 Git 根，公开主分支为 main。
- 所有者已要求将完整项目资料交给 Claude 规整结构、梳理任务与分工，并通过 PR 交付。产品资料、技能快照、固件/电子/网页/结构工程、验证记录、材料基线、协作摘要和历史研究均纳入 main。
- API Key、令牌、密码、Cookie、私钥、账号数据库、机器专用配置和可重建构建缓存不进入仓库。原文件可以在本机保留；敏感账号数据库以相应的原生源码、导出文件和脱敏证据替代。
- 项目级技能位于 .agents/skills/；local/包含经检查的项目工程和交接资料。不能把入库理解为已购买、硬件通过或制造放行。
- 参考资料库只读查阅；采用的材料记录来源、版本和许可。

## 从哪里开始

先读 README.md、CLAUDE_HANDOFF.md、TASKS.md、product/plan.md 和 CONTRIBUTING.md。涉及产品决定、接口与验收时，再查 product/decisions.md、product/interfaces.md、product/validation.md 和对应 features/。

- 软件唯一主入口：firmware/simulator/
- 补充仿真：firmware/simulations/playback-controller/
- L3 结构研究：mechanical/studies/l3-v01/
- 原生 SolidWorks 与模块工程：local/engineering/
- 材料历史观察：local/materials/inventory.md

## 协作与证据

从 main 创建普通工作分支，通过 PR 提交。每项事实保留来源和状态；PC 测试、编译、烧录、EDA 检查、CAD 保存/导出均不能替代硬件、声学、RF、制造或使用体验验收。修改时沿用已有决定和验收编号，更新原维护位置及相对链接。

使用 UTF-8。提交前检查内容、许可、链接、凭据、账号数据库和机器路径；不要用强制添加绕过排除规则。不修改参考资料库或 Codex 内部数据库。

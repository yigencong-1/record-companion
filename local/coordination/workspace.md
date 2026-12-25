# 工作区与交接状态

当前项目对应公开仓库 yigencong-1/record-companion，接手基线为 main。软件主入口是 firmware/simulator/，补充仿真在 firmware/simulations/playback-controller/；模型主线是 mechanical/studies/l3-v01/的 L3 v0.2。

完整工程已按专业移到 firmware/、hardware/、mechanical/，新旧路径对照见 [local/README.md](../README.md)。材料观察见 local/materials/inventory.md，技术事实和验收分别见 product/decisions.md、product/validation.md。

所有新工作从 main 创建普通分支，通过 PR 提交。local/archive/用于追溯；旧分支名、会话编号和旧操作限制是历史记录，不作为本次接手命令。机器配置、App 会话入口、账号数据库与凭据留在本机。

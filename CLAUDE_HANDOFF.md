# Record Companion 完整仓库交接

项目所有者希望接手者核对资料、规整目录、梳理任务和分工，并通过 Pull Request 提交。入口是 main，不依赖旧交接分支。

首轮整理已经完成：工程按专业归位，职责、优先级与依赖见 [TASKS.md](TASKS.md)，各模块做到哪一步见[证据状态总览](product/validation.md#证据状态总览)，本轮检查记录见 V025、V026。

## 继续工作时

1. 先读 AGENTS.md、README.md、TASKS.md、product/plan.md，再按需核对 product/decisions.md、product/interfaces.md 和 product/validation.md。
2. 从 TASKS 的 P0 任务里选一项，保留有效决定、来源、许可与验证边界；“等仓库主人决定”的事项先不动。
3. 改动状态时同时更新证据状态总览和对应的 V 编号。
4. 从 main 创建工作分支，提交可审阅的 PR，说明实际变更、验证命令和未完成项。

## 工程范围

| 位置 | 内容 |
|---|---|
| product/、features/ | 产品范围、决定、接口、验收及专项 |
| firmware/simulator/ | 软件唯一主开发入口 |
| firmware/simulations/ | 补充仿真与证据 |
| firmware/prototypes/ | 音频板固件及固定依赖、音频辅助工程、HXB 外设 |
| web/prototype/ | 本体与网页交互原型 |
| mechanical/studies/、mechanical/archive/ | L3 主线与原生 SolidWorks 工程；V1–V3 历史研究 |
| hardware/prototypes/ | PN7160 读卡器 EDA 与诊断 |
| firmware/archive/ | 历史仿真与完整测试夹具 |
| .agents/skills/ | 项目级技能快照、脚本、参考资料和本地接口修正 |
| local/materials/、local/coordination/、local/archive/ | 材料观察、协作职责和历史资料 |

账号数据库、真实凭据、本机绝对路径、机器配置和可重建构建缓存留在本机。项目的可编辑源文件、必要依赖、模型及验证资料均按各自状态交接。

## 已知技术状态

- 软件主版本历史回归为70项通过，补充工程47 PASS、3 DEFERRED。
- L3 v0.2为结构主线，共53件，仍是未制造研究；V1–V3保留为历史参考。
- PN7160 B版有EDA/DRC和12项PC诊断证据；HAL、RF及可靠读卡仍待实物验证。
- 音频板有构建、烧录与诊断证据；SD播放、WAV/MP3发声和稳定性未完成。

事实以工程 README、product/decisions.md 与 product/validation.md 为准。文件入库、PC测试、编译、烧录、CAD保存或EDA检查都不能替代硬件、声学、RF、制造和体验验收。不采购、不改只读参考库、不直接改写 main。

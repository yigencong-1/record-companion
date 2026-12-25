# 本地资料

`local/` 存放材料观察、历史协作记录和归档。工程已于2026-12-24移到各专业目录，历史文件中的旧路径按下表对应。整体范围见根目录 [完整交接说明](../CLAUDE_HANDOFF.md)。

| 旧路径 | 现在的位置 |
|---|---|
| `local/engineering/electronics/nfc-pn7160-validation/` | `hardware/prototypes/` |
| `local/engineering/electronics/hxb-peripherals/`、`s3-audio-validation/` | `firmware/prototypes/` |
| `local/engineering/mechanical/l3-integrated-sw-20261014/` | `mechanical/studies/` |
| `local/engineering/mechanical/enclosure-concept*/` | `mechanical/archive/` |
| `local/engineering/software/playback-controller-sim/` | `firmware/archive/` |

当前工作基线与入口见[工作区说明](coordination/workspace.md)。

| 位置 | 用途 |
|---|---|
| `coordination/` | 当前工作基线、会话启动卡、主控提示和本机App/Git说明 |
| `materials/` | 实物库存、工具、私人素材、采购和打印条件 |
| `archive/` | 必要迁移状态、旧Git恢复数据和图形素材；按需查阅 |

准确器件型号、能力缺口、技术结论与测试结果继续在 `features/`、`product/` 和相应工程维护；这里的库存、订单及工程材料随本轮一并交接，历史记录按时间和证据判断。

`archive/legacy-root-20261008/`里与`assets/concepts/`逐字节相同的8张概念图已在2026-12-25删除，只保留内容不同的`first-round-concepts.svg`。

旧长篇讨论和重复日志已清理，已完成的目录评审稿不再单独维护。后续直接更新现行文件，保留重要决定、选型依据和实际测试证据。

真实API Key、访问令牌、密码、Cookie和私钥放在仓库外受控配置或进程内；`local/` 不是凭据保险箱。一次性脚本、中间文件和临时检查仍放在约定的独立临时目录，不堆入本目录。

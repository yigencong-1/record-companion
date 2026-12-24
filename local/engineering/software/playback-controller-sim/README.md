# RC-08 播放与内容软件仿真

2026-10-10，当前实现`0.2.2-batch2`；共同规格基线`5262430cb385316403daadc68f4142c04d6f2259`加本对话用户确认的两条行为（见BATCH2_PLAN末尾）。复用首批控制器，补入内容、保存与文件发布。Python标准库，无额外依赖；FakeAudio只记录命令，无真实发声，FakeNFC只接收可信事件。

## 实际结果与工程入口

| 验证 | PASS | FAIL | UNRESOLVED | DEFERRED | 证据 |
|---|---:|---:|---:|---:|---|
| 0.1.2首批原始结果 | 25 | 0 | 1 | 6 | [原始summary](evidence/run-20261010-batch1-final/summary.md)，源保存在[原版本](versions/0.1.2-batch1/) |
| 0.2.1首批回归 | 25 | 0 | 1 | 0 | [回归summary](evidence/run-20261010-batch1-regression-after-batch2/summary.md) |
| 0.2.1第二批 | 19 | 0 | 1 | 3 | [第二批summary](evidence/run-20261010-batch2-final/summary.md) |
| 0.2.2首批回归 | 26 | 0 | 0 | 0 | [确认后首批summary](evidence/run-20261010-batch1-confirmed/summary.md) |
| 0.2.2第二批 | 21 | 0 | 0 | 3 | [确认后第二批summary](evidence/run-20261010-batch2-confirmed/summary.md) |

最新两批合计47 PASS、0 FAIL、0 UNRESOLVED、3 DEFERRED，来自两个独立执行包。X01–X12所列确定序列及两项新确认路径均已执行；不表示全部L/C/E、完整R2或实物验收完成。原0.2.1源码/文档保存在versions/0.2.1-batch2，历史未决结果未覆盖。

| 文件 | 用途 |
|---|---|
| [controller.py](controller.py) | 原ABC/停止控制器、活动快照、坏曲版本屏蔽/有界跳过、内容操作和引用占用 |
| [content_store.py](content_store.py) | 真实SQLite配置/提交/原回执事务，WAV校验/不可变文件版本，抽象UI通知排序 |
| [scenarios.py](scenarios.py) | 原首批独立期望与RAM夹具；原DEFERRED表供历史复现，当前第二批由新场景表接管 |
| [batch2_scenarios.py](batch2_scenarios.py) | X07–X12与文件/进程中断独立断言 |
| [process_worker.py](process_worker.py) | 子进程写入、事务屏障、启动盘点与重启检查 |
| [run.py](run.py) | 分批/单case执行与证据导出，拒绝覆盖已有输出目录 |
| [BATCH2_PLAN.md](BATCH2_PLAN.md) | 实现前写下的期望、持久化边界和故障点 |
| [CONTRACT.md](CONTRACT.md) | 当前状态/事件/命令交接及03/04适配要求 |

```mermaid
flowchart LR
    N["可信取放与读卡健康"] --> C["复用控制器：会话、选择、停止锁"]
    U["本体和网页语义命令"] --> C
    C --> D["真实SQLite：配置、提交序号、原回执"]
    W["合成WAV：完整校验与同步"] --> D
    D --> Q["成功提交：资格解锁与最新通知"]
    Q --> C
    C --> A["FakeAudio命令记录"]
    A --> E["带session、operation、媒体版本的回调"]
    E --> C
    K["独立进程中断与重启"] --> D
    C --> R["实际轨迹与断言证据"]
    D --> R
```

## 复跑

需要Python3.10及以上，本次实际Python3.13.5。在本工程目录执行，输出目录须未存在：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; python -B run.py --batch 2 --output evidence/rerun-batch2"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; python -B run.py --batch 1 --output evidence/rerun-batch1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; python -B run.py --batch all --output evidence/rerun-all"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; python -B run.py --batch 2 --case PROC-TXN --case PROC-MEDIA --output evidence/rerun-process"
```

退出码0表示执行的确定断言无FAIL，UNRESOLVED/DEFERRED仍保留。断言/运行失败返回1，参数错误或输出已存在返回2。原版本可在`versions/0.1.2-batch1/`用其run.py复跑，勿覆盖历史证据。

完整证据包含`summary.md`、`results.json`（版本、源指纹、断言数、状态）、`traces.jsonl`（前后状态、引用、回执、PID/屏障/退出码/恢复快照）。第二批`files/<case>/`保留真实SQLite、合成WAV、候选文件和子进程任务作为复现材料。超过64KiB的JSONL按case及必要字段读取。

## 验证范围与未决项

PROC-TXN在写配置前、配置后、回执后、COMMIT前、COMMIT后五点终止进程，用独立进程恢复；PROC-DUP验证处理中重复仅提交一次。PROC-MEDIA在文件同步后/目录写后/提交后中断，验证目录指针和完整文件一致、旧真实句柄仍读原内容。PROC-BOOT终止已运行C的进程，重启后保存配置保留、模式/音频不恢复、已有片等明确PLAY。PROC-PARTIAL的真实半文件重启后仍未发布。写失败与ENOSPC为软件注入，未填满本机磁盘。

| 状态 | 内容 |
|---|---|
| 已确认并PASS RC-08A-01 | 新有效B/C完整替换旧模式，新模式结束不自动恢复旧模式；预检失败保留旧模式，实际启动失败不回滚 |
| 已确认并PASS RC-08B2-01 | 全坏后明确PLAY，从当前选曲沿活动快照原顺序寻找可播曲，找到后0:00播放；无可播曲仍停止；修复本身不自动发声 |
| DEFERRED SD-POWER | 真实SD/FAT、电源中断与ESP32恢复；PC kill/restart不能代替 |
| DEFERRED REAL-ADAPTERS | 03/04真实回调、取放、保护阈值、HTTP/屏刷和IO并发；1000ms只为模拟参数 |
| DEFERRED CODEC-MP3 | 实际MP3校验/解码，本机发布器仅验证合成PCM WAV |
| 接口待落实 | request_id命名空间/保留期、失败请求是否持久回放、重复歌单项、PAUSED/STARTING/STOP_ERROR中NEXT、PREV/音量/特殊行为、删除后媒体回收 |

## 保留的失败证据

首批[导出失败](evidence/initial-export-failure.md)、[行为回归失败](evidence/regression-before-fix/summary.md)与原最终结果均保留。第二批[首次导出失败](evidence/run-20261010-batch2-initial/export-failure.md)因set序列化遗漏退出1，目录保留当时source、results和部分轨迹，不作完整验收包。0.2.1修复导出，并补测“运行后下一首打开失败跳过、首次启动失败不跳过”，最终两批退出码均0。

03/04只用[当前契约](CONTRACT.md)，由总规划协调。工程与原始证据只留本机；本轮未改公共文档、板级工程或共享入口，未切分支、提交、推送、开PR或向其他对话发消息。

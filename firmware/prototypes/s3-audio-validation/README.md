# 08 音频板：本机工程与接入入口

日期：2026-10-10。用户本轮要求**先搞工程、暂不接板**。原型继续保留在 `firmware/prototypes/s3-audio-board/`，作为原型源码交接；本目录存运行入口与源码回归脚本。机器配置和构建缓存保留在本机。

后续接入更新：用户已确认单独连接音频板，COM8读取到16MB Flash；现有v2重新构建、烧录校验、运行命令及无卡播放保护通过。尚无TF卡，读卡、解码与发声待补；麦克风硬件已复核但固件未启用录音。实际范围和原始证据见[首次接入检查](board-check-20261010.md)。上文“暂不接板”为先前工程准备阶段要求，不再代表当前接入状态。

## 本轮完成的工程准备

- 固件 v2：单声道 WAV/MP3、SD 检查、音量和三键，明确 `play/pause/resume/stop` 与诊断 `toggle`。`next` 明确返回不支持，歌单选曲由 02 行为层后续接入。
- 同一 ESP-IDF v5.5.2 和锁文件；局部替换 GMF 0.7.6 文件读取器，保持原依赖缓存未修改。
- `check-file-reader.py`：抽取原版/修正版的真实读取函数，编译后注入正常和失败返回值；验证 8 个场景，3 条原版错误路径经修正通过。不是 ABC 行为模拟，也不访问 SD/串口。
- 短测试音保留在 `<TASK_TEMP_DIRECTORY>/s3-audio-first-test/20261009/fixtures`；30 分钟测试音在 `<TASK_TEMP_DIRECTORY>/s3-audio-first-test/20261010/fixtures-long`。两个目录的文件均为人工合成音，没有私人音乐；不直接写入用户卡。

## 可复跑命令

在仓库根目录运行，只做构建，无烧录步骤：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File firmware/prototypes/s3-audio-validation/build.ps1
```

脚本从IDF_PATH、IDF_TOOLS_PATH、IDF_PYTHON_ENV_PATH读取本机环境，或通过参数覆盖；干净 SDK 从 v5.5.2 提交 `30aaf645...` 及准确子模块提取。保持该目录以支持本次构建缓存，不移动运行文件。新环境按原型 README 安装同版 SDK。

源码读错误回归：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; & $env:IDF_PYTHON_ENV_PATH/Scripts/python.exe 'firmware/prototypes/s3-audio-validation/check-file-reader.py' --output-dir '<TASK_TEMP_DIRECTORY>/s3-audio-first-test/20261010/reader-regression'"
```

最终构建日志 `<TASK_TEMP_DIRECTORY>/s3-audio-first-test/20261010/build-v2-final.log`，读错误回归输出 `reader-regression.txt`。原始长日志留在构建临时目录；脱敏后的阶段结论在原型 `evidence/2026-10-10.md`，不把本机路径带入公开工程。

## 接入时才落实的直接缺项

| 项目 | 当前证据 | 接入所需 |
|---|---|---|
| 板型 | 用户已找到音频板；资料是原理图 1.1 | 实物 PCB 丝印/修订和芯片标識 |
| USB | 本轮开始仅有两个蓝牙虚拟串口；按要求未再访问设备 | 只连接音频板，确认新增原生 USB 设备与目标端口；COM3/COM4 不是目标依据 |
| Flash/PSRAM | 16MB/8MB 仅厂商标称；构建保守 4MB 地址范围、PSRAM 关闭 | 已确认目标上读取 Flash；芯片标识和配置一致后再验证 PSRAM，不以编译值冒充容量 |
| microSD | 合成素材已备好，用户卡未访问 | 卡、读卡器、容量/FAT 格式及根目录测试文件；未经指示不格式化、覆盖既有文件 |
| 扬声器 | J13 为 GH1.25 2P；OUT+/OUT− 两脚差分 | 随板喇叭或明确匹配负载的阻抗、功率、接头及线序，出声前核实 |
| 实际 MP3 | 尚未提供 | 有使用权的本机样本、真实采样率/声道/码率/时长；公共工程不保存私人音乐 |

## 实物验证顺序与记录

接入时先只连 Type-C 数据线，不接电池/HXB；初始启动不需要喇叭。识别目标后读 Flash，再下载 v2 完整镜像，不执行全片擦除。按启动、I²C/SD、低音量 WAV、实际 MP3、命令/三键、离线连续播放逐项记录，详见原型 README。

每段记录 `日期/固件版本/目标配置/测试文件参数/开始结束时间/执行命令/命令与事件日志/实际听感及异常/结论`。正常 EOF、暂停保留位置、STOP 后 PLAY 回到开头和实际错误分别记录；不把 API 返回或源码测试标成硬件通过。

30 秒素材用于首次发声和 EOF；30 分钟合成素材仅用于可控稳定性测试，还必须以实际 MP3 单独补证据。长素材不是已播放 30 分钟的证据；当前没有实际播放、功耗或断音结果。

软件与硬件联合时使用原型 CONTROL_SEMANTICS.md 的底层事实；会话/媒体代次、NEXT、坏曲跳过与旧 EOF 隔离由行为层适配，规则以[主控制器](../../simulator/README.md)为准，跨 B/C 替换按 D089。本轮不改共享规划，不联系其他对话，不开展 RTC/AP/双声道或制造。

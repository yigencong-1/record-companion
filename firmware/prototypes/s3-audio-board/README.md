# 08 | S3 音频板基础验证

本原型关联 **F01、F03 和 T01 基础项**，使用 Waveshare ESP32-S3-AUDIO-Board 的单声道输出。仅实现板启动、SD 读取、WAV/MP3、音量与三键。2026-10-10 已烧录 **08-s3-audio-v2**，确认启动、16MB 物理 Flash 与 TCA9555/ES8311 应答；实物 PCB 修订、PSRAM 读写、SD 读取和发声仍待验证。见 [构建与首次接入证据](evidence/2026-10-10.md)，[v1 构建记录](evidence/2026-10-09.md)保留追溯。

准确引脚、USB 下载切换、供电和直接所需材料见 [板级核对](BOARD.md)。来源、依赖及许可见 [第三方说明](THIRD_PARTY.md)。

工程已按D097收入仓库，播放功能尚未实测，不算已验证模块。用户已连接过音频板；目前尚未插入 microSD/TF 卡，已记录无卡时 SD 挂载超时，没有执行播放。底层命令/事件与行为层的关系见 [控制语义](CONTROL_SEMANTICS.md)。

```mermaid
flowchart LR
    SD["microSD：1-bit SDMMC"] --> Decode["乐鑫 WAV/MP3 播放器"]
    Decode --> PCM["重采样、转为 48kHz / PCM16 / 单声道"]
    PCM --> Codec["I²S 与 ES8311"]
    Codec --> PA["NS4150B 与单只扬声器"]
    Keys["三键与 TCA9555"] --> Control["播放/暂停、音量"]
    Control --> Decode
    Control --> Codec
```

## 固定构建基线

- ESP-IDF **v5.5.2**，提交 `30aaf64524299d3bde422ca9a2848090d1bc5d0f`，使用该提交规定的子模块。
- Xtensa GCC **esp-14.2.0_20251107**；CMake **3.30.2**；Ninja **1.12.1**。
- `src/idf_component.yml` 固定直接依赖；`dependencies.lock` 固定传递依赖。组件由 IDF 管理器放在本工程的 `managed_components/`，已随D097收入仓库，也可按锁文件重新下载；不要改动其中的文件。
- `sdkconfig.defaults` 固定 **ESP32-S3、DIO/40MHz、4MB 地址范围、无 PSRAM、原生 USB Serial/JTAG 控制台**。这是保守启动配置，不表示实物只有 4MB Flash 或没有 PSRAM。厂商资料标称 16MB Flash、8MB PSRAM。
- 分区仅含 NVS、PHY 和 3MB factory 应用；不启用 OTA。本程序不初始化 Wi-Fi/Bluetooth，不实现网页、RTC、录音或外接模块。

在已激活上述 ESP-IDF 的终端中，进入本原型目录后运行：

```sh
idf.py -B build/diagnostics-v2 -DIDF_TARGET=esp32s3 build
idf.py -B build/diagnostics-v2 size
```

构建输出为 `build/diagnostics-v2/record_companion_s3_audio.bin`、引导程序和分区表。v1 产物仍在 `build/verified/`，接入时使用 v2 的完整产物，不混用版本。不要单独把应用二进制烧到地址 0；后续按 IDF 的完整 flash 参数下载。生成的 `sdkconfig` 和构建缓存不提交。

v2 使用同一锁文件，新增 `vendor/esp_gmf_io_file.c` 替换 GMF 0.7.6 的单个读取源文件：在两次 `fread` 后均检查错误，包括部分数据伴随错误，避免将读取失败标为文件结束。CMake 只替换此编译源，不修改依赖缓存；来源及许可随工程保留。

## 测试文件

第一步使用 FAT32 microSD，根目录放 `test.wav` 与 `test.mp3`。先用 48kHz、16-bit PCM、单声道 WAV；MP3 先用 48kHz、单声道、128kbps，再在本机用有权使用的实际音乐替换 `test.mp3`，记录真实格式、时长和码率。此基线只查这两个固定文件名，不扫描私人曲目。

可用 FFmpeg 生成没有私人音乐内容的低幅度 440Hz 测试音。在 PowerShell 中运行以下命令，输出目录由使用者指定；已有同名文件时脚本拒绝覆盖：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/make-fixtures.ps1 -OutputDirectory "<fixture-directory>"
```

默认 30 秒；`-Seconds 1800` 可生成 30 分钟文件，用于随后连续运行检查。生成文件、私人音乐及原始串口记录放在工程外。程序从不自动格式化 SD 卡。

## 接入与烧录顺序

工程准备完成后再执行本节。先确认实物丝印/修订与板级表相符，核对喇叭，再连接电脑；不要向未确认用途的串口设备发送命令。

1. 保持板子断电，插入 FAT32 卡；首次启动/SD 检查可不接扬声器，也不接电池。使用 Type-A 至 Type-C 数据线连接音频板。
2. 若无法识别下载设备，按住 BOOT 再插线，随后松开 BOOT；或按住 BOOT、按一下 RESET、松开 BOOT。核对插拔前后的新增 USB Serial/JTAG 设备和端口，只选择该目标板。
3. 在已确认端口上，先运行 `esptool.py --chip esp32s3 --port <verified-port> flash_id`，记录芯片与 Flash 容量。真实内存仍未核实时不启用 PSRAM。此操作可能让目标板复位进入 ROM 下载模式。
4. 执行 `idf.py -B build/diagnostics-v2 -p <verified-port> flash`。不执行 `erase_flash`；flash 仍会覆盖所写扇区和原厂应用，烧录前核对目标。若无法自动复位，下载后按 RESET 或重新插线。
5. 执行 `idf.py -B build/diagnostics-v2 -p <verified-port> monitor`；看到启动、I²C ACK 与 SD 挂载证据后，再断电接好已核实的扬声器，重新启动。上电默认不播放，功放关闭。
6. 通过串口发送完整命令行 `wav`，听到 WAV 后再发送 `mp3`。使用能发送 CR/LF 行结束符的终端；程序不把“已发送播放命令”记为发声通过。

| 命令/控件 | 行为 |
|---|---|
| `wav` | 读取并播放 `test.wav`，允许重新播放 |
| `mp3` | WAV 已被选择后，读取并播放 `test.mp3` |
| `play` | 当前已选测试文件从开头重播；不作为暂停恢复 |
| `pause` | 只暂停；重复暂停不恢复；未播放或已停止/结束时报状态错误 |
| `resume` | 只从暂停位置恢复；停止/结束/错误后不恢复 |
| `toggle` | 本轮实体 KEY1 同样的播放/暂停切换；停止/正常结束后显式重播 |
| `stop` | 停止，关闭功放 |
| `next` | 明确返回不支持；本轮没有歌单，后续由行为层先选曲 |
| `+` / `-` | 音量加减 5 个百分点，范围 0–40%，初始 5% |
| `stats` | 输出当前统计；程序也每 10 秒输出一次 |
| KEY1 / KEY2 / KEY3 | MP3 阶段启用：播放/暂停、减音量、加音量；30ms 消抖，仅触发按下沿 |

三键是本轮测试映射，不代表成品操作规范。音量百分比是 Codec 设置值，不能作为声压或响度证据。限幅是首次接入的保护措施，不证明任意喇叭或最大音量安全。

## 实物记录与判定

记录准确 PCB/芯片/存储配置、供电、扬声器、SD 格式与容量、素材格式/时长、固件摘要与步骤。公开证据去掉本机路径、端口个人标识、卡 CID、私人音乐文件名和网络信息。

| 顺序 | 需要的真实证据 |
|---|---|
| 启动/SD | 启动与复位原因、目标 Flash 探测、TCA9555/ES8311 ACK、SD 成功挂载及文件头读取 |
| WAV | 实际发声、是否存在底噪/破音/断音、文件与输出参数、播放到结束的观察 |
| MP3 | 测试音与实际 MP3 分别发声，记录解码信息、控制响应与异常 |
| 音量/三键 | 先命令再按键；每键至少 10 次，记录动作次数、漏触发/连发及暂停/恢复是否有效 |
| 离线稳定性 | WAV 和实际 MP3 分别连续至少 30 分钟；无手机连接、不启用网络；记录断音、重启、最低内部堆、写入错误 |

`PCM_writes` 只表示写入调用；`writes_over_100ms` 是回调阻塞观察，**不是 DMA 欠载计数**。错误为 0 也不能代替实际试听。`stage` 只用于执行顺序，不能当通过标志；`reset_reason` 必须与前后日志和观察结合，不能单独排除重启。

实物未连接时只完成构建和文件准备，不记烧录、SD 实读或播放通过。缺卡/文件时保留错误且阻止播放；初始化失败需复位后重试。

板载结果不覆盖左右独立声道、音质/性价比两条路线、整机边充边用、网页/AP/上传并发或 S31 迁移。上述内容按各专项和后续阶段另测。


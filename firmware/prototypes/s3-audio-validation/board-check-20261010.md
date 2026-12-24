# 音频板首次接入检查

日期：2026-10-10（北京时间）。本次由音频与存储对话执行，后续基础播放在03继续。用户确认先验证已有工程，电路板设计后续再讨论。本记录仅保存在本机，不上传上游。

## 已确认的目标与实际结果

用户先确认COM7是HXB，未向其发送串口命令或烧录；随后断开HXB并单独接入音频板，目标变为COM8。目标身份来自用户确认及USB端口变化，不把通用USB VID/PID当准确板号证明。

| 检查 | 实际结果 | 证据与范围 |
|---|---|---|
| 当前工程构建 | PASS，退出码0 | 现有build.ps1、ESP-IDF v5.5.2，未修改固件源码和配置；日志未出现warning/error/FAILED匹配项 |
| 芯片/Flash读取 | PASS，退出码0 | ESP32-S3 QFN56 revision v0.2，16MB Flash，工具报告封装内8MB PSRAM；本固件仍关闭PSRAM，未验证其读写 |
| 镜像校验 | PASS | v2应用1,004,480字节；checksum与validation hash valid |
| 烧录 | PASS，退出码0 | COM8，通过现有flash_args写入bootloader、分区表与应用，写入数据hash校验通过；未执行全片擦除 |
| 固件运行和串口命令 | PASS | stats返回ESP_OK；周期统计能读取，stage=0、PCM_writes=0，尚未播放 |
| 无TF卡时请求WAV | PASS（保护路径） | 用户确认没有插卡；wav返回ESP_ERR_INVALID_STATE并提示SD required，PCM_writes仍为0 |
| 完整启动日志 | 尚未完整捕获 | 首次串口接入漏掉早期日志；RESET后记录确认运行计时重置，但未保留完整I2C/SD启动输出，不以片段冒充完整启动记录 |
| SD读取、解码、发声 | 未执行 | 缺TF卡；扬声器实物接线和标识尚未核实 |
| 麦克风录音 | 未执行 | 本固件仅启用播放，麦克风是已有硬件能力，不是本轮录音通过结论 |

本次应用SHA-256：`e672d30e49b742d1271fa97343072e5440a676ffa52a242809ae70f07c88478a`，与原v2准备证据一致。本次只使用4MB地址范围，不改变实物16MB容量结论。

## 喇叭与麦克风资料复核

- 本地原理图`ESP32-S3-AUDIO-Board_1.1.pdf`显示ES8311、NS4150B、ES7210和MIC1/MIC2；喇叭输出为GH1.25两芯差分接口，两端都不是GND。
- [厂商产品页](https://www.waveshare.com/esp32-s3-audio-board.htm)与[当前文档](https://docs.waveshare.com/ESP32-S3-AUDIO-Board)说明板载双麦克风阵列、扬声器/扬声器接口。当前包装清单列板体和可选电池，没有单列扬声器，不能据此确定用户持有套件的独立配件数量。用户记得已有喇叭，先检查已有实物，不要求另买麦克风或重复买扬声器。
- 本地厂商例程包含ES7210输入驱动；现有诊断工程没有录音或同时收放音功能。

## 补齐材料与下一步

推荐32GB正规品牌Class 10 microSD/TF卡，首轮使用FAT32。淘宝关键词：`32G TF卡 Class10 闪迪 金士顿`；没有读卡器再搜`USB TF卡读卡器`。本建议是容量与类别，不是已核实商品报价或已批准采购BOM。

短素材已存在`<TASK_TEMP_DIRECTORY>/s3-audio-first-test/20261009/fixtures/`，含test.wav（2,880,078字节）和test.mp3（480,812字节）。收到卡后，确认格式及既有内容，再放入两文件；不自动格式化或覆盖同名文件。先测挂载/读取，再核实已有喇叭连接，低音量WAV后MP3；最后测控制、三键与持续播放。

## 本机证据位置

本批原始记录：`<TASK_TEMP_DIRECTORY>/audio-project-check/20261010-9151b173/`。

| 文件 | 内容 |
|---|---|
| build.log | 本次构建与size输出 |
| flash.log | 实际烧录及hash校验 |
| boot-sd.log、manual-boot.log | 串口运行统计片段，不是完整启动日志 |
| no-card-wav.log | 实际无卡播放请求及拒绝结果 |
| capture_serial.py | 限时串口采集复现脚本，默认不发送播放命令 |
| audio-microphone-circuit.png、microphones-speaker-connector.png | 本地原理图相关区域截图 |

本次未完成读卡、解码、实际发声、音量/三键、稳定性、录音或网页上传并发，不将烧录成功当作完整播放工程通过。

# 来源与许可

本项目板级集成和命令控制代码依据原理图事实及公开 API 编写。厂商 `mp3_play_03` 只用于只读交叉核对；下载包未发现独立应用级许可，本轮不复制其应用源码、预编译固件或音乐素材。v2 复制并局部修正了许可已核实的乐鑫 GMF 文件读取器，说明如下。

采用的乐鑫组件由 IDF 依赖管理器下载/复制到本目录 `managed_components/`，原始版权与 LICENSE 随组件保留；仓库保存这份固定依赖（按D097随交接收录）、锁文件和 [许可副本](licenses/)，SDK 不提交。删除该目录后可按锁文件恢复，不使用未固定的 Git 分支。2026-12-25按各组件的 `CHECKSUMS.json` 核对，除 `esp_codec_dev` 的15个文件外逐字节一致；这15个中13个只差换行符，`es8374_codec.h` 和 `zl38063_config.h` 的差异未查明，本工程用的 ES8311 路径不涉及它们。

| 内容 | 固定版本/来源 | 许可 |
|---|---|---|
| 板级事实 | [Waveshare Wiki](https://www.waveshare.com/wiki/ESP32-S3-AUDIO-Board)、[原理图 1.1](https://files.waveshare.com/wiki/ESP32-S3-AUDIO-Board/ESP32-S3-AUDIO-Board_1.1.pdf) 和 Wiki 的 Demo 中 mp3_play_03；访问 2026-10-09 | 仅记录事实及出处，不重新分发厂商包 |
| ESP-IDF | [v5.5.2](https://github.com/espressif/esp-idf/tree/v5.5.2)，提交 `30aaf64524299d3bde422ca9a2848090d1bc5d0f` | Apache-2.0；第三方子模块遵循其各自许可 |
| esp_audio_simple_player | [0.9.4~2](https://components.espressif.com/components/espressif/esp_audio_simple_player/versions/0.9.4~2)；包内 repository_info 提交 `94f7c7058d28fbd848be3893daf9dcbde45b528f` | Espressif Modified MIT |
| esp_codec_dev | [1.5.1](https://components.espressif.com/components/espressif/esp_codec_dev/versions/1.5.1) | Apache-2.0；本轮只使用 ES8311 路径 |
| esp_audio_codec | [2.3.0](https://components.espressif.com/components/espressif/esp_audio_codec/versions/2.3.0) | Espressif Modified MIT；含厂商提供的预编译解码库 |
| esp_audio_effects | [1.1.0](https://components.espressif.com/components/espressif/esp_audio_effects/versions/1.1.0) | Espressif Modified MIT；含预编译效果库 |
| gmf_audio | [0.7.2](https://components.espressif.com/components/espressif/gmf_audio/versions/0.7.2) | Espressif Modified MIT |
| gmf_core | [0.7.10](https://components.espressif.com/components/espressif/gmf_core/versions/0.7.10) | Espressif Modified MIT |
| gmf_io | [0.7.6](https://components.espressif.com/components/espressif/gmf_io/versions/0.7.6) | Espressif Modified MIT |

**Espressif Modified MIT 限定只与乐鑫产品配合使用，必须保留版权和许可声明，不允许面向非乐鑫产品重新分发。** 本 S3 原型满足产品范围条件；后续迁移仍须重查目标支持和依赖，不把它称为无条件 MIT。

`vendor/esp_gmf_io_file.c` 来自锁定的 `espressif/gmf_io 0.7.6`，包内来源提交 `ca96e197380444145b3abbe4148c93a2da65e9e3`，路径 `elements/gmf_io/esp_gmf_io_file.c`；保留原文件的版权与 SPDX 标记，许可副本为 `licenses/espressif__gmf_io.txt`。本地修改仅为读错误检查：首次读取即使返回部分数据也检查 `ferror`；补读后同样先检查 `ferror` 再决定文件结束。组件目录保留原版，CMake 替换单个编译源，使本地修正可复现。源码故障注入结果不代替真实 SD 拔出、损坏文件或声学验证。

随包 Arduino `ESP32-audioI2S-master` 的 LICENSE 是 GPLv3，本轮未采用。没有把许可不明的厂商应用或私人 MP3 加入源码。测试音由 FFmpeg 的 sine 音源生成；FFmpeg 是本机生成工具，不随固件分发。


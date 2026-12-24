# 固件工程入口

| 目录 | 内容 |
|---|---|
| [simulator](simulator/README.md) | 控制规则的唯一开发入口，PC 上运行 |
| [simulations/playback-controller](simulations/playback-controller/README.md) | 补充故障实验 |
| [prototypes/s3-audio-board](prototypes/s3-audio-board/README.md) | S3 音频板固件；[s3-audio-validation](prototypes/s3-audio-validation/README.md) 是它的构建与回归脚本 |
| [prototypes/hxb-peripherals](prototypes/hxb-peripherals/README.md) | HXB 板下载恢复、屏幕与外设验证 |
| [archive](archive/README.md) | 历史仿真与证据，只读 |

本机S3音频板基线已固定ESP-IDF v5.5.2和组件依赖，构建、烧录和运行命令通过；SD读取、WAV/MP3发声及完整播放器实测仍待材料。完整板级工程在 prototypes/s3-audio-board/交接，尚未通过播放验证。成品SDK及集成固件未定。固件应负责本地播放、内容保存、唱片状态、屏幕、灯光/运动控制、本体菜单和网络配合；管理网页源码归 [web](../web/README.md)。

后续软件统一从[ABC控制器整合版](simulator/README.md)开发和调用。本轮在协作者代码上落实普通选曲开机静音恢复、绑定捕获、暂停切歌，以及首次失败/读卡故障保护；同时迁入异步音频token、媒体版本隔离和JSON进程恢复验收。实际结果及命令见[V023](../product/validation.md#v0232026-10-14-软件主版本实质整合)与主目录README。

[0.2.2-batch2](simulations/playback-controller/README.md)保留补充实验：SQLite事务/多写者、合成WAV校验与发布、旧文件句柄和进程恢复。本轮47项复跑通过，真实SD、适配器与MP3仍为3项DEFERRED。主版本以JSON为当前实现，不因补充证据而冻结ESP32存储格式；GitHub Actions分别验证两套声明范围，不替代实物验收。

阶段平台按D063先S3、成品以S31为主。[候选资源分配](../features/platform/resource-allocation.md)已完成，测试板的实际配置和固定依赖在实现对话中核对；主控选型对话不承担测试。原型实现明确板级引脚和外设配置，参考GPIO表不能直接套到兼容板；迁移重核编译目标、解码组件、GPIO/I2S/SD、DMA/缓存、USB恢复及并发，不沿用S3二进制。详细基线和重验清单见[主控专项](../features/platform/README.md#s3验证到s31成品主线)。

建议先建立音频板SD读歌、解码出声、音量/按键及RTC基线，再加入网页上传并发；通用S3板外接墨水屏、识别和其他模块可并行验证。板载单声道播放不计为左右声道或两条声音路线通过，板载充电能力不计为整机边充边用通过。

完整测试工程与在途实现已交接，成熟度按[模块发布条件](../CONTRIBUTING.md#模块工程发布条件)判断；原型程序随真实平台放入 `firmware/prototypes/`，通过验证的集成工程放入 `firmware/product/`。每个发布模块包含必要源码、准确板卡或PCB版号、依赖和许可、接线与供电、构建/烧录步骤、对应F/T编号及实物证据。凭据和本地网络配置永不进入源码。

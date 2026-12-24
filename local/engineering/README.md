# 本地工程分类

完整工程和验证材料按专业归类，保留每个工程原有文件与证据：

- `mechanical/`：三版外壳研究、当前 L3 集成 SolidWorks 工程。
- `electronics/`：HXB 外设、PN7160 NFC、ESP32-S3 音频验证。
- `software/`：播放控制器仿真历史工程；公开主线仍见 `firmware/simulator/`。

这些目录是本机工程快照，包含源文件、设计模型与可追溯实验记录。进入具体工程前先读该工程 README，并区分 PC/CAD 验证与实物验收。`build/`、`.config/`、`toolchain.local.json` 属于机器专用环境；必要的脱敏验证日志保留。

## 目录索引

| 目录 | 工程 |
|---|---|
| `mechanical/enclosure-concept-20261009/` | V1 外壳概念 |
| `mechanical/enclosure-concept-v2-20261009/` | V2 外壳与卡槽概念 |
| `mechanical/enclosure-concept-v3-20261010/` | V3 外壳、卡座、灯环和维护路径研究 |
| `mechanical/l3-integrated-sw-20261014/` | 当前 L3 v0.2 原生 SolidWorks 零件与装配 |
| `electronics/hxb-peripherals/` | HXB 板级、屏幕和外围验证 |
| `electronics/nfc-pn7160-validation/` | PN7160 B 版读卡器与天线工程 |
| `electronics/s3-audio-validation/` | ESP32-S3 音频板验证辅助工程 |
| `software/playback-controller-sim/` | 播放控制器历史仿真与证据 |

# HXB首轮准备与接入记录

日期：2026-10-10。当前结果为**工程准备完成，原生USB连接及ROM通信通过，应用与外设尚未测试**。

## 任务来源与范围

本机[模块验证交接](../../../../local/coordination/module-test-start.md)将原识别规划对话复用为HXB外设与唱片识别验证：先板级下载/恢复，再测试已有墨水屏，旋钮与NFC按材料条件进入。这里沿用原识别方案，没有冻结成品主控、屏幕或最终接线。用户询问“这是什么？你在规划啥？”后，已说明任务来源与阶段；未将这次询问记为用户已确认型号、连接或新增方案。

## 已有证据

| 检查 | 结果 | 证据与边界 |
|---|---|---|
| HXB资料核对 | 完成 | UART口经CH343P接UART0，USB口接原生USB，板载RGB占GPIO48；仅核已有资料，实板版本未知 |
| UART诊断构建 | PASS | [构建日志](build-uart.log)；未烧录 |
| USB Serial/JTAG诊断构建 | PASS | [构建日志](build-usb.log)；未烧录 |
| 实际构建配置 | PASS | 两份sdkconfig分别选择UART与USB控制台；目标S3，4MiB/DIO/40MHz且PSRAM未启用，不能据此认定实板容量 |
| 程序范围核对 | PASS | [board_probe.c](../main/board_probe.c)未初始化GPIO、SPI、I2C、RGB、屏、NFC或网络；物理Flash读取须在运行后才有结果 |
| 图案与中文素材 | PASS | 296×128、4736字节/帧，像素往返校验和PNG视觉检查通过；[素材记录](../assets/manifest.json)不代表实屏显示通过 |
| 较早的USB串口枚举 | 未发现目标 | 当时USB串口计数为0，只见蓝牙COM3/COM4；未对任何端口执行esptool，不据此判断板损坏 |
| 用户连接后的USB枚举 | PASS | COM7，VID_303A/PID_1001，USB JTAG/serial，设备状态OK；当前为原生USB口，UART口未测 |
| 原生USB ROM探测 | PASS | [ROM日志](h0-native-usb-rom.log)；esptool v4.12.dev1执行flash_id退出0，发生USB复位、RAM stub加载及结束复位，未写Flash |
| 芯片与Flash读回 | PASS | ESP32-S3（QFN56）修订v0.2，40MHz晶振，Flash ID 46/4018及容量16MiB；与参考原理图N8标注不同，不能据此推定实物模组完整型号 |
| PSRAM芯片信息 | 已报告，读写未测 | 芯片信息显示Embedded PSRAM 8MB（AP_3v3）；应用仍未启用PSRAM，不代表内存读写或稳定性通过 |

ESP-IDF沿用音频基线的v5.5.2工具链。当前clean源无Git元数据，只核版本文件与CMake检查，源码提交出处沿用既有记录，本轮未重新核实完整源码提交。

## 未执行与下一步

原生USB ROM探测与Flash容量读回已通过。诊断固件烧录、启动心跳、PSRAM读写及手动BOOT/RESET恢复均为NOT_RUN，UART口也未测试。屏型号、驱动板、色型、电平和BUSY极性未确认，驱动与接线为NOT_READY；静态图、中文、刷新及响应均为NOT_RUN。没有向未知屏带电接试。

用户本次要求查看已连接开发板，已完成设备辨认与只读Flash ID探测。当前原生USB口能够通信，无需为本次检查换线。后续应用下载/心跳及另一UART口测试分别留待执行；接屏阶段再补准确屏/驱动资料。[接入步骤与H0–H6](../README.md)已保留；GPIO4–9仍只是待核的屏信号提案。

旋钮和NFC尚未实测。NFC沿用已有候选与身份/可信放取/故障接口，不采购或扩大候选；单次漏读不控制播放，跨B/C完整替换保留UNRESOLVED。两板分别测试也不能替代单主控整合并发验证。

2026-12-25入库整理：两份构建日志由UTF-16转为UTF-8，本机路径换成占位符，其余内容未改。

机器可读状态见[results.json](results.json)。本轮文件仅留本机工程，未切分支、提交、推送或修改公开规划文件。

# 最小NCI诊断核心

本项目原创C++17代码，未复制第三方驱动。`nci_diagnostic.hpp`与`test_nci.cpp`通过Strawberry g++的`-Wall -Wextra -Werror`编译，12项PC模拟测试PASS。没有ESP32/HXB HAL编译、下载或实物读卡证据。

## HAL移植

实现Hal的单调时钟、等待、VEN、配置极性的IRQ与有超时的I2C读写；7位地址0x28，首试100kHz。固定GPIO由04另行分配。read必须返回实际字节数，write一调用写完整NCI帧；同一总线不能同时由第二个NCI任务访问。常见Wire TX缓冲不足258B，需要配置缓冲或限制命令长度，不能拆成多次写。

`boot_nci2()`只做NCI2 reset/init基础应答，最多两次VEN循环；不支持NCI1、分段NCI重组、固件下载或完整RF会话管理。RESET版本检查和状态码为最低协议检查；INIT能力表和固件版本仍需扩展并用原始帧审核。

`start_poll()`要求传入经过审核的CORE_SET_CONFIG完整帧数组和显式profile_reviewed。当前没有批准的PMU/晶振/RF数组，默认不开RF；不能把布尔参数自行改true当配置已验证。配置成功后映射T2T/frame接口，并启动NFC-A poll。`poll_once()`取原始帧并解析NFC-A/T2T激活UID；重新discovery、Type2持续在位探测和物理离座判定仍需硬件阶段落实。

UID保留原始字节（包含0x00/0xff）及实际长度。异常不会生成CARD_REMOVED。Event携带boot_epoch、monotonic_ms、event_seq；Sink转成JSON时将kind映射为UID_OBSERVED/CARD_UNCERTAIN/READER_FAULT/RECOVERED，并增加技术类型与BOOT/RUNTIME来源。尚无可信placement_id，不能提交CARD_INSERTED/REMOVED。主机不得从这些原始事件直接播放。

## 复跑PC检查

```powershell
g++ -std=c++17 -Wall -Wextra -Werror diagnostic/test_nci.cpp -o <本任务临时目录>/test_nci.exe
<本任务临时目录>/test_nci.exe
```

在Windows按工作区规则调用NoProfile PowerShell并显式UTF-8。测试验证超时、短header/payload、分段帧拒绝、待取数据先读、过期响应拒写、通知洪泛有界、整帧短写、两次复位限制、RESET/INIT及RF配置门禁、UID长度/边界、超时只报告不确定。PC结果不能证明真实I2C时序、RF匹配或可靠取放。

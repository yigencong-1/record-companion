# 板级核对

2026-10-09 核对 Waveshare `ESP32-S3-AUDIO-Board_1.1.pdf`、本地 `mp3_play_03` 例程与公开 [Wiki](https://www.waveshare.com/wiki/ESP32-S3-AUDIO-Board)。**下表为资料配置，实物 PCB 修订尚未核实**；不采用 DevKitC、HXB 或 S31 的候选引脚。

## 本轮固定连接

| 功能 | 资料连接 | 本工程使用 |
|---|---|---|
| I²C | SCL=GPIO10，SDA=GPIO11 | 100kHz；ES8311 与 TCA9555 共用 |
| ES8311 控制 | 7-bit 地址 0x18（驱动默认地址常量按其 API 传入） | 仅 DAC 输出；先探测 ACK |
| I²S | MCLK=GPIO12，BCLK=GPIO13，LRCK=GPIO14，ASDOUT=GPIO15，DSDIN=GPIO16 | MCU 输出 GPIO16；GPIO15 为输入方向，本轮不启用 |
| SDMMC | CLK=GPIO40，CMD=GPIO42，D0=GPIO41 | 1-bit，20MHz；不采用 SPI 引脚 |
| SD D3 | TCA9555 EXIO3 | 保留为默认输入；本轮 1-bit 不驱动 |
| TCA9555 | 地址引脚接地，7-bit 地址 0x20 | 保留无关位，只配置本轮输出/按键 |
| 功放控制 | EXIO8，NS4150B CTRL | 高电平使能，初始低；依据原例程，高低控制仍待实物验证 |
| KEY1/2/3 | EXIO9/10/11，有上拉，按下接地 | 输入，低有效；清除这三位的反相配置 |
| Type-C 原生 USB | GPIO19 D− / GPIO20 D+，经 FSUSB42MUX | EXIO7=低，保留 USB 路径 |
| Type-C 另一开关路径 | GPIO43 UART TX / GPIO44 UART RX | 本轮不启用；板载没有常规 USB-UART 桥 |
| RTC | PCF85063，共用 I²C；EXIO4 中断 | 本轮不初始化 |
| RGB、LCD、摄像头、MIC ADC | 板载其他占用 | 本轮不初始化，也不拿它们作外接自由 GPIO |

EXIO 是 **TCA9555 的位号**，不是 S3 GPIO 号。原理图警告：EXIO7 拉高后 Type-C 切到 UART 路径，GPIO43/44 的 UART 不能直接当 USB 下载设备；GPIO19/20 的原生 USB 路径须保持 EXIO7 低。若旧固件改变了开关，断电重接以恢复上电状态，进入 BOOT 模式后再核对下载设备。

## 内存与板号

厂商 Wiki 标称 **ESP32-S3R8、16MB Flash、8MB PSRAM**，原例程启用了 16MB 和 Octal PSRAM。2026-10-10 在用户连接的音频板上，ROM 工具读取到 ESP32-S3 QFN56 v0.2、16MB Flash、quad Flash/3.3V，并报告封装内 8MB PSRAM（AP_3v3）；固件启动再次读取到物理 Flash 16,777,216 字节。PSRAM 尚未初始化或做读写验证，实物 PCB 丝印/修订仍待核对。

本工程暂按 4MB 可用地址范围、DIO/40MHz 构建，关闭 PSRAM，不使用 GPIO35–37 作外设。启动日志只读取实际 Flash；不宣称已读出 PSRAM。后续核实实物芯片和 Octal 配置后，另行构建并读取 PSRAM 容量，不能仅以打开编译选项认定正确。

## 卡槽位置与名称

microSD 与 TF（TransFlash）指同一种外形的卡；这块板使用 microSD/TF 卡，不使用全尺寸 SD 卡。对照[官方接口图](https://www.waveshare.com/w/upload/7/73/Esp32s3_audio_boarddetails-inter-1.1.jpg)，将正面的 Type-C 接口朝上，卡槽是左侧银色金属卡座，图中标为 **TF Card**。断电后插卡，再接 USB；首轮使用 FAT32，已有内容的卡不自动格式化。

2026-10-10 核对[当前官方资料页](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/Resources-And-Documents)：公开原理图 1.1 与已有本地副本逐字节一致；接口图的 SD/I²C/I²S/功放/三键配置与本表一致。官方 ESP-IDF 教程要求 v5.5.1 以上，当前 v5.5.2 满足要求。其 TF/SD 两种称呼均指板上同一个卡槽，示例的按键映射与本工程的诊断映射分别以各自说明为准。

## 供电与直接所需材料

本轮先用电脑 USB 的 **5V 输入**；板上降压电路产生 3.3V，Codec、SD 和逻辑使用该电源。功放接 VCC 电源轨，原理图允许 USB/电池路径，实际 USB 电流余量、压降与播放峰值尚未测量。初次接入不接电池；板载充电能力不能证明整机边充边用。

| 材料 | 当前步骤要求 | 待核实 |
|---|---|---|
| microSD/TF 卡及读卡器 | 可正常读写，建议先用 4–32GB、FAT32；根目录两个测试文件 | 实际容量/格式、读写状态；不自动格式化或擦除既有内容 |
| 单只无源扬声器与线 | 原理图 J13 为 **GH1.25 2P**；1脚 OUT+、2脚 OUT−，差分功放输出 | 实物接头/线序、阻抗、额定功率；未知规格不接入 |
| USB 数据线 | 厂商步骤采用 Type-A 至 Type-C；需要数据能力 | 线材能否枚举设备，不以“能供电”认定可下载 |

J13 两脚都不是地；不得把 OUT− 接到 GND，也不要直接连接耳机或单端有源音箱输入。GH1.25 与外形相近的其他 1.25mm 接头不能仅凭名称判断互配。

已读原理图与 Wiki未给出足以冻结推荐喇叭负载的完整说明，**目前不把某个阻抗/功率认定为已批准规格**。优先核对随板扬声器的标识；若需要补配，再查 NS4150B 数据表、厂家说明及实际供电条件后落实本轮单只测试负载，不重新开展全面库存或成品声音路线选型。


# 音频电路开源候选清单

核查日期：2026-10-08。范围：嘉立创开源广场及项目作者给出的公开源工程/代码入口。共20项，其中4项沿用首轮核查，16项为本轮新增。

这是本地筛选材料。项目已确认本地音乐播放、左右独立声道评估、本体离线操作与烧录恢复；用户已确认网页上传新歌曲时保持播放，允许上传变慢，先验证无断音。芯片、容量、预算、扬声器和最终电路仍未选定。

建议优先审阅 **A01双MAX98357电路、A03 PCM5102A验证板、A04 DAC加模拟功放、A09 VS1053独立解码**。存储与上传参考先看 **A19、A20**。这些项目能提供可借用的子电路；本次没有找到已核实满足本项目全部要求的整机。

## 如何看资料完整度

- **已打开源工程**：实际打开EDA原理图/PCB并查看内容。本清单只有A01达到这一层。
- **页面有原理图/PCB/BOM**：详情页显示相应预览和入口；尚未逐一打开EDA或下载核验附件。
- **仅有工程入口或描述**：按钮、简介或视频存在，但页面没有形成完整设计预览/BOM；不能据此认定源工程完整可用。
- **代码已见**：明确看到了代码目录或源文件，仍不代表已编译、审查或移植。作者对性能、续航、温升和价格的描述均标为作者报告。

部分项目名称含“解码板”，实际器件仅负责数模转换。**PCM5102A是双声道DAC，ES8311是单声道Codec，二者不能代替MP3压缩音频解码；VS1053属于独立解码路线。**

## 一、功放与DAC子电路：8项

| 编号与项目 | 可复用部分 | 已核实的资料 | 适用判断与待核对项 |
|---|---|---|---|
| **A01** [Max98357AETE立体声验证板](https://oshwhub.com/shepiguai_eda/esp32_ble_audio) | 两只MAX98357A的I2S连接、左右声道选择、去耦和输出滤波 | **已匿名打开原理图和PCB**；页面有BOM、芯片/评估板PDF入口 | 优先功放电路参考。作者报告偶发噪声；须按官方资料核对SD/MODE、增益、供电及回流布局，不能把原PCB视为已合格 |
| **A02** [MAX98357A TDM Stereo](https://oshwhub.com/seraph_lrk/max98357-tdm-stereo) | 双MAX98357、TDM slot0/slot1、板上声道/增益配置 | 页面无设计预览、BOM或附件；现有证据主要为描述 | 候补双声道板。TDM配置须核对，不能直接当作标准I2S左右选择；作者称4Ω/3W测试未见发热，测量条件不完整 |
| **A03** [PCM5102立体声DAC验证板V1](https://oshwhub.com/li-chuang-zhi-neng-ying-jian-bu/pcm5102-yin-pin-li-ti-shengdac-xie-ma-xin-pian-yan-zheng-ban) | PCM5102APWR外围、6P数字接口、FLT/FMT/DEMP/XSMT配置、3.5mm及排针模拟输出 | 页面有原理图、PCB、BOM；附件入口包括原理图PDF、位号图PDF、BOM.xlsx和Gerber.zip | **优先DAC参考，资料最齐全之一**。扬声器仍需双声道模拟功放；3.5mm接口不等于已验证的耳机驱动能力 |
| **A04** [PCM5102＋NS4268验证一体板](https://oshwhub.com/lemon_yu/gong-fang-ban-zi-yan-zheng-pcm5102-ns4268) | 双声道DAC与NS4268模拟功放、电位器音量、双RT9013供电 | 页面有原理图、PCB、BOM，附件为测试视频；作者报告S3 N16R8播放SD卡WAV 24bit/44.1kHz | **优先作为DAC加模拟双声道功放参考**。复核音量控制方式、稳压器负载与温升；其麦克风部分作者未验证，不纳入本项目需求 |
| **A05** [NanoPI NEO/NEO2 PCM5102A解码板V2](https://oshwhub.com/doob/project_utfwsoyv) | DAC电源分区、TPS7A20低噪声LDO、模拟输出布局 | 页面有原理图、PCB、BOM，无附件；作者使用NanoPi、MPD/MPC与外部耳放 | 适合审阅DAC电源和模拟布线；不需要随之采用Linux主控，也不能把DAC输出直接接扬声器 |
| **A06** [max98357最小模块](https://oshwhub.com/eelab/eelab_max98357) | 单路I2S功放的最小板形式 | 页面有PCB预览/BOM，未见原理图页入口，附件为视频 | **降级候选**。作者称能用但发烫；BOM存在标值与物料编码不一致，例如220pF项、1MΩ项，须重核，不能直接用于采购 |
| **A07** [AI小智立体声大功率模块](https://oshwhub.com/loveliang/ai-xiaozhi-stereo-high-power-mod) | 数字输入双声道功放、供电及连接器线索 | 页面无设计预览/BOM；附件为TAS5805MTEST.mp4和tas5805m.pdf | 根据附件名疑似TAS5805M，实际芯片和外围待读源工程。作者称可用5V及排针兼容MAX98357；仍须核对I2C/DSP初始化、功耗和接口，不能据排针判断可直接替换 |
| **A08** [MAX98357功放板＋国产CH98357](https://oshwhub.com/hre521/max98357-power-amplifier-board-d) | 国产替代器件与低成本单路板线索 | 页面无设计预览/BOM，附件仅图片；作者声称CH98357可直接代换 | 低价线索。规格、左右声道选择、供应与质量均未核实，暂不作为替换器件推荐 |

## 二、独立解码与软件解码对照：3项

| 编号与项目 | 可复用部分 | 已核实的资料 | 适用判断与待核对项 |
|---|---|---|---|
| **A09** [基于CW32的MP3播放器](https://oshwhub.com/leichaolin/ji-yu-CW32de-MP3bo-fang-qi) | VS1053B外围、3.3V/1.8V供电、TF卡SPI、模拟输出、OLED控制 | 页面有原理图、PCB、BOM；mp3程序.rar及测试视频入口，附件未下载 | **优先独立解码电路参考**。CW32L031C8U6主控与网页功能需另适配，扬声器需双声道功放；FLAC插件、输出参考地和当前版本待核对。作者报告约12h续航，不作为本项目结果 |
| **A10** [基于STM32的MP3播放器](https://oshwhub.com/ZYNQ/ji-yu-STM32de-MP3bo-fang-qi) | STM32F103RCT6读取FAT32、VS1053硬件解码、本体按键控制 | 页面无设计预览/BOM；附件.rar入口，作者称含程序及字库，未下载核验 | 独立解码的第二参考。作者提到MOS/三极管封装修正，需定位对应版本；TP4056和约10h续航不证明满足本项目边充边用或续航要求 |
| **A11** [基于STM32的音乐播放器](https://oshwhub.com/luki9/project_xzglpruw) | STM32F401/411/412软件MP3解码、PCM5102A、FM8002A、SD/W25Q128与维护接口线索 | 页面无设计预览/BOM/附件；作者说明程序完善中 | **属于软件解码，对照项**。可借鉴耳机切换、TF与SWD；U盘模式不能据此推导两个主设备可同时写同一文件系统，程序公开性和双声道输出待核对 |

## 三、主控与本地播放集成：7项

| 编号与项目 | 可复用部分 | 已核实的资料 | 适用判断与待核对项 |
|---|---|---|---|
| **A12** [ESP32S3R8N8音乐播放器](https://oshwhub.com/ruoxie188/esp32s3r8n8-music-player) | S3开发板底板、TF/FAT32、USB-C、播放器软件与操作界面 | 页面有多页原理图、PCB、BOM；GitHub中已见`main.c`、`esp32_s3_hpy.c`及Task目录，未编译 | S3本地播放集成参考。**ES8311为单声道，不能作为左右独立输出方案定稿**；网页上传与播放并发无证据。其大屏、灯光不直接纳入本项目 |
| **A13** [ESP32 Board V4.1](https://oshwhub.com/wjc74751/esp32-board-v4-1) | TF卡座、CS4344 DAC、左右输出及底板集成 | 页面有多页原理图、PCB、BOM；BOM含左右8Ω/0.5W扬声器；无明确代码仓库入口 | 适合审阅卡、DAC和双输出连接。实际功放型号、MCLK及软件适配待核对；传感器不增加为本项目需求 |
| **A14** [小末蓝牙音箱](https://oshwhub.com/dashilong/esp32-mo-smart-speaker) | ESP32-WROOM32、PCM5102A、8002A模拟链路、OLED和按键 | 页面有原理图、PCB、BOM，视频与Gitee代码入口；代码内容未检查 | 适合模拟链路和控制参考；8002A路数需看原理图。**原ESP32的经典蓝牙A2DP不能直接搬到ESP32-S3**，本项目未新增蓝牙要求 |
| **A15** [Nova-5102-AUX V3](https://oshwhub.com/jiaoniao/nova-5102aux-v3) | S3、PCM5102A AUX输出、MAX98357、TF、USB-C数据烧录的组合线索 | 有EDA入口，但页面无设计预览/BOM，附件为测试视频；固件描述指向他人/群内资料 | 集成候补。AUX立体声不证明内置左右扬声器；作者报告R260原0Ω存在烧IO风险、改330Ω，还提到C3/S3烧录冲突。须核对修正版，不能直接抄整板或认定源码公开 |
| **A16** [ESP32天气时钟与SD卡MP3播放](https://oshwhub.com/lililip/esp32-weather-clock-with-sd-card-mp3-play) | ESP32-WROVER-E-N8R8、TF、MAX98357、ESP-IDF/ADF/LVGL、本体播放控制 | 页面有原理图、PCB、BOM；暖冬造物.zip、STL及视频入口，未下载核验 | 可参考TF与音频输出、播放进度操作。单MAX98357不等于双声道；网页上传无证据，天气功能不纳入本项目 |
| **A17** [ESP32触控屏MP3 PocketMP3](https://oshwhub.com/youngsheldon/pocketmp3) | TF、USB-C、侧键、触屏与便携布局线索 | 有EDA、固件库、3D外壳和刷机工具入口；页面无设计预览/BOM/附件 | 待补资料。音频器件和程序源码尚未核实，固件库不等于完整源码；自动下载歌曲描述不增加为本项目范围 |
| **A18** [IceClock ESP32 S3时钟贴片版](https://oshwhub.com/geniusice18/iceclockesp32s3) | ESP32-S3与双MAX98357的硬件组合线索 | 页面无设计预览/BOM，附件只有视频；作者评论说明代码未开源 | 弱线索候选。不能作为完整播放器复用基线，后续只在源电路确实可读时比较 |

## 四、网页上传与共享存储：2项

| 编号与项目 | 可复用部分 | 已核实的资料 | 适用判断与待核对项 |
|---|---|---|---|
| **A19** [无线管理TF卡](https://oshwhub.com/ztmzzz/wo-de-wu-xian-guan-li-tf-ka-mo-kuai) | S3、SDMMC、异步网页上传/下载/删除、原生USB与恢复按钮 | 页面有PCB/BOM，未见原理图页入口；GitHub已见`.ino`源文件，确认使用`ESPAsyncWebSrv.h`、`SD_MMC.h`及`/fileUpload`路由；未运行 | **优先上传与存储参考**。作者报告260KB/s和打印机切换成功，不证明播放器无断音。其CH483M双主设备切卡用途与本项目不同；N8无PSRAM，资源条件不同。作者说明附件EN/BOOT曾画反、源工程已修，以及主机供电切卡可能挂死主机 |
| **A20** [ESP32便携SD(TF)卡服务器](https://oshwhub.com/heluoly/esp32-fu-wu-qi_copy_copy_copy_copy) | TF卡接口、网页文件管理、AP/外部WiFi与烧录引脚安排 | 页面有原理图、PCB、BOM；GitHub根目录已见Arduino程序、ESP-IDF程序和嘉立创PCB工程文件目录，未展开/运行 | **第二存储参考**，不是播放器，也不证明上传不断音。详情页为ESP32-WROOM32E、Arduino ESP32 2.0.14，当前代码库默认分支为`ESP32S3`，复用需确认对应硬件/分支；原板烧录需拔卡或切跳线 |

## 来源、版本与直接入口

日期为项目页面更新时间。源码仓库状态单独核查，不把页面更新时间当作源码版本。EDA链接已去除网页追踪参数，仍保留工程ID；除A01之外，链接存在不等于本次已读源工程。

| 编号 | 发布者/成员 | 页面更新 | 页面许可原文 | EDA和代码入口 |
|---|---|---|---|---|
| A01 | shepiguai_eda | 2022-07-06 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=8242fb5c604d4c1fa288f2e603626c11)；原理图标题栏另显示2022-08-25 |
| A02 | seraph_lrk | 2025-12-07 | GPL 3.0 | 当前从项目详情页进一步进入；完整源工程未核实 |
| A03 | li-chuang-zhi-neng-ying-jian-bu；成员Li/chensjun/wangD/AuAuAu | 2022-07-11 | GPL 3.0 | [标准版工程](https://lceda.cn/editor#project_id=f9b5b116483449ecbce1147eb599a1de)、[原理图](https://lceda.cn/editor#id=7eed8a3d170b462d943e954f401288aa)、[PCB](https://lceda.cn/editor#id=3eced5a8aa7741da895b32d930212cff) |
| A04 | lemon_yu | 2024-01-03 | GPL 3.0(未经作者授权，禁止转载) | [标准版工程](https://lceda.cn/editor#project_id=ff17dfa8289d44289f3b03d92637b53e)、[原理图](https://lceda.cn/editor#id=92a90dd3e64040648c0194b25aa4b20e)、[PCB](https://lceda.cn/editor#id=1743dedd897d4c96a579fef213c84c62) |
| A05 | doob | 2026-09-23 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=d2c15b6a1e214e7089d9679e3d49a66b) |
| A06 | eelab | 2025-07-30 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=34872930d8e44671b516b7d50375a2cb) |
| A07 | LOVEliang | 2025-05-21 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=5175fbcaf09544459f8a6a9c61a5d52a) |
| A08 | hre521 | 2025-06-30 | GPL 3.0(未经作者授权，禁止转载) | [专业版EDA](https://pro.lceda.cn/editor#id=0c52171f54d246659ed7b24eb2d4df82) |
| A09 | leichaolin，雷老师讲电子 | 2023-12-04 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=b24fac45893748688b83b8f06f4a2b95)；程序附件从项目页进入 |
| A10 | ZYNQ | 2022-04-12 | Public Domain | 当前从项目详情页进一步进入；附件内容未核实 |
| A11 | luki9 | 2026-03-30 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=240490a93f1c4200bd3960e6e57a4587) |
| A12 | ruoxie188 | 2025-11-19 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=842ce2718d934864a951bafbcab78e77)、[GitHub代码](https://github.com/ruoxie188/music_player-for-3.5-inch-tft) |
| A13 | wjc74751 | 2023-07-13 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=28c88532bcc04e6ab40a978813aa8965) |
| A14 | dashilong | 2025-06-20 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=2bfcd5fa7b924a1db031a379bcd5ce47)、[Gitee代码入口](https://gitee.com/yunlong/esp32-pcm5102a-8002a-music) |
| A15 | jiaoniao，秋風落葉 | 2025-08-29 | GPL 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=76d8cb53da1b4e349a6842448e1cd68b) |
| A16 | lililip | 2024-01-16 | MIT License(未经作者授权，禁止转载) | [专业版EDA](https://pro.lceda.cn/editor#id=9452ce43fd9a4d20835396f311701efd)；程序附件从项目页进入 |
| A17 | youngsheldon | 2025-05-15 | MIT License(未经作者授权，禁止转载) | [专业版EDA](https://pro.lceda.cn/editor#id=066d2341af6b450ebe909c2e6040d2ab)、[Gitee固件库入口](https://gitee.com/youngsheldon/pocket_firmware) |
| A18 | geniusice18 | 2026-01-14 | GPL 3.0 | 当前从项目详情页进一步进入；完整源工程未核实 |
| A19 | ztmzzz、szy21 | 2024-01-17 | CC BY-SA 3.0 | [专业版EDA](https://pro.lceda.cn/editor#id=5346bda1466a4649b398251a6e1909c4)、[GitHub代码](https://github.com/ztmzzz/ESP32_TF_Control)，默认分支`master` |
| A20 | heluoly | 2024-05-30 | GPL 3.0 | [标准版工程](https://lceda.cn/editor#project_id=e3c9c492bdd44d07970cf7fa363f26ea)、[GitHub代码](https://github.com/heluoly/ESP32-SDcard-WebServer)，当前默认分支`ESP32S3` |

作者填报复刻成本：A02为￥25、A06为￥10、A07为￥10、A08为￥1.5、A11为￥30、A15为￥80。这些是原项目字段，未核实覆盖范围，不是当前报价，也不是本项目成本。

**代码许可与硬件页面许可分开记录。** A19代码库的`LICENSE.txt`正文为Apache License 2.0，与硬件页面CC BY-SA 3.0不同。A12、A20本次读取的代码库根目录未见独立LICENSE，GitHub API也未识别到许可证，不能直接沿用硬件页面标注作为所有代码的授权结论；目录内可能存在的许可尚未逐一检查。A14、A17代码/固件库内容及许可未核实。

部分页面同时显示“未经作者授权，禁止转载”，平台还存在统一复刻使用说明。这里保留原文，不推定各声明之间的适用关系；正式采用并公开衍生电路时，再落实相应署名、许可和发布条件。

## 可组合的三种待选方案

下表是筛选建议，不是已定电路。三种组合均保留同一主控管理存储与网页上传的方向；主控具体型号尚未确定。

| 待选组合 | 先审阅哪些候选 | 电路关注点 | 原型必须回答的问题 |
|---|---|---|---|
| **主控软件解码＋双I2S功放** | A01为首选电路参考；A02作补充；A12参考主控/TF集成，A19/A20参考上传 | 两只MAX98357类功放分别选左/右，核对供电、去耦、SD/MODE与输出回路 | 软件解码、存储读写及网页同时运行时是否无断音；左右通道、底噪、温升是否符合需求 |
| **主控软件解码＋双声道DAC＋模拟功放** | A03/A04为首选；A05参考DAC电源，A14参考控制/模拟链路，A19/A20参考上传 | PCM5102A数字接口、模拟电源/地、双声道功放、音量及启动静音 | 模拟链路是否带来可听见的收益，供电噪声/爆音能否控制，成本和空间是否值得；并发播放仍须验证 |
| **主控供数＋独立解码器＋模拟功放** | A09为首选；A10作补充；A19/A20参考上传 | VS1053 SPI/DREQ、1.8V/3.3V、复位/时钟、模拟输出参考和功放连接 | 主控移植与共享总线是否可行；输出接法、格式/插件、功耗能否满足要求；独立解码仍不能代替存储并发验证 |

下面是候选组合关系示意，不是实际原理图或运行验证结果。

```mermaid
flowchart LR
    W["网页上传<br/>保持播放，允许上传变慢"] --> M["同一主控管理本地存储<br/>读写调度与播放缓冲"]
    S["TF / SD卡"] <--> M
    M --> D{"候选解码链路"}
    D --> C["主控软件解码"]
    D --> V["VS1053独立解码"]
    C --> I["双I2S功放<br/>各自选择左 / 右"]
    C --> P["PCM5102A<br/>双声道DAC"]
    P --> A["模拟双声道功放"]
    V --> A
    I --> L["左右扬声器"]
    A --> L
```

## 筛选后的下一步

先对A01、A03、A04、A09的源电路与器件官方参考设计逐项比较，核对电源、接口电平、声道、输出接法及准确BOM；A19/A20只提取与本项目相符的TF/USB/上传做法。最终仍以左右测试音、上传并发、供电噪声和温升原型证据选型。

第三方板上的充电芯片和作者续航描述不替代本项目电源专项的边充边用设计。主板集成时，功放供电、模拟回路和电池电源路径需联合评审。

本次交付为链接与核查摘要，没有下载第三方源工程/程序压缩包、克隆工程或将第三方设计纳入公开仓库。附件入口可见与附件内容已取得分别记录；尚未完成本项目硬件试验或源码移植。

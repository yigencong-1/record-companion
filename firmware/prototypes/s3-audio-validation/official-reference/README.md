# 音频板官方资料核对

2026-10-10。本目录原为本机参考补充，按D097随交接收入仓库；原资料目录保持只读。来源为用户提供的[当前官网](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/)及其子页。官方图片保持原样，图上现有标注来自厂商，不是本项目实物照片。

## microSD / TF 卡槽

microSD 与 TF 是同一种卡的名称。将板子正面的 Type-C 接口朝上，左侧银色金属卡座就是卡槽。[官方接口图](official-interfaces.jpg)左侧的 **TF Card** 蓝线指向该卡座；[正反面资源图](official-intro.jpg)的 **10 号**亦指向卡座。板背面白色两针接口是电池、RTC后备电源或扬声器接口，不是卡槽。

![官方接口图，TF Card标注指向正面左侧卡槽](official-interfaces.jpg)

断开 USB 后插卡，再接 USB。先确认卡容量与 FAT32 文件系统；未经用户指示不格式化、覆盖文件。短 WAV/MP3 已在本机准备，但尚未写入用户卡。

## 本地已有与补充结果

| 资料 | 核对结果 |
|---|---|
| 板级原理图 1.1 | 本地已存在；从厂商英文 Wiki 指向的文件服务器取得当前 PDF，279,016 字节，与本地副本逐字节一致，不保存重复文件 |
| 示例程序 | 本地已有 Demo 压缩包、Arduino 和 ESP-IDF 解包目录；本轮沿用已审核并构建的本工程，不覆盖旧资料或下载大包；未声称例程包为最新版 |
| 结构资料 | 本地存在结构 RAR 与解包目录，本轮未做 CAD 验证 |
| 接口图与板载资源图 | 补存两张官方原图；SD/I²C/I²S/功放/三键引脚与本工程一致 |
| 当前产品、开发、烧录与 FAQ 说明 | 补存文章文字，见下表 |
| ES8311 数据手册/用户手册，ES7210 数据手册 | 本地未找到；官方直链返回 HTML，另试官方文件服务器返回404；仅登记链接，文件尚未取得 |

| 离线文字 | 在线来源 |
|---|---|
| [产品概览](official-page.md) | [官网](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/) |
| [相关资料](Resources-And-Documents.md) | [资料页](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/Resources-And-Documents) |
| [ESP-IDF开发](ESP-IDF.md) | [开发页](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/ESP-IDF) |
| [烧录说明](Firmware-Flashing.md) | [烧录页](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/Firmware-Flashing) |
| [常见问题](FAQ.md) | [FAQ](https://docs.waveshare.net/ESP32-S3-AUDIO-Board/FAQ) |

官方开发页要求 ESP-IDF v5.5.1 以上，现有 v5.5.2 满足要求；通用教学使用其他板型，不能照搬其引脚。官网的“TF Card”和“SD卡”在该板的示例说明中指同一个 microSD 卡槽。官方示例的按键映射不同于本工程诊断映射，以对应程序说明为准。

本轮使用 IDF 生成的三个地址下载，不把应用文件单独烧到0地址；没有执行官网另述的整片 ERASE。网页说明和组件 ACK 不能证明 SD、解码或扬声器通过。

尚未取得的手册：[ES8311数据手册](https://www.waveshare.net/w/upload/6/65/ES8311.DS.pdf)、[ES8311用户手册](https://www.waveshare.net/w/upload/5/56/ES8311.user.Guide.pdf)、[ES7210数据手册](https://www.waveshare.net/w/upload/5/54/ES7210-datasheet.pdf)。不保存下载错误页为PDF，也不宣称资料齐全。

图片来源：[接口图](https://www.waveshare.com/w/upload/7/73/Esp32s3_audio_boarddetails-inter-1.1.jpg)、[资源图](https://www.waveshare.com/w/upload/1/13/ESP32-S3-AUDIO-Board-details-intro.jpg)。只用于核对引脚和接口；未发现单独的图片再发布许可，是否继续公开保存待仓库所有者决定（见[TASKS](../../../../TASKS.md#等仓库主人决定)）。

本轮已确认16MB物理Flash、v2烧录、启动及I²C应答；用户确认尚未插卡，SD返回超时。实际结果在原型的 evidence/2026-10-10.md；先前音频与存储对话的 board-check-20261010.md 保持原样。

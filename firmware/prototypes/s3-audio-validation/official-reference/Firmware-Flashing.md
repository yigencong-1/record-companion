# 官方资料摘录：烧录说明

来源：https://docs.waveshare.net/ESP32-S3-AUDIO-Board/Firmware-Flashing

获取日期：2026-10-10。仅保存文章文字供本机查阅，代码和表格布局以在线原文为准；不作为本项目实测结果。

ESP32-S3-AUDIO-Board

Flash 固件的烧录与擦除

ESP32-S3-AUDIO-Board Flash 固件的烧录与擦除

当前产品提供了测试固件，可通过直接烧录测试固件来验证板载设备功能是否正常。

固件下载：

ESP32-S3-AUDIO-Board 示例程序

，bin 文件位于代码资料中的

ESP32-S3-AUDIO-Board-Demo/Firmware

目录下

烧录地址：

0x00

Flash 固件的烧录

Flash 固件的擦除

以下步骤适用于烧录本页提供的固件。

下载并解压乐鑫官方烧录工具 Flash Download Tool（

下载地址

）

运行 Flash Download Tool，根据开发板的主控芯片与下载接口选择对应选项。下图以 ESP32-S3 与 USB 为例，实际选项以产品硬件设计为准

参数设置

选择与开发板所对应的 COM 口

选择 BAUD 为最高的 1152000

点击该行的“...”按钮，选择微雪提供的 bin 文件，并在其右侧手动填写本页上方给出的烧录地址（比如

0x00

），同时勾选该行最左侧的复选框

点击

START

开始烧录

等待烧录完成（烧录过程需要一定时间，请耐心等待）

按下复位键，观察运行现象

提示

若出现一直处于“等待上电同步中”的情况，需按住“boot”重新上电，进下载模式即可解决

提示

点击

ERASE

即可擦除整片 flash。若擦除失败或设备无响应，请按住

BOOT

重新上电进入下载模式后重试。

下载并解压乐鑫官方烧录工具 Flash Download Tool（

下载地址

）

运行 Flash Download Tool，根据开发板的主控芯片与下载接口选择对应选项。下图以 ESP32-S3 与 USB 为例，实际选项以产品硬件设计为准

选择设备对应的 COM 口，

不选择任何 bin 文件

，点击

START

等待上述操作完成后，点击

ERASE

进行擦除

等待擦除完成

文档反馈

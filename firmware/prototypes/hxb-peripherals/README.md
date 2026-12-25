# HXB外设首轮验证

本轮只做一件事：让已有HXB板成为能复现下载/恢复、随后接墨水屏的外设台架。先板级接入，再静态图/中文/刷新，旋钮按材料准备，NFC模块齐备后按既有方案推进。原NFC与挂件接口保留在[识别专项](../../../features/records/README.md)。本工程与音频板工程分离，不提供产品菜单、网页、电池、电机或CAD实现。

## 当前阶段

资料中的HXB为双Type-C ESP32-S3，原理图U4标`ESP32-S3-WROOM-1-N8`。2026-10-10用户连接后，已识别原生USB Serial/JTAG的`COM7`，ROM探测读到ESP32-S3修订v0.2、16MiB Flash，芯片信息报告8MiB PSRAM（AP_3v3）；PSRAM读写未测。实板容量与资料N8标注有差异，实物模组后缀、PCB版号仍待核，不能由容量推定完整型号。原理图文件和正反面图片来自本机已有资料包，未复制第三方固件。[ROM日志](evidence/h0-native-usb-rom.log)已脱敏保存；尚未烧录、验证应用心跳或测试UART口。

`main/board_probe.c`为原创最小板级程序，不初始化GPIO/SPI/I2C/RGB/屏幕/NFC/网络。两种构建只改变控制台入口。屏幕型号、驱动板、色型、电平、BUSY极性均未知，目前**没有启用屏驱动**。测试图片的296×128来自旧项目参考，不宣称已核实实屏。

## 首轮接入表

| 对象 | 已核资料 | 接入条件/动作 |
|---|---|---|
| 标UART的Type-C | USB1→CH343P→S3 UART0，资料中的RXD/TXD对应GPIO44/43，DTR/RTS控制EN/GPIO0 | 首先只用这一口＋数据线接电脑，外接屏/模块全部先断开；枚举新COM并对照板上UART标识 |
| 标USB的Type-C | USB2→S3原生USB，D−/D＋对应GPIO19/20 | 第一口验证后单独换到USB口检查枚举/ROM恢复。不要把控制台换口造成的“无日志”当作芯片损坏 |
| 两USB供电 | 资料图D1/D2把两个VBUS分别经二极管接5V网；原生USB的OTG零欧姆旁路标NC | 首轮一个口供电，不外接第二电源；资料路径并不能证明双口同时供电/反灌/OTG已验证 |
| BOOT/RESET | BOOT将GPIO0拉低，RESET将CHIP_PU/EN拉低 | 手动进ROM：按住BOOT，短按RESET，松开RESET后再松BOOT；确认新串口，再探测，不靠现有应用启动 |
| 板载RGB | GPIO48接WS2812B数据，供电5V | GPIO48保留，本轮程序不操作RGB；仅亮电源灯不算程序已运行 |
| 其他板级保留 | GPIO0/3/45/46为启动/板级控制相关；GPIO19/20、43/44为USB/UART；未知内存版本前保留26–37；39–42暂保留调试 | 不把官方DevKitC的余量或音频板固定占用复制成HXB接线表 |
| 屏幕 | 旧资料只支持“2.9英寸、296×128，黑白/黑白红可选”的参考描述 | 需屏背面/排线完整型号、驱动板型号/版本、VCC/GND/CLK/DIN/CS/DC/RST/BUSY文字，以及供电/逻辑电平 |
| 屏幕信号提案 | HXB资料显示GPIO4–9外露且没有相应板载负载：SCK4、MOSI5、CS6、DC7、RST8、BUSY9 | 仅为接线审阅提案，不是现在可带电连接的表。RST8不能接HXB的RST/EN；BUSY9为输入，模块极性待核；MISO不默认需要 |
| 旋钮 | 型号/模块电路未取得 | 板级/屏基础通过后核A/B/按压引脚、电压、模块上拉和共地，再分配独立空闲引脚；不在本轮冻结成品控件 |

不明确的供电/逻辑电平和驱动板版号先保留未知。裸屏排线不能直接接HXB GPIO；必须确认匹配的升压/驱动板、排线方向和控制器。不能以旧STM32项目能显示推断S3固件可以直接烧入。

## 现在的辨认与连接步骤

1. 只拿HXB和一条确认能传数据的Type-C线，按板背面UART/USB丝印选择UART口接电脑；先不接屏。
2. 用`tools/list-ports.ps1`列出USB串口，记录新增COM、VID/PID与设备名。没有新增时先核线材/接口、驱动与设备管理器；蓝牙COM3/COM4不作为目标。
3. 记下模组金属罩和PCB版本，按BOOT/RESET步骤进入ROM。对确认的HXB端口执行只读探测，例如`python -m esptool --chip esp32s3 --port <HXB_COM> flash_id`。该探测不写Flash，但会改变复位/启动状态；使用工具链里的Python。不要运行`erase_flash`。
4. Flash实际容量明确且实板与资料对应后，才选择下面的板级诊断固件下载。首次下载会覆盖目标扇区中的已有应用；需按实际Flash容量复核配置。没有确认目标端口时不得猜COM。
5. 板级日志可读并完成UART/原生USB恢复后，再核屏型号/驱动、逻辑和接线。若暂时不知道型号，可以先逐字抄屏背面/排线/驱动板的标识；不要按尺寸猜控制器。

## 工具与构建

固定ESP-IDF **v5.5.2**，与现有音频基线使用相同SDK。具体本机路径由不提交的`toolchain.local.json`提供；克隆后需按本机ESP-IDF安装建立该文件，含idf_root、idf_python、idf_tools_root三个字段，构建脚本只设置子进程环境。本机SDK源是已用的clean副本，无`.git`，版本依据`version.txt`/CMake检查；提交出处沿用音频基线记录，不宣称本轮重新核过完整源码提交。

在项目根运行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File firmware/prototypes/hxb-peripherals/tools/list-ports.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File firmware/prototypes/hxb-peripherals/tools/build.ps1 -Profile uart
powershell.exe -NoProfile -ExecutionPolicy Bypass -File firmware/prototypes/hxb-peripherals/tools/build.ps1 -Profile usb
```

UART控制台固定115200，默认TX43/RX44；USB控制台为USB Serial/JTAG（19/20），不是USB-OTG自定义应用。Flash暂用4MiB/DIO/40MHz保守构建且不启用PSRAM，**不表示实板只有4MiB或没有PSRAM**。应用分别打印固件/SDK、芯片信息、Flash读取结果、复位原因和5秒心跳；不打印私人配置。实际容量由ROM探测与应用物理读取核对，不能用构建配置当测量。

构建产物位于`build/uart`或`build/usb`。实际接入条件齐备后，在同一IDF环境按该目录`flash_args`下载完整引导/分区/应用；不要将应用bin烧到地址0。下载/监视示意：

```powershell
idf.py -B build/uart -p <已确认的HXB端口> flash monitor
# 原生USB入口单独验证，控制台和端口须对应，不同时连接两板猜端口。
idf.py -B build/usb -p <已确认的HXB端口> flash monitor
```

上述命令在本工程目录及已经激活相同IDF的终端执行。两份构建各自使用`.config/sdkconfig.uart`/`.config/sdkconfig.usb`，分开缓存；切控制台不应覆盖另一份测试配置。构建日志在`evidence/`；工程源码与脱敏证据已交接，构建输出及本机工具链配置不提交。

## 第一个显示测试的顺序

| 步骤 | 可执行内容 | 预期证据/停止条件 |
|---|---|---|
| H0资料与ROM入口 | 核实实板、UART/USB端口、Flash探测和GPIO保留 | 板/模块型号、COM对应关系、ROM返回；USB枚举仅是接入证据，不是烧录通过 |
| H1板级应用与恢复 | 先UART诊断，再单独验证USB诊断；BOOT/RESET强制ROM后重新下载同应用 | 启动日志、物理Flash容量、持续心跳至少5分钟、手动恢复可复现；RESET原因有记录。只验证基础恢复，不做故障应用/全擦除试验 |
| H2匹配屏驱动与断电接线 | 屏/驱动型号和电平确定，核VCC/GND、六信号、BUSY极性和排线；更新wiring.review.json | 准确驱动版本、初始化/全刷/深睡方法；未知条件保留NOT_READY，不以示例默认波形试错上电 |
| H3静态图 | 已核驱动先全白、黑白pattern、再全白，按厂商允许间隔执行 | 四边、三角/角标、棋盘方向正确；记录供电、BUSY起止、刷新耗时、超时。BUSY超时退出，不无限等、不自动反复刷 |
| H4中文 | 使用离线chinese位图显示固定短句、数字和标点 | 肉眼/照片核对无乱码/裁切/镜像。PNG正确仅证明素材正确，不能代替实屏中文通过 |
| H5刷新与残影 | 同条件3次切图；仅准确屏/驱动明确支持局刷时再做一次局刷对照 | 分别记录全刷/局刷时间、残影、闪烁和允许频率；三色屏不默认支持局刷。驱动深睡后重启/再初始化验证 |
| H6刷新期间响应 | 独立显示任务执行已核刷新，记录心跳/串口控制时序 | 心跳与控制不被BUSY无限等待卡住；两板分工结果不等于音频＋显示同主控并发通过，整合后再验证D054/T03/T11 |

首轮测试没有产品页面、菜单或生日效果。图案/短句只是显示诊断，刷新时序和驱动参数只能取准确屏的资料。本阶段不足以确认整机音质、显示与播放并发或S31迁移通过。

## 测试素材

`tools/make-fixtures.py`生成原创黑白定位图和中文图，以及4736字节/帧的BIN。布局为行优先、MSB先、左上原点、1白0黑。最终屏可能采用128×296物理扫描方向或相反位极性，必须由匹配驱动转换，不能把BIN直接视为所有2.9寸屏可用的RAM数据。

```powershell
python tools/make-fixtures.py --font C:/Windows/Fonts/msyh.ttc
```

此处使用系统字体栅格化，不复制字体文件；素材为离线测试用途。本机Pillow版本和素材校验值记录在`assets/manifest.json`。屏是三色时黑层/色层数据规则同样须按准确驱动处理。

## 结果与后续NFC

实际结果维护在`evidence/results.json`和`evidence/session.md`：分别记录资料核对、编译、ROM探测、烧录、实屏观察；未执行写NOT_RUN，缺准确输入写NOT_READY。构建日志中的本机路径已换成 `<PROJECT>`、`<IDF_PATH>`、`<IDF_TOOLS>`；照片、设备标识和本机路径不提交。

NFC按D091改用[自制PN7160 B版](../../../hardware/prototypes/nfc-pn7160-validation/README.md)，下面只是本板作为主机时的接线条件；早期`PN7160_MINI_I2C`与6P线束方案仅作可选对照。读卡板焊接上电后，核对其电源轨与3.3V逻辑、独立VEN/IRQ、总上拉/共享I2C、线圈/壳厚/金属；先有界UID读取与故障恢复，再做可信放取。输出原始身份、CARD_INSERTED/REMOVED、CARD_UNCERTAIN、READER_FAULT接行为层，不用一次漏读控制播放；跨B/C替换按D089由[主控制器](../../simulator/README.md)处理。

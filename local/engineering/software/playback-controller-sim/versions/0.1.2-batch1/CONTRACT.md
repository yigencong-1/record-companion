# RC-08 第一批命令、事件与状态交接

基线：合并后main `5262430cb385316403daadc68f4142c04d6f2259`，依据当前 `product/interfaces.md`、`product/validation.md`、D052/D066–D085。实现版本 `0.1.2-batch1`。本文命名是PC模拟器的语义契约候选，不冻结固件API、实体按键、传输协议或最终单活动模式架构。

03音频板（原08）、04 HXB（原05）保持各自已有底层诊断工程；本表只用于将其观测/命令接入控制器，不要求替换底层代码。当前只有FakeNFC、命令记录式FakeAudio、VirtualClock及只读RAM目录夹具，未连接两块S3板。

## 命令/事件交接表

| 发送方/语义 | 本机入口及关键载荷 | 控制器处理及必须保留的信息 | 本批状态 |
|---|---|---|---|
| 04可信新放置 | `CARD_INSERTED(card, placement_id)` | 身份为技术类型＋完整UID bytes/长度；ID由适配器在本次可信放置中生成。相同ID重复输入不启动；新A有效则接管，B/C按确定路径建会话，仍活动C遇不同B/C标UNRESOLVED | 已测，可信物理判定本身待硬件 |
| 04可信取走 | `CARD_REMOVED(placement_id)` | 先检查当前物理放置。只结束仍拥有此放置的B；A/C继续；旧B早已被点歌接管时不得停止新音频 | 已测 |
| 04启动盘点 | `BOOT_HELD(card, placement_id)` | 不创建自动播放请求，等待`PLAY/START_CURRENT_CARD`；晚到启动扫描也必须标启动盘点，不能当运行中新放置 | 已测，启动盘点边界需适配器保留 |
| 04原始UID/短漏读/冲突 | `UID_OBSERVED(card)`、`CARD_UNCERTAIN` | 原始扫描只作诊断；同UID不重复启动，邻UID不推定换片，UNCERTAIN不推定取走 | 已测域逻辑；不宣称50/100/200ms实物可靠性 |
| 04读卡器故障/恢复 | `READER_FAULT`、`READER_RECOVERED(card或None)` | B短故障保持并发恢复请求，持续超模拟阈值保护退出/清空并记录故障；保留物理UID。原UID恢复不触发，须可信空座后新放置；故障不能被取走/延迟放置悄悄清除 | 已测；1000ms只是注入参数 |
| 本体/网页独立点歌 | `SELECT_TRACK(track_id)` | 先预检映射/目标/资源；失败保留旧模式。有效则完整退出旧B/C，创建新的普通播放操作；实际启动失败停止不回滚/不自动重试 | 已测；只有虚拟预检和音频回调 |
| 明确执行当前卡绑定 | `START_CURRENT_CARD` | 启动盘点后或明确重试时使用；仍需预检。B故障保护后不可绕过真实重新取放资格；同次UID自动重复不得调用它 | 已测部分，不含D078保存新版 |
| 本体模式音频控制 | `PLAY/PAUSE/STOP/NEXT(session_id可选)` | 当前会话PLAY恢复暂停进度，STOP锁定后PLAY从最新选曲0:00；STOP后NEXT静音选曲。带旧session的模式命令拒绝，普通音频控制可无session | 已测所列确定状态；PAUSED/STARTING/ERROR中的NEXT返回OUT_OF_BATCH_CONTROL_STATE，不是成品规则 |
| 本体退出模式 | `MODE_EXIT(session_id可选)` | 清空模式/选择/音频，消费当前放置资格；重复扫描不会重启，可信取走再放才自动激活 | 已测 |
| 03执行开始/恢复/暂停/停止 | `AUDIO_START/RESUME(token, offset_ms)`、`AUDIO_PAUSE(token)`、`AUDIO_STOP(token, invalidate_through)` | 音频适配器串行执行控制器当前有效操作，保留token。不要执行已经过时的STOP/开始命令；STOP确认只说明底层已停，不重新决定当前逻辑状态 | FakeAudio只记录命令，硬件执行/响应另验 |
| 03开始成功/开始失败/自然结束 | `AUDIO_STARTED(token)`、`AUDIO_START_FAILED(token, reason)`、`EOF(token)` | token完全匹配当前音频操作，且逻辑状态合适时才接受。仅STARTING可成功/失败；仅PLAYING可EOF。旧session或同session旧operation的EOF不得切曲，STOP/PAUSE期间不得循环 | 已测含迟到回调 |
| 03停止完成 | `AUDIO_STOPPED(token)` | 不借旧停止确认覆盖新操作；逻辑已在STOP/MODE_EXIT时失效旧代次 | 迟到回调隔离已测，实物停音时延未测 |
| 内容保存/删除/运行中IO错误/修复 | `SAVE_BINDING/SAVE_PLAYLIST/DELETE_TRACK/DELETE_PLAYLIST/TRACK_READ_ERROR/MEDIA_PUBLISHED` | 本批入口明确返回`DEFERRED_BATCH2`，不伪装成功；播放失败不同于自然EOF，运行坏歌跳过/媒体发布留第二批 | X07–X12 DEFERRED |

音频板尚只有单声道/固定文件诊断接口，HXB尚负责原始读卡/外设验证；上表先让两侧携带身份、可信证据和回调代次，分别汇总结果，不假设当前固件已实现这些契约。

## 状态与编号

| 领域 | PC实现/字段 | 范围与不变量 |
|---|---|---|
| TagPresence | `state,card,placement_id,consumed,requires_replacement,reader_health,fault_since_ms,boot_held` | 物理卡与读卡健康/触发资格独立。BOOT等待意图穿过短故障恢复；新可信放置与读卡恢复不混为一谈 |
| ModeSession | `session_id,kind,origin_card,owner_placement,binding_revision,snapshot` | 仅B/C持有持续模式；A无常驻会话。C同片重新放置保留session，B真实离座退出。并行/不同B/C完整替换仍待决定 |
| AudioState | `status,position_ms,token` | STOPPED/STARTING/PLAYING/PAUSED/STOPPED_USER/STOPPED_ERROR；暂停/停止/模式是不同维度。新B/C启动失败后的会话资源处理不作为最终产品规格，本批重点锁定不回滚/不自动重试 |
| TrackSelection | `snapshot,index,track_id` | STOP后保持选中曲，NEXT更新选择但不发开始命令，PLAY从此曲0:00开始 |
| PlaylistSnapshot | 不可变`playlist_id,revision,tracks` | 本批从只读夹具取得结构，保存/编辑与活动快照关系(X07)尚未验收 |
| MediaVersion | `track_id,version` | 本批仅用于音频token的媒体身份，修复发布/旧句柄释放尚未实现 |
| BindingStore | `FakeCatalogStore.bindings/playlists/tracks` | 仅RAM夹具，测试初始化时设置，运行接口不进行保存。无提交、幂等、持久化或掉电恢复结论 |
| DeviceState | `state_revision,presence,mode,selection,audio,last_error,commit_seq` | 整合控制器权威状态；本批`commit_seq=None`明确未实现 |

`event_seq`是串行处理输入序号；`placement_id`是可信放置唯一标识；`session_id`是模式生命周期标识；`operation_seq`在开始/恢复/暂停/停止时失效旧音频操作；`commit_seq`只能由真实成功保存产生，本批不得用event_seq或state_revision代替。实物适配器的placement ID需带启动代次或保持全局唯一，避免重启后旧排队事件撞号。PC假件用独立递增字符串，不声称满足跨设备持久化。

音频token携带`session_id（普通播放为None）,operation_seq,track_id,media_version`。同session内切歌也必须更新operation_seq；只检查session不足以隔离上一首迟到EOF。

## 决定覆盖与下一批

| 决定 | 第一批可观测输入/动作/状态 | 实际案例与覆盖边界 |
|---|---|---|
| D052/D073 | BOOT_RESET/BOOT_HELD→清旧会话→等待明确PLAY | X04、BOOT02；无RAM断电恢复结论 |
| D066/D067 | 可信ABC、EOF、退出/新放置→B/C循环或结束→资格分离 | X01–X03、L05/L06、LOOP01；特殊行为适配器待后续 |
| D068 | 有效A/SELECT_TRACK接管，模式内暂停/STOP/NEXT，旧代次无效 | L10/L12/L15、RACE01–03；调音量、PREV及PAUSED状态NEXT未覆盖 |
| D069/D070 | 技术类型/UID完整身份到本体绑定；不固定按钮/灯光 | IDENTITY01；没有实体按键或灯光实现 |
| D071/D072 | C同片保持进度/STOP；B故障保护而非伪造离座，恢复后真实取放 | X03/X06、L27、ADAPTER01/02；真实阈值/可信取放需HXB证据 |
| D074 | 预检失败保留旧会话，启动失败停止不回滚，无同放置自动重试 | X05、L13/L25、D074-A、RACE02；重试仅明确命令或真重新取放 |
| D075/D079/D082 | PAUSE保进度、STOP保模式、NEXT静音、PLAY当前曲0:00、MODE_EXIT完整退出 | X02/X03、E01/E15、L12/L27；非音频行为仅以会话保留表示，未驱动生日效果 |
| D076/D077/D078 | 引用保护、配置新版本与旧活动快照、在位保存不触发 | X07/X08留第二批；不可把只读快照类型当保存测试 |
| D080/D084 | 运行坏歌跳过/全部坏停止、完整修复发布解锁、不插播 | X09/X10留第二批；本批仅模拟启动失败，不冒充运行中坏曲测试 |
| D081 | 离线交互和基础编辑 | 本批只运行离线控制器；编辑、网页和固件未实现 |
| D083/D085 | 歌单引用保护、最后成功保存、请求幂等/响应同步/持久恢复 | X08/X11/X12留第二批；commit_seq未实现 |
| RC-08A-01 | 仍活动C1收到新的有效B2/C2 | 实际执行隔离场景并报告UNRESOLVED，模拟器屏障保留旧状态仅便于安全观察，不代表用户决定保留旧C |

第一批确定行为可以独立复跑。RC-08A-02领域契约只有当前范围准备完成，RC-08B-01/X01–X12全批及R2仍未全部完成；配置提交/引用保护/媒体修复、持久化与故障注入是下一批；网页/固件/真实读卡、音频欠载及SD掉电是另外证据层。

# RC-08 命令、事件与状态交接（0.2.2-batch2）

2026-10-10，依据共同main规格基线`5262430cb385316403daadc68f4142c04d6f2259`与D052/D066–D085。03音频板、04 HXB仍各自保留底层工程。本文是PC模拟语义契约，具体字段/错误码及SQLite不是成品接口定稿；总规划协调接入。本工程没有向两板发送命令。

最新证据：[第二批21 PASS](evidence/run-20261010-batch2-confirmed/summary.md)、[首批回归26 PASS](evidence/run-20261010-batch1-confirmed/summary.md)。0 FAIL、0 UNRESOLVED；真实SD/适配器/MP3三层DEFERRED。此前两项未决行为已由用户在本对话确认，记录见BATCH2_PLAN末尾，尚不代替公共D编号。

## 统一命令与事件

| 发起方/事件 | 关键载荷 | 设备端处理与可观测结果 |
|---|---|---|
| 04 `CARD_INSERTED` | 完整技术类型、UID bytes/长度、可信placement_id | 相同放置不重复；有效A接管；新的有效B/C完整替换旧模式，新模式结束不自动恢复旧模式。无效新目标预检保留旧模式；同一张活动C仍按D071保留 |
| 04 `CARD_REMOVED` | 当前可信placement_id | 仅结束仍拥有该放置的B；A/C继续；旧放置不能停止新播放 |
| 04 `BOOT_HELD` | card、带启动代次的placement_id | 只识别并等待PLAY，不合成运行中新放置；真实进程重启已验证C不恢复 |
| 04 `UID_OBSERVED/CARD_UNCERTAIN` | 原始身份/不确定证据 | 原始扫描不触发，短漏读不伪造取走，邻UID不推断换片 |
| 04 `READER_FAULT/RECOVERED` | 健康与恢复身份分开 | 短故障保持B并请求恢复；长期故障保护退出，恢复不重启，必须可靠空座后新放置。1000ms只为测试参数 |
| 本体/网页 `SELECT_TRACK` | track_id | 预检失败保留旧模式；有效则先退出旧B/C再点播；首次实际启动失败停止，不回滚、不自动重试 |
| 本体/网页 `START_CURRENT_CARD` | 明确用户意图 | 预检保存版绑定后执行，可在保存后显式应用新绑定；不能由重复UID扫描调用，也不能绕过B故障后的重新取放要求 |
| 模式 `PLAY/PAUSE/STOP/NEXT` | 可选session_id | PAUSE保进度；STOP保模式且锁循环，STOP后NEXT只选曲保持静音。明确PLAY从当前选曲沿原快照寻找可播曲，找到后0:00播放，无可播则仍停止。旧session拒绝；PAUSED/STARTING/ERROR中NEXT未冻结 |
| 模式 `MODE_EXIT` | 可选session_id | 停止、清选择/模式/失败屏蔽；消费在位资格。仍在位不自动重启，明确启动或真实新放置按对应规则执行 |
| 03 `AUDIO_START/RESUME` | token、offset_ms | token含session_id、operation_seq、track_id、media_version；按有效操作顺序执行并打开对应媒体版本 |
| 03 `AUDIO_PAUSE/STOP` | token、invalidate_through（STOP） | 执行层保留代次并处理失效屏障，过时STOP不能误停新音频；停止确认不重新决定模式 |
| 03 `AUDIO_STARTED/START_FAILED/EOF/STOPPED` | 原token、reason（失败） | token及状态匹配才接受；初始启动失败按D074，已运行模式的下一首打开失败按D080跳过。STOP/PAUSE不被迟到EOF唤醒 |
| 03 `TRACK_READ_ERROR` | 原token、IO原因 | 与EOF分开；只接受当前PLAYING操作。标记当前媒体版本，按冻结顺序有界跳过；全坏停止但保模式；旧媒体错误不毒化已发布新版本 |
| 内容 `SAVE_BINDING` | request_id、card、Binding或None、可选view_revision | None为显式解绑；成功只保存，不合成物理事件/切模式；A只能Track。旧视图新请求允许成功覆盖 |
| 内容 `SAVE_PLAYLIST` | request_id、playlist_id、tracks、可选view_revision | 创建/修改保存版，轨道必须存在；不改变活动快照。重复曲目项未定义，本机返回UNRESOLVED诊断，不宣称产品拒绝策略 |
| 内容 `SAVE_BIRTHDAY` | request_id、唯一target或None | 只建模唯一内容引用，用于卡/菜单共享及删除保护，未实现生日效果 |
| 内容 `DELETE_TRACK/PLAYLIST` | request_id、track_id/playlist_id | 提交时重查保存卡/歌单/唯一生日/活动快照/音频占用，拒绝时给references。歌单删除不删曲目文件；歌曲删除为目录不可见，物理文件回收待下一层 |
| 内容 `PUBLISH_MEDIA` | request_id、track_id、upload_id | 真实候选WAV完整校验、同步不可变文件后，事务提交新目录版本和回执。半文件/格式失败/注入无空间/提交失败不解锁 |
| 内容 `MEDIA_PUBLISHED` | track_id、media_version | 只认可已提交且文件存在的版本；清旧失败资格，不改变token/选择/停止锁，不插播，下次正常轮到再开新版本 |

## 保存回执、通知与错误

| 输出 | 字段与规则 | 实际验证 |
|---|---|---|
| `CONTENT_REPLY` | outcome、replayed、原receipt、latest_config；原receipt内request_id、kind、原commit_seq及对象revision/媒体version | X12、PROC-TXN、PROC-DUP：A成功/回执丢失→B成功→A重试，返原A回执和最新B，不再提交 |
| `CONFIG_COMMITTED` | 只在本次新成功事务后发出，配置含实际commit_seq | X11：失败不发成功通知；旧网页的新保存可以覆盖；活动快照保持 |
| UI显示 | 比较设备commit_seq，丢弃迟到旧通知；原回执用于该请求结果，latest_config用于当前显示 | 两个ClientView抽象适配器均显示最后成功B。实际HTTP/墨水屏未验证 |
| `CONTENT_REJECTED` | reason、具体references；没有成功receipt/新commit_seq | DELETE_BLOCKED_REFERENCED、TARGET_MISSING、PRECHECK_A_REQUIRES_TRACK、MEDIA_INCOMPLETE、MEDIA_VALIDATION_FAILED、NO_SPACE、STORAGE_FAILURE |
| ID协议诊断 | REQUEST_ID_REQUIRED、REQUEST_ID_PAYLOAD_MISMATCH；同ID不同载荷不写入 | 处理中重复仅提交一次；跨进程重启后仍识别成功请求。命名空间、失败回执保留、成功去重保留时长待协议落实 |
| 媒体资格/失败 | TRACK_FAILED包含token和obsolete_media；TRACK_REQUALIFIED含track_id/version；全坏报ALL_TRACKS_UNPLAYABLE | X09/X10/MEDIA-OLD/RUNTIME-OPEN：下一首打开失败有界跳过，再失败重新屏蔽，修好只解锁不发声 |

## 状态与持久化边界

| 领域 | 当前字段/载体 | 边界 |
|---|---|---|
| TagPresence | state/card/placement_id/consumed/requires_replacement/reader_health/fault_since_ms/boot_held | RAM，物理事实与健康独立；重启重新盘点 |
| ModeSession | session_id/kind/origin_card/owner_placement/binding_revision/snapshot | RAM，不恢复旧B/C；结构快照不可变 |
| TrackSelection | snapshot/index/track_id | RAM，STOP保选曲；STOP后NEXT更新选曲但静音 |
| AudioState | status/position_ms/token | RAM，STARTING/PLAYING/PAUSED/STOPPED/STOPPED_USER/STOPPED_ERROR |
| 活动媒体失败 | failed_tracks：track_id→失败media_version；mode_music_started | RAM，媒体版本隔离，不持久恢复旧坏歌屏蔽 |
| MediaVersion | track_id/version；保存目录含file、validated | SQLite权威版本指针；真实WAV版本文件留旧句柄安全使用，下一次打开用新版本 |
| 保存配置 | bindings/playlists/tracks/birthday/commit_seq | SQLite真实文件；config JSON及成功去重原回执在同一事务保存 |
| DeviceState | state_revision/presence/mode/selection/audio/last_error/commit_seq；输出保存/活动revision和media_versions | 统一可观测状态；RAM夹具commit_seq=None，真实保存模型取已提交值 |

event_seq是串行输入编号，state_revision是运行状态观察版本，placement_id是物理放置编号，session_id是模式生命周期编号，operation_seq是音频代次，commit_seq仅为成功持久化提交序号。各自独立。硬件placement/session/operation标识或整个回调信封需带启动代次，使重启前排队事件无法撞上新编号；PC假件当前每个独立Rig从1起，不假装满足硬件跨启动保证。

```mermaid
flowchart TD
    U["保存请求或媒体发布"] --> I{"已有同request_id成功回执？"}
    I -->|同载荷| R["返回原回执和最新设备配置"]
    I -->|不同载荷| E["协议诊断，不写入"]
    I -->|没有| V["串行事务中重新校验目标及引用"]
    V --> F{"校验和写入成功？"}
    F -->|否| O["回滚，保留旧配置和音频"]
    F -->|是| T["同一事务保存配置、commit_seq、原回执"]
    T --> C["COMMIT成功"]
    C --> N["通知最新配置，媒体只恢复资格"]
    N --> A["当前活动快照继续；停止音频仍静音"]
```

## 03/04需要提供的具体内容

| 对接方 | 下一步所需输入/保证 | 由其专项验证的实际证据 |
|---|---|---|
| 03 S3音频板 | 当前文件格式/SD打开方式；AUDIO_START/RESUME/STOP/PAUSE执行顺序；所有成功、EOF、IO错误回传原token；STREAM与媒体version对应；区分首次启动失败/运行中读错；释放旧句柄的确认 | 实际WAV/MP3/音量三键、停音时延、失败原因、异步回调与失效顺序、旧文件句柄安全；PC不作音質/欠载结论 |
| 后续存储联合接入（总规划协调03/04） | 独立临时文件、完整长度/格式校验、sync/close、不可变版本和目录提交；配置与去重回执可恢复关联；成功commit_seq才能反馈已保存 | 真实SD最长阻塞、音频并发、无空间/断网、物理掉电、文件发布恢复；SQLite仅本机验证路线 |
| 04 HXB外设与识别 | UID技术+完整bytes/长度；可信placement/removal、BOOT盘点与运行新放置分开；reader_health独立；恢复后空座证据；硬件实测保护阈值 | 标签取放/邻片/漏读/持续故障/恢复，具体阈值与可靠性；原始UID不直接映射为自动播放 |
| 04后续墨水屏/旋钮UI | 共用语义命令与设备快照；显示保存版与活动版、最新commit_seq、当前selection/STOP、引用具体来源与故障原因；用户明确执行新绑定单独表达 | 旋钮命令映射及屏刷反馈由该专项落实；旧通知不覆盖新显示，断网重连读设备权威状态 |

当前两板的实时固件进度需由各自专项提供，本工程未读取其新状态，不把历史单文件诊断当当前完成度，也不要求替换板级工程。

## 剩余问题与验收界限

用户已确认RC-08A-01完整替换、不自动恢复旧模式；RC-08B2-01明确PLAY从当前选曲沿活动快照寻找可播曲。两项均已移除原隔离屏障并PASS，额外RECOVERY-ORDER验证恢复选曲不采用新保存顺序。原0.2.1未决证据与源码保留，以记录当时未定状态；本机决定记录待总规划统一纳入公开规格。

现有工程覆盖X01–X12确定序列；SQLite五个提交中断点、媒体三个中断点、旧真实句柄、进程重启和处理中幂等均有原始证据。全部确定性模拟完成不替代完整R2、实际UI/HTTP、MP3解码、真实NFC、音频/SD并发、物理断电或S31复测。更多参数和故障计划见[BATCH2_PLAN](BATCH2_PLAN.md)，复跑命令见[README](README.md)。

# 底层诊断命令与行为层接入

当前版本 **08-s3-audio-v2**；以下是已实现源码的语义，尚未取得板上运行证据。只处理两条固定测试文件；曲库、歌单、ABC 模式、NFC、会话快照与跨 B/C 替换不在本工程。02 的行为模拟与本工程实物验证分别记录。

## 命令与返回值

输入为小写 ASCII 命令加 CR 或 LF，不把单个键字符当成完整命令。

| 产品操作 | 本轮诊断入口 | 实现语义及接入限制 |
|---|---|---|
| PLAY | `wav` / `mp3` / `play` | 从 0:00 打开并启动文件；`play` 重播当前已选文件。先做 SD/文件打开预检，再停止旧播放；命令成功只表示 RUN 请求被接受，实际启动、PCM 写入和发声分开观察 |
| PAUSE | `pause` | 仅 RUNNING→PAUSED；重复 PAUSE 保持暂停；不打开新文件，不触发恢复或重播 |
| RESUME | `resume` | 仅 PAUSED→RUNNING，保留管线读取位置；STOP/EOF/ERROR 后拒绝恢复，重复 RESUME 在 RUNNING 时保持播放 |
| STOP | `stop` | 先关闭功放，再停止已启动管线；无播放时保持静音；不自行选下一首或重新运行 |
| NEXT | `next` | 返回 `ESP_ERR_NOT_SUPPORTED`，选曲与播放不变。最终 MODE_NEXT 由控制器持有歌单/选曲，STOP 后只更新选曲；本轮不伪造歌单来验证该规则 |
| 实体播放键 | `toggle` / KEY1 | 本轮诊断便利操作：播放时暂停、暂停时恢复、停止/正常结束后从当前文件开头重播；不得把它直接映射成幂等 PAUSE |
| 音量 | `+` / `-` / KEY2 / KEY3 | Codec 每次 ±5%，初始 5%、上限 40%；未初始化或底层被阻断时报状态错误 |

KEY1/2/3 在 MP3 阶段启用，30ms 消抖。三键映射是本轮测试工具，不冻结成品控件。v1 的 `pause` 是切换/重播；v2 将该便利语义移到 `toggle`，新增明确的 `pause`、`resume` 和 `play`。

`run()` 异步返回后可能尚处于 NONE。此时 STOP/换文件返回状态错误并关闭功放，不能以底层“已经停止”的返回值误记 STOP 成功；等 RUNNING/ERROR 状态明确后再操作。停止失败或启动 API 失败时阻断继续启动，需复位后重试，不自动恢复旧歌。

## 事件与错误

下表为便于阅读省略了状态字符串的 `ESP_AUD_SIMPLE_PLAYER_` 前缀；实际日志如 `raw_state=ESP_AUD_SIMPLE_PLAYER_RUNNING`。命令返回与事件是两类记录，不能用单个命令返回值当作最终播放状态。

| 源日志 | 可解释的含义 | 不可据此认定 |
|---|---|---|
| `command_seq=... cmd=... result=...` | 本次串口诊断命令的返回结果；底层失败另记录 `backend_op` 和原错误码 | 听到声音、控制时延合格、产品 operation_seq 已实现 |
| `event_seq=... event=STATE raw_state=RUNNING` | 播放器已报告运行状态 | 已有 PCM 输出或真实发声 |
| `event=MUSIC_INFO ...` | 管线报告音频参数；固定输出仍为 48kHz/16bit/mono | 双声道或音质通过 |
| `raw_state=PAUSED / STOPPED` | 暂停/停止事件；STOPPED 不当 EOF | ModeSession 退出、当前曲目/引用已由行为层清空 |
| `raw_state=FINISHED` | 管线报告完成；正常素材播放到尾部时的 EOF 候选证据 | 实际听完、任意截断/损坏文件均可正确识别、自动循环已实现 |
| `raw_state=ERROR` | 运行期底层错误，关闭功放且记录 `player_errors` | 自带精确 track_id、媒体版本或错误类别 |
| `PCM write failed` | Codec 写入失败，关闭功放并锁定该次输出；增加 `write_errors` | SD 读失败或 CPU 欠载的确定根因 |
| `preflight=FILE_OPEN_FAILED` | 指定文件预检未能打开，返回 `ESP_ERR_NOT_FOUND`，旧播放尚未被替换 | “必然是缺文件”；具体 fopen/SD 原因须结合底层日志 |

v2 的局部 GMF 修正将 `ferror` 导向 IO_FAIL 而非文件结束；主机源码测试覆盖正常 EOF、完整读取、两次短读及部分数据伴随错误。解码失败和文件系统层的真实异常仍需实物注入确认；合法但缩短的音频或库未识别的损坏可能仍报告完成，不能承诺任意错误均产生 ERROR。

当前命令/事件序号只在本次启动内递增，不等于 `session_id`、`operation_seq`、媒体版本或持久化提交号。管线回调没有模式所有者信息，不能直接接入会话控制器处理旧 EOF。

```mermaid
stateDiagram-v2
    state "已选文件 / 静音" as Selected
    state "启动请求已接受" as Starting
    state "播放" as Playing
    state "暂停" as Paused
    state "正常完成候选" as Finished
    state "底层错误 / 静音" as Failed
    Selected --> Starting: PLAY
    Starting --> Playing: RUNNING 事件
    Starting --> Failed: ERROR 事件
    Playing --> Paused: PAUSE
    Paused --> Playing: RESUME
    Playing --> Selected: STOP
    Paused --> Selected: STOP
    Playing --> Finished: FINISHED 事件
    Playing --> Failed: ERROR / 写入失败
    Finished --> Starting: 显式 PLAY
```

此图描述源码预期，尚未由实物验证；NEXT 尚未实现，也不会隐式触发 PLAY。事件从后台任务到达，记录分析要结合日志顺序和错误，不只看图中的目标状态。

## 后续行为层适配需要的输入

控制器先决定并预检 `selected_track_id`、本次媒体版本与实际文件 URI，再调用底层启动/暂停/停止。建议启动上下文使用不可变的 `session_id + operation_seq + track_id + media_version`；停止旧管线并确认收束后才能绑定新上下文。旧回调失效、STOP 锁、坏曲跳过、NEXT 只选曲及模式退出由控制器维护；不得用读到回调时的“当前选曲”反填旧事件。

本轮日志用于确认底层事实，尚未实现以上适配器，也没有 ABC 通过证据。跨 B/C 的完整替换规则已由 [D089](../../../product/decisions.md) 确认，本固件仍未实现或验证。

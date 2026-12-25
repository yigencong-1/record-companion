"""ABC 唱片与曲库统一控制器的纯软件模拟（RC-08B-01）。

不依赖 ESP32、NFC 或 SD，所有输入都是确定性事件。本文件只做编排：
接收事件和命令，按 product/decisions.md 的 D 编号决定模式与音频如何变化。
具体职责在各模块，边界对应 product/interfaces.md 的 RC-PROT-01：

  presence.PresenceFilter  可信放置、离座与读卡器健康
  audio.AudioService       播放状态、操作代次与回调信封
  session.ModeSession      一次 B/C 会话的快照与选曲
  catalog.ContentCatalog   曲库、歌单、绑定、引用保护与提交

跨 B/C 替换按 D089：先预检，再完整替换；旧模式不自动恢复。
"""

from __future__ import annotations

import copy

from .audio import AudioService
from .catalog import ContentCatalog
from .presence import Insert, PresenceFilter
from .session import ModeSession
from .states import (DEFAULT_FAULT_THRESHOLD_MS, PAUSED, PLAYING, STARTING, STOP_ERROR,
                     STOPPED, STOPPED_USER)
from .store import Store


class Controller:
    def __init__(self, store: Store, present_uid: str | None = None,
                 fault_threshold_ms: int = DEFAULT_FAULT_THRESHOLD_MS, *, async_audio=False):
        self.store = store
        self.catalog = ContentCatalog(store)
        self.presence = PresenceFilter(fault_threshold_ms)
        self.player = AudioService(async_audio)
        self.session: ModeSession | None = None
        self.plain_selection = copy.deepcopy(store.ordinary_selection)
        self.binding_page = False
        self.binding_capture = None
        self.event_seq = 0
        self.last_error = None
        self.log: list[dict] = []
        self._next_session = 1
        if present_uid is not None:
            self.presence.hold_at_boot(present_uid)   # 旧 C 不跨重启恢复（D073）
        self._record("BOOT")

    # ================= 对外只读视图 =================
    @property
    def audio(self):
        return self.player.current

    @property
    def gen(self):
        return self.player.gen

    @property
    def placement(self):
        return self.presence.placement

    @property
    def async_audio(self):
        return self.player.async_mode

    @async_audio.setter
    def async_audio(self, value):
        self.player.async_mode = value

    @property
    def fault_threshold_ms(self):
        return self.presence.fault_threshold_ms

    def audio_token(self):
        return self.player.token()

    def device_state(self):
        """本体与网页共同读取的权威状态（D085：两端显示最新成功保存结果）。

        bindings/playlists 是已保存版本；session 是进入模式时的快照，两者可以不同（D077）。
        """
        session, placement = self.session, self.placement
        return {
            "event_seq": self.event_seq,
            "commit_seq": self.store.commit_seq,
            "tracks": copy.deepcopy(self.store.tracks),
            "bindings": copy.deepcopy(self.store.bindings),
            "playlists": copy.deepcopy(self.store.playlists),
            "birthday": copy.deepcopy(self.store.birthday),
            "mode_kind": session["kind"] if session else None,
            "session_id": session["session_id"] if session else None,
            "session": copy.deepcopy(dict(session)) if session else None,
            "audio_state": self.audio["state"],
            "playing_track_id": self.audio["track_id"],
            "selected_track_id": self._selected_track(),
            "ordinary_selection": copy.deepcopy(self.plain_selection),
            "position_ms": self.audio["position_ms"],
            "binding_page": self.binding_page,
            "binding_capture": copy.deepcopy(self.binding_capture),
            "placement_id": placement["placement_id"] if placement else None,
            "placement": copy.deepcopy(placement),
            "reader": {"healthy": self.presence.fault_since is None,
                       "identity_confirmed": self.presence.identity_confirmed,
                       "requires_replacement": self.presence.requires_replacement},
            "audio_token": self.audio_token(),
            "last_error": self.last_error,
        }

    # ================= 内部工具 =================
    def _record(self, event, **detail):
        self.event_seq += 1
        session, placement = self.session, self.placement
        selected = self._selected_track()
        binding = self.catalog.binding(placement["uid"]) if placement else None
        self.log.append({
            "event_seq": self.event_seq,
            "event": event,
            "detail": detail,
            "placement_id": placement["placement_id"] if placement else None,
            "session_id": session["session_id"] if session else None,
            "mode_kind": session["kind"] if session else None,
            "audio_state": self.audio["state"],
            "playing_track_id": self.audio["track_id"],
            "selected_track_id": selected,
            "playlist_snapshot_revision": session["snapshot_revision"] if session else None,
            "media_revision": self.catalog.media_version(selected) if selected else None,
            "saved_binding_revision": binding["revision"] if binding else None,
            "successful_commit_seq": self.store.commit_seq,
            "last_error": self.last_error,
        })

    def _selected_track(self):
        if self.session:
            return self.session.selected_track
        return (self.plain_selection or {}).get("track_id")

    def _remember_plain(self, selection):
        """D093：保存普通选择；保存失败时旧选择和当前播放都不变。"""
        request_id = f"selection:{self.player.boot_id}:{self.event_seq}:{self.gen}"
        receipt = self.catalog.remember_selection(request_id, selection)
        if not receipt["ok"]:
            self.last_error = receipt["error"]
            return False
        self.plain_selection = copy.deepcopy(selection)
        return True

    def _activate(self, track_id, *, position_ms=0, media_version=None):
        self.last_error = None
        self.player.activate(
            track_id,
            self.catalog.media_version(track_id) if media_version is None else media_version,
            self.session["session_id"] if self.session else None, position_ms)
        if self.session and not self.player.async_mode:
            self.session["has_started"] = True

    def _halt_in_session(self, state):
        """停止音频但保留模式（D075、D080）。"""
        self.player.halt(state, self.session["session_id"])

    def _exit_session(self):
        """完整退出 B/C：停止并清空模式播放任务（D066、D075）。"""
        if self.session is not None:
            self.session = None
            self.player.halt()

    def _start_plain(self, track_id):
        """A 点播或本体/网页点歌：普通播放，不属于任何会话。"""
        if not self.plain_selection or self.plain_selection.get("track_id") != track_id:
            self.plain_selection = {"track_id": track_id, "playlist_id": None}
        if self.catalog.playable(track_id):
            self._activate(track_id)
        else:
            # D074：实际启动失败 → 报错并停止，不回滚旧模式
            self.player.halt()
            self.last_error = "START_FAILED"

    def _session_play_from(self, index):
        """在会话中从 index 开始播放；坏曲记录并跳过，本会话不无限重试（D080）。"""
        session = self.session
        for position, track_id in session.order_from(index):
            version = self.catalog.media_version(track_id)
            if session.is_bad(track_id, version):
                continue
            if not self.catalog.playable(track_id):
                session.mark_bad(track_id, version)
                continue
            session["index"] = position
            self._activate(track_id)
            return
        self._halt_in_session(STOP_ERROR)     # 全部不可播：模式保持（D080）
        self.last_error = "ALL_TRACKS_UNPLAYABLE"

    def _trigger(self, placement, force=False):
        """按本体保存的绑定解释一次放置（D069）；预检失败时旧模式保留（D074）。"""
        binding = self.catalog.binding(placement["uid"])
        if binding is None:
            self.last_error = "UNBOUND"
            return
        kind = binding["kind"]
        session = self.session
        if (not force and kind == "C" and session and session["kind"] == "C"
                and session["origin_uid"] == placement["uid"]):
            # D071：活动 C 同片取走再放入，不重启、不改进度、不解除 STOP
            placement["consumed"] = True
            self.last_error = None
            return
        target = self.catalog.resolve(binding)
        if target is None or (kind == "A" and target.playlist_id is not None):
            self.last_error = "TARGET_INVALID"
            return
        # D068/D089：新目标通过预检后完整替换旧会话，启动失败也不回滚。
        self._exit_session()
        placement["consumed"] = True
        self.last_error = None
        if kind == "A":
            self.plain_selection = {"track_id": target.tracks[0], "playlist_id": None}
            self._start_plain(target.tracks[0])
            return
        self.session = ModeSession.start(kind=kind, session_id=self._next_session,
                                         placement=placement, target=target)
        self._next_session += 1
        if self.catalog.playable(self.session.selected_track):
            self._session_play_from(0)
        else:
            # 首次启动与运行中坏曲分离：D074 不允许首次失败自动尝试下一首。
            self._halt_in_session(STOP_ERROR)
            self.last_error = "START_FAILED"

    # ================= 物理事件 =================
    def card_inserted(self, uid):
        outcome = self.presence.insert(uid)
        if outcome is Insert.BLOCKED:
            self._record("CARD_INSERTED_IGNORED_DURING_FAULT", uid=uid)
            return
        if outcome is Insert.DUPLICATE:
            self._record("DUPLICATE_READ_IGNORED", uid=uid)
            return
        if outcome is Insert.CONFLICT:
            self.last_error = "SEAT_CONFLICT"
        elif self.binding_page:
            self.presence.consume()            # D094：绑定页放片只登记，不播放
            self.binding_capture = dict(self.placement)
        else:
            self._trigger(self.placement)
        self._record("CARD_INSERTED", uid=uid)

    def card_removed(self, placement_id):
        if not self.presence.remove(placement_id):
            self._record("CARD_REMOVED_STALE", placement_id=placement_id)
            return
        session = self.session
        if session and session["kind"] == "B" and session["owner_placement"] == placement_id:
            # D066：B 确认取走即退出，停止并清空；STOP 状态下同样退出（D075、L26）
            self._exit_session()
        self._record("CARD_REMOVED", placement_id=placement_id)

    def reader_fault(self):
        self.presence.fault()
        self._record("READER_FAULT")

    def tick(self, ms):
        self.presence.advance(ms)
        if self.presence.fault_expired and self.session and self.session["kind"] == "B":
            # D072：持续故障超阈值 → 停止清空退出 B，记故障而非取走
            self._exit_session()
            self.presence.lock_until_replaced()
            self.last_error = "READER_FAULT_PROTECTION_EXIT"
            self._record("FAULT_PROTECTION_EXIT")
            return
        self._record("TICK", ms=ms)

    def reader_recovered(self, seen_uid, *, trusted_empty=False):
        """健康恢复与空座证据独立；None 只表示未读到身份。"""
        if trusted_empty and seen_uid is None:
            self.presence.recover_empty()
            if self.placement is not None:
                self.card_removed(self.placement["placement_id"])
            self.presence.confirm_empty()
        elif not self.presence.recover_with(seen_uid):
            self.last_error = "NEEDS_RESEAT"
        self._record("READER_RECOVERED", seen=seen_uid)

    # ================= 绑定页与唱片启动 =================
    def enter_binding_page(self):
        self.binding_page, self.binding_capture = True, None
        self._record("BINDING_PAGE_ENTERED")

    def leave_binding_page(self):
        self.binding_page, self.binding_capture = False, None
        self._record("BINDING_PAGE_LEFT")  # 不补发自动放片；已捕获放置继续已消费

    def save_captured_binding(self, request_id, kind, target):
        placement, capture = self.placement, self.binding_capture
        if (not self.binding_page or not placement or not capture
                or placement["placement_id"] != capture["placement_id"]
                or not self.presence.trusted):
            self.last_error = "NO_TRUSTED_BINDING_CAPTURE"
            self._record("BINDING_CAPTURE_REJECTED")
            return {"ok": False, "error": self.last_error}
        return self.save_binding(request_id, placement["uid"], kind, target)

    def _card_start_allowed(self):
        blocked = "BINDING_PAGE_ACTIVE" if self.binding_page else self.presence.start_blocked_by
        if blocked:
            self.last_error = blocked
        return not blocked

    def start_held(self):
        """D052：开机已有片，用户显式启动。"""
        placement = self.placement
        if (self._card_start_allowed() and placement and placement["held"]
                and not placement["consumed"]):
            placement["held"] = False
            self._trigger(placement)
        self._record("START_HELD")

    def execute_binding(self):
        """D078：用户明确执行在位唱片的新绑定；先预检，失败不动旧会话（D074）。"""
        if self._card_start_allowed():
            binding = self.catalog.binding(self.placement["uid"]) if self.placement else None
            if self.placement is None:
                self.last_error = "NO_CARD"
            elif binding is None or self.catalog.resolve(binding) is None:
                self.last_error = "TARGET_INVALID"
            else:
                self._exit_session()
                self._trigger(self.placement, force=True)
        self._record("EXECUTE_BINDING")

    # ================= 普通播放 =================
    def select_track(self, tid):
        """本体或网页主动点歌（D068、D074）。"""
        if not self.catalog.has_track(tid):
            self.last_error = "TRACK_NOT_FOUND"   # 预检失败，保留旧模式
        else:
            self._select_plain(tid, None)
        self._record("SELECT_TRACK", track_id=tid)

    def select_playlist(self, playlist_id, track_id=None):
        """普通独立歌单选择；不创建 B/C，不在这里新增自动循环规则。"""
        playlist = self.store.playlists.get(playlist_id)
        if not playlist or not playlist["tracks"]:
            self.last_error = "PLAYLIST_NOT_FOUND"
        else:
            track_id = track_id or playlist["tracks"][0]
            if track_id not in playlist["tracks"] or not self.catalog.has_track(track_id):
                self.last_error = "TRACK_NOT_FOUND"
            else:
                self._select_plain(track_id, playlist_id)
        self._record("SELECT_PLAYLIST", playlist_id=playlist_id)

    def _select_plain(self, track_id, playlist_id):
        if self._remember_plain({"track_id": track_id, "playlist_id": playlist_id}):
            self._exit_session()
            self.last_error = None
            self._start_plain(track_id)

    def play(self):
        """明确普通播放与模式播放；唱片启动仍用独立的 start_held。"""
        if self.session:
            self.mode_play()
            return
        if self.player.state == PAUSED:
            self.resume_audio()
            return
        selection = self.plain_selection
        playlist_id = (selection or {}).get("playlist_id")
        if (not selection or not self.catalog.has_track(selection["track_id"])
                or (playlist_id and playlist_id not in self.store.playlists)):
            self.last_error = "SELECTED_TARGET_MISSING"
        elif self.player.state not in (PLAYING, STARTING):
            self.last_error = None
            self._start_plain(selection["track_id"])
        self._record("PLAY")

    def next_track(self):
        if self.session:
            self.mode_next()
            return
        selection = self.plain_selection or {}
        playlist = self.store.playlists.get(selection.get("playlist_id"))
        tracks = playlist["tracks"] if playlist else []
        current = selection.get("track_id")
        if self.player.state == STARTING:
            self.last_error = "CONTROL_STATE_UNSPECIFIED"
        elif current not in tracks:
            self.last_error = "NO_PLAYLIST_SELECTION"
        elif tracks.index(current) + 1 >= len(tracks):
            self.last_error = "ORDINARY_QUEUE_END_UNSPECIFIED"
        else:
            next_id = tracks[tracks.index(current) + 1]
            was = self.player.state
            if self._remember_plain({"playlist_id": selection["playlist_id"],
                                     "track_id": next_id}):
                self.last_error = None
                if was == PLAYING:
                    self._start_plain(next_id)
                else:                          # D095：暂停或停止时只换选曲，保持静音
                    self.player.halt(PAUSED if was == PAUSED else STOPPED)
        self._record("NEXT_TRACK")

    # ================= 音频控制 =================
    def pause_audio(self):
        self.player.pause()                    # 不退出模式（D068）
        self._record("PAUSE_AUDIO")

    def resume_audio(self):
        if self.player.state == PAUSED:
            if self.audio["track_id"] is not None:
                self._activate(self.audio["track_id"], position_ms=self.audio["position_ms"],
                               media_version=self.audio.get("media_version"))
            elif self.session:                 # 暂停中换过曲：从新曲开头（D095）
                self._session_play_from(self.session["index"])
            elif self.plain_selection:
                self._start_plain(self.plain_selection["track_id"])
        self._record("RESUME_AUDIO")

    def stop_audio(self):
        if self.session is not None:
            self._halt_in_session(STOPPED_USER)
        else:
            self.player.halt()
        self._record("STOP_AUDIO")

    # ================= 模式控制 =================
    def mode_next(self):
        session = self.session
        if session is None:
            self.last_error = "NO_MODE"
        elif self.player.state == STARTING:
            self.last_error = "CONTROL_STATE_UNSPECIFIED"
        elif self.player.state in (STOPPED_USER, STOP_ERROR, PAUSED):
            # D082/D095：停止或暂停时 NEXT 只选曲，保持静音
            session["index"] = session.next_index
            if self.player.state == PAUSED:
                self._halt_in_session(PAUSED)
        else:
            self._session_play_from(session.next_index)
        self._record("MODE_NEXT")

    def mode_play(self):
        if self.session is None:
            self.last_error = "NO_MODE"
        elif self.player.state == PAUSED:
            self.resume_audio()
        elif self.player.state in (STOPPED_USER, STOP_ERROR):
            # D079/D082：从当前选中歌曲 0:00 播放
            self._session_play_from(self.session["index"])
        self._record("MODE_PLAY")

    def mode_exit(self):
        self._exit_session()
        self.presence.consume()                # D067：同片仍在位不得自动重新激活
        self._record("MODE_EXIT")

    # ================= 音频回调 =================
    def audio_started(self, token):
        if self.player.is_current(token) and self.player.state == STARTING:
            self.player.mark_playing()
            if self.session:
                self.session["has_started"] = True
        self._record("AUDIO_STARTED", token=token)

    def audio_start_failed(self, token):
        if not self.player.is_current(token) or self.player.state != STARTING:
            self._record("AUDIO_START_FAILED_IGNORED")
            return
        if self.session and self.session["has_started"]:
            # 已运行模式打开下一首失败才采用 D080。
            self.player.mark_playing()
            self.audio_read_error(token)
        else:
            if self.session:
                self._halt_in_session(STOP_ERROR)
            else:
                self.player.halt()
            self.last_error = "START_FAILED"
        self._record("AUDIO_START_FAILED", token=token)

    def advance(self, ms):
        self.player.advance(ms)
        self._record("ADVANCE", ms=ms)

    def audio_eof(self, gen):
        if not self.player.is_current(gen) or self.player.state != PLAYING:
            # 迟到或已失效的回调：不续播、不切歌（L15、L20、D082）
            self._record("AUDIO_EOF_IGNORED", gen=gen)
            return
        if self.session is not None:
            self._session_play_from(self.session.next_index)    # D067 循环
        else:
            self.player.halt()                                  # A/点歌：单曲结束
        self._record("AUDIO_EOF", gen=gen)

    def audio_read_error(self, token):
        """旧媒体错误不可屏蔽已发布的新版本（补充版 MEDIA-OLD）。"""
        if not self.player.is_current(token) or self.player.state != PLAYING:
            self._record("AUDIO_ERROR_IGNORED")
            return
        track_id, version = self.audio["track_id"], self.audio.get("media_version")
        if self.session:
            if self.catalog.media_version(track_id) == version:
                self.session.mark_bad(track_id, version)
            self._session_play_from(self.session.next_index)
        else:
            self.player.halt()
        if self.player.state != STOP_ERROR:
            self.last_error = f"TRACK_READ_ERROR:{track_id}"
        self._record("AUDIO_READ_ERROR", track_id=track_id, media_version=version)

    # ================= 内容管理 =================
    # D078：保存不伪造新放置，也不切换活动会话。
    def save_playlist(self, request_id, playlist_id, tracks):
        receipt = self.catalog.save_playlist(request_id, playlist_id, tracks)
        self._record("SAVE_PLAYLIST", request_id=request_id, receipt=receipt)
        return receipt

    def save_binding(self, request_id, uid, kind, target):
        receipt = self.catalog.save_binding(request_id, uid, kind, target)
        self._record("SAVE_BINDING", request_id=request_id, receipt=receipt)
        return receipt

    def _track_in_use(self, track_id):
        refs = ["now_playing"] if self.audio["track_id"] == track_id else []
        if self.session and track_id in self.session["tracks"]:
            refs.append(f"session:{self.session['session_id']}")
        return refs

    def _playlist_in_use(self, playlist_id):
        if self.session and self.session["playlist_id"] == playlist_id:
            return [f"session:{self.session['session_id']}"]
        return []

    def track_references(self, tid):
        return self.catalog.track_references(tid, self._track_in_use(tid))

    def playlist_references(self, pid):
        return self.catalog.playlist_references(pid, self._playlist_in_use(pid))

    def delete_track(self, request_id, tid):
        receipt = self.catalog.delete_track(request_id, tid, self._track_in_use(tid))
        self._record("DELETE_TRACK", request_id=request_id, receipt=receipt)
        return receipt

    def delete_playlist(self, request_id, pid):
        receipt = self.catalog.delete_playlist(request_id, pid, self._playlist_in_use(pid))
        self._record("DELETE_PLAYLIST", request_id=request_id, receipt=receipt)
        return receipt

    def media_corrupted(self, tid):
        """测试辅助：文件变坏。"""
        self.catalog.corrupt(tid)
        self._record("MEDIA_CORRUPTED", track_id=tid)

    def media_published(self, tid, verified):
        """D084：修复发布成功后才解除本会话坏曲标记；不插播。"""
        if self.catalog.publish(tid, verified) and self.session:
            self.session.clear_bad(tid)
        self._record("MEDIA_PUBLISHED", track_id=tid, verified=verified)

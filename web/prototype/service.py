"""设备端命令服务：本体界面与网页共用的唯一入口（RC-08D）。

只做三件事：校验命令、按 request_id 去重、把结果和最新状态一起返回。
播放、模式和保存规则全部在 firmware/simulator 的 Controller 里，这里不另写一份。

命令分两类，不能混用：
  command()   用户在本体或网页上能做的操作
  simulate()  PC 模拟台注入的物理事件（放片、读卡故障、歌曲播完……），真机上由适配器产生
"""

from __future__ import annotations

import json
import sys
import threading
import uuid
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "firmware" / "simulator"))

from rc_sim import Controller, Store  # noqa: E402

import demo_content  # noqa: E402

REPLY_CACHE_SIZE = 256


class BadRequest(ValueError):
    """请求格式不对；与“设备按规则拒绝”区分。"""


def _text(value, name):
    if not isinstance(value, str) or not value.strip() or len(value) > 64:
        raise BadRequest(f"{name} 必须是 1–64 个字符的文本")
    return value.strip()


def _binding(args):
    kind, target = args.get("kind"), args.get("target")
    if kind not in ("A", "B", "C"):
        raise BadRequest("kind 只能是 A、B、C")
    if (not isinstance(target, dict) or len(target) != 1
            or next(iter(target)) not in ("track", "playlist")):
        raise BadRequest("target 只能是一首歌或一个歌单")
    key, value = next(iter(target.items()))
    return kind, {key: _text(value, key)}


def _tracks(args):
    tracks = args.get("tracks")
    if not isinstance(tracks, list) or len(tracks) > 500:
        raise BadRequest("tracks 必须是曲目编号列表")
    return [_text(t, "track") for t in tracks]


def _ms(args):
    value = args.get("ms")
    if type(value) is not int or not 0 < value <= 3_600_000:
        raise BadRequest("ms 必须是 1–3600000 的整数")
    return value


# 用户命令 -> 执行方式。每一项都直接对应 Controller 的一个入口。
COMMANDS = {
    "SELECT_TRACK": lambda c, rid, a: c.select_track(_text(a.get("track_id"), "track_id")),
    "SELECT_PLAYLIST": lambda c, rid, a: c.select_playlist(
        _text(a.get("playlist_id"), "playlist_id"),
        _text(a["track_id"], "track_id") if a.get("track_id") is not None else None),
    "PLAY": lambda c, rid, a: c.play(),
    "NEXT_TRACK": lambda c, rid, a: c.next_track(),
    "MODE_PLAY": lambda c, rid, a: c.mode_play(),
    "MODE_NEXT": lambda c, rid, a: c.mode_next(),
    "MODE_EXIT": lambda c, rid, a: c.mode_exit(),
    "PAUSE_AUDIO": lambda c, rid, a: c.pause_audio(),
    "STOP_AUDIO": lambda c, rid, a: c.stop_audio(),
    "START_HELD": lambda c, rid, a: c.start_held(),
    "EXECUTE_BINDING": lambda c, rid, a: c.execute_binding(),
    "ENTER_BINDING_PAGE": lambda c, rid, a: c.enter_binding_page(),
    "LEAVE_BINDING_PAGE": lambda c, rid, a: c.leave_binding_page(),
    "SAVE_CAPTURED_BINDING": lambda c, rid, a: c.save_captured_binding(rid, *_binding(a)),
    "SAVE_BINDING": lambda c, rid, a: c.save_binding(rid, _text(a.get("uid"), "uid"), *_binding(a)),
    "SAVE_PLAYLIST": lambda c, rid, a: c.save_playlist(
        rid, _text(a.get("playlist_id"), "playlist_id"), _tracks(a)),
    "DELETE_TRACK": lambda c, rid, a: c.delete_track(rid, _text(a.get("track_id"), "track_id")),
    "DELETE_PLAYLIST": lambda c, rid, a: c.delete_playlist(
        rid, _text(a.get("playlist_id"), "playlist_id")),
}


class DeviceService:
    def __init__(self, store_path):
        self.store_path = str(store_path)
        self._lock = threading.RLock()      # 设备端单一写入者
        self._replies = OrderedDict()       # request_id -> (请求内容, 原结果)
        self._version = 0
        self._server_id = uuid.uuid4().hex  # 进程重启后版本号从头计，界面靠它识别
        self.seat_uid = None                # 座上实际放着什么（物理真值，不等于控制器已知）
        self.reader_ok = True
        store = Store.load(self.store_path)
        if not Path(self.store_path).exists():
            demo_content.seed(store)
        self.controller = Controller(store)

    # ---------- 状态 ----------
    def state(self):
        with self._lock:
            c = self.controller
            state = c.device_state()
            state.pop("audio_token")        # 只给音频适配器用
            state.update(
                server_id=self._server_id,
                state_version=self._version,
                cards=dict(demo_content.CARDS),
                track_references={t: c.track_references(t) for t in state["tracks"]},
                playlist_references={p: c.playlist_references(p) for p in state["playlists"]},
                bench={"seat_uid": self.seat_uid, "reader_ok": self.reader_ok},
            )
            return state

    # ---------- 用户命令 ----------
    def command(self, name, request_id, args=None):
        args = {} if args is None else args
        if not isinstance(name, str) or name not in COMMANDS:
            raise BadRequest(f"未知命令：{name}")
        if not isinstance(args, dict):
            raise BadRequest("args 必须是对象")
        request_id = _text(request_id, "request_id")
        payload = json.dumps([name, args], ensure_ascii=False, sort_keys=True)
        with self._lock:
            cached = self._replies.get(request_id)
            if cached:
                if cached[0] != payload:
                    return self._reply({"ok": False, "error": "REQUEST_ID_PAYLOAD_MISMATCH"})
                return self._reply(dict(cached[1], replayed=True))
            result = self._run(lambda c: COMMANDS[name](c, request_id, args))
            if result["error"] != "WRITE_FAILED":   # 写入失败允许用同一编号重试
                self._replies[request_id] = (payload, result)
                while len(self._replies) > REPLY_CACHE_SIZE:
                    self._replies.popitem(last=False)
            return self._reply(result)

    def _run(self, action):
        """执行一次操作，区分“这次操作的错误”和设备上仍显示的旧错误。"""
        c = self.controller
        previous, c.last_error = c.last_error, None
        try:
            receipt = action(c)
        except BadRequest:
            c.last_error = previous
            raise
        self._version += 1
        if isinstance(receipt, dict):
            # 保存类操作以回执为准，不改动设备上的播放错误
            c.last_error = previous
            return {"ok": receipt["ok"], "error": receipt["error"],
                    "commit_seq": receipt.get("commit_seq"),
                    "replayed": receipt.get("replayed", False)}
        error = c.last_error
        return {"ok": error is None, "error": error, "replayed": False}

    def _reply(self, result):
        return {"replayed": False, **result, "state": self.state()}

    # ---------- PC 模拟台 ----------
    def simulate(self, event, args=None):
        args = args or {}
        handler = getattr(self, f"_sim_{event.lower()}", None) if isinstance(event, str) else None
        if handler is None or not isinstance(args, dict):
            raise BadRequest(f"未知模拟事件：{event}")
        with self._lock:
            handler(args)
            self._version += 1
            return {"ok": True, "state": self.state()}

    def _track(self, args):
        track_id = _text(args.get("track_id"), "track_id")
        if track_id not in self.controller.store.tracks:
            raise BadRequest("没有这首歌")
        return track_id

    def _sim_card_insert(self, args):
        uid = _text(args.get("uid"), "uid")
        if self.seat_uid is not None:
            raise BadRequest("座上已有唱片，请先取走")
        self.seat_uid = uid
        if self.reader_ok:
            self.controller.card_inserted(uid)

    def _sim_card_remove(self, args):
        if self.seat_uid is None:
            raise BadRequest("座上没有唱片")
        self.seat_uid = None
        if not self.reader_ok:
            return                          # 读卡器坏着，控制器无从得知
        c = self.controller
        if c.presence.fault_since is None and c.placement:
            c.card_removed(c.placement["placement_id"])
        else:
            c.reader_recovered(None, trusted_empty=True)

    def _sim_reader_fault(self, args):
        self.reader_ok = False
        self.controller.reader_fault()

    def _sim_reader_recover(self, args):
        self.reader_ok = True
        self.controller.reader_recovered(self.seat_uid, trusted_empty=self.seat_uid is None)

    def _sim_time_pass(self, args):
        ms = _ms(args)
        self.controller.advance(ms)
        self.controller.tick(ms)

    def _sim_track_end(self, args):
        self.controller.audio_eof(self.controller.audio_token())

    def _sim_track_corrupt(self, args):
        """文件变坏；若正在播放它，同时产生一次读取错误。"""
        track_id = self._track(args)
        self.controller.media_corrupted(track_id)
        if self.controller.audio["track_id"] == track_id:
            self.controller.audio_read_error(self.controller.audio_token())

    def _sim_media_publish(self, args):
        self.controller.media_published(self._track(args), verified=True)

    def _sim_fail_next_write(self, args):
        self.controller.store.fail_next_write = True

    def _sim_reboot(self, args):
        self.reader_ok = True
        self._replies.clear()
        self.controller = Controller(Store.load(self.store_path), present_uid=self.seat_uid)

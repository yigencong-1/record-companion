"""音频职责：播放状态、操作代次与回调信封。

只记录“正在播什么、哪次操作有效”，不决定播哪一首，也不知道 A/B/C 规则。
真实适配器替换这里的假播放器时，必须保留代次语义：每次启动、停止、暂停都让旧回调失效。
"""

from __future__ import annotations

import uuid

from .states import PAUSED, PLAYING, STARTING, STOPPED


class AudioService:
    def __init__(self, async_mode=False):
        self.async_mode = async_mode
        self.gen = 0                     # 操作代次：迟到回调靠它失效
        self.boot_id = uuid.uuid4().hex  # 隔离重启前的回调
        self.current = self._idle(STOPPED, None)

    @staticmethod
    def _idle(state, owner_session):
        return {"state": state, "track_id": None, "position_ms": 0,
                "owner_session": owner_session}

    @property
    def state(self):
        return self.current["state"]

    def token(self):
        """实际适配器应回传整个信封；整数 gen 只保留给旧 PC 用例。"""
        return {"boot_id": self.boot_id, "gen": self.gen,
                "session_id": self.current["owner_session"],
                "track_id": self.current["track_id"],
                "media_version": self.current.get("media_version")}

    def is_current(self, token):
        return token == (self.token() if isinstance(token, dict) else self.gen)

    def activate(self, track_id, media_version, owner_session=None, position_ms=0):
        self.gen += 1
        self.current = {"state": STARTING if self.async_mode else PLAYING,
                        "track_id": track_id, "position_ms": position_ms,
                        "owner_session": owner_session, "media_version": media_version}

    def halt(self, state=STOPPED, owner_session=None):
        """停止出声并清空当前曲目；state 说明停在哪种无曲目状态。"""
        self.gen += 1
        self.current = self._idle(state, owner_session)

    def pause(self):
        """暂停并保留位置（D068）；非播放状态不变。"""
        if self.state == PLAYING:
            self.gen += 1
            self.current["state"] = PAUSED

    def mark_playing(self):
        self.current["state"] = PLAYING

    def advance(self, ms):
        if self.state == PLAYING:
            self.current["position_ms"] += ms

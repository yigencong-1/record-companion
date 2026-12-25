"""识别职责：可信放置、离座与读卡器健康。

只回答“座上是谁、是不是一次新放置、现在能不能信”，不解释 A/B/C，也不碰音频。
真实 NFC 适配器接在这里；阈值与空座证据须由实物测定（D072）。
"""

from __future__ import annotations

from enum import Enum

from .states import DEFAULT_FAULT_THRESHOLD_MS


class Insert(Enum):
    NEW = "new"                # 一次新的可信放置
    DUPLICATE = "duplicate"    # 同片持续在位的重复读取
    CONFLICT = "conflict"      # 座上有片时读到另一张 UID
    BLOCKED = "blocked"        # 读卡故障或尚未重新取放


class PresenceFilter:
    def __init__(self, fault_threshold_ms=DEFAULT_FAULT_THRESHOLD_MS):
        self.fault_threshold_ms = fault_threshold_ms
        self.clock_ms = 0
        self.placement = None                  # {"uid","placement_id","consumed","held"}
        self.fault_since = None
        self.fault_protection_exit = False
        self.requires_replacement = False
        self.identity_confirmed = True
        self._next_placement = 1

    # ---------- 放置与离座 ----------
    def _place(self, uid, held=False):
        self.placement = {"uid": uid, "placement_id": self._next_placement,
                          "consumed": False, "held": held}
        self._next_placement += 1
        return self.placement

    def hold_at_boot(self, uid):
        """D052/D073：开机已有片只识别，等待显式启动。"""
        return self._place(uid, held=True)

    def insert(self, uid) -> Insert:
        if self.fault_since is not None or self.requires_replacement:
            return Insert.BLOCKED
        if self.placement is not None:
            # D046、L02：重复读取不是新放置；L16：不凭一次身份变化切换
            return Insert.DUPLICATE if self.placement["uid"] == uid else Insert.CONFLICT
        self._place(uid)
        self.identity_confirmed = True
        return Insert.NEW

    def remove(self, placement_id) -> bool:
        """确认离座；过期的 placement_id 返回 False。"""
        if self.placement is None or self.placement["placement_id"] != placement_id:
            return False
        self.placement = None
        if self.fault_since is None:
            self._trust()
        return True

    def consume(self):
        """标记本次放置已用过：同片仍在位时不得自动重新激活（D067）。"""
        if self.placement:
            self.placement["consumed"] = True

    # ---------- 读卡器健康 ----------
    def fault(self):
        if self.fault_since is None:
            self.fault_since = self.clock_ms   # 重复故障报告不延后 D072 保护时限

    def advance(self, ms):
        self.clock_ms += ms

    @property
    def fault_expired(self):
        return (self.fault_since is not None and not self.fault_protection_exit
                and self.clock_ms - self.fault_since >= self.fault_threshold_ms)

    def lock_until_replaced(self):
        """D072：保护退出后必须真实重新取放。"""
        self.fault_protection_exit = True
        self.requires_replacement = True
        self.consume()

    def recover_empty(self):
        """独立可信空座证据：故障结束。离座本身仍由调用方走 remove。"""
        self._clear_fault()

    def confirm_empty(self):
        self._trust()

    def recover_with(self, uid) -> bool:
        """恢复后读到 uid（None 表示没读到身份）。同片返回 True，其余保持不确定。"""
        if self.placement is not None and self.placement["uid"] == uid:
            self._clear_fault()
            self.identity_confirmed = True
            return True
        # 不伪造离座，也不从一次恢复观测创建新放置。
        self.identity_confirmed = False
        self.fault()
        return False

    def _clear_fault(self):
        self.fault_since = None
        self.fault_protection_exit = False

    def _trust(self):
        self.requires_replacement = False
        self.identity_confirmed = True

    @property
    def start_blocked_by(self):
        """显式启动在位唱片前的可信度检查；返回错误码或 None。"""
        if self.requires_replacement or not self.identity_confirmed:
            return "REPLACEMENT_REQUIRED"
        if self.fault_since is not None:
            return "READER_UNHEALTHY"
        return None

    @property
    def trusted(self):
        return self.fault_since is None and self.identity_confirmed

"""模式职责：一次 B/C 会话的快照、选曲位置与坏曲记录。

会话在进入时固定曲目顺序和歌单版本（D077），之后的保存不改变它。
沿用字典形式，字段可直接进入日志和状态输出。
"""

from __future__ import annotations


class ModeSession(dict):
    @classmethod
    def start(cls, *, kind, session_id, placement, target):
        return cls(
            kind=kind,
            session_id=session_id,
            owner_placement=placement["placement_id"] if kind == "B" else None,
            origin_uid=placement["uid"],
            playlist_id=target.playlist_id,
            snapshot_revision=target.revision,
            tracks=list(target.tracks),
            index=0,
            bad={},                       # track_id -> 判坏时的媒体版本（D080、D084）
            has_started=False,
        )

    @property
    def selected_track(self):
        return self["tracks"][self["index"]]

    @property
    def next_index(self):
        return (self["index"] + 1) % len(self["tracks"])

    def order_from(self, index):
        """从 index 起按快照顺序绕一圈（D090）。"""
        count = len(self["tracks"])
        for step in range(count):
            position = (index + step) % count
            yield position, self["tracks"][position]

    def is_bad(self, track_id, media_version):
        return track_id in self["bad"] and self["bad"][track_id] == media_version

    def mark_bad(self, track_id, media_version):
        self["bad"][track_id] = media_version

    def clear_bad(self, track_id):
        self["bad"].pop(track_id, None)

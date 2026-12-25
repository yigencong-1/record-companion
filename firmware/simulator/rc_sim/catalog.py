"""内容职责：曲库、歌单、绑定的读取、保存、引用保护与媒体发布。

所有写入都经过 Store.commit，保持最后成功保存与重复请求幂等（D085）。
这里不改变正在运行的会话；是否占用由控制器通过 in_use 告知。
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass

from .store import Store


@dataclass(frozen=True)
class Target:
    """一次放置解析出的播放目标。"""
    tracks: tuple
    playlist_id: str | None = None
    revision: int | None = None


def payload_key(*parts):
    return json.dumps(parts, ensure_ascii=False, sort_keys=True)


class ContentCatalog:
    def __init__(self, store: Store):
        self.store = store

    # ---------- 读取 ----------
    def has_track(self, track_id):
        return track_id in self.store.tracks

    def playable(self, track_id):
        track = self.store.tracks.get(track_id)
        return bool(track and track["ok"] and track["start_ok"])

    def media_version(self, track_id):
        return self.store.tracks.get(track_id, {}).get("media_version")

    def binding(self, uid):
        return self.store.bindings.get(uid)

    def resolve(self, binding) -> Target | None:
        """预检绑定目标；无效返回 None（D074）。"""
        target = binding["target"]
        if "track" in target:
            return Target((target["track"],)) if self.has_track(target["track"]) else None
        if "playlist" in target:
            playlist = self.store.playlists.get(target["playlist"])
            if playlist and playlist["tracks"]:
                return Target(tuple(playlist["tracks"]), target["playlist"], playlist["revision"])
        return None

    # ---------- 引用（D076、D083） ----------
    def _saved_references(self, kind, content_id):
        refs = [f"binding:{uid}" for uid, b in self.store.bindings.items()
                if b["target"].get(kind) == content_id]
        if kind == "track":
            refs += [f"playlist:{pid}" for pid, p in self.store.playlists.items()
                     if content_id in p["tracks"]]
        if self.store.birthday and self.store.birthday.get(kind) == content_id:
            refs.append("birthday")
        return refs

    def track_references(self, track_id, in_use=()):
        return self._saved_references("track", track_id) + list(in_use)

    def playlist_references(self, playlist_id, in_use=()):
        return self._saved_references("playlist", playlist_id) + list(in_use)

    # ---------- 保存 ----------
    def remember_selection(self, request_id, selection):
        def mutate():
            self.store.ordinary_selection = copy.deepcopy(selection)
        return self.store.commit(request_id, payload_key("SELECT", selection), mutate)

    def save_playlist(self, request_id, playlist_id, tracks):
        def mutate():
            if any(not self.has_track(t) for t in tracks):
                return "TRACK_NOT_FOUND"
            old = self.store.playlists.get(playlist_id, {"revision": 0})
            self.store.playlists[playlist_id] = {"revision": old["revision"] + 1,
                                                 "tracks": list(tracks)}
        return self.store.commit(request_id, payload_key("SAVE_PLAYLIST", playlist_id, tracks),
                                 mutate)

    def save_binding(self, request_id, uid, kind, target):
        def mutate():
            if kind == "A" and "track" not in target:
                return "A_REQUIRES_SINGLE_TRACK"
            if "track" in target and not self.has_track(target["track"]):
                return "TRACK_NOT_FOUND"
            if "playlist" in target and target["playlist"] not in self.store.playlists:
                return "PLAYLIST_NOT_FOUND"
            old = self.store.bindings.get(uid, {"revision": 0})
            self.store.bindings[uid] = {"kind": kind, "target": dict(target),
                                        "revision": old["revision"] + 1}
        return self.store.commit(request_id, payload_key("SAVE_BINDING", uid, kind, target), mutate)

    def _delete(self, request_id, action, content_id, references, items):
        def mutate():
            refs = references()            # 提交时重查引用（D076、E04）
            if refs:
                return "REFERENCED:" + ",".join(refs)
            items.pop(content_id, None)
        return self.store.commit(request_id, payload_key(action, content_id), mutate)

    def delete_track(self, request_id, track_id, in_use=()):
        return self._delete(request_id, "DELETE_TRACK", track_id,
                            lambda: self.track_references(track_id, in_use), self.store.tracks)

    def delete_playlist(self, request_id, playlist_id, in_use=()):
        """只删歌单元数据，不删除歌曲文件（D083）。"""
        return self._delete(request_id, "DELETE_PLAYLIST", playlist_id,
                            lambda: self.playlist_references(playlist_id, in_use),
                            self.store.playlists)

    # ---------- 媒体 ----------
    def corrupt(self, track_id):
        """测试辅助：文件变坏。"""
        self.store.tracks[track_id]["ok"] = False

    def publish(self, track_id, verified) -> bool:
        """D084：只有完整校验后的新媒体版本才恢复可播资格。"""
        if not verified or not self.has_track(track_id):
            return False
        track = self.store.tracks[track_id]
        track.update(ok=True, start_ok=True, media_version=track["media_version"] + 1)
        return True

"""演示用曲库、歌单和唱片。曲名均为虚构；UID 是夹具字符串，不是真实标签编码。"""

TRACKS = {
    "t1": "清晨第一班车", "t2": "窗边的雨", "t3": "慢慢走回家", "t4": "橘色路灯",
    "t5": "海风和旧磁带", "t6": "周末不设闹钟", "t7": "星星晚点名", "t8": "生日的烛光",
}
PLAYLISTS = {
    "通勤": ["t1", "t2", "t3", "t4"],
    "睡前": ["t5", "t7"],
    "生日": ["t8"],
}
# 八张首批卡：两张歌手卡、通用 1–5、生日卡
CARDS = {
    "demo-singer-1": "歌手卡 甲", "demo-singer-2": "歌手卡 乙",
    "demo-1": "通用 1", "demo-2": "通用 2", "demo-3": "通用 3",
    "demo-4": "通用 4", "demo-5": "通用 5", "demo-0": "生日卡",
}
BINDINGS = {
    "demo-singer-1": {"kind": "A", "target": {"track": "t2"}},
    "demo-singer-2": {"kind": "A", "target": {"track": "t6"}},
    "demo-1": {"kind": "B", "target": {"playlist": "通勤"}},
    "demo-2": {"kind": "C", "target": {"playlist": "睡前"}},
    "demo-3": {"kind": "B", "target": {"track": "t5"}},
    "demo-4": {"kind": "C", "target": {"playlist": "通勤"}},
    "demo-0": {"kind": "B", "target": {"playlist": "生日"}},
    # demo-5 故意不绑定，用来演示“未绑定”提示和登记流程
}
BIRTHDAY = {"playlist": "生日"}


def seed(store):
    store.seed(tracks={tid: {"title": title} for tid, title in TRACKS.items()},
               playlists=PLAYLISTS, bindings=BINDINGS, birthday=BIRTHDAY)

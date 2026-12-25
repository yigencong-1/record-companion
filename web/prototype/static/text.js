// 把设备状态和错误码翻成界面文字，本体与网页共用。

const MODE = { A: "点播", B: "驻留", C: "锁存" };
export const KINDS = [
  ["A", "A 点播：放上播一首，取走继续"],
  ["B", "B 驻留：循环播放，取走就停"],
  ["C", "C 锁存：循环播放，取走继续"],
];
export const modeName = (kind) => `${kind} ${MODE[kind]}模式`;

export const trackTitle = (state, id) => state.tracks[id]?.title ?? id ?? "";
export const cardName = (state, uid) => state.cards[uid] ?? `唱片 ${uid}`;

export function targetText(state, target) {
  if (target?.track) return `《${trackTitle(state, target.track)}》`;
  return target?.playlist ? `歌单“${target.playlist}”` : "无内容";
}

export function bindingText(state, uid) {
  const binding = state.bindings[uid];
  return binding ? `${binding.kind} ${MODE[binding.kind]} · ${targetText(state, binding.target)}` : "未绑定";
}

export function audioText(state) {
  const inMode = Boolean(state.mode_kind);
  return {
    PLAYING: "正在播放",
    STARTING: "正在启动",
    PAUSED: "已暂停",
    STOPPED_USER: "音乐停止，模式仍在",
    STOP_ERROR: inMode ? "无法播放，模式仍在" : "无法播放",
    STOPPED: "已停止",
  }[state.audio_state];
}

export function clock(ms) {
  const seconds = Math.floor(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function referenceText(state, ref) {
  const [kind, ...rest] = ref.split(":");
  const id = rest.join(":");
  if (kind === "binding") return cardName(state, id);
  if (kind === "playlist") return `歌单“${id}”`;
  return { birthday: "生日入口", now_playing: "正在播放", session: "当前模式" }[kind] ?? ref;
}

export const referencesText = (state, refs) => refs.map((r) => referenceText(state, r)).join("、");

const ERRORS = {
  UNBOUND: "这张唱片还没有绑定内容",
  TARGET_INVALID: "绑定的内容不存在或歌单是空的",
  START_FAILED: "这首歌打不开，已停止",
  ALL_TRACKS_UNPLAYABLE: "歌单里没有能播放的歌，音乐已停止。修复后请按播放",
  SEAT_CONFLICT: "座上已有唱片，又读到另一张，请只放一张",
  READER_FAULT_PROTECTION_EXIT: "读卡器持续故障，已退出驻留模式。恢复后请重新放片",
  NEEDS_RESEAT: "唱片身份不确定，请取走后重新放上",
  REPLACEMENT_REQUIRED: "请取走唱片，再重新放上",
  READER_UNHEALTHY: "读卡器还没恢复",
  BINDING_PAGE_ACTIVE: "正在登记唱片，请先离开登记页",
  NO_TRUSTED_BINDING_CAPTURE: "没有读到刚放上的唱片，请取走后重新放上",
  NO_CARD: "座上没有唱片",
  NO_MODE: "当前不在模式里",
  TRACK_NOT_FOUND: "歌曲不存在",
  PLAYLIST_NOT_FOUND: "歌单不存在或是空的",
  SELECTED_TARGET_MISSING: "上次选的内容已经不在，请重新选歌",
  NO_PLAYLIST_SELECTION: "当前不是从歌单播放，没有下一首",
  ORDINARY_QUEUE_END_UNSPECIFIED: "已是歌单最后一首",
  CONTROL_STATE_UNSPECIFIED: "歌曲正在启动，请稍后再试",
  A_REQUIRES_SINGLE_TRACK: "A 点播只能绑定一首歌",
  WRITE_FAILED: "保存失败，原来的内容没有变，请重试",
  REQUEST_ID_PAYLOAD_MISMATCH: "请求重复但内容不同，设备已拒绝",
  OFFLINE: "连不上设备，操作可能没有生效",
};

export function errorText(state, error) {
  if (!error) return "";
  if (error.startsWith("REFERENCED:")) {
    const refs = error.slice("REFERENCED:".length).split(",");
    return `不能删除，仍被使用：${referencesText(state, refs)}`;
  }
  if (error.startsWith("TRACK_READ_ERROR:")) {
    return `《${trackTitle(state, error.slice("TRACK_READ_ERROR:".length))}》读取出错，已跳过`;
  }
  return ERRORS[error] ?? error;
}

// 保存成功后的提示：说明当前模式仍用旧版本（D077、D078）。
export const savedText = (state) =>
  state.mode_kind ? "已保存。当前模式不变，下次进入模式时生效" : "已保存";

export function resultText(state, reply, success) {
  return reply.ok ? success : errorText(state, reply.error) || reply.message;
}

// 本体与网页共用的操作语义：同一个动作只在这里决定发哪条命令。
import { command, getState } from "./api.js";

export const audible = (state) => ["PLAYING", "STARTING"].includes(state.audio_state);

export const playPause = () => {
  const state = getState();
  if (audible(state)) return command("PAUSE_AUDIO");
  return command(state.mode_kind ? "MODE_PLAY" : "PLAY");
};
export const next = () => command(getState().mode_kind ? "MODE_NEXT" : "NEXT_TRACK");
export const stop = () => command("STOP_AUDIO");
export const exitMode = () => command("MODE_EXIT");

export const canStartHeld = (state) => Boolean(state.placement?.held && !state.placement.consumed);

export const savePlaylist = (id, tracks) =>
  command("SAVE_PLAYLIST", { playlist_id: id, tracks });
export const deletePlaylist = (id) => command("DELETE_PLAYLIST", { playlist_id: id });

export function unusedPlaylistName(state) {
  let n = 1;
  while (state.playlists[`新歌单 ${n}`]) n += 1;
  return `新歌单 ${n}`;
}

// A 只能绑定单曲；B/C 可以绑定单曲或歌单。
export function targetChoices(state, kind) {
  const tracks = Object.keys(state.tracks).map((track) => ({ track }));
  if (kind === "A") return tracks;
  return [...Object.keys(state.playlists).map((playlist) => ({ playlist })), ...tracks];
}

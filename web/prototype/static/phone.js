// 手机网页：播放、曲库、歌单、唱片四个栏目。
import { command, getState, subscribe } from "./api.js";
import * as act from "./actions.js";
import { h, replace } from "./dom.js";
import * as text from "./text.js";

const TABS = { play: "播放", library: "曲库", playlists: "歌单", cards: "唱片" };
let tab = "play";
let draft = null;          // 编辑中的内容：{ type, id, revision, ... }

const page = document.getElementById("page");
const toast = document.getElementById("toast");

async function run(action, success = "") {
  const reply = await action();
  toast.textContent = text.resultText(getState(), reply, success);
  toast.className = reply.ok ? "" : "bad";
  render();
  return reply;
}

const button = (label, onclick, props = {}) => h("button", { onclick, ...props }, label);

function show(next) {
  tab = next;
  draft = null;
  toast.textContent = "";
  render();
}

// ---------- 播放 ----------
function playPage(state) {
  const session = state.session;
  const saved = session?.playlist_id ? state.playlists[session.playlist_id] : null;
  const outdated = saved && saved.revision !== session.snapshot_revision;
  return [
    h("div", { class: "now" },
      h("p", { class: "song" }, text.trackTitle(state, state.selected_track_id) || "还没有选歌"),
      h("p", {}, `${text.audioText(state)} · ${text.clock(state.position_ms)}`),
      h("div", { class: "row" },
        button(act.audible(state) ? "暂停" : "播放", () => run(act.playPause), { class: "main" }),
        button("下一首", () => run(act.next)),
        button("停止", () => run(act.stop)))),
    state.last_error && h("p", { class: "bad" }, text.errorText(state, state.last_error)),
    !state.reader.healthy && h("p", { class: "bad" }, "读卡器故障，正在尝试恢复"),
    session && h("div", { class: "block" },
      h("h3", {}, text.modeName(session.kind)),
      h("p", {}, `来自${text.cardName(state, session.origin_uid)}`),
      h("ol", {}, session.tracks.map((id, index) =>
        h("li", { class: index === session.index ? "on" : "" }, text.trackTitle(state, id),
          id in session.bad ? "（不可播放，已跳过）" : ""))),
      outdated && h("p", { class: "tip" },
        `歌单“${session.playlist_id}”已有新版本，当前模式仍用进入时的版本，下次进入模式时生效。`),
      button("退出模式", () => run(act.exitMode, "已退出模式"))),
    act.canStartHeld(state) && h("div", { class: "block" },
      h("p", {}, `${text.cardName(state, state.placement.uid)}在开机前就放着，等待启动。`),
      button("启动唱片", () => run(() => command("START_HELD")))),
  ];
}

// ---------- 曲库 ----------
function libraryPage(state) {
  return Object.keys(state.tracks).map((id) => {
    const refs = state.track_references[id];
    return h("div", { class: "item" },
      h("div", {}, h("strong", {}, text.trackTitle(state, id)),
        refs.length ? h("small", {}, `使用中：${text.referencesText(state, refs)}`) : null),
      button("播放", () => run(() => command("SELECT_TRACK", { track_id: id }))),
      deleteButton(`track:${id}`, text.trackTitle(state, id),
        () => command("DELETE_TRACK", { track_id: id }), "歌曲已删除"));
  });
}

// 删除需要点两次；是否允许由设备判断，网页不自行放行。
function deleteButton(key, name, action, success) {
  const asking = draft?.type === "delete" && draft.id === key;
  return button(asking ? "确认删除" : "删除", () => {
    if (!asking) {
      draft = { type: "delete", id: key };
      render();
      return;
    }
    draft = null;
    run(action, success);
  }, { "aria-label": `${asking ? "确认删除" : "删除"} ${name}`, "data-key": `del-${key}`,
    class: asking ? "danger" : "" });
}

// ---------- 歌单 ----------
function playlistsPage(state) {
  if (draft?.type === "playlist") return playlistEditor(state);
  return [
    ...Object.entries(state.playlists).map(([id, value]) => h("div", { class: "item" },
      h("div", {}, h("strong", {}, id), h("small", {}, `${value.tracks.length} 首`),
        state.playlist_references[id].length
          ? h("small", {}, `使用中：${text.referencesText(state, state.playlist_references[id])}`) : null),
      button("播放", () => run(() => command("SELECT_PLAYLIST", { playlist_id: id }))),
      button("编辑", () => {
        draft = { type: "playlist", id, name: id, tracks: [...value.tracks], revision: value.revision };
        render();
      }),
      deleteButton(`playlist:${id}`, id, () => act.deletePlaylist(id), "歌单已删除，歌曲仍保留"))),
    button("新建歌单", () => {
      draft = { type: "playlist", id: null, name: act.unusedPlaylistName(state), tracks: [], revision: 0 };
      render();
    }),
  ];
}

function newerVersion(saved) {
  return saved && saved.revision !== draft.revision
    && h("p", { class: "tip" }, "打开之后，另一端保存过新版本。现在保存会覆盖它。");
}

function playlistEditor(state) {
  const move = (index, step) => {
    const [track] = draft.tracks.splice(index, 1);
    draft.tracks.splice(index + step, 0, track);
    render();
  };
  const rest = Object.keys(state.tracks).filter((id) => !draft.tracks.includes(id));
  const save = async () => {
    const id = draft.id ?? draft.name.trim();
    if (!id || (!draft.id && state.playlists[id])) {
      toast.textContent = id ? "已有同名歌单，请换个名字" : "请填写歌单名";
      toast.className = "bad";
      return;
    }
    const reply = await run(() => act.savePlaylist(id, draft.tracks), text.savedText(state));
    if (reply.ok) { draft = null; render(); }
  };
  return [
    draft.id ? h("h3", {}, draft.id) : h("label", {}, "歌单名",
      nameInput()),
    newerVersion(state.playlists[draft.id]),
    draft.tracks.length ? h("ol", {}, draft.tracks.map((id, index) => {
      const title = text.trackTitle(state, id);
      return h("li", { class: "item" }, h("div", {}, title),
        button("↑", () => move(index, -1), { disabled: index === 0, "aria-label": `上移 ${title}` }),
        button("↓", () => move(index, 1),
          { disabled: index === draft.tracks.length - 1, "aria-label": `下移 ${title}` }),
        button("移出", () => { draft.tracks.splice(index, 1); render(); }, { "aria-label": `移出 ${title}` }));
    })) : h("p", { class: "tip" }, "歌单还是空的，从下面添加歌曲。"),
    rest.length > 0 && h("h3", {}, "添加歌曲"),
    h("div", { class: "row" }, rest.map((id) =>
      button(`＋ ${text.trackTitle(state, id)}`, () => { draft.tracks.push(id); render(); }))),
    h("div", { class: "row" }, button("保存", save, { class: "main" }),
      button("取消", () => { draft = null; render(); })),
  ];
}

function nameInput() {
  const input = h("input", { maxlength: 20, "data-key": "playlist-name",
    oninput: (event) => { draft.name = event.target.value; } });
  input.value = draft.name;
  return input;
}

// ---------- 唱片 ----------
function cardsPage(state) {
  if (draft?.type === "binding") return bindingEditor(state);
  const uids = [...new Set([...Object.keys(state.cards), ...Object.keys(state.bindings)])];
  return [
    state.placement && !act.canStartHeld(state) && h("div", { class: "block" },
      h("p", {}, `座上：${text.cardName(state, state.placement.uid)}`),
      button("按最新绑定重新执行", () => run(() => command("EXECUTE_BINDING")))),
    ...uids.map((uid) => h("div", { class: "item" },
      h("div", {}, h("strong", {}, text.cardName(state, uid)),
        h("small", {}, text.bindingText(state, uid))),
      button("修改", () => {
        const saved = state.bindings[uid];
        draft = { type: "binding", uid, kind: saved?.kind ?? "A",
          target: saved?.target ?? act.targetChoices(state, "A")[0], revision: saved?.revision ?? 0 };
        render();
      }, { "aria-label": `修改 ${text.cardName(state, uid)}` }))),
  ];
}

function bindingEditor(state) {
  const choices = act.targetChoices(state, draft.kind);
  const key = (target) => JSON.stringify(target);
  if (!choices.some((c) => key(c) === key(draft.target))) draft.target = choices[0];
  const select = (label, name, options, current, onchange) => h("label", {}, label,
    h("select", { "data-key": name, onchange: (event) => { onchange(event.target.value); render(); } },
      options.map(([value, title]) => h("option", { value, selected: value === current }, title))));
  return [
    h("h3", {}, text.cardName(state, draft.uid)),
    newerVersion(state.bindings[draft.uid]),
    select("行为", "kind", text.KINDS, draft.kind, (value) => { draft.kind = value; }),
    select("内容", "target", choices.map((c) => [key(c), text.targetText(state, c)]), key(draft.target),
      (value) => { draft.target = JSON.parse(value); }),
    h("div", { class: "row" },
      button("保存", async () => {
        const { uid, kind, target } = draft;
        const reply = await run(() => command("SAVE_BINDING", { uid, kind, target }),
          state.placement?.uid === uid
            ? "已保存。唱片在座上，不会自动切换；重新放片后生效，也可以点“重新执行”"
            : text.savedText(state));
        if (reply.ok) { draft = null; render(); }
      }, { class: "main" }),
      button("取消", () => { draft = null; render(); })),
  ];
}

// ---------- 画页面 ----------
const PAGES = { play: playPage, library: libraryPage, playlists: playlistsPage, cards: cardsPage };

function render() {
  const state = getState();
  if (!state) return;
  replace(document.getElementById("tabs"), ...Object.entries(TABS).map(([key, label]) =>
    h("button", { role: "tab", "aria-selected": String(key === tab), "data-key": `tab-${key}`,
      onclick: () => show(key) }, label)));
  replace(page, ...PAGES[tab](state).flat());
}

export function startPhone() {
  subscribe(render);
}

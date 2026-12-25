// 本体界面：墨水屏页面与菜单。只用旋钮、返回、播放键就能完成基础操作（D081）。
import { command, getState, subscribe } from "./api.js";
import * as act from "./actions.js";
import { h } from "./dom.js";
import * as text from "./text.js";

const ROWS = 5;
const stack = [];         // [{ page, cursor }]，空栈就是日常页
let notice = "";

const screen = document.getElementById("screen");

// ---------- 页面定义：title(state)、items(state) ----------
const run = (label, action, success) => ({
  label,
  async select() {
    const reply = await action();
    notice = text.resultText(getState(), reply, success);
    return reply;
  },
});
const open = (label, page) => ({ label, select: () => { notice = ""; push(page); } });

const menu = {
  title: () => "菜单",
  items: () => [open("播放控制", controls), open("曲库", library),
    open("歌单", playlists), open("唱片登记", binding)],
};

const controls = {
  title: () => "播放控制",
  items: (state) => [
    run(act.audible(state) ? "暂停" : "播放", act.playPause, ""),
    run("下一首", act.next, ""),
    run("停止音乐", act.stop, ""),
    state.mode_kind && run(`退出${text.modeName(state.mode_kind)}`, act.exitMode, "已退出模式"),
    act.canStartHeld(state) && run("启动座上的唱片", () => command("START_HELD"), ""),
    state.placement && !act.canStartHeld(state)
      && run("按最新绑定重新执行唱片", () => command("EXECUTE_BINDING"), ""),
  ].filter(Boolean),
};

const library = {
  title: () => "曲库 · 点歌",
  items: (state) => Object.keys(state.tracks).map((id) =>
    run(text.trackTitle(state, id), () => command("SELECT_TRACK", { track_id: id }), "")),
};

const playlists = {
  title: () => "歌单",
  items: (state) => [
    ...Object.keys(state.playlists).map((id) => open(id, playlist(id))),
    {
      label: "＋ 新建歌单",
      async select() {
        const id = act.unusedPlaylistName(getState());
        const reply = await act.savePlaylist(id, []);
        notice = text.resultText(getState(), reply, `已新建“${id}”`);
        if (reply.ok) push(playlist(id));
      },
    },
  ],
};

const playlist = (id) => ({
  title: () => id,
  exists: (state) => id in state.playlists,
  items: (state) => {
    const saved = state.playlists[id].tracks;
    const save = (tracks) => act.savePlaylist(id, tracks);
    return [
      run("播放歌单", () => command("SELECT_PLAYLIST", { playlist_id: id }), ""),
      open("添加歌曲", {
        title: () => `加入“${id}”`,
        exists: (s) => id in s.playlists,
        items: (s) => Object.keys(s.tracks).filter((t) => !s.playlists[id].tracks.includes(t))
          .map((t) => run(text.trackTitle(s, t),
            () => act.savePlaylist(id, [...getState().playlists[id].tracks, t]),
            text.savedText(s))),
      }),
      ...saved.map((t, index) => run(`移出 ${text.trackTitle(state, t)}`,
        () => save(saved.filter((_, i) => i !== index)), text.savedText(state))),
      run("删除歌单", () => act.deletePlaylist(id), "歌单已删除，歌曲仍保留"),
    ];
  },
});

// D094：先进入登记页，再放片；这次放片只读身份，不播放。
const binding = {
  title: (state) => (state.binding_capture
    ? `登记 ${text.cardName(state, state.binding_capture.uid)}` : "唱片登记"),
  enter: () => command("ENTER_BINDING_PAGE"),
  leave: () => command("LEAVE_BINDING_PAGE"),
  hint: (state) => {
    if (state.binding_capture) return `现在：${text.bindingText(state, state.binding_capture.uid)}`;
    return state.placement ? "请取走座上的唱片，再放上要登记的" : "请放上要登记的唱片";
  },
  items: (state) => (state.binding_capture
    ? text.KINDS.map(([kind, label]) => open(label, bindingTarget(kind))) : []),
};

const bindingTarget = (kind) => ({
  title: () => `${kind} 播放什么`,
  exists: (state) => Boolean(state.binding_capture),
  items: (state) => act.targetChoices(state, kind).map((target) => ({
    label: text.targetText(state, target),
    async select() {
      const reply = await command("SAVE_CAPTURED_BINDING", { kind, target });
      notice = text.resultText(getState(), reply, text.savedText(getState()));
      if (reply.ok) pop();
    },
  })),
});

// ---------- 导航 ----------
function push(page) {
  stack.push({ page, cursor: 0 });
  page.enter?.();
}

function pop() {
  const { page } = stack.pop() ?? {};
  page?.leave?.();
}

const items = (state) => stack.at(-1)?.page.items(state) ?? [];

function turn(step) {
  const top = stack.at(-1);
  if (!top) return;                     // 日常页旋钮留给音量，音量规则未定，这里不做
  const count = items(getState()).length;
  if (count) top.cursor = (top.cursor + step + count) % count;
  notice = "";
  render(getState());
}

async function press() {
  const top = stack.at(-1);
  if (top) await items(getState())[top.cursor]?.select();
  else open("", menu).select();
  render(getState());
}

function back() {
  notice = "";
  pop();
  render(getState());
}

async function toggle() {
  const reply = await act.playPause();
  notice = text.resultText(getState(), reply, "");
  render(getState());
}

// ---------- 画屏 ----------
function home(state) {
  const now = new Date();
  const title = text.trackTitle(state, state.selected_track_id) || "还没有选歌";
  const seat = state.placement ? text.cardName(state, state.placement.uid) : "";
  return [
    h("div", { class: "bar" },
      h("span", {}, now.toLocaleDateString("zh-CN", { month: "long", day: "numeric", weekday: "short" })),
      h("span", {}, now.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit", hour12: false }))),
    h("div", { class: "song" }, title),
    h("div", {}, text.audioText(state) + (state.position_ms ? ` · ${clockOf(state)}` : "")),
    h("div", { class: "bar low" },
      h("span", {}, state.mode_kind ? text.modeName(state.mode_kind) : "普通播放"),
      h("span", {}, act.canStartHeld(state) ? `${seat}待启动` : seat && `座上：${seat}`)),
  ];
}
const clockOf = (state) => text.clock(state.position_ms);

function list(state, top) {
  const all = top.page.items(state);
  top.cursor = Math.min(top.cursor, Math.max(all.length - 1, 0));
  const start = Math.max(0, Math.min(top.cursor - 2, all.length - ROWS));
  const hint = top.page.hint?.(state);
  return [
    h("div", { class: "bar" }, h("strong", {}, top.page.title(state)),
      h("span", {}, all.length > ROWS ? `${top.cursor + 1}/${all.length}` : "")),
    hint && h("div", { class: "hint" }, hint),
    h("ul", {}, all.slice(start, start + ROWS).map((item, i) =>
      h("li", { class: start + i === top.cursor ? "on" : "" }, item.label))),
  ].filter(Boolean);
}

function render(state) {
  if (!state) return;
  // 另一端删掉了正在看的内容，或唱片已取走：退回上一层。
  while (stack.length && stack.at(-1).page.exists?.(state) === false) pop();
  const top = stack.at(-1);
  const message = notice || (!top && text.errorText(state, state.last_error))
    || (!state.reader.healthy && "读卡器故障，正在尝试恢复");
  screen.replaceChildren(...(top ? list(state, top) : home(state)),
    ...(message ? [h("div", { class: "notice" }, message)] : []));
}

export function startBody() {
  const on = (id, fn) => { document.getElementById(id).onclick = fn; };
  on("turn-back", () => turn(-1));
  on("turn-next", () => turn(1));
  on("press", press);
  on("back", back);
  on("toggle", toggle);
  document.getElementById("body-panel").addEventListener("keydown", (event) => {
    const keys = { ArrowUp: () => turn(-1), ArrowLeft: () => turn(-1),
      ArrowDown: () => turn(1), ArrowRight: () => turn(1), Escape: back };
    if (event.key === "Enter" && event.target.id !== "back" && event.target.id !== "toggle") {
      event.preventDefault();
      press();
    } else if (keys[event.key]) {
      event.preventDefault();
      keys[event.key]();
    }
  });
  subscribe(render);
  setInterval(() => { if (!stack.length) render(getState()); }, 30000);
}

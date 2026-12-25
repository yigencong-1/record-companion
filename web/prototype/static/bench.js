// 模拟台：注入物理事件。真机上这些由读卡器、音频和存储适配器产生。
import { simulate, subscribe } from "./api.js";
import { h, replace } from "./dom.js";
import * as text from "./text.js";

const bench = document.getElementById("bench");
let track = null;

function render(state) {
  const { seat_uid: seat, reader_ok: readerOk } = state.bench;
  const fire = (label, event, args, disabled = false) =>
    h("button", { onclick: () => simulate(event, args), disabled, "data-key": label }, label);
  if (!(track in state.tracks)) track = Object.keys(state.tracks)[0];
  replace(bench,
    h("h3", {}, "唱片座"),
    h("div", { class: "row cards" }, Object.keys(state.cards).map((uid) =>
      h("button", {
        class: seat === uid ? "disc on" : "disc", "aria-pressed": String(seat === uid), "data-key": uid,
        disabled: Boolean(seat) && seat !== uid,
        onclick: () => (seat === uid ? simulate("CARD_REMOVE") : simulate("CARD_INSERT", { uid })),
      }, text.cardName(state, uid)))),
    h("p", { class: "note" }, seat ? `${text.cardName(state, seat)} 在座上，再点一次取走。` : "座上是空的，点一张放上去。"),
    h("h3", {}, "时间与歌曲"),
    h("div", { class: "row" }, fire("过 30 秒", "TIME_PASS", { ms: 30000 }),
      fire("这首播完", "TRACK_END")),
    h("h3", {}, "读卡器"),
    h("div", { class: "row" }, fire("读卡器故障", "READER_FAULT", {}, !readerOk),
      fire("读卡器恢复", "READER_RECOVER", {}, readerOk),
      fire("过 1 秒", "TIME_PASS", { ms: 1000 })),
    h("h3", {}, "歌曲文件"),
    h("div", { class: "row" },
      h("select", { "data-key": "track", "aria-label": "选择歌曲文件",
        onchange: (event) => { track = event.target.value; render(state); } },
      Object.entries(state.tracks).map(([id, t]) =>
        h("option", { value: id, selected: id === track }, t.title + (t.ok ? "" : "（已损坏）")))),
      fire("弄坏文件", "TRACK_CORRUPT", { track_id: track }, !state.tracks[track]?.ok),
      fire("修复并发布", "MEDIA_PUBLISH", { track_id: track }, Boolean(state.tracks[track]?.ok))),
    h("h3", {}, "设备"),
    h("div", { class: "row" }, fire("让下次保存失败", "FAIL_NEXT_WRITE"), fire("断电重启", "REBOOT")));
}

export function startBench() {
  subscribe(render);
}

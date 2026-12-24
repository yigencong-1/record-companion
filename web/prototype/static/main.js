import { onOnline, refresh } from "./api.js";
import { startBench } from "./bench.js";
import { startBody } from "./body.js";
import { startPhone } from "./phone.js";

// ?view=phone 只显示网页，便于在另一台设备上打开做双端走查。
const view = new URLSearchParams(location.search).get("view");
if (view) document.body.dataset.view = view;

onOnline((ok) => { document.getElementById("offline").hidden = ok; });
startBody();
startPhone();
startBench();

async function poll() {
  await refresh();
  setTimeout(poll, 1000);
}
poll();

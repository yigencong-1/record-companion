// 与设备通信：命令重试沿用同一 request_id；旧响应不覆盖更新的状态（D085）。

let state = null;
const listeners = [];
const onlineListeners = [];

export const getState = () => state;
export const subscribe = (fn) => listeners.push(fn);
export const onOnline = (fn) => onlineListeners.push(fn);

function accept(next) {
  const sameServer = state?.server_id === next.server_id;
  if (sameServer && next.state_version < state.state_version) return;
  const changed = !sameServer || next.state_version !== state.state_version;
  state = next;
  if (changed) listeners.forEach((fn) => fn(state));
}

const setOnline = (ok) => onlineListeners.forEach((fn) => fn(ok));

// AP 网页走普通 http，crypto.randomUUID 不可用，所以自己拼编号。
function newRequestId() {
  const bytes = crypto.getRandomValues(new Uint8Array(12));
  return "web-" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

// 操作排队发送：连续快速点击时，设备收到的顺序与点击顺序一致。
let queue = Promise.resolve();
const inOrder = (task) => {
  queue = queue.then(task);
  return queue;
};

async function send(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const reply = await response.json();
  if (reply.state) accept(reply.state);
  return reply;
}

export const command = (name, args = {}) => inOrder(() => runCommand(name, args));

async function runCommand(name, args) {
  const body = { command: name, request_id: newRequestId(), args };
  for (let attempt = 0; ; attempt += 1) {
    try {
      const reply = await send("/api/command", body);
      setOnline(true);
      return reply;
    } catch (error) {
      if (attempt === 2) {
        setOnline(false);
        return { ok: false, error: "OFFLINE" };
      }
      await new Promise((resolve) => setTimeout(resolve, 300 * (attempt + 1)));
    }
  }
}

// 模拟事件不是用户命令，不重试，避免一次放片变成两次。
export const simulate = (event, args = {}) => inOrder(() => runSimulate(event, args));

async function runSimulate(event, args) {
  try {
    return await send("/api/simulate", { event, args });
  } catch (error) {
    setOnline(false);
    return { ok: false, error: "OFFLINE" };
  }
}

export async function refresh() {
  try {
    const response = await fetch("/api/state");
    accept(await response.json());
    setOnline(true);
  } catch (error) {
    setOnline(false);
  }
}

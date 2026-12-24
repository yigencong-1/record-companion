import { wrapBinaryCode, writeBinaryResult } from './native-client.mjs';

async function request(base, route, payload) {
  const response = await fetch(`${base}${route}`, {
    method: payload ? 'POST' : 'GET',
    headers: payload ? { 'Content-Type': 'application/json; charset=utf-8' } : {},
    body: payload ? JSON.stringify(payload) : undefined,
    signal: AbortSignal.timeout(payload ? 35000 : 700),
  });
  const data = await response.json();
  if (!response.ok || data.success === false) throw Error(data.error || `HTTP ${response.status}`);
  return data;
}

export async function runGateway({ code, windowId, binaryPath } = {}) {
  let base;
  let health;
  for (let port = 49620; port <= 49629; port++) {
    try {
      const candidate = `http://127.0.0.1:${port}`;
      const result = await request(candidate, '/health');
      if (result.service === 'easyeda-bridge') { base = candidate; health = result; break; }
    } catch {}
  }
  if (!base) throw Error('Gateway bridge is not running; start scripts/windows-bridge.ps1 -Action start');
  const windows = await request(base, '/eda-windows');
  if (code === undefined) return { ok: true, value: { base, health, ...windows } };
  const selected = windowId || (windows.count === 1 ? windows.windows[0].windowId : undefined);
  if (!selected) throw Error('Expected one connected gateway window; supply windowId from gateway status');
  const result = await request(base, '/execute', { code: binaryPath ? wrapBinaryCode(code) : code, windowId: selected });
  if (binaryPath) return writeBinaryResult(result.result, binaryPath);
  return { ok: true, value: result.result, windowId: selected };
}

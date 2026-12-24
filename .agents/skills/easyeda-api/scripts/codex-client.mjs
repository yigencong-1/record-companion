import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

const args = process.argv.slice(2);
const command = args.shift() || 'status';
const options = {};
for (let i = 0; i < args.length; i += 2) {
  if (!args[i].startsWith('--') || !args[i + 1]) throw new Error('Options require a value');
  options[args[i].slice(2)] = args[i + 1];
}

async function request(base, route, payload) {
  const response = await fetch(`${base}${route}`, {
    method: payload ? 'POST' : 'GET',
    headers: payload ? { 'Content-Type': 'application/json; charset=utf-8' } : {},
    body: payload ? JSON.stringify(payload) : undefined,
    signal: AbortSignal.timeout(payload ? 35000 : 1000),
  });
  const data = await response.json();
  if (!response.ok || data.success === false) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}

async function discover() {
  const ports = options.port ? [Number(options.port)] : Array.from({ length: 10 }, (_, i) => 49620 + i);
  for (const port of ports) {
    const base = `http://127.0.0.1:${port}`;
    try {
      const health = await request(base, '/health');
      if (health.service === 'easyeda-bridge') return { base, health };
    } catch {}
  }
  throw new Error('EasyEDA bridge not found on 49620-49629');
}

const catalogCode = `const modules={}; for(const key of Object.keys(eda)){if(!/^(dmt|pcb|sch|lib|sys)_/.test(key))continue;const names=new Set();let p=eda[key];for(let d=0;p&&p!==Object.prototype&&d<4;d++,p=Object.getPrototypeOf(p)){for(const name of Object.getOwnPropertyNames(p)){const desc=Object.getOwnPropertyDescriptor(p,name);if(name!=='constructor'&&typeof desc?.value==='function')names.add(name);}}modules[key]=[...names].sort();}return {modules,moduleCount:Object.keys(modules).length,methodCount:Object.values(modules).reduce((n,a)=>n+a.length,0)};`;

try {
  const { base, health } = await discover();
  const windows = await request(base, '/eda-windows');
  let result;
  if (command === 'status') {
    result = { base, health, ...windows };
  } else {
    if (!['exec', 'catalog'].includes(command)) throw new Error('Commands: status, catalog, exec --file code.js');
    const windowId = options.window || (windows.count === 1 ? windows.windows[0].windowId : undefined);
    if (!windowId) throw new Error('Expected one connected EDA window; use --window <id>');
    let code = command === 'catalog' ? catalogCode : await readFile(resolve(options.file), 'utf8');
    if (options.binary) {
      code = `const file=await(async()=>{${code}\n})();if(!file||typeof file.arrayBuffer!=='function')throw new Error('Expected a Blob/File return value');const bytes=new Uint8Array(await file.arrayBuffer());let text='';for(let i=0;i<bytes.length;i+=8192)text+=String.fromCharCode(...bytes.subarray(i,i+8192));return {base64:btoa(text),type:file.type,name:file.name,size:bytes.length};`;
    }
    result = await request(base, '/execute', { code, windowId });
    if (options.binary) {
      const path = resolve(options.binary);
      await mkdir(dirname(path), { recursive: true });
      await writeFile(path, Buffer.from(result.result.base64, 'base64'));
      result = { success: true, path, size: result.result.size, type: result.result.type, windowId };
    }
  }
  if (options.output) {
    const path = resolve(options.output);
    await mkdir(dirname(path), { recursive: true });
    await writeFile(path, `${JSON.stringify(result, null, 2)}\n`, 'utf8');
    console.log(JSON.stringify({ success: true, path, moduleCount: result.result?.moduleCount, methodCount: result.result?.methodCount }));
  } else {
    const text = JSON.stringify(result, null, 2);
    if (text.length > 14000) throw new Error('Result exceeds console limit; repeat with --output <file.json>');
    console.log(text);
  }
} catch (error) {
  console.error(JSON.stringify({ success: false, error: error.message }));
  process.exitCode = 1;
}

import { spawn } from 'node:child_process';
import { mkdir, readFile, realpath, writeFile } from 'node:fs/promises';
import { basename, dirname, extname, resolve } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';

export const executable = process.env.LCEDA_EXECUTABLE || (process.platform === 'win32' ? 'lceda-pro.exe' : 'lceda-pro');
const runtimeDirectory = fileURLToPath(new URL('../.runtime/', import.meta.url));

export function runCli(arguments_, timeoutMs = 100000, signal) {
  const args = [...arguments_];
  if (args[0] === 'invoke' && !args.some(arg => arg === '--ext-uuid' || arg.startsWith('--ext-uuid='))) {
    args.push('--ext-uuid', 'eda');
  }
  return new Promise((resolveResult, reject) => {
    const child = spawn(executable, args, { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '';
    let stderr = '';
    const cancel = () => {
      clearTimeout(timer);
      signal?.removeEventListener('abort', cancel);
      child.kill();
      child.stdout.destroy();
      child.stderr.destroy();
      child.unref();
      reject(new Error(signal?.aborted ? 'CLI request cancelled' : `CLI timeout after ${timeoutMs} ms`));
    };
    const timer = setTimeout(cancel, timeoutMs);
    signal?.addEventListener('abort', cancel, { once: true });
    child.stdout.setEncoding('utf8');
    child.stderr.setEncoding('utf8');
    child.stdout.on('data', chunk => { stdout += chunk; });
    child.stderr.on('data', chunk => { stderr += chunk; });
    child.on('error', error => { clearTimeout(timer); signal?.removeEventListener('abort', cancel); reject(error); });
    child.on('close', exitCode => {
      clearTimeout(timer);
      signal?.removeEventListener('abort', cancel);
      let result;
      try { result = JSON.parse(stdout.trim()); }
      catch { result = { ok: exitCode === 0, exitCode, stdout: stdout.trim(), stderr: stderr.trim() }; }
      resolveResult(result);
    });
  });
}

export async function openProject(path, headless = false) {
  const before = await runCli(['session', 'list']);
  if (!before.ok) return before;
  const previousIds = new Set(before.value.map(session => session.sessionId));
  const controller = new AbortController();
  let response;
  const pending = runCli(['open', '--path', path, ...(headless ? ['--headless'] : [])], 90000, controller.signal)
    .then(result => { response = result; }, error => { response = { ok: false, error: { message: error.message } }; });
  const expectedName = basename(path.replaceAll('\\', '/'), extname(path));
  const deadline = Date.now() + 75000;
  while (Date.now() < deadline) {
    if (response) return response;
    await delay(500);
    const sessions = await runCli(['session', 'list']);
    if (!sessions.ok) continue;
    const candidates = sessions.value.filter(session => !previousIds.has(session.sessionId) && session.status === 'alive');
    if (candidates.length !== 1) continue;
    const session = candidates[0];
    const project = await invoke({ session: session.sessionId, code: 'return await eda.dmt_Project.getCurrentProjectInfo();', timeoutMs: 5000 });
    if (!project.ok || !project.value) continue;
    if (![project.value.friendlyName, project.value.name?.split('/').pop()].includes(expectedName)) continue;
    // Some V4.1.60 open clients hang after the editor session is ready.
    controller.abort();
    await pending;
    return { ok: true, value: { ...session, path, projectUuid: project.value.uuid, recoveredCliResponse: true } };
  }
  controller.abort();
  await pending;
  return { ok: false, error: { message: 'Could not verify the opened project session; inspect session list before retrying.' } };
}

export function wrapBinaryCode(code) {
  return `const f=await(async()=>{${code}\n})();if(!f||typeof f.arrayBuffer!=='function')throw Error('Expected Blob/File');const b=new Uint8Array(await f.arrayBuffer());let s='';for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));return {base64:btoa(s),size:b.length,type:f.type,name:f.name};`;
}

export async function writeBinaryResult(file, binaryPath) {
  const path = resolve(binaryPath);
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, Buffer.from(file.base64, 'base64'));
  return { ok: true, value: { path, size: file.size, type: file.type, name: file.name } };
}

export async function invoke({ session, code, args, timeoutMs = 60000, binaryPath }) {
  if (binaryPath) code = wrapBinaryCode(code);
  const command = ['invoke', '--session', String(session), '--ext-uuid', 'eda', '--code', code, '--timeout', String(timeoutMs)];
  if (args !== undefined) command.push('--args', JSON.stringify(args));
  const result = await runCli(command, timeoutMs + 30000);
  if (binaryPath && result.ok) {
    return writeBinaryResult(result.value, binaryPath);
  }
  return result;
}

export async function report(result, outputPath) {
  const json = JSON.stringify(result, null, 2);
  if (!outputPath && json.length <= 14000) return result;
  const path = resolve(outputPath || `${runtimeDirectory}/result-${Date.now()}-${Math.random().toString(16).slice(2, 8)}.json`);
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, `${json}\n`, 'utf8');
  return { ok: result.ok, path, characters: json.length, error: result.error, moduleCount: result.value?.moduleCount, methodCount: result.value?.methodCount };
}

const entryPath = process.argv[1] ? await realpath(resolve(process.argv[1])).catch(() => undefined) : undefined;
if (entryPath && import.meta.url === pathToFileURL(entryPath).href) {
  try {
    const command = process.argv[2] || 'status';
    const args = process.argv.slice(3);
    let result;
    if (command === 'status') {
      const [doctor, sessions] = await Promise.all([runCli(['doctor']), runCli(['session', 'list'])]);
      result = { ok: doctor.ok && sessions.ok, doctor, sessions };
    } else if (command === 'exec') {
      const options = {};
      for (let i = 0; i < args.length; i += 2) {
        if (!args[i].startsWith('--') || !args[i + 1]) throw Error('Options require a value');
        options[args[i].slice(2)] = args[i + 1];
      }
      if (!options.session || !options.file) throw Error('exec requires --session and --file');
      result = await invoke({ session: options.session, code: await readFile(options.file, 'utf8'), binaryPath: options.binary });
      result = await report(result, options.output);
    } else if (command === 'open') {
      const index = args.indexOf('--path');
      if (index < 0 || !args[index + 1]) throw Error('open requires --path');
      result = await openProject(args[index + 1], args.includes('--headless'));
    } else {
      result = await runCli([command, ...args]);
    }
    console.log(JSON.stringify(await report(result), null, 2));
    if (!result.ok) process.exitCode = 1;
  } catch (error) {
    console.error(JSON.stringify({ ok: false, error: error.message }));
    process.exitCode = 1;
  }
}

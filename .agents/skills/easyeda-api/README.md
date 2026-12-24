# EasyEDA API Skill

[简体中文](README.zh-Hans.md)

Operate EasyEDA Pro through the official CLI/API, without an MCP server. See [SKILL.md](SKILL.md) for the workflow and [LOCAL_SETUP.md](LOCAL_SETUP.md) for Windows commands and project installation.

Local `.eprj2` projects use `scripts/native-client.mjs` and require Node.js 18+ plus a CLI-capable EasyEDA Pro client. Ordinary online windows additionally use the official Run API Gateway and `scripts/windows-bridge.ps1` / `scripts/codex-client.mjs`; only the online bridge needs `npm install --ignore-scripts --no-fund --no-audit` for `ws`.

The complete [API reference](references/_index.md), [source formats](format/index.md), and extension guides are preserved. No build or packaging command is needed to use the skill. `UPSTREAM_GUIDE.md` and `guide/upstream-readme.*.md` retain the previous upstream documentation as reference, not the current startup instructions.

Install only under a project's `.agents/skills/easyeda-api/`. A new project needs its own copy; exclude `node_modules/`, `.runtime/`, and project-specific history, then install `ws` only if the online bridge is needed. No user-level skill entry or MCP registration is configured. Always resolve scripts from the loaded skill directory and query the actual project/session before changing a design.

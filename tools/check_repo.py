"""仓库检查：文档相对链接、禁止入库的文件、疑似凭据。只用标准库。

    python tools/check_repo.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

# 上游原样保存的内容，链接以上游为准
VENDORED = (".agents/skills/", "firmware/prototypes/s3-audio-board/managed_components/",
            "firmware/prototypes/s3-audio-validation/official-reference/")
FORBIDDEN = re.compile(
    r"(\.eprj2|\.pyc|\.pem|\.key|(^|/)~\$[^/]*|(^|/)toolchain\.local\.json|(^|/)\.env(\.[^/]*)?)$"
    r"|(^|/)(node_modules|__pycache__|\.runtime|\.config|build)/")
SECRETS = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{36}|\bgithub_pat_[A-Za-z0-9_]{40}"
    rb"|\bsk-[A-Za-z0-9_-]{32}|\bAKIA[0-9A-Z]{16}\b|\bxox[baprs]-[A-Za-z0-9-]{20}")
LINK = re.compile(r"\]\(<?([^)>\s]+)>?(?:\s+\"[^\"]*\")?\)")
TEXT_LIMIT = 5 * 1024 * 1024


def tracked_files():
    output = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True)
    return [name for name in output.stdout.decode().split("\0") if name]


def broken_links(name, text):
    for target in LINK.findall(text):
        if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|#|/", target):
            continue
        path = ROOT / PurePosixPath(name).parent / unquote(target.split("#")[0])
        if not path.exists():
            yield target


def main():
    problems = []
    files = tracked_files()
    for name in files:
        path = ROOT / name
        if FORBIDDEN.search(name) and not name.startswith(VENDORED):
            problems.append(f"{name}: 这类文件不应入库")
        if not path.is_file() or path.stat().st_size > TEXT_LIMIT:
            continue
        data = path.read_bytes()
        if SECRETS.search(data):
            problems.append(f"{name}: 疑似包含凭据")
        if name.endswith(".md") and not name.startswith(VENDORED):
            problems += [f"{name}: 链接失效 {target}"
                         for target in broken_links(name, data.decode("utf-8", "replace"))]
    print("\n".join(problems) or f"检查通过：{len(files)} 个文件")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

"""仓库检查：文档链接与锚点、禁止入库的文件、疑似凭据、本机绝对路径。只用标准库。

    python tools/check_repo.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

# 上游原样保存的内容，链接以上游为准
VENDORED = (".agents/skills/", "firmware/prototypes/s3-audio-board/managed_components/",
            "firmware/prototypes/s3-audio-validation/official-reference/")
FORBIDDEN = re.compile(
    r"(\.eprj2|\.pyc|\.pem|\.key|(^|/)~\$[^/]*|(^|/)toolchain\.local\.json|(^|/)\.env(\.[^/]*)?)$"
    r"|(^|/)(node_modules|__pycache__|\.runtime|\.config|build)/")
# 每条都以固定字符开头，边界条件用后置的回顾断言写，扫描整个仓库才足够快
SECRETS = [re.compile(pattern) for pattern in (
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----", rb"gh[pousr]_[A-Za-z0-9]{36}", rb"github_pat_[A-Za-z0-9_]{40}",
    rb"sk-(?<!\wsk-)[A-Za-z0-9_-]{32}", rb"AKIA[0-9A-Z]{16}\b", rb"xox[baprs]-[A-Za-z0-9-]{20}")]
# 盘符路径和用户目录；Windows、Program Files 是系统公共位置，不暴露个人信息
LOCAL_PATHS = [re.compile(pattern) for pattern in (
    r":(?<=[A-Z]:)(?<![A-Za-z][A-Z]:)(?:\\{1,2}|/)(?!Windows\b|Program Files\b)[A-Za-z0-9_]",
    r"/home/(?<![\w.]/home/)[A-Za-z0-9_.-]+/", r"/Users/(?<![\w.]/Users/)[A-Za-z0-9_.-]+/")]
LINK = re.compile(r"\]\(<?([^)>\s]+)>?(?:\s+\"[^\"]*\")?\)")
UTF16 = (b"\xff\xfe", b"\xfe\xff")
TEXT_LIMIT = 5 * 1024 * 1024


def tracked_files():
    output = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True)
    return [name for name in output.stdout.decode().split("\0") if name]


def decode(data):
    """文本文件的内容；二进制文件返回 None。Windows 工具写出的日志常是 UTF-16。"""
    if data.startswith(UTF16):
        return data.decode("utf-16", "replace")
    return None if b"\0" in data else data.decode("utf-8", "replace")


@lru_cache(maxsize=None)
def anchors(path):
    """按 GitHub 的规则列出一个 Markdown 文件里的标题锚点和手写锚点。"""
    text = re.sub(r"^(```|~~~).*?^\1", "", path.read_text(encoding="utf-8"), flags=re.M | re.S)
    found = set(re.findall(r"<a (?:id|name)=\"([^\"]+)\"", text))
    seen = Counter()
    for title in re.findall(r"^#{1,6}[ \t]+(.+?)[ \t]*#*$", text, flags=re.M):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).lower()
        slug = re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
        found.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
        seen[slug] += 1
    return found


def broken_links(name, text):
    for target in LINK.findall(text):
        if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|/", target):
            continue
        file, _, anchor = target.partition("#")
        path = ROOT / PurePosixPath(name).parent / unquote(file) if file else ROOT / name
        if not path.exists() or (anchor and path.suffix == ".md"
                                 and unquote(anchor).lower() not in anchors(path)):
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
        text = decode(data)
        raw = text.encode() if data.startswith(UTF16) else data
        if any(pattern.search(raw) for pattern in SECRETS):
            problems.append(f"{name}: 疑似包含凭据")
        if text is None or name.startswith(VENDORED):
            continue
        for match in filter(None, (pattern.search(text) for pattern in LOCAL_PATHS)):
            problems.append(f"{name}:{text.count(chr(10), 0, match.start()) + 1}: 包含本机绝对路径")
        if name.endswith(".md"):
            problems += [f"{name}: 链接失效 {target}" for target in broken_links(name, text)]
    print("\n".join(problems) or f"检查通过：{len(files)} 个文件")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

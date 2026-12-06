# -*- coding: utf-8 -*-
"""MANIFEST.md 机器生成器 —— 清单声明「机器生成」，故生成器随仓库公开。

用法：仓库根目录下  python tools/build_manifest.py
规则：
  - MANIFEST.md 自身不入清单
  - 文本文件哈希按 LF 归一后计算（与 .gitattributes `* text=auto eol=lf` 一致），
    二进制（.zip 等）按原字节
  - 同源组 = 内容哈希相同且路径数 >1 的文件自动成组，编号沿用旧 MANIFEST 中
    出现过的组号（保序），新组递增
  - 头部归属线注释与尾部「状态与边界」段为手写 prose，生成器不覆盖
    （以 MANIFEST_HEADER_TAIL 标记之间的内容为准重算，之外原样保留）
"""
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BINARY_SUFFIX = {".zip", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf"}
SKIP_PARTS = {".git", ".pytest_cache", "__pycache__", "node_modules"}
SKIP_DIRS = {"fin_audit.egg-info", "build", "dist"}
# 运行输出目录（.gitignore 同步排除）：CLI 跑批产物不入交付清单，
# 否则 MANIFEST（=交付包台账）与 git 包内容不一致（D2-03 实测教训；
# round-14 追加 web_jobs——同一教训的 web 路径复发）
SKIP_PREFIXES = ("verify_out", "fa_out", "fin_audit_report", "ci_out", "web_jobs", "web_runs", "web_staging")

LINE_OF_RULES = [
    ("01_SEALED_PROTOCOL/", "① 协议封板"),
    ("02_COVERAGE_AUDIT/", "② 覆盖度审计"),
    ("03_EXPERIMENTS/", "③ 验证实验"),
    ("04_DELIVERY_HISTORY/", "④ 交付史/可复算"),
    ("fin_audit/", "⑦ 适配层(v1.0.0)"),
    ("tests/", "⑥ pytest 门禁(v1.0.0)"),
    ("tools/", "⑧ 复算工具"),
    ("ROADMAP.md", "⑨ 升级计划"),
    ("LICENSE", "⑧ 发布治理"), ("NOTICE", "⑧ 发布治理"),
    ("CITATION.cff", "⑧ 发布治理"), ("SECURITY.md", "⑧ 发布治理"),
    ("README.md", "⑧ 发布治理"), (".gitignore", "⑧ 发布治理"),
    (".gitattributes", "⑧ 发布治理"), ("REQUIREMENTS_LOCKED.txt", "⑧ 发布治理"),
]


def line_of(rel):
    for prefix, label in LINE_OF_RULES:
        if rel == prefix or rel.startswith(prefix):
            return label
    return "总览/包根"


def collect():
    files = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel == "MANIFEST.md":
            continue
        if any(part in SKIP_PARTS for part in p.parts):
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if any(p.name.startswith(pre) for pre in SKIP_PREFIXES) or \
                any(part.startswith(pre) for part in p.parts for pre in SKIP_PREFIXES):
            continue
        files.append(rel)
    return files


def metrics(rel):
    b = (ROOT / rel).read_bytes()
    if Path(rel).suffix.lower() in BINARY_SUFFIX:
        return len(b), "(binary)", hashlib.sha256(b).hexdigest()
    n = b.replace(b"\r\n", b"\n")
    return len(n), str(n.count(b"\n")), hashlib.sha256(n).hexdigest()


def main():
    man = ROOT / "MANIFEST.md"
    old = man.read_text(encoding="utf-8")
    old_gid = {}
    for line in old.splitlines():
        m = re.match(r"\| `([^`]+)` \| \d+ \| \S+ \| `[0-9a-f]{16}` \| [^|]+ \| (\S+) \|", line)
        if m and m.group(2) != "—":
            old_gid[m.group(1)] = m.group(2)

    files = collect()
    info = {rel: metrics(rel) for rel in files}

    by_hash = defaultdict(list)
    for rel in files:
        by_hash[info[rel][2]].append(rel)

    groups = {}
    next_n = 1
    used = set(old_gid.values())
    for h, paths in sorted(by_hash.items(), key=lambda kv: kv[1][0]):
        if len(paths) < 2:
            continue
        gids = sorted({old_gid[p] for p in paths if p in old_gid})
        gid = gids[0] if gids else None
        if gid is None or gid in used:
            while f"G{next_n:03d}" in used:
                next_n += 1
            gid = f"G{next_n:03d}"
        used.add(gid)
        groups[h] = (gid, paths)
    gid_of = {h: g for h, (g, _) in groups.items()}

    N = len(files)
    U = len(by_hash)
    G = len(groups)
    B = sum(info[r][0] for r in files)

    body = f"""## 规模

```
清单条目     {N}   (+ 本 MANIFEST = 包内 {N + 1})
唯一内容     {U}
同源组       {G}
清单总字节   {B:,}
```

## 逐文件清单

| 包内路径 | bytes | lines | sha256[:16] | 归属线 | 同源组 |
|---|---:|---:|---|---|---|
"""
    body += "\n".join(
        f"| `{rel}` | {info[rel][0]} | {info[rel][1]} | `{info[rel][2][:16]}` | {line_of(rel)} | {gid_of.get(info[rel][2], '—')} |"
        for rel in files)

    body += "\n\n## 同源分组\n\n> 重复不是遗漏，是同一交付件在不同线的副本；编号与上表一致。\n\n"
    for h, (g, paths) in sorted(groups.items(), key=lambda kv: kv[1][0]):
        body += f"**{g}** · `{h[:16]}` · {len(paths)} 个路径\n"
        body += "".join(f"  - `{p}`\n" for p in paths) + "\n"

    body += "## 完整 SHA-256\n\n"
    body += "".join(f"- `{rel}` — `{info[rel][2]}`\n" for rel in files)

    # 只替换规模段起点到完整 SHA 段终点之间的机器生成域
    start = old.index("## 规模")
    end_marker = "## 状态与边界"
    end = old.index(end_marker) if end_marker in old else len(old)
    new = old[:start] + body + "\n\n" + old[end:]
    # 头部计数行同步
    new = re.sub(r"清单 \d+ 条 \+ 本文件 = 包内 \d+ 条目",
                 f"清单 {N} 条 + 本文件 = 包内 {N + 1} 条目", new)
    new = re.sub(r"清单条目\s+\d+\s+\(\+ 本 MANIFEST = 包内 \d+\)",
                 f"清单条目     {N}   (+ 本 MANIFEST = 包内 {N + 1})", new, count=1)
    man.write_text(new, encoding="utf-8", newline="\n")
    print(f"MANIFEST rebuilt: entries={N} total={N+1} unique={U} groups={G} bytes={B:,}")


if __name__ == "__main__":
    sys.exit(main())

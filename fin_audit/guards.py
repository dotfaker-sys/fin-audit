# -*- coding: utf-8 -*-
"""guards.py — v0.2.0 行动清单 01：把双签封板件纳入 pytest 的**子进程**门禁。

纪律（PATCH_NOTES_v2 已立，蓝图 rev1 第 ⑤ 处已继承）：
  电池类封板件用 Path("d4_crosscheck.py").read_text()，依赖 CWD；
  历史审计脚本含绝对路径。因此一律 cwd=其所在目录、用独立解释器子进程调用，
  **绝不原地 import**。封板件字节必须保持只读。
"""
from __future__ import annotations
import subprocess
import sys
import zipfile
import hashlib
from pathlib import Path
from ._paths import artifact, sealed_root, repo_root

__all__ = ["SEAL_DIR", "SMOKE_DIR", "run_batteries", "run_sealed", "sealed_hashes_unchanged"]

SEAL_DIR = artifact("seal/d4_crosscheck.py").parent
SMOKE_DIR = artifact("smoke/eval_smoke_v11.py").parent


def run_sealed(script_rel: str, *, cwd: Path | None = None, args=()) -> subprocess.CompletedProcess:
    """script_rel 相对 sealed_root，如 'seal/mutation_battery_v31.py'。"""
    p = sealed_root() / script_rel
    if not p.is_file():
        raise FileNotFoundError(p)
    work = Path(cwd) if cwd is not None else p.parent
    return subprocess.run([sys.executable, p.name, *map(str, args)],
                          cwd=str(work), capture_output=True, text=True,
                          encoding="utf-8", timeout=300)


def run_batteries() -> list[tuple[str, subprocess.CompletedProcess]]:
    return [(n, run_sealed(f"seal/{n}")) for n in
            ("d4_crosscheck.py", "mutation_battery.py", "mutation_battery_v31.py")]


def sealed_hashes_unchanged(history_zip: str | Path | None = None) -> tuple[bool, list[str]]:
    """封板件 .py 与上一阶段历史 zip 逐字节对拍；返回 (是否全等, 差异路径列表)。"""
    zpath = Path(history_zip) if history_zip else \
        repo_root() / "04_DELIVERY_HISTORY" / "rl_finance_audit_archive.zip"
    z = zipfile.ZipFile(zpath)
    prev = {n.split("/", 1)[1]: z.read(n) for n in z.namelist() if n.endswith(".py")}
    bad = []
    for rel, old in prev.items():
        cur = (sealed_root() / rel).read_bytes()
        if cur != old:
            bad.append(f"{rel}: {hashlib.sha256(cur).hexdigest()[:12]} != "
                       f"{hashlib.sha256(old).hexdigest()[:12]}")
    return (not bad), bad

"""路径解析唯一真源 —— 消除 _verify_unzip/... 硬编码与 CWD 依赖。

优先级：环境变量 FIN_AUDIT_SEALED_ROOT > 包根下的 01_SEALED_PROTOCOL >
        rl_finance_audit_archive > 历史布局 _verify_unzip/rl_finance_audit_archive。
任何 CWD 下都按 __file__ 向上找 pyproject.toml 锚定包根。
"""
from __future__ import annotations
import os
from pathlib import Path

_MARK = ("seal/d4_crosscheck.py", "seal/mutation_battery_v31.py",
         "smoke/eval_smoke_v11.py", "protocol.md")

def _valid(q: Path) -> bool:
    return all((q / m).is_file() for m in _MARK)

def repo_root(start: str | Path | None = None) -> Path:
    p = Path(start or __file__).resolve()
    for q in (p, *p.parents):
        if (q / "pyproject.toml").is_file() and (q / "fin_audit" / "_paths.py").is_file():
            return q
    raise RuntimeError(
        "找不到 fin_audit 包根（需含 pyproject.toml 与 fin_audit/_paths.py）。"
        "请在 FINAL_DELIVERY 内运行，或 pip install -e . 后用 python -m fin_audit 入口。"
    )

def sealed_root(start: str | Path | None = None) -> Path:
    env = os.environ.get("FIN_AUDIT_SEALED_ROOT")
    if env:
        q = Path(env).resolve()
        if _valid(q):
            return q
        raise FileNotFoundError(f"FIN_AUDIT_SEALED_ROOT={q} 不含完整封板件")
    r = repo_root(start)
    for name in ("01_SEALED_PROTOCOL", "rl_finance_audit_archive",
                 "_verify_unzip/rl_finance_audit_archive"):
        q = r / name
        if _valid(q):
            return q
    raise FileNotFoundError(
        f"包根 {r} 下未找到封板件目录；可设 FIN_AUDIT_SEALED_ROOT 指向含 seal/ 与 smoke/ 的目录"
    )

def artifact(relpath: str, start: str | Path | None = None) -> Path:
    """封板件内的只读路径（如 'seal/d4_crosscheck.py'）。"""
    p = sealed_root(start) / relpath
    if not p.is_file():
        raise FileNotFoundError(f"封板件缺失: {p}")
    return p

def out_path(script_file: str | Path, filename: str) -> Path:
    """输出/配置文件写回脚本同目录，与存档逐字对拍；不再依赖 CWD。"""
    return Path(script_file).resolve().parent / filename

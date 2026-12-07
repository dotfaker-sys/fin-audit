# -*- coding: utf-8 -*-
"""pytest 路径锚定：任何 CWD 下都能 import fin_audit 与定位封板件。"""
import os
import sys
from pathlib import Path

# 采纳工程 L1（round-13）：Windows 默认 GBK 控制台会让封板件子进程的 Unicode
# 输出（如 U+2212）崩掉 5 条跨 CWD 测试。子进程继承本进程 env，故在此显式
# 钉 UTF-8——Linux/CI 原生 UTF-8 不受影响，Windows 用户无需任何手动环境变量。
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
# round-21：Web 层测试密封化——限流关闭 + 根目录指向临时目录（xdist 每 worker 独立根，
# 不再污染仓库 web_runs/web_staging/web_jobs）。生产/真实 serve 不受影响。
os.environ.setdefault("FIN_AUDIT_RATE_LIMIT", "0")
import tempfile as _tempfile
os.environ.setdefault("FIN_AUDIT_WEB_ROOT",
                      _tempfile.mkdtemp(prefix="fa_web_test_"))

HERE = Path(__file__).resolve()
ROOT = next((q for q in (HERE, *HERE.parents)
             if (q / "pyproject.toml").is_file() and (q / "fin_audit" / "_paths.py").is_file()), None)
if ROOT is None:
    raise RuntimeError("找不到 fin_audit 包根")
sys.path.insert(0, str(ROOT))

import pytest
from fin_audit._paths import sealed_root, artifact, repo_root

@pytest.fixture(scope="session")
def root(): return repo_root()

@pytest.fixture(scope="session")
def sealed(): return sealed_root()

@pytest.fixture(scope="session")
def d4_module():
    """d4_crosscheck 无 CWD 依赖，可安全 import（电池件不可，走 guards 子进程）。"""
    import importlib.util
    p = artifact("seal/d4_crosscheck.py")
    s = importlib.util.spec_from_file_location("d4_sealed", p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m

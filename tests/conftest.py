# -*- coding: utf-8 -*-
"""pytest 路径锚定：任何 CWD 下都能 import fin_audit 与定位封板件。"""
import sys
from pathlib import Path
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

"""fin_audit — 阶段一止血层。

只做两件事：定位封板件、定位脚本自身输出目录。
**不 import 双签封板件本体、不修改它们**（d4_crosscheck.py / eval_smoke_v11.py 保持字节不变）。
"""
import os as _os

# round-16 根因修复（缺陷家族：子进程编码）——本包在任何上下文被导入时，
# 为**后续派生的子进程**钉 UTF-8： guards/封板电池/冒烟件会打印 Unicode
# （如 U+2212），Windows GBK 控制台继承环境会让子进程写出 GBK、父进程
# （encoding="utf-8"）解码崩溃 → d4_sealed EXCEPTION（实测 web 路径复现）。
# setdefault：不覆盖用户显式选择；Linux/CI 原生 UTF-8 不受影响。
# 注意：这只影响子进程编码；当前进程自身编码不受影响（Python 启动时已定）。
_os.environ.setdefault("PYTHONUTF8", "1")
_os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from ._paths import repo_root, sealed_root, artifact, out_path

__version__ = "1.16.0"
__all__ = ["artifact", "out_path", "repo_root", "sealed_root"]

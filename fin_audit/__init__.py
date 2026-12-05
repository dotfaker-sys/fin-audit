"""fin_audit — 阶段一止血层。

只做两件事：定位封板件、定位脚本自身输出目录。
**不 import 双签封板件本体、不修改它们**（d4_crosscheck.py / eval_smoke_v11.py 保持字节不变）。
"""
from ._paths import repo_root, sealed_root, artifact, out_path

__version__ = "1.1.0"
__all__ = ["repo_root", "sealed_root", "artifact", "out_path"]

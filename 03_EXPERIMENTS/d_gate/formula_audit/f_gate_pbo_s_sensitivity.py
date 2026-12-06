# -*- coding: utf-8 -*-
"""PBO S 敏感性实测（F 门销案前置项，P05_PBO_audit.md §5 待办）。

复用 d_gate_realdata_v3 的数据管线与 F 口径引擎，重建 11 策略日收益矩阵 RT，
先对 v2 SR 逐策略回归（<1e-12），再跑 pbo_report S=4（锚：v2 PBO=1/6）、S=6、S=8。
"""
import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np

HERE = Path(r"D:\fin-audit\fin_audit_all\_github_publish_20261205_114545\03_EXPERIMENTS\d_gate")
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))

spec = importlib.util.spec_from_file_location("dgv3", HERE / "d_gate_realdata_v3.py")
dgv3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dgv3)

from fin_audit.metrics import pbo_report  # noqa: E402

# ---- 重建 F 口径引擎与 RT 矩阵（与 v3 main() 同路径）----
cal, pf = dgv3.preflight()
closes, quotes, malformed = dgv3.load_data(cal)
states = dgv3.build_states_v3(quotes, cal)
r_bench = dgv3.run_engine("bench", cal=cal, closes=closes, quotes=quotes,
                          states=states, a1=True, b1=True, c1=True, d1=True,
                          cn_markdown=False, collect=False)
specs = ([f"topk:{lb}:1:std" for lb in dgv3.LOOKBACKS_TOP1]
         + [f"topk:{lb}:3:std" for lb in dgv3.LOOKBACKS_TOP3]
         + [f"topk:{lb}:1:rev" for lb in dgv3.LOOKBACKS_REV])
per = {sp: dgv3.run_engine(sp, cal=cal, closes=closes, quotes=quotes,
                           states=states, a1=True, b1=True, c1=True, d1=True,
                           cn_markdown=False, collect=False) for sp in specs}
daily_mat = np.column_stack([per[sp]["daily"] for sp in specs]
                            + [r_bench["daily"]])
RT = daily_mat.T

# ---- 回归锚：逐策略 SR vs v2 ----
v2 = json.loads((HERE / "d_gate_realdata_v2_result.json").read_text(encoding="utf-8"))
v2_srs = v2["audit"]["F"]["sr_daily"]
max_diff = 0.0
for i, n in enumerate(dgv3.STRAT_NAMES):
    sr = RT[i].mean() / RT[i].std(ddof=1)
    d = abs(sr - v2_srs[n])
    max_diff = max(max_diff, d)
print(f"SR 回归锚: 11 策略 max|diff| = {max_diff:.3e} -> "
      f"{'PASS' if max_diff < 1e-12 else 'FAIL'}")
assert max_diff < 1e-12, "RT 矩阵与 v2 F 口径不一致，不得出敏感性读数"

# ---- S 敏感性 ----
print("=" * 60)
with warnings.catch_warnings(record=True) as ws:
    warnings.simplefilter("always")
    for S in (4, 6, 8):
        rep = pbo_report(RT, S=S)
        sealed = rep.sealed_pbo
        print(f"S={S}: T={rep.T} remainder={rep.remainder} "
              f"n_combos={rep.n_combos} pbo(本层)={rep.pbo:.6f} sealed={sealed:.6f}")
        if rep.truncation_warning:
            print(f"    截断告警: {rep.truncation_warning[:110]}...")
print("=" * 60)
print("判读要点: S=4 必须复现 1/6=0.166667；S=6/8 与 0.5 的相对位置"
      "（低于=非过拟合主导）是否翻转结论")

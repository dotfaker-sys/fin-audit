# -*- coding: utf-8 -*-
"""DSR 论文算例端到端复现（F 门一手原文核对 · DSR 销案用）。

一手出处（Bailey & Lopez de Prado, "The Deflated Sharpe Ratio",
davidhbailey.com/dhbpapers/deflated-sharpe.pdf，正文印刷页 9-10，页面图逐字读取）：
  输入: N=100, V[{SR_n}]=1/2, T=1250, gamma3=-3, gamma4=10, 年化 SR=2.5, 250 观测/年
  论文读数:
    (a) SR0_hat ≈ 0.1132  (非年化)
    (b) DSR ≈ Z[...] = 0.9004 < 0.95
    (c) N=46  -> DSR = 0.9505
    (d) 正态收益 (gamma3=0, gamma4=3) -> N=88 后 DSR = 0.9505
本脚本用封板件 eval_smoke_v11.sr0 / psr_z 复现 (a)-(d)。
注: 论文 DSR = Z[psr_z] 即 PSR 概率本体；封板件 dsr_p = 1-PSR（互补量，审计文件已声明）。
"""
import importlib.util
import math
import sys

REPO = r"D:\fin-audit\fin_audit_all\_github_publish_20261205_114545"
spec = importlib.util.spec_from_file_location(
    "eval_smoke_v11", REPO + r"\01_SEALED_PROTOCOL\smoke\eval_smoke_v11.py")
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)

ND = smoke.ND
sr0, psr_z = smoke.sr0, smoke.psr_z

# ---- 构造 100 个年化试验 SR，样本方差(ddof=1)恰为 1/2 ----
a = math.sqrt(0.5 * 99 / 100)          # 等量 ±a 两点集 ddof=1 方差 = a^2 * 100/99 = 0.5
srs = [a if i % 2 == 0 else -a for i in range(100)]
v = float(np.var(srs, ddof=1)) if False else None
import numpy as np
v = float(np.var(srs, ddof=1))
assert abs(v - 0.5) < 1e-12, f"var={v}"

gamma = 0.5772156649015329
sr_ann = 2.5
sr_daily = 2.5 / math.sqrt(250)        # 0.15811
T = 1250

def dsr_prob(n_trials, g3, g4):
    s0_annual = sr0(srs, n_trials)             # 年化口径（试验 SR 为年化）
    s0_daily = s0_annual / math.sqrt(250)      # 论文同样把阈值除回日频
    z = psr_z(sr_daily, s0_daily, T, g3, g4)
    return ND.cdf(z), s0_daily                 # PSR = Z[psr_z]

print("=" * 62)
print("论文算例复现（V=1/2, T=1250, SR年化=2.5, gamma3=-3, gamma4=10）")
p100, s0_100 = dsr_prob(100, -3, 10)
print(f"(a) SR0(N=100) 非年化 = {s0_100:.4f}   论文: 0.1132  -> "
      f"{'MATCH' if abs(s0_100 - 0.1132) < 5e-4 else 'MISMATCH'}")
print(f"(b) DSR(N=100) = {p100:.4f}            论文: 0.9004  -> "
      f"{'MATCH' if abs(p100 - 0.9004) < 5e-4 else 'MISMATCH'}")
p46, _ = dsr_prob(46, -3, 10)
print(f"(c) DSR(N=46)  = {p46:.4f}            论文: 0.9505  -> "
      f"{'MATCH' if abs(p46 - 0.9505) < 5e-4 else 'MISMATCH'}")
p88, _ = dsr_prob(88, 0, 3)
print(f"(d) DSR(N=88, 正态 gamma3=0,gamma4=3) = {p88:.4f}  论文: 0.9505  -> "
      f"{'MATCH' if abs(p88 - 0.9505) < 5e-4 else 'MISMATCH'}")
print("=" * 62)
ok = all([
    abs(s0_100 - 0.1132) < 5e-4, abs(p100 - 0.9004) < 5e-4,
    abs(p46 - 0.9505) < 5e-4, abs(p88 - 0.9505) < 5e-4,
])
print("总结论: 封板件公式复现论文全部 4 个算例锚点 -> " + ("PASS" if ok else "FAIL"))

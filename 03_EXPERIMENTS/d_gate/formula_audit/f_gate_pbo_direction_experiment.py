# -*- coding: utf-8 -*-
"""PBO 方向性实证实验（F 门一手原文核对 · PBO 销案用）。

论文原文（Bailey-Borwein-Lopez de Prado-Zhu, backtest-prob.pdf 2015 工作稿，§3.1）：
  PBO 定义 = "The probability that the model configuration selected as optimal IS
  will underperform the median of the N model configurations OOS."
  估计量   = phi = ∫_{-∞}^{0} f(λ) dλ，λc = ln[ω̄c/(1-ω̄c)]，ω̄c = r̄c_{n*}/(N+1)。

实验设计（结论不依赖排名约定，直接测行为）：
  实验 1（真技能）：模型 A 全期均值 +0.02，B/C 纯噪声 → IS 最优即 OOS 最优
                    → 若实现方向正确，PBO 应 ≈ 0（远小于 0.5）。
  实验 2（构造性过拟合）：4 个模型，收益为块级常量：模型 i 在块 i 为 +1、其余块 -1
                    → 任一训练组合选出的 IS 最优模型，在验证块必然垫底
                    → 若实现方向正确，PBO 应 ≈ 1（远大于 0.5）。
两实验共同钉死：pbo 读数 = 「IS 最优在 OOS 跑输中位数」的比例，
即论文 φ = ∫_{-∞}^0 f(λ)dλ 的行为等价物；审计文件旧公式 #{λ≥0} 若与此矛盾即为笔误。
"""
import sys
import numpy as np

sys.path.insert(0, r"D:\fin-audit\fin_audit_all\_github_publish_20261205_114545")
from fin_audit.metrics import pbo_report

rng = np.random.default_rng(20261206)
T, N = 400, 3

# ---- 实验 1：真技能 ----
A = 0.02 + rng.normal(0, 0.01, T)          # 真技能 + 低噪
B = rng.normal(0, 0.02, T)                 # 噪声
C = rng.normal(0, 0.02, T)                 # 噪声
R1 = np.stack([A, B, C])                   # (N_models, T)

# ---- 实验 2：构造性过拟合（4 模型 × 4 块）----
blk = T2 = 400
quarter = T2 // 4
rows = []
for i in range(4):
    r = -np.ones(T2) + rng.normal(0, 0.01, T2)   # 加噪声避免 std=0 的 Sharpe 除零退化
    r[i * quarter:(i + 1) * quarter] = 1.0 + rng.normal(0, 0.01, quarter)
    rows.append(r)
R2 = np.stack(rows)

print("=" * 64)
print("实验 1：真技能（IS 最优应 OOS 仍最优 → PBO 应≈0）")
rep1 = pbo_report(R1, S=4)
print(f"  pbo(本层)={rep1.pbo:.4f}  sealed_pbo={rep1.sealed_pbo:.4f}  n_combos={rep1.n_combos}")
print(f"  logits={np.round(rep1.logits, 3).tolist()}")
print("=" * 64)
print("实验 2：构造性过拟合（IS 最优必 OOS 垫底 → PBO 应≈1）")
rep2 = pbo_report(R2, S=4)
print(f"  pbo(本层)={rep2.pbo:.4f}  sealed_pbo={rep2.sealed_pbo:.4f}  n_combos={rep2.n_combos}")
print(f"  logits={np.round(rep2.logits, 3).tolist()}")

ok1 = rep1.pbo < 0.5 and rep1.sealed_pbo < 0.5
ok2 = rep2.pbo > 0.5 and rep2.sealed_pbo > 0.5
print("=" * 64)
print(f"方向判定: 实验1 PBO≈0 -> {ok1}; 实验2 PBO≈1 -> {ok2}")
print("结论: pbo = IS 最优跑输 OOS 中位数的比例" if (ok1 and ok2)
      else "结论: 方向不符/实现方向存疑 —— 不得销案")

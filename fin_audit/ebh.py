# -*- coding: utf-8 -*-
"""ebh.py — v0.4.0 行动清单 06：纯 e-value / e-BH **决策通道**。

只做一件事：把一组**已经合法**的 e-values 映射成拒绝集。step-up 阈值严格按

    k · E_(k) / G ≥ 1/α   ⟺   E_(k) ≥ G / (α·k)

取满足的最大 k，拒绝前 k 个最大 e-values；k=0 即空拒绝集。Wang & Ramdas 的
e-BH 在**任意依赖结构**下控 FDR，前提是每个输入在零假设下确为 e-value。

## 本模块的边界（先于运行声明，不许越权）

1. **不验证 e-value 合法性**：不检查 H0 下 `E[e]≤1`，不构造财富过程，不处理
   filtration、不宣称 anytime-valid。H1 的全 H₀ 多流实验已被强证伪
   （`U=0.0017 ≪ α`），本模块**不是**那条研究线的成果。
2. **不与描述性诊断混算**：DSR / PSR / PBO 属于「描述性通道」，e-BH 属于
   「决策通道」。`separate_channels()` 在结构上强制分栏，`assert_no_fusion()`
   拦截任何把两通道加权求和 / 拼成单一 score 的企图。
3. **不是新方法**：只是把已发表规则做成可审计的确定性实现；拒绝集只依赖
   e-values 的排序，与输入顺序无关。

参考锚点（按 F 门纪律仍标待核，不因摸过链接提前销案）：
  Wang & Ramdas, "Anytime-valid FDR control with the stopped e-BH procedure",
  arXiv:2009.02824 / arXiv:2502.08539（stopped 版的 local/global filtration 条件）。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = [
    "FUSION_KEYS",
    "DualChannelReport",
    "EBHResult",
    "assert_no_fusion",
    "ebh_reject",
    "separate_channels",
]

FUSION_KEYS = ("combined", "total", "overall_score", "weighted",
               "fused", "aggregate_score", "sum", "dsr_plus_ebh")

_NOTE = ("纯决策通道：不处理 filtration、不宣称 anytime-valid、不验证 e-value 合法性；"
         "不与 DSR/PBO 描述性读数相加或混算。H1 全 H₀ 实验已强证伪，本模块不是该方法线成果。")


@dataclass(frozen=True)
class EBHResult:
    alpha: float
    G: int
    k_star: int
    threshold: float                 # G/(alpha*k_star)，k_star=0 时为 +inf
    rejected: tuple[int, ...]        # 原始输入下标，按 e 降序
    reject_mask: tuple[bool, ...]
    sorted_e: tuple[float, ...]
    channel: str = "decision"
    note: str = _NOTE

    def as_dict(self) -> dict:
        return dict(alpha=self.alpha, G=self.G, k_star=self.k_star,
                    threshold=self.threshold, rejected=list(self.rejected),
                    reject_mask=list(self.reject_mask), channel=self.channel,
                    note=self.note)


def ebh_reject(evalues, *, alpha: float = 0.05) -> EBHResult:
    """e-BH step-up 拒绝集。输入须为有限非负 e-values；不检查其统计合法性。"""
    e = np.asarray(evalues, dtype=float)
    if e.ndim != 1 or e.size == 0:
        raise ValueError("evalues 必须是一维非空数组")
    if not np.all(np.isfinite(e)):
        raise ValueError("evalues 含 NaN/Inf —— 响亮失败，不静默替换")
    if np.any(e < 0):
        raise ValueError("e-value 定义要求非负；负值不接受")
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha 必须在 (0,1)，收到 {alpha!r}")

    G = int(e.size)
    order = np.argsort(-e, kind="stable")      # 稳定排序，平局按原下标，保证确定性
    s = e[order]
    rank = np.arange(1, G + 1, dtype=float)
    crit = G / (alpha * rank)
    passed = s >= crit
    k_star = int(np.max(np.nonzero(passed)[0]) + 1) if passed.any() else 0
    threshold = float(crit[k_star - 1]) if k_star else float("inf")
    rejected = tuple(int(i) for i in order[:k_star])
    mask = [False] * G
    for i in rejected:
        mask[i] = True
    return EBHResult(alpha=alpha, G=G, k_star=k_star, threshold=threshold,
                     rejected=rejected, reject_mask=tuple(mask),
                     sorted_e=tuple(float(x) for x in s))


def assert_no_fusion(obj: dict) -> None:
    """拦截把描述性读数与决策拒绝集拼成单一 score 的字段。"""
    keys = {str(k).lower() for k in obj}
    hits = sorted(keys & {k.lower() for k in FUSION_KEYS})
    if hits:
        raise ValueError(f"两通道禁止混算，检测到融合字段: {hits}")


@dataclass(frozen=True)
class DualChannelReport:
    """物理隔离：顶层**只有**两个键，不存在第三列。"""
    descriptive: dict          # DSR/PSR/PBO 等描述性读数
    decision: dict             # e-BH 拒绝集
    note: str = ("描述性通道与决策通道物理隔离：前者陈述证据强度，后者给出拒绝集；"
                 "两者不可相加、不可互相替代、不可拼成单一评分。")

    def keys(self) -> tuple[str, ...]:
        return ("descriptive", "decision")


def separate_channels(descriptive: dict, decision: EBHResult | dict) -> DualChannelReport:
    if not isinstance(descriptive, dict):
        raise TypeError("descriptive 必须是 dict")
    d = decision.as_dict() if isinstance(decision, EBHResult) else dict(decision)
    overlap = set(descriptive) & set(d)
    if overlap:
        raise ValueError(f"两通道字段名冲突（物理隔离要求不相交）: {sorted(overlap)}")
    assert_no_fusion(descriptive)
    assert_no_fusion(d)
    return DualChannelReport(descriptive=dict(descriptive), decision=d)

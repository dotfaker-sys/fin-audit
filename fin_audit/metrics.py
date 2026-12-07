# -*- coding: utf-8 -*-
"""metrics.py — v0.2.0 行动清单 03：实现口径对齐层（**不是统计方法创新**）。

硬约束
------
1. `eval_smoke_v11.py` 是双签封板件，本模块**只读导入**，一个字节不改；
   只调用其纯函数（dsr_p / sr0 / sharpe / skew_kurt / psr_z / cscv_pbo），
   绝不调用 check() / s1()..s8()（避免污染模块级 RESULTS）。
2. 本层产出的是 **实现差异声明表**（见 03_EXPERIMENTS/f_gate/implementation_alignment.md），
   不是公式正确性证据。F1–F6 逐符号对一手原文的销案仍按排期独立触发，不提前开门。
3. 与 purgedcv / arch 对齐 = 「一个实现对齐另一个实现」。数值相等只在已归因夹具上报告，
   不推广为普遍等价。

三处 F 门暴露的口径，本层的处置
--------------------------------
F-C 互补量：`smoke.dsr_p` 是 **p 值 = 1 − PSR**，`purgedcv.deflated_sharpe_ratio`
            返回 **PSR 置信度**。DSRReport 同时暴露 psr 与 dsr_p_value，禁止模糊字段名。
F-D 试验次数：n_naive / n_effective / cscv_rows **三值并列** + 可比性脚注，
            不用 effective_n_trials 单值覆盖 S1 注册双视图。
F-A 切分契约：在 splitter.py（行动清单 02）参数化，本模块不重复。
"""
from __future__ import annotations

import importlib.util
import warnings
from dataclasses import dataclass
from math import comb
from typing import Any

import numpy as np

from ._paths import artifact

__all__ = [
    "DSRReport",
    "DdofReport",
    "PBOReport",
    "SPAHansenReport",
    "SPAReport",
    "cpcv_folds",
    "ddof_declaration",
    "dsr_report",
    "n_monotonicity",
    "pbo_report",
    "psr_moment_sensitivity",
    "smoke",
    "spa_hansen_report",
    "spa_report",
]

# ---------------------------------------------------------------- 封板件只读导入
_SEALED_SMOKE = None


def smoke():
    """惰性导入 eval_smoke_v11（无顶层副作用；只暴露纯函数）。"""
    global _SEALED_SMOKE
    if _SEALED_SMOKE is None:
        p = artifact("smoke/eval_smoke_v11.py")
        spec = importlib.util.spec_from_file_location("eval_smoke_v11_sealed", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _SEALED_SMOKE = m
    return _SEALED_SMOKE


# ---------------------------------------------------------------- F-C / F-D
_COMPARABILITY = (
    "DSR(N={n_naive}) 与 CSCV({cscv_rows} 完整覆盖行) 建立在不同 trial set，"
    "两 N 并列报，可比性受限；n_effective 为 purgedcv.effective_n_trials 的 "
    "autocorr 启发式估计（输入为按运行顺序的 trial Sharpe 序列，废弃条目无 returns 故不进序列），"
    "仅作诊断，不覆盖注册口径。高估 N 使 SR₀ 抬高 → DSR 更保守（功效损失）；"
    "低估 N 才使 DSR 偏乐观。"
)


@dataclass(frozen=True)
class DSRReport:
    psr: float                       # 置信度：对齐 purgedcv
    dsr_p_value: float               # p 值：对齐封板件 smoke.dsr_p
    sr0: float
    observed_sr: float
    n_naive: int
    n_effective: int | None
    cscv_rows: int
    n_used_for_dsr: int
    comparability_note: str
    ddof_sharpe: int = 1
    ddof_moments: int = 0
    ddof_note: str = (
        "封板件 sharpe 用 np.std(ddof=1)；skew_kurt 用 (m**k).mean() 即总体矩(ddof=0)。"
        "二者自由度不一致，本层显式标明，不静默统一（统一会改动封板读数）。"
    )
    source: str = "eval_smoke_v11.dsr_p / sr0 / sharpe（只读导入，字节未改）"

    def __post_init__(self):
        assert abs(self.psr + self.dsr_p_value - 1.0) < 1e-12, "互补量契约被破坏"
        assert 0.0 <= self.psr <= 1.0 and 0.0 <= self.dsr_p_value <= 1.0


def _effective_n(srs: np.ndarray) -> int | None:
    try:
        import purgedcv
        return int(purgedcv.effective_n_trials(np.asarray(srs, dtype=float)))
    except (ImportError, AttributeError, ValueError):
        return None                       # 显式降级，不编数


def dsr_report(returns_matrix, *, n_naive: int, cscv_rows: int,
               n_for_dsr: int | None = None) -> DSRReport:
    """同一批 returns 上同时给出双字段 + 三值并列。"""
    s = smoke()
    R = np.asarray(returns_matrix, dtype=float)
    srs = [s.sharpe(R[j]) for j in range(R.shape[0])]
    N = int(n_for_dsr if n_for_dsr is not None else n_naive)
    assert N >= 1

    p_value = float(s.dsr_p(R, N=N))      # 封板件 = 1 − PSR
    psr = 1.0 - p_value
    sr0_val = float(s.sr0(srs, N))
    best = int(np.argmax(srs))

    return DSRReport(
        psr=psr, dsr_p_value=p_value, sr0=sr0_val, observed_sr=float(srs[best]),
        n_naive=int(n_naive), n_effective=_effective_n(srs), cscv_rows=int(cscv_rows),
        n_used_for_dsr=N,
        comparability_note=_COMPARABILITY.format(n_naive=n_naive, cscv_rows=cscv_rows),
    )


# ---------------------------------------------------------------- ddof 口径
@dataclass(frozen=True)
class DdofReport:
    sharpe_ddof: int
    moment_ddof: int
    var_sharpe_ddof: int
    consistent: bool
    note: str


def ddof_declaration() -> DdofReport:
    """显式标明封板件的自由度口径，并给出「不一致」判定（不静默统一）。"""
    return DdofReport(
        sharpe_ddof=1, moment_ddof=0, var_sharpe_ddof=1, consistent=False,
        note=("eval_smoke_v11.sharpe → np.std(ddof=1); "
              "skew_kurt → (m**2).mean() / (m**4).mean() 为总体矩(ddof=0); "
              "sr0 → np.var(ddof=1)。矩项与 Sharpe 自由度不一致，"
              "F1/F2 逐符号销案时须对一手原文确认；本层只声明不静默统一，不改写封板读数。"),
    )


def psr_moment_sensitivity(x, sr_star: float = 0.0) -> dict:
    """灵敏度诊断：把矩改成 ddof=1 口径后 psr_z 变化多少。**不替换**封板件读数。"""
    s = smoke()
    a = np.asarray(x, dtype=float)
    sr = s.sharpe(a)
    n = len(a)
    g3_0, g4_0 = s.skew_kurt(a)                     # ddof=0（封板口径）
    m = a - a.mean()
    m2 = (m ** 2).mean()
    sd = a.std(ddof=1)
    g3_1 = (m ** 3).mean() / sd ** 3
    g4_1 = (m ** 4).mean() / sd ** 4
    z0 = s.psr_z(sr, sr_star, n, g3_0, g4_0)
    z1 = s.psr_z(sr, sr_star, n, g3_1, g4_1)
    return dict(ddof=0, ddof1=1, g3=(g3_0, g3_1), g4=(g4_0, g4_1),
                psr_z_ddof0=z0, psr_z_ddof1=z1, delta=z1 - z0,
                note="仅灵敏度诊断；不替换封板读数，不据此宣称公式正确")


# ---------------------------------------------------------------- SPA 三口径
@dataclass(frozen=True)
class SPAReport:
    lower: float
    consistent: float
    upper: float
    n_models_tested: int
    benchmark_excluded: bool
    bootstrap: str
    reps: int
    studentize: bool
    sign_note: str = (
        "arch.bootstrap.SPA 输入为 losses（越小越好）；本层取 -returns.T 完成符号转换；"
        "基准列从 models 中剔除，避免零方差差分产生不可靠 studentize 警告。"
    )


def spa_report(returns_matrix, *, benchmark_index: int = 0, reps: int = 200,
               bootstrap: str = "stationary", studentize: bool = True,
               seed: Any = None) -> SPAReport:
    """封装 arch.bootstrap.SPA，完整暴露 lower / consistent / upper 三档。"""
    from arch.bootstrap import SPA
    R = np.asarray(returns_matrix, dtype=float)
    assert R.ndim == 2 and R.shape[0] >= 2 and R.shape[1] >= 3, "需要 >=2 模型 × >=3 期"
    losses = -R.T                                   # T × J, loss = -return
    bench = losses[:, benchmark_index]
    models = np.delete(losses, benchmark_index, axis=1)
    if seed is None:
        seed = np.random.default_rng([20261204, reps, benchmark_index])
    spa = SPA(bench, models, reps=reps, bootstrap=bootstrap,
              studentize=studentize, seed=seed)
    spa.compute()
    p = spa.pvalues
    return SPAReport(lower=float(p["lower"]), consistent=float(p["consistent"]),
                     upper=float(p["upper"]), n_models_tested=int(models.shape[1]),
                     benchmark_excluded=True, bootstrap=bootstrap,
                     reps=int(reps), studentize=bool(studentize))


# ---------------------------------------------------------------- CSCV / PBO
@dataclass(frozen=True)
class PBOReport:
    pbo: float
    logits: tuple[float, ...]
    n_combos: int
    slope: float
    S: int
    T: int
    remainder: int
    discarded_bars: int
    truncation_warning: str | None
    sealed_pbo: float                     # 封板件同夹具读数，并列报不替换


def pbo_report(returns_matrix, *, S: int = 4) -> PBOReport:
    """封装 purgedcv.probability_of_backtest_overfitting；T % S != 0 时显式告警。

    封板件 cscv_pbo 用 b=T//S 后取 R[:, :S*b]，会静默丢弃末尾 T%S 个 bar。
    本层把该截断显式化，并把封板件读数并列保留（不替换）。
    """
    import purgedcv
    s = smoke()
    R = np.asarray(returns_matrix, dtype=float)
    T = int(R.shape[1])
    rem = T % S
    warn = None
    if rem:
        warn = (f"T={T} 不能被 S={S} 整除：封板件 cscv_pbo 取 b=T//S={T // S} 并截断 "
                f"R[:, :S*b]，静默丢弃末尾 {rem} 个 bar；purgedcv CSCV 按 n_splits={S} "
                f"分块的余数处理需另行核对。本层并列报告两实现读数，不静默吞掉截断。")
        warnings.warn(warn, RuntimeWarning, stacklevel=2)
    res = purgedcv.probability_of_backtest_overfitting(R, n_splits=S)
    sealed = float(s.cscv_pbo(R, S)[0])
    return PBOReport(
        pbo=float(res.pbo), logits=tuple(float(x) for x in res.logits),
        n_combos=int(res.n_combos), slope=float(res.slope), S=int(S), T=T,
        remainder=rem, discarded_bars=rem, truncation_warning=warn,
        sealed_pbo=sealed,
    )


# ---------------------------------------------------------------- CPCV
def cpcv_folds(prediction_times, evaluation_times, *, n_splits: int,
               n_test_groups: int, embargo_observations: int | None = None) -> list:
    """封装 purgedcv.CombinatorialPurgedCV；折数必须等于 comb(n_splits, n_test_groups)。"""
    import purgedcv
    P = np.asarray(prediction_times)
    E = np.asarray(evaluation_times)
    assert len(P) == len(E), "prediction_times / evaluation_times 长度不等"
    kw = {}
    if embargo_observations is not None:
        kw["embargo_observations"] = embargo_observations
    cv = purgedcv.CombinatorialPurgedCV(
        n_splits=n_splits, n_test_groups=n_test_groups,
        prediction_times=P, evaluation_times=E, **kw)
    folds = list(cv.split(np.arange(len(P))))
    expected = comb(n_splits, n_test_groups)
    assert len(folds) == expected, f"CPCV 折数 {len(folds)} != comb({n_splits},{n_test_groups})={expected}"
    return folds


# ---------------------------------------------------------------- N 单调性（F2 方向）
def n_monotonicity(sr_list, Ns=(1, 2, 5, 10, 20, 50)) -> dict:
    """机器验证：N↑ → SR₀↑ → PSR(SR₀)↓ → DSR 更保守；高估 N 不是偏乐观。"""
    s = smoke()
    srs = [float(x) for x in sr_list]
    sr0s = [float(s.sr0(srs, N)) for N in Ns]
    # N>1 段必须单调不减
    tail = sr0s[1:]
    nondec = all(b >= a - 1e-12 for a, b in zip(tail, tail[1:]))
    return dict(Ns=list(Ns), sr0=sr0s, sr0_nondecreasing_for_N_gt1=bool(nondec),
                N1_is_zero=bool(sr0s[0] == 0.0),
                note=("SR₀ 随 N 单调不减；SR₀ 抬高使 PSR(SR₀) 下降，"
                      "故高估 N 使 DSR 更保守（功效损失），低估 N 才偏乐观。"))


# ---------------------------------------------------------------- Hansen (2005) studentized SPA
@dataclass(frozen=True)
class SPAHansenReport:
    """Hansen (2005) 严格 studentized SPA 三档 p-value。

    lower   : μ̂^l = min(d̄,0) 档 —— liberal（原文 Corollary 2 讨论：渐近小于正确 p）
    consistent: μ̂^c = d̄·1{√T d̄_k/ω̂_k ≤ −√(2 ln ln T)} 档 —— 相合
    upper   : μ̂^u = 0（LFC）档 —— conservative
    """
    lower: float
    consistent: float
    upper: float
    n_models: int
    t_periods: int
    reps: int
    block: int
    studentized: bool
    note: str


def _stationary_idx_hansen(T: int, B: int, ell: int, rng: np.random.Generator) -> np.ndarray:
    """Politis–Romano (1994) stationary bootstrap 索引（几何块长，均值 ell）。

    自带实现、不导入封板件（metrics 只读导入白名单不含 stat_boot_idx）；
    算法与封板 stat_boot_idx 同式（p=1/ell，新块几何到达，环形回绕）。
    """
    if ell <= 1:
        return rng.integers(0, T, size=(B, T))
    p = 1.0 / ell
    newb = rng.random((B, T)) < p
    newb[:, 0] = True
    starts = rng.integers(0, T, size=(B, T))
    idx = np.empty((B, T), dtype=np.int64)
    st = starts[:, 0].copy()
    run = np.zeros(B, dtype=np.int64)
    for t in range(T):
        nb = newb[:, t]
        st = np.where(nb, starts[:, t], st)
        run = np.where(nb, 0, run + 1)
        idx[:, t] = (st + run) % T
    return idx


def _omega2_stationary(d: np.ndarray, block: int) -> np.ndarray:
    """ω̂²_k = var(√T·d̄_k) 的 stationary bootstrap 隐含核估计。

    与 arch 7.2.0 `SPA._compute_variance` 非 nested 分支同式：
    kappa 加权自协方差，p = 1/block。原文只要求 ω̂²_k 为相合估计（§2.1），
    具体估计量属实现自由度，此处选择对自相关稳健的核版本。
    """
    T = d.shape[0]
    dm = d - d.mean(axis=0)
    p = 1.0 / block
    v = np.sum(dm**2, axis=0) / T
    for i in range(1, T):
        kappa = (1.0 - i / T) * (1 - p) ** i + (i / T) * (1 - p) ** (T - i)
        v = v + 2 * kappa * np.sum(dm[: T - i, :] * dm[i:, :], axis=0) / T
    return v


def spa_hansen_report(returns_matrix, *, benchmark_index: int = 0,
                      reps: int = 400, block: int = 20,
                      seed: Any = None) -> SPAHansenReport:
    """Hansen (2005, JBES 23(4)) 严格 studentized SPA（三档重中心化）。

    与 `spa_report`（arch 7.2.0 封装）的统计量层差异（见
    03_EXPERIMENTS/f_gate/F_GATE_SYMBOL_DIFF_v1.md A6a）：
    arch 统计量为裸 `max_k d̄_k`（无 studentization）＝"Hansen 重中心化版
    White RC"；本实现按原文
        T^SPA_n = max[ max_k √T·d̄_k/ω̂_k , 0 ]，
    ω̂²_k 用 stationary bootstrap 隐含核（kappa 加权自协方差）。
    三档模拟统计量均为 √T·(mean*_k − d̄_k + μ̂^i_k)/ω̂_k
    （demeaned bootstrap + μ̂^i，与原文 F^l ≤ F^c ≤ F^u 构造同构）：
      μ̂^l = min(d̄, 0)；μ̂^c = d̄·1{√T d̄_k/ω̂_k ≤ −√(2 ln ln T)}；μ̂^u = 0。
    p 档方向：lower ≤ consistent ≤ upper（lower liberal，upper 保守）。
    μ̂^l 档与封板 `rc_spa_p(stat="spa")` 同构（重中心化逐符号一致；
    ω̂ 估计不同：封板为 iid 近似 std(d)，本实现为核加权版）。
    """
    R = np.asarray(returns_matrix, dtype=float)
    assert R.ndim == 2 and R.shape[0] >= 8 and R.shape[1] >= 3, "需要 T>=8 期 × >=3 模型"
    T = R.shape[0]
    bench = R[:, benchmark_index]
    d = np.delete(R, benchmark_index, axis=1) - bench[:, None]   # T×K，正 = 模型更好
    K = d.shape[1]
    dbar = d.mean(axis=0)
    om = np.sqrt(np.maximum(_omega2_stationary(d, block), 1e-12))
    stud = np.sqrt(T) * dbar / om                                 # √T·d̄_k/ω̂_k
    V = float(max(stud.max(), 0.0))
    mu_l = np.minimum(dbar, 0.0)
    thresh = -np.sqrt(2.0 * np.log(np.log(T))) if T >= 3 else -np.inf
    mu_c = np.where(stud <= thresh, dbar, 0.0)
    mu_u = np.zeros_like(dbar)
    if seed is None:
        seed = np.random.default_rng([20261205, reps, block, benchmark_index])
    rng = seed if isinstance(seed, np.random.Generator) else np.random.default_rng(seed)
    Dc = d - dbar
    idx = _stationary_idx_hansen(T, reps, block, rng)
    dmean = Dc[idx].mean(axis=1)                                  # (B, K) demeaned bootstrap 均值
    pvals = {}
    for name, mu in (("lower", mu_l), ("consistent", mu_c), ("upper", mu_u)):
        stat = np.maximum(np.sqrt(T) * (dmean + mu[None, :]) / om[None, :], 0.0).max(axis=1)
        pvals[name] = float((stat >= V).mean())
    return SPAHansenReport(
        lower=pvals["lower"], consistent=pvals["consistent"], upper=pvals["upper"],
        n_models=K, t_periods=T, reps=int(reps), block=int(block), studentized=True,
        note=("统计量 = Hansen T^SPA（studentized）；arch 7.2.0 spa_report 为无 "
              "studentization 的重中心化 RC（A6a 已对拍）；ω̂² 为 stationary bootstrap "
              "隐含核估计；μ̂^l 档与封板 rc_spa_p(stat='spa') 同构。三档为原文 "
              "F^l≤F^c≤F^u 的 bootstrap 实现，不改封板件、不冒充销案。"))

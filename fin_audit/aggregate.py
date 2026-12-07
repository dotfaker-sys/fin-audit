# -*- coding: utf-8 -*-
"""aggregate.py — v0.4.0 行动清单 06：多种子 / 多任务聚合（封装 `rliable` 1.2.0）。

输入契约：`score_dict = {algo_name: np.ndarray(num_runs, num_tasks)}`。
输出：IQM 点估计 + 分层 Bootstrap 置信区间 + Performance Profile（点估计与 CI）。

## 种子化（一条实证发现，不是照抄文档）

机器实测两条，都不是靠读文档猜的：

1. `get_interval_estimates(..., random_state=RandomState(seed))` 的 **point** 确定，
   但 **CI** 仍受全局 RNG 影响（同 seed 连续两次 ci 不同）；
2. `create_performance_profile(...)` 不暴露 `random_state`，连续两次调用 CI 不同。

因此本模块在调用块最前、以及 profile 调用前各钉一次 `np.random.seed(seed)` +
`random.seed(seed)`，让两个调用各自从确定状态出发；
`tests/test_aggregate_ebh.py` 对「同种子逐位一致 / 不同种子确有差异」做断言。
这是「一切 RNG 种子化」纪律在这个依赖上的具体落地，不是一句口号。

`AGGREGATE_SEED` 属工件内预注册期望（双轨中的期望轨）：改动走对拍协议，
不散落在调用点；运行期读数由程序写入报告，不手抄。

## 边界（先于运行声明）

* **不处理单条曲线内部时序自相关**。rliable 的分层 Bootstrap 在
  `(num_runs × num_tasks)` 层面重采样；单条收益曲线被 `curve_to_scalar()` 压成
  一个标量后，曲线内部的时间顺序对聚合层**不可见**。
  `tests/test_aggregate_ebh.py` 用两条自相关结构截然不同、终端值相同的曲线
  构造性证明这一点 —— 边界是机器演示，不是文字声明。
* 不把 IQM / CI 解释为金融显著性：跨 seed 聚合裁的是内部一致性，
  公式对不对原文归 F 门，数据对不对现实归 D 门。
* 不接交易 API、不训练模型、不产生买卖信号。
"""
from __future__ import annotations

import random
import warnings
from dataclasses import dataclass, field

import numpy as np
from rliable import library as rlib
from rliable import metrics as rmet

__all__ = [
    "AGGREGATE_SEED",
    "DEFAULT_TAU",
    "AggregateReport",
    "aggregate_scores",
    "curve_to_scalar",
]

AGGREGATE_SEED = 20261204
DEFAULT_REPS = 2000
DEFAULT_CI_SIZE = 0.95
DEFAULT_TAU = tuple(float(x) for x in np.linspace(0.0, 1.0, 21))


def curve_to_scalar(curve, *, how: str = "terminal") -> float:
    """把单条时序收益曲线压成聚合层可见的一个标量。

    这一步就是边界本身：压缩之后，曲线内部的自相关结构不再进入 rliable 的
    `(runs × tasks)` 矩阵。保留 `how='mean'` 仅为诊断，不改变该性质。
    """
    x = np.asarray(curve, dtype=float)
    if x.ndim != 1 or x.size == 0:
        raise ValueError("curve 必须是一维非空数组")
    if how == "terminal":
        return float(x[-1])
    if how == "mean":
        return float(x.mean())
    raise ValueError(f"未知 how: {how!r}")


@dataclass(frozen=True)
class AggregateReport:
    point: dict[str, float]
    ci_low: dict[str, float]
    ci_high: dict[str, float]
    profile_tau: tuple[float, ...]
    profile_point: dict[str, tuple[float, ...]]
    profile_ci_low: dict[str, tuple[float, ...]]
    profile_ci_high: dict[str, tuple[float, ...]]
    num_runs: int
    num_tasks: int
    reps: int
    ci_size: float
    seed: int
    method: str
    rng_policy: str
    warnings_: tuple[str, ...] = field(default_factory=tuple)
    note: str = (
        "跨种子/跨任务聚合，不处理单条曲线内部时序自相关；"
        "IQM/分层 Bootstrap CI/Performance Profile 由 rliable 1.2.0 产出，"
        "只作内部一致性证据，不作公式保真度或真实金融有效性证据。"
    )

    def as_dict(self) -> dict:
        return dict(point=self.point, ci_low=self.ci_low, ci_high=self.ci_high,
                    num_runs=self.num_runs, num_tasks=self.num_tasks,
                    reps=self.reps, ci_size=self.ci_size, seed=self.seed,
                    rng_policy=self.rng_policy, warnings=list(self.warnings_),
                    note=self.note)


def _validate(score_dict: dict) -> tuple[int, int]:
    if not isinstance(score_dict, dict) or not score_dict:
        raise ValueError("score_dict 必须是非空 dict")
    shapes = {}
    for k, v in score_dict.items():
        a = np.asarray(v, dtype=float)
        if a.ndim != 2:
            raise ValueError(f"{k!r}: rliable 要求 2D (num_runs, num_tasks)，收到 shape {a.shape}")
        if not np.all(np.isfinite(a)):
            raise ValueError(f"{k!r}: 含 NaN/Inf，响亮失败")
        shapes[str(k)] = a.shape
    n_tasks = {s[1] for s in shapes.values()}
    if len(n_tasks) != 1:
        raise ValueError(f"各算法 task 数必须一致: {shapes}")
    n_runs = {s[0] for s in shapes.values()}
    if n_runs == {0}:
        raise ValueError("num_runs=0")
    return int(next(iter(n_runs))), int(next(iter(n_tasks)))


def aggregate_scores(score_dict: dict, *, reps: int = DEFAULT_REPS,
                     ci_size: float = DEFAULT_CI_SIZE,
                     seed: int = AGGREGATE_SEED,
                     tau: tuple[float, ...] = DEFAULT_TAU,
                     method: str = "percentile") -> AggregateReport:
    sd = {k: np.asarray(v, dtype=float) for k, v in score_dict.items()}
    n_runs, n_tasks = _validate(sd)
    if not (0.0 < ci_size < 1.0):
        raise ValueError(f"ci_size 必须在 (0,1): {ci_size!r}")
    if reps < 100:
        raise ValueError(f"reps 过小 ({reps})，分层 Bootstrap 区间不可信")

    collected: list[str] = []
    tau_arr = np.asarray(tau, dtype=float)
    # v1.1.0 A5（外部审查 P0 核实属实）：RNG 状态隔离——保存调用者全局状态，
    # 块内钉种子保证确定性（机器实测 rliable CI 依赖全局 RNG），finally 恢复，
    # 不再污染调用者的随机状态。
    _np_state = np.random.get_state()
    _py_state = random.getstate()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always", FutureWarning)
        try:
            # 机器实测（审计层第 2 次）：即使显式传了 random_state=RandomState(seed)，
            # get_interval_estimates 的 **CI** 仍受全局 RNG 影响（point 确定、ci 不确定）。
            # 故整块最前先钉全局种子，profile 调用前再钉一次，让两个调用各自从确定状态出发。
            np.random.seed(seed)
            random.seed(seed)
            # rliable 内部经 arch.bootstrap 传 RandomState，arch 9.0.0 会发弃用警告。
            # 局部隔离，不静默吞：读出的警告文本进入 report.warnings_ 存档。
            fn = lambda x: np.array([rmet.aggregate_iqm(x)])
            point, ci = rlib.get_interval_estimates(
                sd, fn, method=method, reps=reps,
                confidence_interval_size=ci_size,
                random_state=np.random.RandomState(seed))

            # create_performance_profile 不暴露 random_state → 显式全局种子，机器验过确定性
            np.random.seed(seed)
            random.seed(seed)
            pp, pc = rlib.create_performance_profile(
                sd, tau_list=tau_arr, reps=reps, method=method,
                confidence_interval_size=ci_size)
        finally:
            np.random.set_state(_np_state)
            random.setstate(_py_state)

    for x in w:
        msg = f"{x.category.__name__}: {x.message}"
        if msg not in collected:
            collected.append(msg)

    pt = {k: float(np.asarray(v).reshape(-1)[0]) for k, v in point.items()}
    lo, hi = {}, {}
    for k, v in ci.items():
        a = np.asarray(v)
        lo[k] = float(a[0].reshape(-1)[0])
        hi[k] = float(a[1].reshape(-1)[0])
        assert lo[k] <= pt[k] <= hi[k], f"{k}: 点估计不在 CI 内（rliable 返回结构已变）"

    prof_pt = {k: tuple(float(x) for x in np.asarray(v).reshape(-1)) for k, v in pp.items()}
    pl, ph = {}, {}
    for k, v in pc.items():
        a = np.asarray(v)
        pl[k] = tuple(float(x) for x in a[0].reshape(-1))
        ph[k] = tuple(float(x) for x in a[1].reshape(-1))

    return AggregateReport(
        point=pt, ci_low=lo, ci_high=hi,
        profile_tau=tuple(float(x) for x in tau_arr),
        profile_point=prof_pt, profile_ci_low=pl, profile_ci_high=ph,
        num_runs=n_runs, num_tasks=n_tasks, reps=reps, ci_size=ci_size,
        seed=seed, method=method,
        rng_policy=("v1.1.0 A5: 调用块最前 + profile 前各钉一次 "
                    "np.random.seed(seed)/random.seed(seed) 并显式传 RandomState(seed)；"
                    "块结束在 finally 中恢复调用者全局 RNG 状态（不再污染外部）"),
        warnings_=tuple(collected))

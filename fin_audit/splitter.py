# -*- coding: utf-8 -*-
"""splitter.py — v0.2.0 行动清单 02（只读适配层，不改封板件）。

对封板件 d4_crosscheck.purge_audit 的 **closed / max_eval_time 默认口径** 做逐元素等价的
O(T log T) 快路径，并把 F 门 F-A 暴露的两处契约差异参数化：

  interval        : 'closed'(d4 默认, <=) | 'half_open'(purgedcv 风格, <)
  embargo_anchor  : 'max_eval_time'(d4 默认, last_idx) | 'test_fold_end'(purgedcv 风格, t1-1)

复杂度: 每个 i 一次 np.searchsorted(O(log T)) + O(T) 前缀最大值 ⇒ O(T log T)。
        可选 return_pairs=True 用广播精确生成 pairs（O(T·|test|)，标注为兼容模式，非快路径）。

非交易日: d4 用 list(pred).index(x)，值不在 pred 中直接 ValueError。
        本层默认 nonaligned='error' 保持等价；另提供 ffill/bfill/nearest 显式对齐策略，
        绝不静默吞掉不匹配。
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Any
from collections.abc import Sequence

__all__ = ["DEFAULT_COVERAGE_MIN", "SplitConfig", "index_of_eval_times", "purge_split"]

DEFAULT_COVERAGE_MIN = 0.5  # 预注册阈值: 改动走对拍协议, 不散落在实现里


@dataclass(frozen=True)
class SplitConfig:
    interval: str = "closed"
    embargo_anchor: str = "max_eval_time"
    nonaligned: str = "error"
    coverage_min: float = DEFAULT_COVERAGE_MIN


def _keys(a: Sequence[Any]) -> np.ndarray:
    """把 pandas Timestamp / datetime / datetime64 / 数值时间轴统一成可比较的一维数值数组。"""
    arr = np.asarray(a)
    if arr.dtype.kind in "Mm":
        return arr.astype("datetime64[ns]").astype("int64")
    if arr.dtype.kind == "O":
        return np.asarray(pd.to_datetime(arr).astype("int64"), dtype="int64")
    return arr.astype("float64")


def _key_scalar(v: Any) -> float | int:
    a = _keys([v])
    return a[0]


def _index_of(P: np.ndarray, v: Any, policy: str, what: str) -> int:
    """searchsorted 定位; 精确落点校验; 失配按预注册策略显式处理, 不静默。"""
    kv = _key_scalar(v)
    k = int(np.searchsorted(P, kv, side="left"))
    if k < len(P) and P[k] == kv:
        return k
    if policy == "error":
        raise ValueError(
            f"{what}: 值 {v!r} 未精确落在 pred 轴上 (searchsorted -> {k})。"
            f"d4 的 list(pred).index() 在此同样会 ValueError; "
            f"如需对齐请显式传 nonaligned='ffill'|'bfill'|'nearest'。"
        )
    if policy == "ffill":
        if k == 0:
            raise ValueError(f"{what}: ffill 越界(值早于 pred 起点)")
        return k - 1
    if policy == "bfill":
        if k >= len(P):
            raise ValueError(f"{what}: bfill 越界(值晚于 pred 终点)")
        return k
    if policy == "nearest":
        cand = [x for x in (k - 1, k) if 0 <= x < len(P)]
        if not cand:
            raise ValueError(f"{what}: nearest 无候选")
        return min(cand, key=lambda x: abs(P[x] - kv))
    raise ValueError(f"未知 nonaligned 策略: {policy!r}")


def index_of_eval_times(pred, evl, cfg: SplitConfig | None = None) -> list[int]:
    """等价于封板件 run_checks 的 r = [list(pred).index(x) for x in evl]，但用 searchsorted。"""
    cfg = cfg or SplitConfig()
    P = _keys(pred)
    return [_index_of(P, x, cfg.nonaligned, f"index_of_eval_times[{i}]")
            for i, x in enumerate(evl)]


def purge_split(pred, evl, t0: int, t1: int, e: int, *,
                drop_embargo: bool = True,
                interval: str | None = None,
                embargo_anchor: str | None = None,
                nonaligned: str | None = None,
                return_pairs: bool = False,
                cfg: SplitConfig | None = None) -> dict:
    """返回与 d4_crosscheck.purge_audit 同结构 dict（默认口径逐元素等价）。"""
    cfg = cfg or SplitConfig()
    interval = interval or cfg.interval
    embargo_anchor = embargo_anchor or cfg.embargo_anchor
    nonaligned = nonaligned or cfg.nonaligned
    if interval not in ("closed", "half_open"):
        raise ValueError(f"未知 interval: {interval!r}")
    if embargo_anchor not in ("max_eval_time", "test_fold_end"):
        raise ValueError(f"未知 embargo_anchor: {embargo_anchor!r}")

    P, E = _keys(pred), _keys(evl)
    T = len(P)
    if len(E) != T:
        raise ValueError(f"pred/evl 长度不等: {T} vs {len(E)}")
    if not all(isinstance(x, (int, np.integer)) for x in (t0, t1, e)):
        raise ValueError(f"t0/t1/e 必须为整数: t0={t0!r}, t1={t1!r}, e={e!r}")
    if e < 0:
        raise ValueError(f"embargo 长度 e 必须 >= 0: e={e}")
    if T == 0:
        raise ValueError("pred/evl 为空")
    if not (0 <= t0 < t1 <= T):
        raise ValueError(f"test 区间非法: t0={t0}, t1={t1}, T={T}")
    _Pa = np.asarray(P, dtype=float)
    _Ea = np.asarray(E, dtype=float)
    # datetime 轴经 _keys 映射为 int64，NaT 变 iNaT（极小但有限），isfinite 抓不到；
    # 对整型轴额外检测 iNaT 哨兵值。
    _iNaT = np.iinfo(np.int64).min
    _nat = ((P.dtype == np.int64) and bool((P == _iNaT).any())) or \
           ((E.dtype == np.int64) and bool((E == _iNaT).any()))
    if _nat or not np.all(np.isfinite(_Pa)) or not np.all(np.isfinite(_Ea)):
        raise ValueError("pred/evl 含 NaN/Inf/NaT（时间轴必须为有限值）")
    if np.any(np.diff(P) <= 0):
        raise ValueError("pred 必须严格递增(business_day 轴); 快路径依赖有序性")

    test = list(range(t0, t1))
    naive = [i for i in range(T) if not t0 <= i < t1]
    ia = np.asarray(naive, dtype=np.int64)
    Pi, Ei = P[ia], E[ia]

    # 条件 pj <= ei (closed) / pj < ei (half_open): pred 严格递增 ⇒ j 的上界用一次 searchsorted
    side = "right" if interval == "closed" else "left"
    U = np.searchsorted(P, Ei, side=side) - 1
    J = np.minimum(U, t1 - 1)
    has = J >= t0

    # 条件 pi <= ej (closed) / pi < ej (half_open): 前缀最大 evl, O(T), 不要求 evl 单调
    pm = np.maximum.accumulate(E[t0:t1])           # pm[k] = max E[t0..t0+k]
    overlap = np.zeros(len(ia), dtype=bool)
    if has.any():
        pv = pm[J[has] - t0]
        overlap[has] = (pv >= Pi[has]) if interval == "closed" else (pv > Pi[has])

    kf0 = [int(i) for i, ov in zip(ia, overlap) if not ov]
    obs = sorted(int(i) for i, ov in zip(ia, overlap) if ov)
    assert len(naive) - len(kf0) == len(obs)

    # pairs: 兼容模式, 广播精确生成 (O(T·|test|), 非快路径; 默认关闭)
    pairs: list[tuple[int, int]] = []
    if return_pairs:
        Pj, Ej = P[t0:t1][None, :], E[t0:t1][None, :]
        M = ((Pi[:, None] <= Ej) & (Pj <= Ei[:, None])) if interval == "closed" \
            else ((Pi[:, None] < Ej) & (Pj < Ei[:, None]))
        rr, cc = np.nonzero(M)
        pairs = [(int(ia[r]), int(t0 + c)) for r, c in zip(rr, cc)]
        assert sorted({i for i, _ in pairs}) == obs, "pairs 与前缀快路径不一致"

    # 锚: d4 = max(evl[test]) 在 pred 中的位置; purgedcv 风格 = test 段末端
    last_idx = _index_of(P, max(evl[t0:t1]), nonaligned, "last_idx")
    anchor = last_idx if embargo_anchor == "max_eval_time" else (t1 - 1)
    if drop_embargo:
        kfE = [i for i in kf0 if not (anchor < i <= anchor + e)]
    else:
        kfE = list(kf0)

    return dict(T=T, test=test, naive=naive, pairs=pairs, obs=obs,
                bo=sum(i < t0 for i in obs), ao=sum(i >= t0 for i in obs),
                kf0=kf0, kfE=kfE, emb=len(kf0) - len(kfE), last_idx=last_idx,
                anchor=anchor, interval=interval, embargo_anchor=embargo_anchor,
                kf0_set=set(kf0), kfE_set=set(kfE))

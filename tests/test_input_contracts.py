# -*- coding: utf-8 -*-
"""v1.1.0 A 阶段边界测试（外部审查 P0 项）：输入契约、panel strict、RNG 隔离。

覆盖：
- splitter：负 embargo / 非整数下标 / NaN 时间 / 空轴 全部阻断；e=0 合法
- panel strict：重复 bar_index / NaN 收益 / 未声明资产 阻断；非 strict 只 Notice
- aggregate：调用前后调用者全局 RNG 状态逐位一致（不污染外部）
"""
import numpy as np
import pandas as pd
import pytest

from fin_audit.splitter import purge_split


def _axes(seed=1, T=60):
    rng = np.random.default_rng([20261204, seed])
    dates = pd.bdate_range("2024-01-01", periods=T)
    h = rng.integers(0, 6, size=T)
    evl = [dates[min(i + int(h[i]), T - 1)] for i in range(T)]
    t0 = int(rng.integers(1, T // 2))
    t1 = int(rng.integers(t0 + 2, T - 2))
    return list(dates), evl, t0, t1


# ---------------- splitter A1 ----------------

def test_splitter_rejects_negative_embargo():
    pred, evl, t0, t1 = _axes()
    with pytest.raises(ValueError, match="embargo"):
        purge_split(pred, evl, t0, t1, e=-2)


def test_splitter_accepts_zero_embargo():
    pred, evl, t0, t1 = _axes()
    out = purge_split(pred, evl, t0, t1, e=0)
    assert out["T"] == len(pred)


def test_splitter_rejects_non_integer_index():
    pred, evl, t0, t1 = _axes()
    with pytest.raises(ValueError, match="整数"):
        purge_split(pred, evl, t0, t1, e=1.5)


def test_splitter_rejects_non_integer_t0():
    pred, evl, t0, t1 = _axes()
    with pytest.raises(ValueError, match="整数"):
        purge_split(pred, evl, "0", t1, e=1)


def test_splitter_rejects_nan_pred():
    pred, evl, t0, t1 = _axes()
    pred2 = list(pred)
    pred2[3] = pd.NaT
    with pytest.raises(ValueError, match="NaN|有限"):
        purge_split(pred2, evl, t0, t1, e=1)


def test_splitter_rejects_empty_axis():
    with pytest.raises(ValueError):
        purge_split([], [], 0, 1, e=0)


# ---------------- panel A2 strict ----------------

def _mini_panel_frames(strict_violation: str):
    """构造最小 Panel 输入；strict_violation 指定注入哪类违例。"""
    cal = pd.bdate_range("2024-01-01", periods=10)
    meta = pd.DataFrame([{
        "asset_id": "A1", "listed_date": "2024-01-01",
        "delisted_date": "", "is_delisted": 0, "expected_bars": 10,
    }])
    rows = [{"asset_id": "A1", "pred_time": d, "eval_time": d,
             "ret": 0.01 * (i % 3), "bar_index": i}
            for i, d in enumerate(cal)]
    if strict_violation == "dup_bar":
        rows[3]["bar_index"] = rows[2]["bar_index"]
    if strict_violation == "nan_ret":
        rows[4]["ret"] = float("nan")
    if strict_violation == "dup_pred":
        rows[5]["pred_time"] = rows[4]["pred_time"]
    ret = pd.DataFrame(rows)
    if strict_violation == "undeclared":
        ret = pd.concat([ret, pd.DataFrame([{
            "asset_id": "GHOST", "pred_time": cal[0], "eval_time": cal[0],
            "ret": 0.0, "bar_index": 0}])], ignore_index=True)
    return cal, meta, ret


def test_panel_strict_rejects_duplicate_bars():
    from fin_audit.panel import Panel
    cal, meta, ret = _mini_panel_frames("dup_bar")
    with pytest.raises(ValueError, match="bar_index 重复"):
        Panel(cal, meta, ret, source="test", strict=True)


def test_panel_strict_rejects_nonfinite_ret():
    from fin_audit.panel import Panel
    cal, meta, ret = _mini_panel_frames("nan_ret")
    with pytest.raises(ValueError, match="NaN|Inf"):
        Panel(cal, meta, ret, source="test", strict=True)


def test_panel_strict_rejects_duplicate_pred():
    from fin_audit.panel import Panel
    cal, meta, ret = _mini_panel_frames("dup_pred")
    with pytest.raises(ValueError, match="pred_time 重复"):
        Panel(cal, meta, ret, source="test", strict=True)


def test_panel_strict_rejects_undeclared_asset():
    from fin_audit.panel import Panel
    cal, meta, ret = _mini_panel_frames("undeclared")
    with pytest.raises(ValueError, match="未声明资产"):
        Panel(cal, meta, ret, source="test", strict=True)


def test_panel_nonstrict_keeps_notices_not_raise():
    from fin_audit.panel import Panel
    cal, meta, ret = _mini_panel_frames("dup_bar")
    p = Panel(cal, meta, ret, source="test", strict=False)
    kinds = [n.kind for n in p.notices]
    assert "DUPLICATE_BARS" in kinds


# ---------------- aggregate A5 ----------------

def test_aggregate_restores_global_rng():
    """调用 aggregate_scores 前后，调用者全局 RNG 状态逐位一致（v1.1.0 A5）。"""
    from fin_audit.aggregate import aggregate_scores
    np.random.seed(42)
    random_state_before = np.random.get_state()
    scores = {f"algo_{i}": np.random.default_rng(i).normal(size=(8, 3)).tolist()
              for i in range(3)}
    rep = aggregate_scores(scores, reps=200)
    random_state_after = np.random.get_state()
    assert rep is not None
    a = random_state_before[1]
    b = random_state_after[1]
    assert np.array_equal(np.asarray(a), np.asarray(b)), "全局 RNG 被污染"
    assert random_state_before[2] == random_state_after[2]

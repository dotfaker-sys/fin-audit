# -*- coding: utf-8 -*-
"""门禁 02：快路径与封板件逐元素等价（fixture + 100 组随机轴）+ 契约参数 + 非交易日策略。"""
import numpy as np
import pandas as pd
import pytest
from fin_audit.splitter import purge_split, index_of_eval_times, SplitConfig

FIELDS = ["T", "test", "naive", "pairs", "obs", "bo", "ao",
          "kf0", "kfE", "emb", "last_idx", "kf0_set", "kfE_set"]


def _axes(seed, T=60):
    rng = np.random.default_rng([20261204, seed])
    dates = pd.bdate_range("2024-01-01", periods=T)
    h = rng.integers(0, 6, size=T)
    evl = [dates[min(i + int(h[i]), T - 1)] for i in range(T)]
    t0 = int(rng.integers(1, T // 2))
    t1 = int(rng.integers(t0 + 2, T - 2))
    e = int(rng.integers(0, 4))
    return (list(dates), evl, t0, t1, e)


@pytest.mark.parametrize("drop", [True, False])
def test_fixture_axes_full_field_equivalence(d4_module, drop):
    for name, ax in d4_module.fixture_axes().items():
        a = d4_module.purge_audit(*ax, drop_embargo=drop)
        b = purge_split(*ax, drop_embargo=drop, return_pairs=True)
        bad = [k for k in FIELDS if a[k] != b[k]]
        assert not bad, f"{name} drop={drop}: 差异字段 {bad}"


def test_100_random_axes_set_equivalence(d4_module):
    for seed in range(100):
        ax = _axes(seed)
        for drop in (True, False):
            a = d4_module.purge_audit(*ax, drop_embargo=drop)
            b = purge_split(*ax, drop_embargo=drop, return_pairs=True)
            assert a["kf0_set"] == b["kf0_set"], f"seed={seed} drop={drop} kf0"
            assert a["kfE_set"] == b["kfE_set"], f"seed={seed} drop={drop} kfE"
            assert a["pairs"] == b["pairs"], f"seed={seed} drop={drop} pairs"
            assert a["last_idx"] == b["last_idx"], f"seed={seed} last_idx"


def test_index_of_eval_times_matches_sealed(d4_module):
    for name, ax in d4_module.fixture_axes().items():
        pred, evl = ax[0], ax[1]
        assert index_of_eval_times(pred, evl) == [list(pred).index(x) for x in evl]


def test_nonaligned_policy_is_explicit_not_silent(d4_module):
    pred, evl, t0, t1, e = d4_module.fixture_axes()["main"]
    # 构造必须让 bogus 成为 max(evl[test])，才会命中封板件 last_idx 处的 .index()。
    # 取 pred[58]+12h：位于 pred[58] 与 pred[59] 之间(非交易日)，且大于 test 段全部 evl。
    bogus = list(evl); bogus[t0] = pred[58] + pd.Timedelta(12, unit="h")
    assert max(bogus[t0:t1]) == bogus[t0]
    # 封板件同样会 ValueError
    with pytest.raises(ValueError):
        d4_module.purge_audit(pred, bogus, t0, t1, e)
    # 默认策略保持等价：显式报错
    with pytest.raises(ValueError, match="未精确落在 pred 轴上"):
        purge_split(pred, bogus, t0, t1, e)
    # 显式对齐策略可跑通，且不再静默
    got = {}
    for pol in ("ffill", "bfill", "nearest"):
        r = purge_split(pred, bogus, t0, t1, e, nonaligned=pol)
        assert isinstance(r["last_idx"], int)
        got[pol] = r["last_idx"]
    assert got["ffill"] == 58 and got["bfill"] == 59
    assert got["nearest"] in (58, 59)


def test_contract_params_change_sets_deterministically(d4_module):
    """interval / embargo_anchor 是显式配置项；默认口径必须与封板件相等。"""
    ax = d4_module.fixture_axes()["main"]
    base = purge_split(*ax)
    assert base["kfE_set"] == d4_module.purge_audit(*ax)["kfE_set"]
    alt = purge_split(*ax, interval="half_open", embargo_anchor="test_fold_end")
    assert (alt["interval"], alt["embargo_anchor"]) == ("half_open", "test_fold_end")
    assert alt["anchor"] == ax[3] - 1
    # 参数一改，集合必须改变（契约参数真的生效，不是装饰）
    assert alt["kf0_set"] != base["kf0_set"] or alt["kfE_set"] != base["kfE_set"]


def test_config_threshold_is_preregistered():
    assert SplitConfig().coverage_min == 0.5
    assert SplitConfig(coverage_min=0.7).coverage_min == 0.7


def test_f_a_symmetric_difference_is_fully_parameterized(d4_module):
    """把 F-A 的对称差 [34,35,36] 按两个契约轴分解，并精确复现 purgedcv 训练集。

    这一步是构造性的：不是「观察到差集能解释」，而是关掉/打开参数后差集逐项出现。
    边界如实：purgedcv 的 n_splits=6 切分点与 d4 单折 test=[20,30) 不是同一折定义，
    本断言只覆盖该已归因夹具，不推广为两实现普遍等价（F 门仍待核）。
    """
    import numpy as np
    import purgedcv
    pred, evl, t0, t1, e = d4_module.fixture_axes()["main"]
    cv = purgedcv.PurgedKFold(n_splits=6,
                              prediction_times=np.array(pred, dtype="datetime64[ns]"),
                              evaluation_times=np.array(evl, dtype="datetime64[ns]"),
                              embargo_observations=2)
    tr, _ = list(cv.split(np.arange(60)))[2]
    pkg = set(map(int, tr))
    base = purge_split(pred, evl, t0, t1, e)["kfE_set"]
    assert base == d4_module.purge_audit(pred, evl, t0, t1, e)["kfE_set"]
    assert base ^ pkg == {34, 35, 36}

    only_interval = purge_split(pred, evl, t0, t1, e, interval="half_open")["kfE_set"]
    only_anchor = purge_split(pred, evl, t0, t1, e,
                              embargo_anchor="test_fold_end")["kfE_set"]
    both = purge_split(pred, evl, t0, t1, e, interval="half_open",
                       embargo_anchor="test_fold_end")["kfE_set"]
    assert only_interval ^ base == {34}, "interval 端点应单独解释 34"
    assert only_anchor ^ base == {35, 36}, "embargo_anchor 应单独解释 35,36"
    assert both == pkg, "两参数同时切换应精确复现 purgedcv 训练集"

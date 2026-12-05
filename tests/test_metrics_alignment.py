# -*- coding: utf-8 -*-
"""行动清单 03 门禁：psr/dsr_p 双字段、三值并列、ddof 声明、SPA 三档、CSCV 余数、CPCV、S8。

按蓝图 rev1 第 ③ 处纪律：本文件只验**实现对齐**，不验公式正确性。
F1–F6 逐符号销案仍归 F 门一手原文，不在这里提前开门。
"""
import warnings
import numpy as np
import pandas as pd
import pytest

from fin_audit import metrics as M
from fin_audit._paths import repo_root


@pytest.fixture(scope="module")
def R():
    rng = np.random.default_rng([20261204, 99])
    a = rng.standard_normal((10, 240))
    a[0] += 0.45
    return a


# ---------------------------------------------------------- F-C 双字段
@pytest.mark.parametrize("N", [1, 2, 5, 10, 20])
def test_psr_plus_dsr_p_value_is_one(R, N):
    r = M.dsr_report(R, n_naive=12, cscv_rows=10, n_for_dsr=N)
    assert r.psr + r.dsr_p_value == pytest.approx(1.0, abs=1e-12)
    assert r.psr == pytest.approx(1.0 - M.smoke().dsr_p(R, N=N), abs=1e-12)
    assert 0.0 <= r.psr <= 1.0 and 0.0 <= r.dsr_p_value <= 1.0


def test_psr_is_confidence_not_pvalue(R):
    """互补量正名：p 值小 ⇔ 置信度高，字段名不许含糊。"""
    r = M.dsr_report(R, n_naive=12, cscv_rows=10)
    assert r.dsr_p_value < 0.05 < r.psr
    assert "psr" in M.DSRReport.__annotations__
    assert "dsr_p_value" in M.DSRReport.__annotations__


def test_sealed_psr_vs_purgedcv_dsr_not_claimed_equal(R):
    """如实：同量纲同方向，但数值不等；不强行断言相等、也不裁定谁对。"""
    import purgedcv
    s = M.smoke()
    srs = np.array([s.sharpe(R[j]) for j in range(R.shape[0])])
    sealed_psr = 1.0 - float(s.dsr_p(R, N=10))
    pc_dsr = float(purgedcv.deflated_sharpe_ratio(R[0], 10, float(np.var(srs, ddof=1))))
    assert 0.0 <= sealed_psr <= 1.0 and 0.0 <= pc_dsr <= 1.0
    assert abs(sealed_psr - pc_dsr) > 1e-9, "若相等，需重新归因（本夹具已知差约 0.002）"
    note = (repo_root() / "03_EXPERIMENTS/f_gate/implementation_alignment.md").read_text(encoding="utf-8")
    assert "不相等" in note and "不裁定谁对" in note


# ---------------------------------------------------------- F-D 三值并列
def test_three_n_values_reported_not_replaced(R):
    r = M.dsr_report(R, n_naive=12, cscv_rows=10)
    assert r.n_naive == 12 and r.cscv_rows == 10
    assert isinstance(r.n_effective, int) and r.n_effective > 0
    assert r.n_naive != r.cscv_rows, "S1 双视图必须保持不等（可比性脚注的前提）"
    assert "可比性" in r.comparability_note and "不覆盖注册口径" in r.comparability_note
    assert "高估 N 使 SR₀ 抬高" in r.comparability_note


def test_N_monotonicity_direction(R):
    """F2 方向：N↑ → SR₀↑ → PSR↓（DSR 更保守）；高估 N 不偏乐观。"""
    s = M.smoke()
    srs = [s.sharpe(R[j]) for j in range(R.shape[0])]
    m = M.n_monotonicity(srs)
    assert m["N1_is_zero"] is True
    assert m["sr0_nondecreasing_for_N_gt1"] is True
    assert m["sr0"][1] < m["sr0"][-1]
    # purgedcv DSR 随 n_trials 增大不增（同向验证）
    import purgedcv
    var_s = float(np.var(np.array(srs), ddof=1))
    vals = [float(purgedcv.deflated_sharpe_ratio(R[0], n, var_s)) for n in (1, 2, 5, 10, 20)]
    assert all(b <= a + 1e-9 for a, b in zip(vals, vals[1:])), vals


# ---------------------------------------------------------- ddof
def test_ddof_declared_explicitly_not_silently_unified():
    d = M.ddof_declaration()
    assert (d.sharpe_ddof, d.moment_ddof, d.var_sharpe_ddof) == (1, 0, 1)
    assert d.consistent is False and "不静默统一" in d.note
    r = M.psr_moment_sensitivity(np.random.default_rng(7).standard_normal(240))
    assert set(r) >= {"psr_z_ddof0", "psr_z_ddof1", "delta"}
    assert "不替换封板读数" in r["note"]


# ---------------------------------------------------------- SPA 三口径
def test_spa_three_calibers_exposed(R):
    r = M.spa_report(R, reps=200)
    for k in ("lower", "consistent", "upper"):
        assert 0.0 <= getattr(r, k) <= 1.0, (k, getattr(r, k))
    # 只断言 keys 与值域；不把「本夹具观测到的排序」升格为普遍命题
    assert r.n_models_tested == R.shape[0] - 1 and r.benchmark_excluded
    assert r.bootstrap == "stationary" and r.reps == 200 and r.studentize is True
    assert "losses" in r.sign_note and "-returns.T" in r.sign_note


def test_spa_calibers_via_arch_directly_are_same_keys(R):
    from arch.bootstrap import SPA
    losses = -R.T
    spa = SPA(losses[:, 0], np.delete(losses, 0, axis=1), reps=100,
              seed=np.random.default_rng([20261204, 1]))
    spa.compute()
    assert set(spa.pvalues.keys()) == {"lower", "consistent", "upper"}


# ---------------------------------------------------------- CSCV 余数告警
def test_pbo_no_remainder_silent(R):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        r = M.pbo_report(R, S=4)
    assert r.remainder == 0 and r.discarded_bars == 0
    assert r.truncation_warning is None
    assert not any(issubclass(x.category, RuntimeWarning) for x in w)
    assert r.n_combos == 6 and len(r.logits) == 6
    assert isinstance(r.sealed_pbo, float)           # 封板读数并列保留


def test_pbo_remainder_warns_loudly():
    rng = np.random.default_rng([20261204, 243])
    R2 = rng.standard_normal((10, 243))
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        r = M.pbo_report(R2, S=4)
    assert (r.T, r.S, r.remainder, r.discarded_bars) == (243, 4, 3, 3)
    assert r.truncation_warning is not None and "静默丢弃末尾 3" in r.truncation_warning
    assert any(issubclass(x.category, RuntimeWarning) for x in w), "余数必须响亮告警"


def test_pbo_equality_is_not_dressed_as_validation():
    note = (repo_root() / "03_EXPERIMENTS/f_gate/implementation_alignment.md").read_text(encoding="utf-8")
    assert "相等 ≠ 验真" in note and "F3 逐符号待核" in note


# ---------------------------------------------------------- CPCV
def test_cpcv_fold_count_is_combinatorial():
    dates = pd.bdate_range("2024-01-01", periods=240)
    P = np.array(dates, dtype="datetime64[ns]")
    E = np.array([dates[min(i + 2, 239)] for i in range(240)], dtype="datetime64[ns]")
    folds = M.cpcv_folds(P, E, n_splits=6, n_test_groups=2, embargo_observations=2)
    assert len(folds) == 15
    assert all(len(tr) and len(te) for tr, te in folds)


# ---------------------------------------------------------- S8 哨兵回归 + 封板只读
def test_s8_sentinel_regression():
    """v1.1 的 pos 行修正（id→名次反演）回归：手算期望 PBO=0.0。"""
    SENT = np.array([[-0.9, -1.1, -0.9, -1.1],
                     [1.1, 0.9, 1.1, 0.9],
                     [0.1, -0.1, 0.1, -0.1]])
    p, n = M.smoke().cscv_pbo(SENT, 2)
    assert p == 0.0 and n == 2


def test_sealed_smoke_module_is_read_only():
    """只读导入不得污染封板件模块级状态，也不得改写其字节。"""
    s = M.smoke()
    assert s.RESULTS == [], "check()/s1..s8 不应被调用"
    from fin_audit.guards import sealed_hashes_unchanged
    ok, bad = sealed_hashes_unchanged()
    assert ok, bad


def test_alignment_note_does_not_claim_formula_signoff():
    """第 ③ 处纪律：差异声明表不许冒充 F 门销案。"""
    note = (repo_root() / "03_EXPERIMENTS/f_gate/implementation_alignment.md").read_text(encoding="utf-8")
    assert "不是公式正确性证据" in note
    assert "仍按排期独立触发" in note
    assert "逐符号销案" in note

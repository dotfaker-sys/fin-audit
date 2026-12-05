# -*- coding: utf-8 -*-
"""行动清单 06 门禁：rliable 多种子聚合 + e-BH 决策通道 + 双通道物理隔离。

纪律继承
--------
* **一致性覆盖必须构造，不能观察**：`test_within_curve_autocorrelation_is_invisible`
  用两条 lag1 自相关 0.896 vs −0.047、终端值相同的曲线，构造性证明聚合层看不见
  单条曲线内部时序结构 —— 边界是机器演示，不是文字声明。
* **种子化入 ledger**：同 seed 逐位一致 / 不同 seed 确有差异；rng_policy 记录
  两个 rliable API 的实测 RNG 行为，不靠读文档猜。
* **不越权**：ebh.py 不宣称 anytime-valid、不处理 filtration、不与 DSR/PBO 相加；
  H1 全 H₀ 实验已强证伪，本模块不是该方法线成果。
* **合成读数不冒充真实金融有效性**：全部夹具为确定性合成矩阵。
"""
import numpy as np
import pytest
from rliable import metrics as rmet

from fin_audit import aggregate as A
from fin_audit import ebh as E
from fin_audit._paths import repo_root
from fin_audit.guards import sealed_hashes_unchanged
from fin_audit.prereg import PREREG

REPS = 500   # 门禁用较小 reps 控制时长；种子确定性仍逐位断言


def _scores():
    rng = np.random.RandomState(20261204)
    return {"algo_A": rng.normal(0.5, 0.1, (5, 3)),
            "algo_B": rng.normal(0.2, 0.1, (5, 3))}


# ---------------------------------------------------------------- e-BH 决策通道
def test_ebh_stepup_threshold_examples():
    """k·E_(k)/G ≥ 1/α ⟺ E_(k) ≥ G/(α·k)；取最大 k。"""
    r1 = E.ebh_reject([100, 1, 1, 1], alpha=0.05)
    assert r1.k_star == 1 and r1.threshold == 80.0 and r1.rejected == (0,)
    r2 = E.ebh_reject([50, 45, 1, 1], alpha=0.05)
    assert r2.k_star == 2 and r2.threshold == 40.0 and r2.rejected == (0, 1)
    r0 = E.ebh_reject([1, 1, 1, 1], alpha=0.05)
    assert r0.k_star == 0 and r0.rejected == () and r0.reject_mask == (False,) * 4
    r4 = E.ebh_reject([20, 20, 20, 20], alpha=0.05)
    assert r4.k_star == 4 and r4.threshold == 20.0
    assert r4.channel == "decision"


def test_ebh_arbitrary_dependence_and_permutation_invariance():
    """e-BH 只依赖排序；输入顺序打乱后 k* / sorted_e / 掩码按置换映射一致。"""
    ev = np.array([100., 1., 1., 1.])
    perm = [2, 0, 3, 1]
    r, rp = E.ebh_reject(ev), E.ebh_reject(ev[perm])
    assert r.k_star == rp.k_star and r.sorted_e == rp.sorted_e
    assert tuple(r.reject_mask[i] for i in perm) == rp.reject_mask
    assert tuple(perm[i] for i in rp.rejected) == r.rejected
    # 任意依赖：把 e-values 全设成高度相关（相等）也能算出确定拒绝集
    assert E.ebh_reject([30.] * 4, alpha=0.05).k_star == 4


@pytest.mark.parametrize("ev,exc", [
    ([1.0, np.nan], "NaN/Inf"),
    ([-1.0, 2.0], "非负"),
    ([[1.0, 2.0]], "一维非空"),
])
def test_ebh_input_validation_is_loud(ev, exc):
    with pytest.raises(ValueError, match=exc):
        E.ebh_reject(ev)
    with pytest.raises(ValueError, match=r"\(0,1\)"):
        E.ebh_reject([1.0], alpha=1.5)


def test_ebh_does_not_claim_anytime_valid():
    """H1 已强证伪：本模块只是拒绝集计算器，不碰 filtration / 财富过程。"""
    n = E.ebh_reject([100, 1, 1, 1]).note
    for s in ("不处理 filtration", "不宣称 anytime-valid",
              "不与 DSR/PBO 描述性读数相加或混算", "强证伪"):
        assert s in n
    src = (repo_root() / "fin_audit" / "ebh.py").read_text(encoding="utf-8")
    assert "supermartingale" not in src and "Ville" not in src


# ---------------------------------------------------------------- 双通道物理隔离
def test_dual_channels_are_physically_separated():
    descr = {"psr": 0.99, "dsr_p_value": 0.01, "pbo": 0.0}
    r = E.ebh_reject([100, 1, 1, 1])
    rep = E.separate_channels(descr, r)
    assert rep.keys() == ("descriptive", "decision")
    assert set(rep.descriptive) & set(rep.decision) == set()
    assert rep.decision["channel"] == "decision" and rep.decision["k_star"] == 1
    assert "不可相加" in rep.note


def test_no_fusion_and_no_field_collision():
    with pytest.raises(ValueError, match="融合字段"):
        E.assert_no_fusion({"psr": 0.9, "combined": 0.95})
    with pytest.raises(ValueError, match="融合字段"):
        E.separate_channels({"psr": 0.9, "weighted": 0.8}, {"alpha": 0.05})
    with pytest.raises(ValueError, match="字段名冲突"):
        E.separate_channels({"channel": "descriptive"}, E.ebh_reject([100]))


# ---------------------------------------------------------------- rliable 聚合
def test_iqm_point_matches_rliable_library():
    sd = _scores()
    r = A.aggregate_scores(sd, reps=REPS)
    for k, v in sd.items():
        assert r.point[k] == pytest.approx(float(rmet.aggregate_iqm(v)), rel=1e-12)
    assert r.num_runs == 5 and r.num_tasks == 3 and r.seed == A.AGGREGATE_SEED


def test_ci_brackets_point_and_profile_structure():
    r = A.aggregate_scores(_scores(), reps=REPS)
    for k in r.point:
        assert r.ci_low[k] <= r.point[k] <= r.ci_high[k]
        assert len(r.profile_point[k]) == len(r.profile_tau) == 21
        assert len(r.profile_ci_low[k]) == len(r.profile_ci_high[k]) == 21
        assert r.profile_point[k][0] >= r.profile_point[k][-1]   # 阈值越高，达标比例不增
        assert all(lo <= p + 1e-12 for lo, p in zip(r.profile_ci_low[k], r.profile_point[k]))
    assert r.ci_size == 0.95 and r.method == "percentile"


def test_seed_determinism_and_sensitivity():
    """同 seed 逐位一致；不同 seed 确有差异 —— 种子化不是装饰。"""
    sd = _scores()
    a = A.aggregate_scores(sd, reps=REPS)
    b = A.aggregate_scores(sd, reps=REPS)
    c = A.aggregate_scores(sd, reps=REPS, seed=999)
    assert a.as_dict() == b.as_dict(), "同 seed 全字段必须逐位一致"
    assert a.as_dict() != c.as_dict(), "不同 seed 必须确有差异（否则是假确定性）"
    assert "get_interval_estimates" in a.rng_policy
    assert "create_performance_profile" in a.rng_policy
    assert "np.random.seed" in a.rng_policy


def test_third_party_warning_is_recorded_not_swallowed():
    """arch 9.0.0 的 RandomState 弃用警告：局部隔离 + 进 report，不静默吞。"""
    r = A.aggregate_scores(_scores(), reps=REPS)
    assert any("FutureWarning" in w and "random_state" in w for w in r.warnings_)
    assert r.warnings_  # 空元组会让本条失败：警告被吞也是缺陷


def test_input_shape_contract_is_loud():
    with pytest.raises(ValueError, match="2D"):
        A.aggregate_scores({"A": np.ones(5)})
    with pytest.raises(ValueError, match="task 数必须一致"):
        A.aggregate_scores({"A": np.ones((5, 3)), "B": np.ones((5, 4))})
    with pytest.raises(ValueError, match="NaN/Inf"):
        A.aggregate_scores({"A": np.array([[1.0, np.nan], [2.0, 3.0]])})
    with pytest.raises(ValueError, match="reps 过小"):
        A.aggregate_scores({"A": np.ones((5, 3))}, reps=10)


def test_within_curve_autocorrelation_is_invisible():
    """构造性哨兵：两条自相关结构截然不同、终端值相同的曲线，压缩后完全同值。

    这实证了聚合层只看 (runs × tasks) 标量矩阵 —— 「不处理单条曲线内部时序
    自相关」不是声明，是这里被机器演示出来的边界。
    """
    T, rho = 200, 0.95
    g = np.random.RandomState(7)
    iid = g.normal(0, 1, T)
    ar = np.empty(T)
    ar[0] = g.normal()
    for t in range(1, T):
        ar[t] = rho * ar[t - 1] + g.normal()
    iid[-1] = ar[-1]                       # 只对齐终端值，保留内部结构差异
    lag_iid = float(np.corrcoef(iid[:-1], iid[1:])[0, 1])
    lag_ar = float(np.corrcoef(ar[:-1], ar[1:])[0, 1])
    assert lag_ar > 0.8 and abs(lag_iid) < 0.15
    assert A.curve_to_scalar(iid) == A.curve_to_scalar(ar)
    r = A.aggregate_scores(_scores(), reps=REPS)
    assert "不处理单条曲线内部时序自相关" in r.note
    assert "不作公式保真度或真实金融有效性证据" in r.note
    with pytest.raises(ValueError, match="未知 how"):
        A.curve_to_scalar(iid, how="median")


# ---------------------------------------------------------------- 冻结底座 / 边界
def test_prereg_is_single_source():
    assert PREREG.min_asset_coverage == 0.5
    assert PREREG.coverage_basis == "declared_window"


def test_sealed_files_unchanged():
    ok, bad = sealed_hashes_unchanged()
    assert ok, bad

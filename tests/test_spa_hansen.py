# -*- coding: utf-8 -*-
"""spa_hansen_report 门禁：Hansen (2005) studentized SPA 三档行为验证。

纪律
----
* 行为验证，不冒充公式销案（公式层对拍见 03_EXPERIMENTS/f_gate/）。
* 阴性判定=分布级（K 次独立重抽样 + 二项容差），单次读数只记录不设断言。
* 阳性夹具：单模型真优势必须检出；三档方向 lower ≤ consistent ≤ upper 必须成立。
* 确定性：同 seed 逐位一致。
"""
import numpy as np

from fin_audit.metrics import spa_hansen_report

T_MAT, J_MAT = 240, 10


def _null_matrix(seed):
    rng = np.random.default_rng(seed)
    return rng.standard_normal((T_MAT, J_MAT))


def test_three_tier_ordering_on_null():
    """三档方向：p_lower ≤ p_consistent ≤ p_upper（μ̂^l ≤ μ̂^c ≤ μ̂^u 的直接推论）。"""
    r = spa_hansen_report(_null_matrix(11), reps=200)
    assert 0.0 <= r.lower <= r.consistent <= r.upper <= 1.0


def test_deterministic_same_seed():
    """同 seed 逐位一致；不同 seed 允许抖动但同 seed 必须可复算。"""
    a = spa_hansen_report(_null_matrix(11), reps=200, seed=20261205)
    b = spa_hansen_report(_null_matrix(11), reps=200, seed=20261205)
    assert (a.lower, a.consistent, a.upper) == (b.lower, b.consistent, b.upper)


def test_null_calibration_distribution_level():
    """全 H₀ 下 consistent 档分布级校准：20 次独立矩阵，p<0.05 计数 ≤ 5（二项容差）。"""
    cnt = sum(spa_hansen_report(_null_matrix(3000 + i), reps=200).consistent < 0.05
              for i in range(20))
    assert cnt <= 5, f"全H₀ 下 consistent 档过检 {cnt}/20，超出二项容差"


def test_positive_model_is_detected():
    """阳性夹具：一个模型真优势 +0.45 → consistent 档必须检出。"""
    R = _null_matrix(7)
    R[:, 5] += 0.45          # 模型 5 优于基准 0
    r = spa_hansen_report(R, reps=400)
    assert r.consistent < 0.05
    assert r.lower <= r.consistent <= r.upper


def test_report_fields_and_note():
    r = spa_hansen_report(_null_matrix(11), reps=200)
    assert r.studentized is True
    assert r.n_models == J_MAT - 1
    assert r.t_periods == T_MAT
    assert r.reps == 200
    assert "studentized" in r.note and "A6a" in r.note

# -*- coding: utf-8 -*-
"""test_quantaudit.py — round-24 QuantAudit 生成层接入验收（轨迹契约 + 候选网格）。

全离线：vectorbt/optuna 未安装也能测（duck-typed stub + enumerate 默认采样）。
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from fin_audit._paths import repo_root
from fin_audit.grid import (GridError, enumerate_grid, generate_candidates,
                            load_spec, spec_sha256)
from fin_audit.trajectory import (TrajectoryError, load_trajectory,
                                  save_trajectory, trajectory_to_returns,
                                  vectorbt_to_trajectory)

# ---------- 轨迹契约 ----------

def _traj_df() -> pd.DataFrame:
    rows = []
    for i, d in enumerate(["2020-01-02", "2020-01-03", "2020-01-06"]):
        rows.append({"schema_version": "fin_audit_trajectory/1", "asset_id": "600519", "date": d,
                     "state": "NORMAL" if i else "NORMAL", "action": "buy" if i == 0 else "hold",
                     "observed_price": 10.0 + i, "valuation_price": 10.0 + i,
                     "shares_before": 0.0 if i == 0 else 100.0,
                     "shares_after": 100.0 if i == 0 else 100.0,
                     "cash_before": 1000.0, "cash_after": 0.0 if i == 0 else 1000.0,
                     "daily_pnl": 0.0 if i == 0 else (100.0 * (10.0 + i - (10.0 + i - 1))),
                     "evidence_ref": f"engine:600519#{d}"})
    return pd.DataFrame(rows)


def test_trajectory_load_and_convert():
    p = _tmpdir() / "t.csv"
    save_trajectory(_traj_df(), p)
    loaded = load_trajectory(p)
    rets = trajectory_to_returns(loaded)
    assert set(rets.columns) == {"asset_id", "date", "ret"}
    # 首日空仓 → ret 0；次日有持仓 → ret = pnl/(shares×price)
    assert rets.iloc[0]["ret"] == 0.0
    assert rets.iloc[1]["ret"] == pytest.approx(100.0 / (100.0 * 11.0))


def _tmpdir() -> Path:
    import tempfile
    return Path(tempfile.mkdtemp(prefix="fa_traj_"))


def test_trajectory_fail_closed():
    df = _traj_df().drop(columns=["daily_pnl"])
    p = _tmpdir() / "bad.csv"
    df.to_csv(p, index=False, lineterminator="\n")
    with pytest.raises(TrajectoryError, match="缺字段"):
        load_trajectory(p)
    # 重复 (asset_id, date)
    dup = pd.concat([_traj_df(), _traj_df().iloc[[-1]]])
    p2 = _tmpdir() / "dup.csv"
    dup.to_csv(p2, index=False, lineterminator="\n")
    with pytest.raises(TrajectoryError, match="重复"):
        load_trajectory(p2)
    # 非 NORMAL 日空 evidence_ref（D2-03.1 红线）
    bad_ev = _traj_df()
    bad_ev.loc[bad_ev.index[-1], "state"] = "SUSPENDED"
    bad_ev.loc[bad_ev.index[-1], "evidence_ref"] = ""
    p3 = _tmpdir() / "ev.csv"
    bad_ev.to_csv(p3, index=False, lineterminator="\n")
    with pytest.raises(TrajectoryError, match="evidence_ref"):
        load_trajectory(p3)
    # 自由文本 evidence_ref
    ft = _traj_df()
    ft.loc[ft.index[0], "evidence_ref"] = "随手写的备注"
    p4 = _tmpdir() / "ft.csv"
    ft.to_csv(p4, index=False, lineterminator="\n")
    with pytest.raises(TrajectoryError, match="枚举引用"):
        load_trajectory(p4)


def test_vectorbt_ducktyped_adapter():
    class FakeOrders(list):
        pass
    class FakePortfolio:
        def asset_ids(self): return ["600519"]
        def cash(self): return 1000.0
        def orders_records(self):
            return [{"column": "600519", "ts_index": "2020-01-02", "size": 100.0, "side": 0},
                    {"column": "600519", "ts_index": "2020-01-06", "size": 100.0, "side": 1}]
    prices = pd.DataFrame({"600519": [10.0, 11.0, 10.5]},
                          index=["2020-01-02", "2020-01-03", "2020-01-06"])
    traj = vectorbt_to_trajectory(FakePortfolio(), prices=prices)
    assert set(traj.columns) >= set(["asset_id", "date", "shares_before", "shares_after"])
    assert traj.iloc[0]["action"] == "buy" and traj.iloc[1]["action"] == "sell"
    # 缺 orders_records → 响亮报错
    with pytest.raises(TrajectoryError, match="orders_records"):
        vectorbt_to_trajectory(object())


# ---------- 候选网格 ----------

def _spec(tmp: Path, **over) -> Path:
    doc = {"schema": "fin_audit_grid/1", "name": "demo_grid",
           "params": {"window": {"values": [10, 20]}, "top": {"values": [1, 2]}},
           "budget": {"n_candidates": 4}, "sampler": "enumerate", **over}
    p = tmp / "spec.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    return p


def test_grid_enumerate_full_universe(tmp_path):
    p = _spec(tmp_path)
    spec = load_spec(p)
    cands = enumerate_grid(spec)
    assert len(cands) == 4                                  # 2×2 全枚举 = PBO 完整 trials 宇宙
    cands2, meta = generate_candidates(p)
    assert meta["n_candidates"] == 4 and meta["spec_sha256"] == spec_sha256(p)
    assert cands == cands2                                  # 确定性


def test_grid_budget_enforced(tmp_path):
    p = _spec(tmp_path, budget={"n_candidates": 3})         # 2×2=4 > 3 → 响亮拒绝
    with pytest.raises(GridError, match="超过预算"):
        generate_candidates(p)


def test_grid_optuna_requires_install(tmp_path):
    p = _spec(tmp_path, sampler="optuna")
    try:
        cands, meta = generate_candidates(p)
        assert meta["n_candidates"] == 4                    # optuna 已装则可采样
        assert len({json.dumps(c, sort_keys=True) for c in cands}) >= 1
    except GridError as ex:
        assert "optuna 未安装" in str(ex)                   # 未装则如实报错


def test_grid_spec_validation(tmp_path):
    with pytest.raises(GridError, match="params"):
        generate_candidates(_spec(tmp_path, params={}))
    with pytest.raises(GridError, match="schema"):
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps({"schema": "other/1"}), encoding="utf-8")
        generate_candidates(bad)


# ---------- CLI ----------

def test_cli_traj2ret_and_grid():
    from fin_audit.cli import main
    tmp = _tmpdir()
    p = tmp / "t.csv"
    save_trajectory(_traj_df(), p)
    out = tmp / "ret.csv"
    rc = main(["traj2ret", "--trajectory", str(p), "--out", str(out)])
    assert rc == 0 and out.is_file()
    spec = _spec(tmp)
    gout = tmp / "cands.json"
    rc2 = main(["grid", "--spec", str(spec), "--out", str(gout)])
    assert rc2 == 0 and gout.is_file()
    body = json.loads(gout.read_text(encoding="utf-8"))
    assert body["n_candidates"] == 4

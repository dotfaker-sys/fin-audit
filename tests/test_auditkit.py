# -*- coding: utf-8 -*-
"""test_auditkit.py — round-25/26 验收：探针套件 / 压力矩阵 / 实验报告 / MLflow 导出。

全离线（mlflow 未装则如实走报错分支）。
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from fin_audit.experiment_report import build_experiment_report
from fin_audit.fetch_tencent import FetchError
from fin_audit.mlflow_export import export_run_to_mlflow
from fin_audit.pools import write_pool
from fin_audit.probes import run_probes
from fin_audit.stress import run_stress
from fin_audit.trajectory import save_trajectory


def _traj_csv(tmp: Path) -> Path:
    """构造一份带真实价格路径的轨迹（分红/价格逐日变化），用于探针。"""
    rows = []
    px = 10.0
    shares, cash = 0.0, 10000.0
    dates = [f"2020-01-{d:02d}" for d in range(2, 21)]        # 2020-01-02..20
    for i, d in enumerate(dates):
        new_px = px * (1.02 if i % 3 else 0.99)              # 上下交错（趋势+波动）
        if i == 0:
            action, new_shares = "buy", 1000.0
            pnl = 0.0
        else:
            new_shares = shares
            action = "hold"
            pnl = shares * (new_px - px)
        rows.append({"schema_version": "fin_audit_trajectory/1", "asset_id": "600519",
                     "date": d, "state": "NORMAL", "action": action,
                     "observed_price": round(new_px, 4), "valuation_price": round(new_px, 4),
                     "shares_before": shares, "shares_after": new_shares,
                     "cash_before": cash, "cash_after": cash,
                     "daily_pnl": round(pnl, 4), "evidence_ref": f"engine:600519#{d}"})
        shares, px = new_shares, new_px
    df = pd.DataFrame(rows)
    p = tmp / "traj.csv"
    save_trajectory(df, p)
    return p


def test_probes_full_suite(tmp_path):
    p = _traj_csv(tmp_path)
    rep = run_probes(p, bps=10.0)
    names = [x["probe"] for x in rep["probes"]]
    assert names == ["execution_lag", "cost_sensitivity", "half_split"]
    for x in rep["probes"]:
        assert x["verdict"] and "非审计结论" in x["note"]
    # 探针报告落盘
    assert (tmp_path / "traj_probes.json").is_file()


def test_execution_lag_detects_same_bar_edge(tmp_path):
    """构造真·同 Bar 偷看：上涨日**当日开仓当日平仓**吃完全部涨幅（日内往返）。
    滞后一日后所有当日往返都错过（昨日持仓=0）→ 收益全零 → 探针给强嫌疑 verdict。"""
    rows = []
    tmp = tmp_path
    dates = [f"2020-01-{d:02d}" for d in range(2, 21)]
    px, prev_px = 10.0, 10.0
    cash = 100000.0
    for i, d in enumerate(dates):
        px = prev_px * (1.05 if i % 2 == 1 else 0.999)       # 隔日大涨/微跌
        if i % 2 == 1:
            # 偷看者：今日必涨 → 当日开盘满仓、收盘清仓（日内往返）
            pnl = 9000.0 * (px - prev_px)
            rows.append({"schema_version": "fin_audit_trajectory/1", "asset_id": "X", "date": d,
                         "state": "NORMAL", "action": "day_trade",
                         "observed_price": round(px, 4), "valuation_price": round(px, 4),
                         "shares_before": 9000.0, "shares_after": 0.0,
                         "cash_before": cash, "cash_after": cash,
                         "daily_pnl": round(pnl, 4), "evidence_ref": f"engine:X#{d}"})
        else:
            rows.append({"schema_version": "fin_audit_trajectory/1", "asset_id": "X", "date": d,
                         "state": "NORMAL", "action": "hold",
                         "observed_price": round(px, 4), "valuation_price": round(px, 4),
                         "shares_before": 0.0, "shares_after": 0.0,
                         "cash_before": cash, "cash_after": cash,
                         "daily_pnl": 0.0, "evidence_ref": f"engine:X#{d}"})
        prev_px = px
    p = tmp / "cheat.csv"
    save_trajectory(pd.DataFrame(rows), p)
    rep = run_probes(p)
    lag = next(x for x in rep["probes"] if x["probe"] == "execution_lag")
    assert "嫌疑" in lag["verdict"], lag


# ---------- 压力矩阵 ----------

def _returns_csv(tmp: Path) -> Path:
    import datetime as dt
    rows = []
    d0, days, d = dt.date(2020, 1, 1), [], dt.date(2020, 1, 1)
    while len(days) < 80:                                    # 切片场景（半段=40 日）也须 ≥33 日下界
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    for aid, base in (("600519", 0.001), ("000002", -0.0005)):
        for j, dstr in enumerate(days):
            # 非退化收益（避免常数序列触发封板诚实断言）
            rows.append({"asset_id": aid, "date": dstr,
                         "ret": base + 0.002 * ((-1) ** j) / (1 + aid.count("0"))})
    p = tmp / "ret.csv"
    pd.DataFrame(rows).to_csv(p, index=False, lineterminator="\n")
    return p


def test_stress_matrix_batch(tmp_path):
    p = _returns_csv(tmp_path)
    rep = run_stress(p, tmp_path / "stress", verify_workers=2)
    assert len(rep["results"]) == len(rep["scenarios"])
    for r in rep["results"]:
        assert r.get("rc") == 0, r
        assert r.get("gates", {}).get("F") == "NOT_OPEN"
    assert (tmp_path / "stress" / "stress_report.json").is_file()
    assert "base" in rep["sr_display"]


def test_stress_unknown_scenario(tmp_path):
    p = _returns_csv(tmp_path)
    with pytest.raises(FetchError, match="未知场景"):
        run_stress(p, tmp_path / "s2", scenarios=["nope"])


# ---------- 实验报告 ----------

def test_experiment_report_assembles(tmp_path):
    # 伪造最小 pipeline_report + probes + stress 产物（汇编层不新增判断）
    (tmp_path / "pipeline_report.json").write_text(json.dumps({
        "schema": "fin_audit_pipeline/1", "pool_name": "demo",
        "pool_sha256": "a" * 64, "rules_note": "演示", "source_id": "tencent",
        "adjust_method": "qfq", "window": {"beg": "2020-01-01", "end": "2020-03-31"},
        "aggregate": {"buckets_total": 1, "buckets_ok": 1, "buckets_failed": 0,
                      "gates_pinned": {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}},
        "results": [{"bucket": "01", "codes": ["600519"], "rc": 0,
                     "gates": {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"},
                     "descriptive": {"dsr_p_value": 0.3, "pbo": 0.2, "spa_consistent": 0.1}}],
    }), encoding="utf-8")
    (tmp_path / "probes.json").write_text(json.dumps({
        "probes": [{"probe": "cost_sensitivity", "verdict": "扣费后形态保持",
                    "note": "探针读数"}]}), encoding="utf-8")
    (tmp_path / "stress_report.json").write_text(json.dumps({
        "scenarios": {"base": "对照"}, "results": [{"bucket": "base", "rc": 0}],
        "sr_display": {"base": 1.23}, "disclaimer": "展示层"}), encoding="utf-8")
    build_experiment_report(tmp_path, title="演示实验")
    md = (tmp_path / "experiment_report.md").read_text(encoding="utf-8")
    assert "演示实验" in md and "门状态（硬钉）" in md and "探针读数" in md
    assert (tmp_path / "experiment_report.json").is_file()


def test_experiment_report_empty_dir(tmp_path):
    with pytest.raises(FetchError, match="没有任何可汇编产物"):
        build_experiment_report(tmp_path)


# ---------- MLflow（可选依赖） ----------

def test_mlflow_export_honest_without_pkg(tmp_path):
    try:
        import mlflow                                          # noqa: F401
        has_mlflow = True
    except ImportError:
        has_mlflow = False
    (tmp_path / "report.json").write_text(json.dumps({
        "run_id": "x-001", "gates": {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"},
        "hash_check": {"checked": 5, "ok": True, "mismatches": []},
        "stages": [{"name": "statistics", "status": "PASS",
                    "channels": {"descriptive": {"dsr_p_value": 0.3}}}]}), encoding="utf-8")
    if not has_mlflow:
        with pytest.raises(FetchError, match="mlflow 未安装"):
            export_run_to_mlflow(tmp_path)
    else:
        rid = export_run_to_mlflow(tmp_path, tracking_uri=tmp_path / "mlruns")
        assert rid

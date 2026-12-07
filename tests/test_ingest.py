# -*- coding: utf-8 -*-
"""test_ingest.py — fin-audit ingest 采纳链路（round-13）。

端到端：用户的 wide/long 收益 CSV → ingest → 契约四件套 → Panel.from_dir
原样读回 → fin-audit verify 全链出报告。可行动报错逐类钉住。
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fin_audit._paths import repo_root
from fin_audit.ingest import IngestError, build_contract, load_returns
from fin_audit.panel import Panel


def _wide_csv(tmp_path: Path, n_days: int = 40) -> Path:
    """40 个交易日的 wide 收益 CSV（2 资产；撑得起默认审计配置 t0=20/t1=30）。"""
    dates = pd.bdate_range("2024-01-02", periods=n_days).strftime("%Y-%m-%d")
    rng = np.random.default_rng(7)
    aaa = np.round(rng.normal(0.001, 0.02, n_days), 6)
    bbb = np.round(rng.normal(0.0005, 0.015, n_days), 6)
    lines = ["date,AAA,BBB"] + [f"{d},{a},{b}" for d, a, b in zip(dates, aaa, bbb)]
    p = tmp_path / "returns_wide.csv"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_wide_csv_to_contract_to_panel_roundtrip(tmp_path):
    """wide CSV → 契约四件套 → Panel.from_dir 原样读回（资产/行/日历一致）。"""
    p = _wide_csv(tmp_path)
    rets = load_returns(p)
    out = tmp_path / "contract"
    s = build_contract(rets, out, eval_lag=1)
    assert s["assets"] == 2 and s["rows"] == 78 and s["calendar_days"] == 40
    assert s["dropped_tail_bars"] == 2          # 每资产最后一个 bar 无执行日
    panel = Panel.from_dir(out, fixture=False)
    ret = pd.read_csv(out / "returns.csv")
    assert set(ret["asset_id"]) == {"AAA", "BBB"}
    assert set(panel.coverage_table()["asset_id"]) == {"AAA", "BBB"}
    cal = pd.read_csv(out / "trading_calendar.csv")["date"].tolist()
    assert cal == pd.bdate_range("2024-01-02", periods=40).strftime("%Y-%m-%d").tolist()
    ret = pd.read_csv(out / "returns.csv")
    # eval_time = 日历轴 next-bar
    row = ret[(ret["asset_id"] == "AAA") & (ret["pred_time"] == "2024-01-04")]
    assert row.iloc[0]["eval_time"] == "2024-01-05"
    assert row.iloc[0]["bar_index"] == 2
    # manifest 诚实：fixture=false + UNKNOWN 哈希 + 冻结语义字段
    man = json.loads((out / "env_manifest.json").read_text(encoding="utf-8"))
    assert man["fixture"] is False and man["env_commit_hash"] == "UNKNOWN"
    assert man["declared_fields"]["eval_time.unit"] == "business_day"


def test_long_csv_aliases_and_tail_drop(tmp_path):
    """long 形态 + 别名列；尾部 bar 无执行日 → 丢弃并计入摘要（40 日数据）。"""
    dates = pd.bdate_range("2024-01-02", periods=40).strftime("%Y-%m-%d")
    # round-31：聚合站需要 ≥2 资产——单资产数据在预览阶段就被挡掉了
    lines = ["symbol,日期,return"]
    for aid in ("AAA", "BBB"):
        lines += [f"{aid},{d},{i * 0.001:.4f}" for i, d in enumerate(dates)]
    p = tmp_path / "returns_long.csv"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rets = load_returns(p)
    s = build_contract(rets, tmp_path / "c2", eval_lag=2)
    ret = pd.read_csv(tmp_path / "c2" / "returns.csv", dtype={"asset_id": str})
    # eval_lag=2：最后 2 个 bar（pos 38/39）越界被丢 → 38 行 ×2 资产
    assert s["dropped_tail_bars"] == 4 and len(ret) == 76
    assert (ret["pred_time"] == "2024-01-02").sum() == 2
    assert (ret["eval_time"] == dates[2]).sum() == 2     # 首行 eval = 日历 pos+2


def test_actionable_errors_each_class(tmp_path):
    """可行动报错：重复 (asset,date) / NaN ret / 非数值 / 空文件 / 缺列。"""
    dup = tmp_path / "dup.csv"
    dup.write_text("date,AAA\n2024-01-02,0.01\n2024-01-02,0.02\n", encoding="utf-8")
    with pytest.raises(IngestError, match="重复"):
        load_returns(dup)
    nan = tmp_path / "nan.csv"
    nan.write_text("date,AAA\n2024-01-02,\n2024-01-03,0.01\n", encoding="utf-8")
    with pytest.raises(IngestError, match="NaN"):
        load_returns(nan)
    bad = tmp_path / "bad.csv"
    bad.write_text("date,AAA\n2024-01-02,abc\n", encoding="utf-8")
    with pytest.raises(IngestError, match="NaN|非数值"):
        load_returns(bad)
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(IngestError, match="为空"):
        load_returns(empty)
    nocol = tmp_path / "nocol.csv"
    nocol.write_text("foo,bar\n1,2\n", encoding="utf-8")
    with pytest.raises(IngestError, match="日期"):
        load_returns(nocol)


def test_too_small_data_rejected_loudly(tmp_path):
    """默认审计配置撑不起的迷你数据 → 响亮拒绝（不静默缩参数），报错可行动。"""
    # round-31：≥2 资产规则先于"数据不足"——单资产迷你数据报单资产错
    p = tmp_path / "tiny.csv"
    p.write_text("date,AAA\n2024-01-02,0.01\n2024-01-03,0.02\n", encoding="utf-8")
    with pytest.raises(IngestError, match="只有 1 只资产"):
        build_contract(load_returns(p), tmp_path / "tiny_contract")
    # 两资产 + 日历不足 → "数据不足"
    dates = pd.bdate_range("2024-01-02", periods=10).strftime("%Y-%m-%d")
    p2 = tmp_path / "tiny2.csv"
    lines = ["date,AAA,BBB"] + [f"{d},0.01,0.02" for d in dates]
    p2.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(IngestError, match="数据不足"):
        build_contract(load_returns(p2), tmp_path / "tiny2_contract")
    short = tmp_path / "short_second.csv"
    dates = pd.bdate_range("2024-01-02", periods=40).strftime("%Y-%m-%d")
    lines = ["asset_id,date,ret"] + [f"AAA,{d},0.01" for d in dates] + \
            [f"BBB,{d},0.02" for d in dates[20:]]     # BBB 只有 20 个观测（晚上市）
    short.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(IngestError, match="观测数不足"):
        build_contract(load_returns(short), tmp_path / "short_contract")


def test_calendar_mismatch_is_actionable(tmp_path):
    """提供日历但行情日期不在其中 → 报错列出越界日期（不静默吞）。"""
    rets = load_returns(_wide_csv(tmp_path))
    cal = tmp_path / "cal.csv"
    cal.write_text("date\n2024-02-01\n2024-02-02\n", encoding="utf-8")
    with pytest.raises(IngestError, match="不在交易日历"):
        build_contract(rets, tmp_path / "c3", calendar_csv=cal)


def test_cli_ingest_then_verify_end_to_end(tmp_path):
    """CLI 全链：ingest → verify（默认模式）→ 报告生成 rc=0。"""
    csv = _wide_csv(tmp_path)
    r1 = subprocess.run([sys.executable, "-m", "fin_audit.cli", "ingest",
                         "--returns", str(csv), "--out", str(tmp_path / "contract")],
                        capture_output=True, text=True, encoding="utf-8",
                        cwd=str(repo_root()))
    assert r1.returncode == 0, r1.stderr + r1.stdout
    assert "下一步" in r1.stdout
    assert "HAND_PICKED_POOL_ONLY" in r1.stderr          # 无生命周期提示
    r2 = subprocess.run([sys.executable, "-m", "fin_audit.cli", "verify",
                         "--config", str(tmp_path / "contract" / "verify_config.json"),
                         "--out", str(tmp_path / "report")],
                        capture_output=True, text=True, encoding="utf-8",
                        cwd=str(repo_root()))
    assert r2.returncode == 0, r2.stderr + r2.stdout
    rep = json.loads((tmp_path / "report" / "report.json").read_text(encoding="utf-8"))
    assert len(rep["stages"]) == 5
    assert rep["provenance"]["data_kind"] != "synthetic_fixture"   # 真实 ingest 数据不被误标

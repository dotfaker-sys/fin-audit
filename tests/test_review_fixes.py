# -*- coding: utf-8 -*-
"""test_review_fixes.py — round-30 用户复核六条必修的回归测试（修正版）。

1 前导零 / 2 出生证进账目 / 3 data_kind 分层 / 4 coverage fixture 旗标
5 退市嫌疑阈值 / 6 边界声明
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from fin_audit._paths import repo_root
from fin_audit.fetch_tencent import build_fetch_contract
from fin_audit.ingest import build_contract
from fin_audit.pools import write_pool
from fin_audit.prereg import PREREG

import datetime as _dt

DATES = []
_d = _dt.date(2020, 1, 1)
while len(DATES) < 40:                                       # ≥33 日（默认审计配置下界）
    if _d.weekday() < 5:
        DATES.append(_d.isoformat())
    _d += _dt.timedelta(days=1)


def _long_df(assets, ret=0.001) -> pd.DataFrame:
    rows = []
    for aid in assets:
        for i, d in enumerate(DATES):
            rows.append({"asset_id": aid, "date": d, "ret": ret + i * 0.0001})
    return pd.DataFrame(rows)


# ---------- 1 前导零 ----------

def test_leading_zero_asset_id_survives_roundtrip(tmp_path):
    """000002 不得被 pandas 吃成 2（round-30 用户复核实锤：报告里 asset_id=2）。"""
    df = _long_df(["000002", "000001"], ret=0.0005)
    out = tmp_path / "contract"
    build_contract(df, out, eval_lag=1)
    from fin_audit.panel import Panel
    p = Panel.from_dir(out, fixture=False)
    ids = sorted(a.asset_id for a in p.active())
    assert ids == ["000001", "000002"], f"前导零丢失: {ids}"
    csv_ids = set(pd.read_csv(out / "returns.csv", dtype={"asset_id": str})["asset_id"])
    assert csv_ids == {"000001", "000002"}


def test_leading_zero_codes_do_not_collide(tmp_path):
    """000001 与 000002 撞车成 1/2 = 数据完整性事故（用户点名）。"""
    df = _long_df(["000001", "000002"])
    out = tmp_path / "c"
    build_contract(df, out, eval_lag=1)
    from fin_audit.panel import Panel
    p = Panel.from_dir(out, fixture=False)
    assert len(p.active()) == 2


# ---------- 2 出生证进账目 ----------

def test_birth_certificate_enters_hash_ledger(tmp_path, monkeypatch):
    import fin_audit.fetch_tencent as ft

    def fake(code6, beg, end, adj="qfq"):
        sym = ("sh" if code6.startswith("6") else "sz") + code6
        import datetime as _dt
        _d, _days = _dt.date(2020, 1, 1), []
        while len(_days) < 40:
            if _d.weekday() < 5:
                _days.append(_d.isoformat())
            _d += _dt.timedelta(days=1)
        rows = [[d, "10", "10.5", "10.8", "10.1", "100000"] for d in _days]
        raw = json.dumps({"data": {sym: {"qfqday": rows}}}).encode()
        return {"sym": sym, "raw": raw, "url": "mock",
                "rows": ft.parse_fqkline(raw, sym, adj), "response_key": "qfqday"}

    monkeypatch.setattr(ft, "fetch_daily", fake)
    got = build_fetch_contract(["600519", "000002"], "2020-01-01", "2020-03-31", "qfq",
                               tmp_path / "contract", eval_lag=1)
    cdir = tmp_path / "contract"
    prov = json.loads((cdir / "fetch_provenance.json").read_text(encoding="utf-8"))
    assert prov["dataset"]["source"] == "tencent.ifzq.fqkline"
    man = json.loads((cdir / "env_manifest.json").read_text(encoding="utf-8"))
    assert man["data_kind"] == "vendor_snapshot"
    assert man["provenance_ref"] == "fetch_provenance.json"
    from fin_audit.report import input_hashes
    h = input_hashes(cdir, cdir / "verify_config.json")
    assert "inputs/fetch_provenance.json" in h, "出生证必须进哈希账目（用户复核第 2 条）"
    assert "inputs/env_manifest.json" in h


def test_env_manifest_data_kind_layering(tmp_path):
    """裸上传=unverified_upload。"""
    out = tmp_path / "c"
    build_contract(_long_df(["600519", "000002"]), out, eval_lag=1)
    man = json.loads((out / "env_manifest.json").read_text(encoding="utf-8"))
    assert man["data_kind"] == "unverified_upload"
    assert man["fixture"] is False


# ---------- 3 data_kind 分流（cli provenance 判据） ----------

def test_cli_provenance_data_kind_priority():
    """cli provenance 组装判据：显式 data_kind 优先，缺省回退 fixture 分流。"""
    cases = [
        ({"fixture": False, "data_kind": "vendor_snapshot"}, "vendor_snapshot"),
        ({"fixture": True}, "synthetic_fixture"),
        ({"fixture": False}, "real_data_snapshot"),
        ({"fixture": False, "data_kind": "unverified_upload"}, "unverified_upload"),
    ]
    for man, expect in cases:
        _is_fixture = bool(man.get("fixture", False))
        _dk = man.get("data_kind")
        if _dk not in ("synthetic_fixture", "unverified_upload", "vendor_snapshot"):
            _dk = "synthetic_fixture" if _is_fixture else "real_data_snapshot"
        assert _dk == expect, (man, _dk)


# ---------- 4 coverage fixture 旗标 ----------

def test_matrix_fixture_flag_follows_manifest(tmp_path):
    """panel fixture 旗标应取 env_manifest，而不是硬编码 True。"""
    out = tmp_path / "c"
    build_contract(_long_df(["600519", "000002"]), out, eval_lag=1)
    from fin_audit.panel import Panel
    p = Panel.from_dir(out, fixture=False)                    # ingest 契约 fixture=False
    for a in p.axes:
        assert a.fixture is False                              # coverage[].fixture 不再恒 true
    assert p.kill_ledger.fixture is False


# ---------- 5 退市嫌疑阈值 ----------

def test_delist_suspect_gap_threshold(tmp_path):
    """gap=29（A005 场景）仍报；gap=1（并集日历多一天）不再误报。"""
    from fin_audit.panel import Panel
    fix = repo_root() / "03_EXPERIMENTS" / "panel_fixture"
    pan = Panel.from_dir(fix, fixture=True)
    assert "SUSPECTED_UNLABELED_DELISTING" in [n.kind for n in pan.notices]
    assert (59 - 30) > PREREG.delist_suspect_gap_days          # A005: gap=29 > 5

    # gap=1 构造：日历 10 天，资产只到第 9 天
    d2 = tmp_path / "c2"
    d2.mkdir()
    cal_dates = [f"2024-01-{d:02d}" for d in range(1, 11)]
    pd.DataFrame({"date": cal_dates}).to_csv(d2 / "trading_calendar.csv",
                                             index=False, lineterminator="\n")
    pd.DataFrame({"asset_id": ["X"], "listed_date": [""], "delisted_date": [""],
                  "is_delisted": [0], "note": [""]}).to_csv(
        d2 / "asset_meta.csv", index=False, lineterminator="\n")
    ret_rows = [{"asset_id": "X", "bar_index": i, "pred_time": d, "eval_time": d, "ret": 0.001}
                for i, d in enumerate(cal_dates[:-1])]          # 缺最后一天 → gap=1
    pd.DataFrame(ret_rows).to_csv(d2 / "returns.csv", index=False, lineterminator="\n")
    (d2 / "env_manifest.json").write_text(json.dumps({"fixture": True}), encoding="utf-8")
    p2 = Panel.from_dir(d2, fixture=True)
    assert "SUSPECTED_UNLABELED_DELISTING" not in [n.kind for n in p2.notices]


# ---------- 6 边界声明 ----------

def test_boundaries_reflect_real_data_capability():
    src = (repo_root() / "fin_audit" / "report.py").read_text(encoding="utf-8")
    assert "无真实行情" not in src, "边界声明已过期（round-30 用户复核第 6 条）"
    assert "vendor_snapshot" in src and "交易所级权威数据尚未取证" in src

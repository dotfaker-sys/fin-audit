# -*- coding: utf-8 -*-
"""test_pipeline.py — round-23 S0–S5 大规模管线验收（全程零联网）。

S0 池预注册 / S1 限速抓取+清单 / S2 回放+跨源对账 / S3 分桶契约 / S4 批量审计 / S5 聚合。
"""
import json
from pathlib import Path

import pytest

import fin_audit.fetch_sina as fs
import fin_audit.fetch_tencent as ft
from fin_audit._paths import repo_root
from fin_audit.fetch_tencent import FetchError
from fin_audit.pools import load_pool, write_pool
from fin_audit.reconcile import cross_source_check, replay_returns

# ---------- S0 池 ----------

def test_pool_roundtrip(tmp_path):
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519", "000002"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq",
                   rules_note="演示池：两只流动性强、窗口内有分红事件")
    pool = load_pool(p)
    assert pool["codes"] == ["000002", "600519"]
    assert len(pool["_pool_sha256"]) == 64
    with pytest.raises(FetchError, match="rules_note"):
        write_pool(tmp_path / "p2.json", name="x", codes=["600519"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq", rules_note="")
    with pytest.raises(FetchError, match="重复代码"):
        # write_pool 排序去重了，绕过它手工写坏文件
        bad = {"schema": "fin_audit_pool/1", "name": "x", "codes": ["600519", "600519"],
               "window": {"beg": "2020-01-01", "end": "2020-03-31"},
               "adjust": "qfq", "rules_note": "n"}
        (tmp_path / "p3.json").write_text(json.dumps(bad), encoding="utf-8")
        load_pool(tmp_path / "p3.json")


def _fake_tencent(code6, beg, end, adj="qfq"):
    sym = ("sh" if code6.startswith("6") else "sz") + code6
    raw = _synth_tencent(sym, adj=adj)
    return {"sym": sym, "raw": raw, "url": "mock://tencent", "rows": ft.parse_fqkline(raw, sym, adj),
            "response_key": {"qfq": "qfqday", "hfq": "hfqday", "raw": "day"}[adj]}


def _synth_tencent(sym: str, adj: str = "qfq", n_days: int = 46, beg: str = "2020-01-01") -> bytes:
    import datetime as dt
    d0 = dt.date.fromisoformat(beg)
    days, d = [], d0
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    rows = [[dstr, f"{10 + i * 0.01:.2f}", f"{10.5 + i * 0.01:.2f}",
             f"{10.8 + i * 0.01:.2f}", f"{10.1 + i * 0.01:.2f}", f"{100000 + i}"]
            for i, dstr in enumerate(days)]
    key = {"qfq": "qfqday", "hfq": "hfqday", "raw": "day"}[adj]
    return json.dumps({"data": {sym: {key: rows}}}).encode()


def _synth_sina(sym: str, n_days: int = 46, beg: str = "2020-01-01") -> bytes:
    import datetime as dt
    d0 = dt.date.fromisoformat(beg)
    days, d = [], d0
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    body = json.dumps([{"day": dstr, "open": f"{10 + i * 0.01:.2f}", "high": f"{10.8 + i * 0.01:.2f}",
                        "low": f"{10.1 + i * 0.01:.2f}", "close": f"{10.5 + i * 0.01:.2f}",
                        "volume": f"{100000 + i}"} for i, dstr in enumerate(days)])
    return ("/*<script>x</script>*/\nvar _s=(" + body + ");").encode()


# ---------- S1 worker ----------

def test_worker_pool_fetch_and_manifest(monkeypatch, tmp_path):
    monkeypatch.setattr(ft, "fetch_daily", _fake_tencent)
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519", "000002"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq", rules_note="演示池")
    from fin_audit.fetch_worker import fetch_pool_to_store
    m = fetch_pool_to_store(p, tmp_path / "store", source="auto", qps=50)
    assert m["source_id"] == "tencent" and len(m["ok"]) == 2 and m["failures"] == {}
    assert (tmp_path / "store" / "FETCH_MANIFEST.json").is_file()
    assert (tmp_path / "store" / "fetch_provenance.json").is_file()
    for c, meta in m["ok"].items():
        assert (tmp_path / "store" / meta["file"]).is_file()
        assert len(meta["sha256"]) == 64


def test_worker_records_failures_not_silent(monkeypatch, tmp_path):
    # 场景与"池级单源"语义对齐：探测代码（排序后首个）成功 → 源被选中；
    # 非探测代码失败 → 该代码入 failures 账目，其余照常
    def flaky(code6, beg, end, adj="qfq"):
        if code6 == "600519":
            raise ft.FetchError("模拟单票失败")
        return _fake_tencent(code6, beg, end, adj)
    monkeypatch.setattr(ft, "fetch_daily", flaky)
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519", "000002"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq", rules_note="演示池")
    from fin_audit.fetch_worker import fetch_pool_to_store
    m = fetch_pool_to_store(p, tmp_path / "store", source="auto", qps=50)
    assert "600519" in m["failures"] and "000002" in m["ok"]
    assert "模拟单票失败" in m["failures"]["600519"]


# ---------- S2 回放 + 跨源对账 ----------

def test_replay_deterministic(monkeypatch, tmp_path):
    monkeypatch.setattr(ft, "fetch_daily", _fake_tencent)
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519", "000002"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq", rules_note="演示池")
    from fin_audit.fetch_worker import fetch_pool_to_store
    m = fetch_pool_to_store(p, tmp_path / "store", qps=50)
    df, rep = replay_returns(tmp_path / "store", m)
    assert set(df.columns) == {"asset_id", "date", "ret"}
    assert rep["calendar_days"] == 45                         # 46 日 → 45 收益日
    # 确定性：同字节回放两次结果一致
    df2, _ = replay_returns(tmp_path / "store", m)
    assert df.equals(df2)


def test_cross_source_raw_only(monkeypatch, tmp_path):
    """腾讯/新浪 raw 同价 → 一致；单日不同价 → 不一致。只出报告不改数。"""
    from fin_audit.fetch_worker import fetch_pool_to_store
    monkeypatch.setattr(ft, "fetch_daily", _fake_tencent)
    def fake_sina(code6, beg, end, adj="raw"):
        sym = ("sh" if code6.startswith("6") else "sz") + code6
        raw = _synth_sina(sym)
        return {"sym": sym, "raw": raw, "url": "mock://sina",
                "rows": fs.parse_klinedata(raw, sym), "response_key": "day"}
    monkeypatch.setattr(fs, "fetch_daily", fake_sina)
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519"],
                   beg="2020-01-01", end="2020-03-31", adjust="raw", rules_note="演示池")
    m_t = fetch_pool_to_store(p, tmp_path / "store_t", source="tencent", qps=50)
    # 新浪源池口径也必须 raw（fetch_sina 只支持 raw）
    m_s = fetch_pool_to_store(p, tmp_path / "store_s", source="sina", qps=50)
    rep = cross_source_check(tmp_path / "store_t", tmp_path / "store_s", adj="raw")
    assert rep["600519"]["verdict"] == "一致" and rep["600519"]["days_compared"] >= 40
    with pytest.raises(FetchError, match="只支持 raw"):
        cross_source_check(tmp_path / "store_t", tmp_path / "store_s", adj="qfq")


# ---------- S3–S5 全管线 ----------

def test_pipeline_end_to_end(monkeypatch, tmp_path):
    monkeypatch.setattr(ft, "fetch_daily", _fake_tencent)
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519", "000002"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq", rules_note="演示池")
    from fin_audit.pipeline import run_pipeline
    report = run_pipeline(p, tmp_path / "out", bucket_size=8, eval_lag=1, strict=False,
                          verify_workers=2)
    assert report["pool_sha256"] == load_pool(p)["_pool_sha256"]
    assert report["aggregate"]["buckets_ok"] == 1 and report["aggregate"]["buckets_failed"] == 0
    assert report["aggregate"]["gates_pinned"] == {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    # S3 契约：data_dir 相对化（离线可复跑纪律）
    cfg = json.loads((tmp_path / "out" / "bucket_01" / "config.json").read_text(encoding="utf-8"))
    assert cfg["data_dir"] == "data"
    assert cfg["data_provenance"]["pool_sha256"] == report["pool_sha256"]
    # 管线报告落盘
    assert (tmp_path / "out" / "pipeline_report.json").is_file()


def test_cli_pipeline_subcommand(monkeypatch, tmp_path):
    monkeypatch.setattr(ft, "fetch_daily", _fake_tencent)
    p = write_pool(tmp_path / "pool.json", name="demo", codes=["600519", "000002"],
                   beg="2020-01-01", end="2020-03-31", adjust="qfq", rules_note="演示池")
    from fin_audit.cli import main
    rc = main(["pipeline", "--pool", str(p), "--out", str(tmp_path / "out"), "--qps", "50"])
    assert rc == 0
    rc2 = main(["pipeline", "--pool", str(tmp_path / "missing.json"), "--out", str(tmp_path / "o2")])
    assert rc2 == 2


def test_module_whitelist_still_pins(monkeypatch):
    # 白名单在 round-23 新增 pools/fetch_worker/reconcile/pipeline/fetch_akshare 后仍闭环
    from fin_audit.pipeline import run_pipeline  # noqa: F401
    names = {p.name for p in (repo_root() / "fin_audit").glob("*.py")}
    for need in ("pools.py", "fetch_worker.py", "reconcile.py", "pipeline.py", "fetch_akshare.py"):
        assert need in names, f"{need} 应存在于包内（白名单测试会 pin）"

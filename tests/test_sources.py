# -*- coding: utf-8 -*-
"""test_sources.py — round-22 多源注册表 + 整单 fail-over 轮换验收。

口径纪律锚点（round-11）：一份契约只能有一个来源——轮换是整单切换，不做资产级混源；
所有测试零联网（monkeypatch + 合成字节）。
"""
import json

import pytest

fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")

from fastapi.testclient import TestClient   # noqa: E402

import fin_audit.fetch_sina as fs           # noqa: E402
import fin_audit.fetch_tencent as ft        # noqa: E402
import fin_audit.sources as src             # noqa: E402
from fin_audit.web import app               # noqa: E402

client = TestClient(app)


def _jsonp(rows: list[list]) -> bytes:
    body = json.dumps([{"day": d, "open": o, "high": h, "low": l,
                        "close": c, "volume": v} for d, o, h, l, c, v in rows],
                      ensure_ascii=False)
    return ("/*<script>location.href='//sina.com';</script>*/\nvar _s=(" + body + ");").encode()


SAMPLE = _jsonp([["2020-01-02", "32.50", "33.00", "32.10", "32.80", "123456"],
                 ["2020-01-03", "32.80", "33.50", "32.60", "33.20", "130000"],
                 ["2020-01-06", "33.20", "33.30", "32.40", "32.90", "110000"]])


def _synth_raw(sym: str, n_days: int = 46, beg: str = "2020-01-01") -> bytes:
    import datetime as _dt
    d0 = _dt.date.fromisoformat(beg)
    days, d = [], d0
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += _dt.timedelta(days=1)
        rows = [[dstr, f"{10 + i * 0.01:.2f}", f"{10.8 + i * 0.01:.2f}",
                 f"{10.1 + i * 0.01:.2f}", f"{10.5 + i * 0.01:.2f}",
                 f"{100000 + i}"] for i, dstr in enumerate(days)]
    return _jsonp(rows)


# ---------- 新浪解析层（离线） ----------

def test_sina_parse_jsonp():
    rows = fs.parse_klinedata(SAMPLE, "sz000002")
    assert len(rows) == 3 and rows[0]["close"] == pytest.approx(32.80)
    assert [r["date"] for r in rows] == sorted(r["date"] for r in rows)


def test_sina_parse_null_and_bad():
    null_body = b"/*<script>x</script>*/\nvar _s=(null);"
    with pytest.raises(fs.FetchError, match="null"):
        fs.parse_klinedata(null_body, "sz000002")
    empty = _jsonp([])
    with pytest.raises(fs.FetchError, match="0 行"):
        fs.parse_klinedata(empty, "sz000002")
    dup = _jsonp([["2020-01-02", "1", "1", "1", "1", "1"],
                  ["2020-01-02", "1", "1", "1", "1", "1"]])
    with pytest.raises(fs.FetchError, match="重复日期"):
        fs.parse_klinedata(dup, "sz000002")


def test_sina_raw_only():
    with pytest.raises(fs.FetchError, match="只支持未复权"):
        fs.fetch_daily("600519", "2020-01-01", "2020-03-31", "qfq")


def test_sina_window_filtered():
    # 网络函数不打真网：patch urlopen，验证窗口过滤逻辑
    import urllib.request
    class FakeResp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return _synth_raw("sh600519", 10, "2020-01-01")
    orig = urllib.request.urlopen
    urllib.request.urlopen = lambda req, timeout=30: FakeResp()
    try:
        got = fs.fetch_daily("600519", "2020-01-02", "2020-01-10", "raw")
        assert all("2020-01-02" <= r["date"] <= "2020-01-10" for r in got["rows"])
    finally:
        urllib.request.urlopen = orig


# ---------- 轮换层（整单 fail-over，零联网） ----------

def test_auto_failover_to_sina(monkeypatch, tmp_path):
    """腾讯拥堵 → 整单切新浪：provenance 记录实际来源，失败清单入账。"""
    def tencent_fail(*a, **k):
        raise ft.FetchError("模拟拥堵 ECONNRESET")
    def sina_ok(code6, beg, end, adj="raw"):
        sym = ("sh" if code6.startswith("6") else "sz") + code6
        raw = _synth_raw(sym)
        return {"sym": sym, "raw": raw, "url": "https://mock/sina", "rows": fs.parse_klinedata(raw, sym),
                "response_key": "day"}
    monkeypatch.setattr(ft, "fetch_daily", tencent_fail)
    monkeypatch.setattr(fs, "fetch_daily", sina_ok)
    got = src.resolve_source(["600519", "000002"], "2020-01-01", "2020-03-31", "raw",
                             tmp_path / "c", source="auto")
    assert got["source_id"] == "sina"
    assert "tencent" in got["failover_errors"]
    assert got["staging_summary"]["assets"] == 2


def _synth_qfq(sym: str, n_days: int = 46, beg: str = "2020-01-01") -> bytes:
    """合成腾讯 fqkline 响应（n 个交易日，周末跳过）。"""
    import datetime as _dt
    d0 = _dt.date.fromisoformat(beg)
    days, d = [], d0
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += _dt.timedelta(days=1)
    rows = [[dstr, f"{10 + i * 0.01:.2f}", f"{10.5 + i * 0.01:.2f}",
             f"{10.8 + i * 0.01:.2f}", f"{10.1 + i * 0.01:.2f}",
             f"{100000 + i}"] for i, dstr in enumerate(days)]
    return json.dumps({"data": {sym: {"qfqday": rows}}}).encode()


def test_auto_qfq_uses_tencent_only(monkeypatch, tmp_path):
    """qfq 候选只有腾讯（口径绑定）——新浪不在候选，混源不可能发生。"""
    called = {}
    def tencent_ok(code6, beg, end, adj="qfq"):
        called["tencent"] = True
        sym = ("sh" if code6.startswith("6") else "sz") + code6
        raw = _synth_qfq(sym)
        return {"sym": sym, "raw": raw, "url": "mock", "rows": ft.parse_fqkline(raw, sym, "qfq"),
                "response_key": "qfqday"}
    monkeypatch.setattr(ft, "fetch_daily", tencent_ok)
    got = src.resolve_source(["600519", "000002"], "2020-01-01", "2020-03-31", "qfq",
                             tmp_path / "c", source="auto")
    assert got["source_id"] == "tencent"
    assert called.get("tencent") is True


def test_source_caliber_mismatch_rejected():
    with pytest.raises(src.FetchError, match="不支持口径"):
        src.source_candidates("sina", "qfq")
    with pytest.raises(src.FetchError, match="未知数据源"):
        src.source_candidates("eastmoney", "raw")


def test_endpoint_source_param_validation():
    r = client.post("/api/v1/fetch", data={"symbols": "600519", "beg": "2020-01-01",
                                           "end": "2020-03-31", "adj": "qfq", "source": "sina"})
    assert r.status_code == 400
    assert "不支持口径" in r.json()["detail"]

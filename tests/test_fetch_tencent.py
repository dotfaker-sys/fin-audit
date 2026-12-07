# -*- coding: utf-8 -*-
"""test_fetch_tencent.py — round-19 在线抓取层（腾讯源）验收。

纪律对齐：
  - 测试零联网：解析用已存 fixture 字节；端点测试 monkeypatch fetch_daily。
  - 出生证：fetch_provenance.json 必须随契约归档、进 report 哈希账目。
  - 口径红线：响应必须声明 source=tencent.ifzq.fqkline + 数据商绑定口径。
  - 门状态：任何端点不出现 OPEN。
"""
import json
import time
from pathlib import Path

import pytest

fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")

from fastapi.testclient import TestClient   # noqa: E402

import fin_audit.fetch_tencent as ft        # noqa: E402
from fin_audit._paths import repo_root      # noqa: E402
import fin_audit.web as webmod              # noqa: E402
from fin_audit.web import app               # noqa: E402

HERE = Path(__file__).resolve().parent
client = TestClient(app)

FIXTURE = (HERE / "fixtures" / "fqkline_sample.json").read_bytes()


def _make_raw(sym: str, n_days: int = 46, beg: str = "2020-01-01") -> bytes:
    """确定性合成 fqkline 响应字节（n 个交易日，周末跳过）——零联网测试用。"""
    import datetime as _dt
    d0 = _dt.date.fromisoformat(beg)
    days, d = [], d0
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += _dt.timedelta(days=1)
    rows = [[dstr, f"{10 + i * 0.01:.2f}", f"{10.5 + i * 0.01:.2f}",
             f"{10.8 + i * 0.01:.2f}", f"{10.1 + i * 0.01:.2f}",
             f"{100000 + i}.00"] for i, dstr in enumerate(days)]
    return json.dumps({"code": 0, "data": {sym: {"qfqday": rows}}}).encode()


# ---------- 解析层（离线） ----------

def test_parse_fqkline_reads_fixture():
    rows = ft.parse_fqkline(FIXTURE, "sz000002", "qfq")
    assert len(rows) == 4
    assert rows[0]["date"] == "2020-01-02" and rows[0]["close"] == pytest.approx(32.80)
    assert rows[-1]["date"] == "2020-01-07"
    assert [r["date"] for r in rows] == sorted(r["date"] for r in rows)


def test_parse_fqkline_rejects_empty_and_bad_rows():
    empty = json.dumps({"data": {"sz000002": {"qfqday": []}}}).encode()
    with pytest.raises(ft.FetchError, match="0 行"):
        ft.parse_fqkline(empty, "sz000002", "qfq")
    short = json.dumps({"data": {"sz000002": {"qfqday": [["2020-01-02", "32.5"]]}}}).encode()
    with pytest.raises(ft.FetchError, match="不足 6 个字段|字段不足"):
        ft.parse_fqkline(short, "sz000002", "qfq")
    dup = json.dumps({"data": {"sz000002": {"qfqday": [
        ["2020-01-02", "1", "2", "3", "0.9", "1"],
        ["2020-01-02", "1", "2", "3", "0.9", "1"]]}}}).encode()
    with pytest.raises(ft.FetchError, match="重复日期"):
        ft.parse_fqkline(dup, "sz000002", "qfq")


def test_daily_to_returns_math():
    rows = ft.parse_fqkline(FIXTURE, "sz000002", "qfq")
    rets = ft.daily_to_returns(rows)
    assert len(rets) == len(rows) - 1                  # 首日无前收盘 → 跳过
    assert rets[0][0] == "2020-01-03"
    assert rets[0][1] == pytest.approx(33.20 / 32.80 - 1.0)
    assert rets[1][1] == pytest.approx(32.90 / 33.20 - 1.0)


def test_code_and_window_validation():
    assert ft._norm_code("sh600519") == "600519"
    assert ft._norm_code("SZ000002") == "000002"
    assert ft.pfx("600519") == "sh" and ft.pfx("000002") == "sz"
    with pytest.raises(ft.FetchError, match="不合法"):
        ft._norm_code("60051a")
    with pytest.raises(ft.FetchError, match="早于"):
        ft._validate_window("2020-12-31", "2020-01-01")
    with pytest.raises(ft.FetchError, match="未来"):
        ft._validate_window("2020-01-01", "2999-01-01")
    with pytest.raises(ft.FetchError, match="跨度"):
        ft._validate_window("2010-01-01", "2020-12-31")


# ---------- 端点层（monkeypatch 抓取，全程零联网） ----------

def _fake_fetch(code6: str, beg: str, end: str, adj: str = "qfq") -> dict:
    sym = ft.pfx(code6) + code6
    raw = _make_raw(sym)
    rows = ft.parse_fqkline(raw, sym, adj)
    return {"sym": sym, "raw": raw, "url": f"https://web.ifzq.gtimg.cn/mock/{sym}",
            "rows": rows, "response_key": ft.RESP_KEY[adj]}


@pytest.fixture(scope="module")
def fetched_staging():
    orig = ft.fetch_daily
    ft.fetch_daily = _fake_fetch
    try:
        r = client.post("/api/v1/fetch",
                        data={"symbols": "600519, 000002", "beg": "2020-01-01",
                              "end": "2020-03-31", "adj": "qfq", "eval_lag": "1"})
        assert r.status_code == 200, r.text
        return r.json()
    finally:
        ft.fetch_daily = orig


def test_fetch_endpoint_contract_and_birth_certificate(fetched_staging):
    body = fetched_staging
    assert body["source"] == "tencent.ifzq.fqkline"
    assert body["adjust_method"] == "qfq"
    assert body["codes"] == ["600519", "000002"]
    assert body["assets"] == 2
    assert len(body["per_code"]) == 2
    for e in body["per_code"]:
        assert len(e["response_bytes_sha256"]) == 64
    # 口径红线必须出现在 warnings（数据商绑定声明）
    assert any("数据商绑定" in w for w in body["warnings"])
    assert any("HAND_PICKED_POOL_ONLY" in w for w in body["warnings"])
    # 预览曲线数据（round-19 ②：上传/抓取阶段即可画图）
    ps = body["preview_series"]
    assert ps["truncated"] is False
    assert {a["asset_id"] for a in ps["assets"]} == {"600519", "000002"}
    for a in ps["assets"]:
        assert len(a["dates"]) == len(a["rets"]) == 45   # 46 根日线 → 45 个收益


def test_birth_certificate_archived_and_pinned_in_config(fetched_staging):
    sid = fetched_staging["staging_id"]
    r = client.post("/api/v1/jobs", data={"source": "staging", "sid": sid,
                                          "strict": "true"})
    assert r.status_code == 200, r.text
    jid = r.json()["job_id"]
    job = client.get(f"/api/v1/jobs/{jid}").json()
    deadline = time.time() + 240
    while time.time() < deadline and job["state"] == "running":
        time.sleep(1)
        job = client.get(f"/api/v1/jobs/{jid}").json()
    assert job["state"] == "done", job
    rep = client.get(f"/api/v1/runs/{job['exec_id']}").json()
    assert rep["hash_check"]["ok"] is True
    assert {g: rep["gates"][g] for g in ("F", "D", "D1")} == {
        "F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    # 出生证随执行记录归档：契约目录内有 fetch_provenance.json 全文
    exec_dir = webmod.RUNS_ROOT / job["exec_id"]
    prov = json.loads((exec_dir / "data" / "fetch_provenance.json").read_text(encoding="utf-8"))
    assert prov["schema"] == "fin_audit_data_provenance/v2"
    assert prov["dataset"]["source"] == "tencent.ifzq.fqkline"
    assert all(a["source_verifiable"] is True for a in prov["assets"])
    # 出生证摘要钉进 config（config 进哈希账目 inputs/verify_config.json）
    cfg = json.loads((exec_dir / "config.json").read_text(encoding="utf-8"))
    dp = cfg["data_provenance"]
    assert dp["source"] == "tencent.ifzq.fqkline" and dp["source_verifiable"] is True
    assert dp["adjust_method"] == "qfq"
    assert len(dp["per_code"]) == 2
    for e in dp["per_code"]:
        assert len(e["response_bytes_sha256"]) == 64
    assert "fetch_provenance.json" in dp["birth_certificate_file"]


def test_fetch_endpoint_input_validation():
    for data, needle in [
        ({"symbols": "60051a", "beg": "2020-01-01", "end": "2020-03-31"}, "不合法"),
        ({"symbols": "600519", "beg": "2020-12-31", "end": "2020-01-01"}, "早于"),
        ({"symbols": "600519", "beg": "2010-01-01", "end": "2020-12-31"}, "跨度"),
        ({"symbols": "600519", "beg": "2020-01-01", "end": "2020-03-31", "adj": "naive"}, "复权口径"),
        ({"symbols": "600519,600519", "beg": "2020-01-01", "end": "2020-03-31"}, "重复代码"),
        ({"symbols": ",".join(f"60051{i}" for i in range(9)),
          "beg": "2020-01-01", "end": "2020-03-31"}, "1..8"),
    ]:
        r = client.post("/api/v1/fetch", data=data)
        assert r.status_code == 400, (data, r.text)
        assert needle in r.json()["detail"], (data, r.text)


def test_fixture_demo_job_runs():
    r = client.post("/api/v1/jobs", data={"source": "fixture", "strict": "true"})
    assert r.status_code == 200, r.text
    jid = r.json()["job_id"]
    job = client.get(f"/api/v1/jobs/{jid}").json()
    deadline = time.time() + 240
    while time.time() < deadline and job["state"] == "running":
        time.sleep(1)
        job = client.get(f"/api/v1/jobs/{jid}").json()
    assert job["state"] == "done", job
    assert "合成面板" in job["label"] and "非真实数据" in job["label"]
    assert job["gates"] == {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    # 完成态各站终态回写（round-18 修复延续）
    assert set(job["stages"].values()) == {"PASS"}


def test_jobs_source_unknown_rejected():
    r = client.post("/api/v1/jobs", data={"source": "wat"})
    assert r.status_code == 400
    assert "staging、upload 或 fixture" in r.json()["detail"]

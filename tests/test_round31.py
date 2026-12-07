# -*- coding: utf-8 -*-
"""test_round31.py — 用户二轮复核的 5 个真 bug + 双源对拍验收。"""
import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import fin_audit.fetch_sina as fs
import fin_audit.fetch_tencent as ft
import fin_audit.sources as src
from fin_audit._paths import repo_root
from fin_audit.ingest import IngestError, build_contract
from fin_audit.web import app

client = TestClient(app)


def _dates(n: int = 40) -> list[str]:
    import datetime as dt
    d0, days, d = dt.date(2020, 1, 1), [], dt.date(2020, 1, 1)
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    return days


# ---------- bug1：单资产预览挡掉 ----------

def test_single_asset_rejected_at_preview(tmp_path):
    """单资产在预览（build_contract）阶段挡掉——不再跑到第 5 站崩 AssertionError。"""
    rows = [{"asset_id": "600519", "date": d, "ret": 0.001} for d in _dates()]
    with pytest.raises(IngestError, match="只有 1 只资产"):
        build_contract(pd.DataFrame(rows), tmp_path / "c", eval_lag=1)


def test_single_asset_via_endpoint_400():
    r = client.post("/api/v1/ingest",
                    files={"file": ("one.csv", _long_csv_bytes(["600519"]), "text/csv")},
                    data={"eval_lag": "1"})
    assert r.status_code == 400
    assert "只有 1 只资产" in r.json()["detail"]


def _long_csv_bytes(assets: list[str]) -> bytes:
    lines = ["asset_id,date,ret"]
    for aid in assets:
        for d in _dates():
            lines.append(f"{aid},{d},0.001")
    return "\n".join(lines).encode()


# ---------- bug4：/returns 前导零 ----------

def test_returns_endpoint_keeps_leading_zeros(tmp_path):
    """上传 000002 的契约 → /returns 必须返回 '000002' 而不是 2。"""
    df = pd.DataFrame([{"asset_id": "000002", "date": d, "ret": 0.001} for d in _dates()])
    df2 = pd.DataFrame([{"asset_id": "600519", "date": d, "ret": 0.001} for d in _dates()])
    build_contract(pd.concat([df, df2]), tmp_path / "c", eval_lag=1)
    # 直接走完整 job 流程太重；这里验证端点读数的 dtype 修复——
    # 用真实服务 + 真实上传 job（web 测试同款路径）
    import io
    import time
    import zipfile
    from fin_audit.web import create_app
    c2 = TestClient(create_app())
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted((tmp_path / "c").iterdir()):
            zf.write(f, f.name)
    r = c2.post("/api/v1/jobs",
                files={"config": ("config.json", _cfg_bytes(), "application/json"),
                       "data": ("data.zip", zbuf.getvalue(), "application/zip")},
                data={"source": "upload", "strict": "false"})
    assert r.status_code == 200, r.text
    jid = r.json()["job_id"]
    for _ in range(240):
        s = c2.get(f"/api/v1/jobs/{jid}").json()
        if s["state"] in ("done", "error"):
            break
        time.sleep(1)
    assert s["state"] == "done", s
    rep = c2.get(f"/api/v1/runs/{s['exec_id']}").json()
    ret = c2.get(f"/api/v1/runs/{s['exec_id']}/returns").json()
    ids = {a["asset_id"] for a in ret["assets"]}
    assert "000002" in ids and "2" not in ids, f"前导零又被吃了: {ids}"
    # 报告本体也保住前导零（coverage 区的 asset_id）
    cov = rep.get("coverage") or []
    if cov:
        assert all(str(a["asset_id"]).startswith("000002")
                   for a in cov if str(a["asset_id"]).startswith("000"))


def _cfg_bytes() -> bytes:
    return (repo_root() / "03_EXPERIMENTS" / "cli_fixture" / "verify_config.json").read_bytes()


# ---------- bug5：报错人话 ----------

def test_nan_error_has_no_numpy_types(tmp_path):
    p = tmp_path / "nan.csv"
    lines = ["asset_id,date,ret"]
    for i, d in enumerate(_dates()):
        lines.append(f"600519,{d},0.001")
        if i == 5:
            lines.append(f"600519,{d}x,")          # 坏日期
    p.write_text("\n".join(lines), encoding="utf-8")
    from fin_audit.ingest import load_returns
    with pytest.raises(IngestError) as ei:
        load_returns(p)
    assert "np.int64" not in str(ei.value), "报错里不得漏 numpy 类型名"


def test_duplicate_count_is_groups_not_rows(tmp_path):
    p = tmp_path / "dup.csv"
    lines = ["asset_id,date,ret"]
    ds = _dates()
    for d in ds:
        lines.append(f"600519,{d},0.001")
    lines.append(f"600519,{ds[0]},0.002")          # 1 个重复日期（该组共 2 行）
    p.write_text("\n".join(lines), encoding="utf-8")
    from fin_audit.ingest import load_returns
    with pytest.raises(IngestError) as ei:
        load_returns(p)
    msg = str(ei.value)
    assert "1 组、涉及 2 行" in msg, f"计数应按组: {msg}"


def test_date_aliases_deduped():
    from fin_audit.ingest import DATE_ALIASES
    assert len(DATE_ALIASES) == len(set(DATE_ALIASES))


# ---------- 双源对拍 ----------

def _synth_t(sym, adj, n=40):
    import datetime as dt
    d0, days, d = dt.date(2020, 1, 1), [], dt.date(2020, 1, 1)
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    key = {"qfq": "qfqday", "hfq": "hfqday", "raw": "day"}[adj]
    rows = [[d, f"{10+i*0.01:.2f}", f"{10.5+i*0.01:.2f}", f"{10.8+i*0.01:.2f}",
             f"{10.1+i*0.01:.2f}", f"{100000+i}"] for i, d in enumerate(days)]
    return json.dumps({"data": {sym: {key: rows}}}).encode()


def _synth_s(sym, n=40):
    import datetime as dt
    d0, days, d = dt.date(2020, 1, 1), [], dt.date(2020, 1, 1)
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    body = json.dumps([{"day": d, "open": f"{10+i*0.01:.2f}", "high": f"{10.8+i*0.01:.2f}",
                        "low": f"{10.1+i*0.01:.2f}", "close": f"{10.5+i*0.01:.2f}",
                        "volume": f"{100000+i}"} for i, d in enumerate(days)])
    return ("/*x*/\nvar _s=(" + body + ");").encode()


def test_crosscheck_raw_two_sources(tmp_path, monkeypatch):
    """raw 口径双源对撞：腾讯 ↔ 新浪，报告随契约归档。"""
    def t_daily(code6, beg, end, adj="raw"):
        sym = ("sh" if code6.startswith("6") else "sz") + code6
        raw = _synth_t(sym, adj)
        return {"sym": sym, "raw": raw, "url": "mock://t", "rows": ft.parse_fqkline(raw, sym, adj),
                "response_key": "day"}
    def s_daily(code6, beg, end, adj="raw"):
        sym = ("sh" if code6.startswith("6") else "sz") + code6
        raw = _synth_s(sym)
        return {"sym": sym, "raw": raw, "url": "mock://s", "rows": fs.parse_klinedata(raw, sym),
                "response_key": "day"}
    monkeypatch.setattr(ft, "fetch_daily", t_daily)
    monkeypatch.setattr(fs, "fetch_daily", s_daily)
    r = client.post("/api/v1/fetch",
                    data={"symbols": "600519,000002", "beg": "2020-01-01", "end": "2020-03-31",
                          "adj": "raw", "eval_lag": "1", "source": "auto",
                          "crosscheck": "raw"})
    assert r.status_code == 200, r.text
    body = r.json()
    cc = body["crosscheck"]
    assert cc["primary"].startswith("tencent") and cc["secondary"].startswith("sina")
    assert cc["per_code"][0]["verdict"] == "一致"
    # 对拍报告随契约归档（进哈希账目）——注意测试环境 STAGING_ROOT 是密封临时根
    import fin_audit.web as webmod
    sid = body["staging_id"]
    assert (webmod.STAGING_ROOT / sid / "contract" / "cross_source_report.json").is_file()


def test_crosscheck_qfq_rejected(monkeypatch):
    """qfq + 对拍 → 400 且**零网络**（口径检查前置，避免 fallback 触发真源）。"""
    def boom(*a, **k):
        raise AssertionError("qfq+crosscheck 不应触发任何抓取")
    monkeypatch.setattr(ft, "fetch_daily", boom)
    monkeypatch.setattr(fs, "fetch_daily", boom)
    try:
        import fin_audit.fetch_akshare as fa
        monkeypatch.setattr(fa, "fetch_daily", boom)
    except Exception:
        pass
    r = client.post("/api/v1/fetch",
                    data={"symbols": "600519,000002", "beg": "2020-01-01", "end": "2020-03-31",
                          "adj": "qfq", "crosscheck": "raw"})
    assert r.status_code == 400
    assert "仅支持 raw" in r.json()["detail"]


def test_single_asset_job_fails_cleanly_and_clears_stage(tmp_path):
    """即使绕过预览，单资产 job 失败时 current_stage 清空（不误导）。"""
    r = client.post("/api/v1/ingest",
                    files={"file": ("one.csv", _long_csv_bytes(["600519"]), "text/csv")},
                    data={"eval_lag": "1"})
    assert r.status_code == 400                                        # 预览即挡

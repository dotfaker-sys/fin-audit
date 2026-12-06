# -*- coding: utf-8 -*-
"""test_web.py — 最小 Web 工作台（round-14）。

端到端：上传收益 CSV → 后台五站 → 轮询到 done → 门状态硬钉 + 阶段 + 报告可下载。
importorskip：审计核心环境（无 [web] 依赖）自动跳过，核心锁定不动。
"""
import time

import pytest

fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")

from fastapi.testclient import TestClient   # noqa: E402

from fin_audit._paths import repo_root      # noqa: E402
from fin_audit.web import app               # noqa: E402

client = TestClient(app)


def _wide_csv_bytes(n_days: int = 40) -> bytes:
    import numpy as np
    dates = __import__("pandas").bdate_range("2024-01-02", periods=n_days).strftime("%Y-%m-%d")
    rng = np.random.default_rng(11)
    lines = ["date,AAA,BBB"] + [
        f"{d},{rng.normal(0.001, 0.02):.6f},{rng.normal(0.0, 0.015):.6f}" for d in dates]
    return ("\n".join(lines) + "\n").encode("utf-8")


def test_index_shows_boundary_banner():
    r = client.get("/")
    assert r.status_code == 200
    assert "绿灯只裁" in r.text and "F=NOT_OPEN" in r.text
    assert "不输出买卖信号" in r.text


def test_upload_rejects_non_csv():
    r = client.post("/audit", files={"file": ("x.txt", b"date,AAA\n2024-01-02,0.01\n")},
                    data={"eval_lag": "1"})
    assert r.status_code == 400 and ".csv" in r.json()["detail"]


def test_full_audit_job_end_to_end():
    r = client.post("/audit", files={"file": ("returns.csv", _wide_csv_bytes())},
                    data={"eval_lag": "1"})
    assert r.status_code == 202, r.text
    job_id = r.json()["job_id"]
    # 轮询至 done（verify 五站 + 封板电池在测试环境数十秒级；上限放宽）
    deadline = time.time() + 600
    payload = None
    while time.time() < deadline:
        s = client.get(f"/jobs/{job_id}/status").json()
        if s["state"] in ("done", "error"):
            payload = s
            break
        time.sleep(1)
    assert payload is not None and payload["state"] == "done", payload
    assert {k: payload["gates"][k] for k in ("F", "D", "D1")} == \
        {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    assert len(payload["stages"]) == 5
    assert payload["hash"]["ok"] is True
    assert payload["provenance"]["fixture"] is False        # 真实 ingest 数据不被误标
    # 报告可下载
    md = client.get(f"/jobs/{job_id}/report.md")
    js = client.get(f"/jobs/{job_id}/report.json")
    assert md.status_code == 200 and js.status_code == 200
    assert "fin-audit" in md.text and '"gates"' in js.text


def test_error_job_surfaces_actionable_message():
    tiny = b"date,AAA\n2024-01-02,0.01\n2024-01-03,0.02\n"   # 数据不足默认配置
    r = client.post("/audit", files={"file": ("tiny.csv", tiny)}, data={"eval_lag": "1"})
    assert r.status_code == 202
    job_id = r.json()["job_id"]
    deadline = time.time() + 60
    while time.time() < deadline:
        s = client.get(f"/jobs/{job_id}/status").json()
        if s["state"] in ("done", "error"):
            break
        time.sleep(0.5)
    assert s["state"] == "error" and "数据不足" in s["error"]


def test_unknown_job_404():
    assert client.get("/jobs/nope/status").status_code == 404
    assert client.get("/jobs/nope").status_code == 404
    assert client.get("/jobs/nope/report.md").status_code == 404

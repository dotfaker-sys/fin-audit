# -*- coding: utf-8 -*-
"""test_web.py — 全功能展示层后端 + SPA（round-18 可信工作台）。

验收驱动（用户 Round-18 工单）：
  P0-1 执行身份：同输入同内容指纹；执行记录不覆盖历史（exec 句柄）；归档配置
       data_dir 相对化 → 可在 run 目录离线复跑。
  P0-3 Job Center：异步五站进度 → 轮询至 done → 跳转执行记录。
  验收硬项保留：zip-slip/symlink/超限拒绝、data_dir 受控、原字节下载、
  DELETE fail-closed、SPA 回退、门状态任何端点不出现 OPEN。
"""
import io
import json
import time
import zipfile
from pathlib import Path

import pytest

fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")

from fastapi.testclient import TestClient   # noqa: E402

import fin_audit.web as webmod              # noqa: E402
from fin_audit._paths import repo_root      # noqa: E402
from fin_audit.web import app               # noqa: E402

client = TestClient(app)
DG = repo_root() / "03_EXPERIMENTS"


def _fixture_zip(tmp_path: Path) -> Path:
    src = DG / "panel_fixture"
    zpath = tmp_path / "data.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(src.iterdir()):
            if f.is_file():
                zf.write(f, f.name)
    return zpath


def _config_file(tmp_path: Path) -> Path:
    dst = tmp_path / "config.json"
    dst.write_bytes((DG / "cli_fixture" / "verify_config.json").read_bytes())
    return dst


def _wait_job(jid: str, timeout: float = 240) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        s = client.get(f"/api/v1/jobs/{jid}").json()
        if s["state"] in ("done", "error"):
            return s
        time.sleep(1)
    raise TimeoutError(f"job {jid} 未在 {timeout}s 内完成")


@pytest.fixture(scope="module")
def verified_run(tmp_path_factory):
    """走 Job Center 全链路：上传 → 异步五站 → 执行记录。"""
    tmp = tmp_path_factory.mktemp("verify")
    r = client.post("/api/v1/jobs",
                    files={"config": ("config.json", _config_file(tmp).read_bytes(), "application/json"),
                           "data": ("data.zip", _fixture_zip(tmp).read_bytes(), "application/zip")},
                    data={"source": "upload", "strict": "false"})
    assert r.status_code == 200, r.text
    jid = r.json()["job_id"]
    job = _wait_job(jid)
    assert job["state"] == "done", job
    # 五站进度已被回调记录（Job Center 验收）
    assert set(job["stages"]) >= {"d_gate", "d4_sealed", "panel_split", "statistics", "aggregation"}
    return {"job": job, "run_id": job["exec_id"],
            "content_run_id": job["exec_id"].split("-")[0] if "-" in job["exec_id"] else job["exec_id"],
            "rc": job["rc"], "gates": job["gates"], "hash_check": job["hash_check"]}


def test_health_pins_gates():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["gates"] == {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    assert "只裁内部一致性" in body["disclaimer"]


def test_job_progress_stages_recorded(verified_run):
    """P0-3 验收：五站进度被逐一记录（含 RUNNING 轨迹的最终态）。"""
    stages = verified_run["job"]["stages"]
    for name in ("d_gate", "d4_sealed", "panel_split", "statistics", "aggregation"):
        assert name in stages, f"站 {name} 未被进度回调记录"


def test_verify_gates_and_rc(verified_run):
    assert verified_run["rc"] == 0
    assert verified_run["gates"]["F"] == "NOT_OPEN"
    assert verified_run["gates"]["D"] == "BLOCKED"
    assert verified_run["gates"]["D1"] == "PENDING"


def test_execution_records_not_overwritten(tmp_path_factory):
    """P0-1 验收：同一输入两次执行 → 同内容指纹、两个执行记录（历史不覆盖）。"""
    tmp = tmp_path_factory.mktemp("twice")
    cfg = _config_file(tmp).read_bytes()
    dat = _fixture_zip(tmp).read_bytes()
    ids = []
    for _ in range(2):
        r = client.post("/api/v1/jobs",
                        files={"config": ("config.json", cfg, "application/json"),
                               "data": ("data.zip", dat, "application/zip")},
                        data={"source": "upload", "strict": "false"})
        assert r.status_code == 200
        jid = r.json()["job_id"]
        job = _wait_job(jid)
        assert job["state"] == "done"
        ids.append(job["exec_id"])
    # 同内容指纹、不同执行句柄
    content = {i.rsplit("-", 1)[0] for i in ids}
    assert len(content) == 1, f"同输入内容指纹漂移: {ids}"
    assert len(set(ids)) == 2, "执行记录被覆盖（历史丢失）"
    assert client.get(f"/api/v1/runs/{ids[0]}").status_code == 200
    assert client.get(f"/api/v1/runs/{ids[1]}").status_code == 200


def test_archived_config_offline_rerun(verified_run):
    """P0-1 验收：归档 config（相对 data_dir）可在 run 目录内离线复跑。"""
    rid = verified_run["run_id"]
    run_dir = webmod.RUNS_ROOT / rid
    cfg = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
    assert cfg["data_dir"] == "data", "归档配置未相对化（临时绝对路径回归）"
    # 直接以 config-dir 相对解析验证（_resolve_data_dir 新语义）
    from fin_audit.cli import _resolve_data_dir
    resolved = _resolve_data_dir("data", config_path=run_dir / "config.json")
    assert resolved == (run_dir / "data").resolve()


def test_runs_list_filters_server_side(verified_run):
    r = client.get("/api/v1/runs?hash_ok=true&rc=0")
    assert r.status_code == 200
    items = r.json()
    assert any(i["run_id"] == verified_run["run_id"] for i in items)
    assert all(i["hash_ok"] and i["rc"] == 0 for i in items)


def test_runs_count_endpoint(verified_run):
    """P1 修复：Dashboard 的审计总数来自计数端点而非列表截断。"""
    r = client.get("/api/v1/runs/count")
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_run_detail_native_report(verified_run):
    rid = verified_run["run_id"]
    r = client.get(f"/api/v1/runs/{rid}")
    assert r.status_code == 200
    rep = r.json()
    assert rep["run_id"] == verified_run["content_run_id"]     # 报告内=内容指纹
    assert rep["boundaries"] and rep["environment"] and rep["hashes"]
    assert all(v != "OPEN" for v in rep["gates"].values())
    for st in rep["stages"]:
        assert st["status"] in ("PASS", "EXCEPTION", "SKIP")


def test_report_downloads_byte_identical(verified_run):
    rid = verified_run["run_id"]
    for name in ("report.md", "report.json"):
        r = client.get(f"/api/v1/runs/{rid}/{name}")
        stored = (webmod.RUNS_ROOT / rid / name).read_bytes()
        assert r.content == stored


def test_hashes_and_recompute(verified_run):
    rid = verified_run["run_id"]
    r = client.get(f"/api/v1/runs/{rid}/hashes")
    assert r.status_code == 200 and r.json()["hash_check"]["checked"] >= 22
    rec = client.post(f"/api/v1/runs/{rid}/recompute-hashes").json()
    assert rec["hash_check"]["ok"] is True and rec["note"]


def test_decision_channel_present(verified_run):
    """P1 修复源数据：报告五站 statistics 含 decision 通道（前端展示用）。"""
    rep = client.get(f"/api/v1/runs/{verified_run['run_id']}").json()
    stats = next(s for s in rep["stages"] if s["name"] == "statistics")
    assert "decision" in stats["channels"]
    assert stats["channels"]["decision"]["channel"] == "decision"


def test_provenance_endpoint(verified_run):
    r = client.get(f"/api/v1/runs/{verified_run['run_id']}/provenance")
    assert r.status_code == 200


def test_returns_endpoint(verified_run):
    r = client.get(f"/api/v1/runs/{verified_run['run_id']}/returns")
    assert r.status_code == 200
    body = r.json()
    assert body["rows"] > 0 and len(body["assets"]) >= 1
    for a in body["assets"]:
        assert len(a["dates"]) == len(a["rets"])


def test_csv_ingest_wizard_flow(tmp_path):
    """P0-2 验收：CSV 上传 → 暂存预览 → Job 执行 → 执行记录。"""
    csv_bytes = _wide_csv_bytes()
    r = client.post("/api/v1/ingest",
                    files={"file": ("returns.csv", csv_bytes, "text/csv")},
                    data={"eval_lag": "1"})
    assert r.status_code == 200, r.text
    preview = r.json()
    assert preview["assets"] == 2 and preview["calendar_days"] == 40
    assert any("交易日历" in w for w in preview["warnings"])
    assert any("HAND_PICKED_POOL_ONLY" in w for w in preview["warnings"])
    # staging → job
    r2 = client.post("/api/v1/jobs",
                     data={"source": "staging", "sid": preview["staging_id"], "strict": "false"})
    assert r2.status_code == 200, r2.text
    job = _wait_job(r2.json()["job_id"])
    assert job["state"] == "done" and job["rc"] == 0


def _wide_csv_bytes(n_days: int = 40) -> bytes:
    import numpy as np
    import pandas as pd
    dates = pd.bdate_range("2024-01-02", periods=n_days).strftime("%Y-%m-%d")
    rng = np.random.default_rng(13)
    lines = ["date,AAA,BBB"] + [
        f"{d},{rng.normal(0.001, 0.02):.6f},{rng.normal(0.0, 0.015):.6f}" for d in dates]
    return ("\n".join(lines) + "\n").encode("utf-8")


def test_zip_slip_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../evil.txt", "pwned")
    r = client.post("/api/v1/jobs",
                    files={"config": ("config.json", b"{}", "application/json"),
                           "data": ("data.zip", buf.getvalue(), "application/zip")},
                    data={"source": "upload", "strict": "false"})
    assert r.status_code == 400 and "穿越" in r.text


def test_symlink_member_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("link.csv")
        info.external_attr = (0o120777 << 16)
        zf.writestr(info, "/etc/passwd")
    r = client.post("/api/v1/jobs",
                    files={"config": ("config.json", b"{}", "application/json"),
                           "data": ("data.zip", buf.getvalue(), "application/zip")},
                    data={"source": "upload", "strict": "false"})
    assert r.status_code == 400 and "symlink" in r.text


def test_oversize_zip_rejected(monkeypatch):
    monkeypatch.setattr(webmod, "MAX_ZIP_BYTES", 100)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("returns.csv", "asset_id,bar_index,pred_time,eval_time,ret\n" * 200)
    r = client.post("/api/v1/jobs",
                    files={"config": ("config.json", b"{}", "application/json"),
                           "data": ("data.zip", buf.getvalue(), "application/zip")},
                    data={"source": "upload", "strict": "false"})
    assert r.status_code == 400 and "50MB" in r.text


def test_non_json_config_rejected(tmp_path):
    zpath = _fixture_zip(tmp_path)
    r = client.post("/api/v1/jobs",
                    files={"config": ("config.txt", b"{}", "application/octet-stream"),
                           "data": ("data.zip", zpath.read_bytes(), "application/zip")},
                    data={"source": "upload", "strict": "false"})
    assert r.status_code == 400 and ".json" in r.text


def test_delete_fail_closed_without_key(verified_run):
    r = client.delete(f"/api/v1/runs/{verified_run['run_id']}")
    assert r.status_code == 403


def test_spa_served_with_fallback():
    if not webmod.DIST.is_dir():
        pytest.skip("web/dist 未构建")
    idx = client.get("/")
    assert idx.status_code == 200 and "fin-audit" in idx.text
    deep = client.get("/runs/whatever")
    assert deep.status_code == 200 and "fin-audit" in deep.text


def test_env_pin_lives_in_package_init():
    src = (repo_root() / "fin_audit" / "__init__.py").read_text(encoding="utf-8")
    assert 'os.environ.setdefault("PYTHONUTF8", "1")' in src
    assert 'os.environ.setdefault("PYTHONIOENCODING", "utf-8")' in src


def test_sample_csv_download():
    """round-20 业余友好：示例 CSV 可下载（只读端点，Content-Disposition 附件）。"""
    # CI #36 教训：端点依赖的文件必须入库——干净 checkout 上没有就会 404
    asset = repo_root() / "assets" / "sample_returns.csv"
    assert asset.is_file(), "assets/sample_returns.csv 必须是入库资产（示例下载端点依赖）"
    r = client.get("/api/v1/sample-csv")
    assert r.status_code == 200, r.text
    assert "attachment" in r.headers.get("content-disposition", "")
    assert r.headers["content-type"].startswith("text/csv")
    assert b"date" in r.content[:200] or b"asset" in r.content[:200]


def test_rate_limit_429_on_write_endpoints(monkeypatch):
    """round-21 限流落地：限流打开时重量级写端点超限返回 429（测试环境默认关闭限流）。"""
    from fin_audit.web import create_app
    monkeypatch.setenv("FIN_AUDIT_RATE_LIMIT", "2/minute")
    fresh = TestClient(create_app())
    for _ in range(2):
        r = fresh.post("/api/v1/jobs", data={"source": "staging"})   # 缺 sid -> 400（快速失败路径）
        assert r.status_code == 400, r.text
    r = fresh.post("/api/v1/jobs", data={"source": "staging"})
    assert r.status_code == 429, r.text
    # 限流只作用于写端点：读端点不受影响
    assert fresh.get("/api/v1/health").status_code == 200

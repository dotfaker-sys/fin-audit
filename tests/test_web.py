# -*- coding: utf-8 -*-
"""test_web.py — 全功能展示层后端 + SPA（round-16）。

验收清单驱动（用户规范第五节）：
  - 所有页面用 cli_fixture 跑通一次（config + data.zip → verify → 五站）
  - F/D/D1 任何端点都不出现 OPEN
  - hash_check 异常时结构化返回（前端红色警告的数据源）
  - 上传 zip 的 ../、symlink、超限全部拒绝
  - report.md/json 下载与存储文件逐字节一致
  - DELETE fail-closed（未配置密钥一律 403）
  - SPA：构建产物服务 + 客户端路由回退 + 未构建诚实提示
"""
import io
import json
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
    """把 cli_fixture 的契约目录（panel_fixture）打包成 data.zip。"""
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


@pytest.fixture(scope="module")
def verified_run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("verify")
    r = client.post("/api/v1/verify",
                    files={"config": ("config.json", _config_file(tmp).read_bytes(), "application/json"),
                           "data": ("data.zip", _fixture_zip(tmp).read_bytes(), "application/zip")},
                    data={"strict": "false"})
    assert r.status_code == 200, r.text
    return r.json()


def test_health_pins_gates():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["gates"] == {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"}
    assert "只裁内部一致性" in body["disclaimer"]


def test_verify_fixture_end_to_end(verified_run):
    """验收：cli_fixture 全链路跑通一次。"""
    assert verified_run["rc"] == 0
    assert len(verified_run["stages"]) == 5
    assert verified_run["hash_check"]["ok"] is True
    # F/D/D1 任何端点都不出现 OPEN（逐态断言）
    assert verified_run["gates"]["F"] == "NOT_OPEN"
    assert verified_run["gates"]["D"] == "BLOCKED"
    assert verified_run["gates"]["D1"] == "PENDING"


def test_runs_list_and_filters(verified_run):
    r = client.get("/api/v1/runs")
    assert r.status_code == 200
    items = r.json()
    assert any(i["run_id"] == verified_run["run_id"] for i in items)
    s = next(i for i in items if i["run_id"] == verified_run["run_id"])
    assert s["stages_pass"] == 5 and s["stages_total"] == 5   # SKIP 不计入通过数
    assert s["hash_ok"] is True
    # 过滤参数生效
    ok = client.get("/api/v1/runs?hash_ok=true").json()
    assert all(i["hash_ok"] for i in ok)
    rc0 = client.get("/api/v1/runs?rc=0").json()
    assert all(i["rc"] == 0 for i in rc0)


def test_run_detail_full_report(verified_run):
    r = client.get(f"/api/v1/runs/{verified_run['run_id']}")
    assert r.status_code == 200
    rep = r.json()
    assert rep["run_id"] == verified_run["run_id"]
    assert rep["boundaries"] and rep["environment"] and rep["hashes"]
    for st in rep["stages"]:
        assert st["status"] in ("PASS", "EXCEPTION", "SKIP")


def test_report_md_download_byte_identical(verified_run):
    rid = verified_run["run_id"]
    r = client.get(f"/api/v1/runs/{rid}/report.md")
    stored = (repo_root() / "web_runs" / rid / "report.md").read_bytes()
    assert r.content == stored                                  # 验收：逐字节一致
    r2 = client.get(f"/api/v1/runs/{rid}/report.json")
    stored2 = (repo_root() / "web_runs" / rid / "report.json").read_bytes()
    assert r2.content == stored2


def test_hashes_endpoint(verified_run):
    r = client.get(f"/api/v1/runs/{verified_run['run_id']}/hashes")
    assert r.status_code == 200
    body = r.json()
    assert set(body["hashes"]) >= {"inputs", "artifacts"}
    assert body["hash_check"]["checked"] >= 22


def test_recompute_live_matches_ledger(verified_run):
    """第四站复跑纪律：现场重算与账目一致；已存报告不回改。"""
    rid = verified_run["run_id"]
    before = client.get(f"/api/v1/runs/{rid}").json()["hash_check"]
    r = client.post(f"/api/v1/runs/{rid}/recompute-hashes")
    assert r.status_code == 200, r.text
    live = r.json()["hash_check"]
    assert live["ok"] is True and live["checked"] == before["checked"]
    assert r.json()["note"]


def test_provenance_endpoint(verified_run):
    r = client.get(f"/api/v1/runs/{verified_run['run_id']}/provenance")
    assert r.status_code == 200
    assert r.json()["fixture"] is False or r.json()["fixture"] is True   # 结构存在，不预设


def test_returns_endpoint(verified_run):
    """展示层数据源：逐资产收益序列（权益/回撤/夏普排名由前端可视化）。"""
    r = client.get(f"/api/v1/runs/{verified_run['run_id']}/returns")
    assert r.status_code == 200
    body = r.json()
    assert body["rows"] > 0 and len(body["assets"]) >= 1
    for a in body["assets"]:
        assert set(a) >= {"asset_id", "dates", "rets"}
        assert len(a["dates"]) == len(a["rets"])
        assert all(isinstance(x, float) for x in a["rets"])


def test_env_pin_lives_in_package_init():
    """round-16 根因回归钉：env 钉必须在 fin_audit/__init__.py。

    缺陷史：round-14 在 web.py 加钉修了 web 路径；round-16 重写 web.py 时钉被丢，
    裸启动服务器里封板电池子进程 GBK 输出 → 父进程解码崩 → d4_sealed EXCEPTION
    （run 1f6c3a127b997b0e 实测）。根治层 = 包 __init__（CLI 裸 shell 同族一并覆盖）。
    """
    src = (repo_root() / "fin_audit" / "__init__.py").read_text(encoding="utf-8")
    assert 'os.environ.setdefault("PYTHONUTF8", "1")' in src
    assert 'os.environ.setdefault("PYTHONIOENCODING", "utf-8")' in src


def test_gates_never_open_in_any_payload(verified_run):
    rep = client.get(f"/api/v1/runs/{verified_run['run_id']}").json()
    assert all(v != "OPEN" for v in rep["gates"].values())
    for st in rep["stages"]:
        assert st["status"] != "OPEN"


def test_delete_fail_closed_without_key(verified_run):
    """验收硬项：未配置 FIN_AUDIT_API_KEY 时删除一律 403。"""
    r = client.delete(f"/api/v1/runs/{verified_run['run_id']}")
    assert r.status_code == 403


def test_delete_with_key_roundtrip(verified_run, monkeypatch):
    """删除测试置文件末位（会真删共享 run，避免影响其他钉子）。"""
    rid = verified_run["run_id"]
    monkeypatch.setenv("FIN_AUDIT_API_KEY", "test-key-123")
    bad = client.delete(f"/api/v1/runs/{rid}", headers={"X-API-Key": "wrong"})
    assert bad.status_code == 401
    ok = client.delete(f"/api/v1/runs/{rid}", headers={"X-API-Key": "test-key-123"})
    assert ok.status_code == 200 and ok.json()["deleted"] == rid
    assert client.get(f"/api/v1/runs/{rid}").status_code == 404


def test_zip_slip_rejected(tmp_path):
    """验收硬项：../ 路径穿越成员拒绝。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../evil.txt", "pwned")
    r = client.post("/api/v1/verify",
                    files={"config": ("config.json", b"{}", "application/json"),
                           "data": ("data.zip", buf.getvalue(), "application/zip")},
                    data={"strict": "false"})
    assert r.status_code == 400 and "穿越" in r.text


def test_symlink_member_rejected(tmp_path):
    """验收硬项：symlink 成员拒绝。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("link.csv")
        info.external_attr = (0o120777 << 16)          # symlink 模式位
        zf.writestr(info, "/etc/passwd")
    r = client.post("/api/v1/verify",
                    files={"config": ("config.json", b"{}", "application/json"),
                           "data": ("data.zip", buf.getvalue(), "application/zip")},
                    data={"strict": "false"})
    assert r.status_code == 400 and "symlink" in r.text


def test_oversize_zip_rejected(monkeypatch, tmp_path):
    """验收硬项：超限 zip 拒绝（monkeypatch 上限避免测试传输 50MB）。"""
    monkeypatch.setattr(webmod, "MAX_ZIP_BYTES", 100)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("returns.csv", "asset_id,bar_index,pred_time,eval_time,ret\n" * 200)
    r = client.post("/api/v1/verify",
                    files={"config": ("config.json", b"{}", "application/json"),
                           "data": ("data.zip", buf.getvalue(), "application/zip")},
                    data={"strict": "false"})
    assert r.status_code == 400 and "50MB" in r.text


def test_non_json_config_rejected(tmp_path):
    zpath = _fixture_zip(tmp_path)
    r = client.post("/api/v1/verify",
                    files={"config": ("config.txt", b"{}", "application/octet-stream"),
                           "data": ("data.zip", zpath.read_bytes(), "application/zip")},
                    data={"strict": "false"})
    assert r.status_code == 400 and ".json" in r.text


def test_spa_served_with_fallback():
    """验收：SPA 构建产物服务 + 客户端路由回退 + 骨架含标题。"""
    if not webmod.DIST.is_dir():
        pytest.skip("web/dist 未构建（本环境无前端构建产物）")
    idx = client.get("/")
    assert idx.status_code == 200 and "fin-audit" in idx.text
    deep = client.get("/runs/whatever")                  # 客户端路由直接加载 → index 回退
    assert deep.status_code == 200 and "fin-audit" in deep.text


def test_gates_never_open_in_any_payload(verified_run):
    rep = client.get(f"/api/v1/runs/{verified_run['run_id']}").json()
    assert all(v != "OPEN" for v in rep["gates"].values())
    for st in rep["stages"]:
        assert st["status"] != "OPEN"

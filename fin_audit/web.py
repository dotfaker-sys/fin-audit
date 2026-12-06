# -*- coding: utf-8 -*-
"""web.py — 全功能展示层后端（round-16；总作战计划第六阶段推进）。

架构原则（不变）：**Web 只做壳，统计仍由 CLI 完成，门状态永不改成 OPEN。**
  * 五站流水线 = run_verify()（与 CLI 同一函数）；Web 层零统计代码；
  * 三扇门由 report.py 的 GATE_STATES 常量硬钉，任何 API/页面都改不了；
  * 报告的权威形态 = 可复算的 report.json/md（本服务按字节原样下载）。

API 全集（/api/v1）：
  GET  /health                     服务、版本、门状态
  POST /verify                     multipart: config(json) + data(zip) + strict → 触发 CLI
  GET  /runs                       历史列表（?limit=&hash_ok=&rc=）
  GET  /runs/{rid}                 完整 report.json
  GET  /runs/{rid}/report.md|.json 原字节下载
  GET  /runs/{rid}/hashes          哈希账目与自检
  POST /runs/{rid}/recompute-hashes 现场重算（不改已存报告——第四站纪律）
  GET  /runs/{rid}/provenance      数据溯源
  DELETE /runs/{rid}               管理删除（fail-closed：需 FIN_AUDIT_API_KEY）

安全（验收清单硬项）：
  * data.zip 上限 50MB；解压防御 zip-slip（绝对路径/.. 组合/盘符）；
  * symlink 成员拒绝（external_attr 高位检查）；条目数/总解压尺寸上限；
  * 解压后 data_dir 强制指向受控解压目录（不信任上传 config 里的路径）；
  * DELETE 在未配置 FIN_AUDIT_API_KEY 时一律 403（不提供"未鉴权删除"）。

存储：web_runs/<report.run_id>/（**run_id 由报告内容确定性派生**——同输入同
  run_id，重跑覆盖；历史因此反映"不同输入"的轨迹，属设计语义）。每 run 存
  report.json/md + meta.json(rc/created_at/strict) + config.json + data/（原样
  契约，供 recompute 与第三方复算）。

前端：web/dist（Vite 构建）；未构建时 SPA 路由返回诚实的"未构建"提示页。
"""
from __future__ import annotations

import json
import os
import shutil
import threading
import zipfile
from datetime import datetime, timezone
from pathlib import Path

try:                                     # 可选依赖：审计核心不 import 本模块即不受影响
    from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
except ImportError as _e:                # pragma: no cover
    raise ImportError("web 界面需要可选依赖：pip install -e .[web]") from _e

from .ingest import IngestError
from .report import verify_hashes

HERE = Path(__file__).resolve().parent          # fin_audit/
REPO = HERE.parent                              # 仓库根
RUNS_ROOT = REPO / "web_runs"
DIST = HERE.parent / "web" / "dist"
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_MEMBERS = 2000
MAX_TOTAL_UNCOMPRESSED = 200 * 1024 * 1024
DISCLAIMER = "绿灯只裁内部一致性，不代表公式验真或真实金融有效性。"
NOT_BUILT_PAGE = (
    "<!doctype html><meta charset='utf-8'><title>fin-audit</title>"
    "<body style='font-family:system-ui;padding:2rem;background:#0b1220;color:#e5e7eb'>"
    "<h2>Web 前端尚未构建</h2><p>本部署只有 /api/v1 后端。构建前端：</p>"
    "<pre>cd web && npm ci && npm run build</pre>"
    f"<p style='color:#f59e0b'>{DISCLAIMER}</p></body>")


def create_app() -> FastAPI:
    app = FastAPI(title="fin-audit API", docs_url="/api/docs", redoc_url=None)
    RUNS_ROOT.mkdir(exist_ok=True)

    # ---------- 帮助函数 ----------
    def require_write_key(x_api_key: str | None, *, destructive: bool) -> None:
        """写操作鉴权：配置了 FIN_AUDIT_API_KEY 则必须匹配；DELETE 额外要求
        必须配置过密钥（fail-closed，不提供未鉴权删除）。"""
        expected = os.environ.get("FIN_AUDIT_API_KEY", "")
        if destructive and not expected:
            raise HTTPException(403, "删除功能需要配置 FIN_AUDIT_API_KEY 环境变量"
                                     "（未配置时一律拒绝——fail-closed）")
        if expected and (x_api_key or "") != expected:
            raise HTTPException(401, "X-API-Key 不匹配")

    def run_dir(rid: str) -> Path:
        if not rid or "/" in rid or "\\" in rid or rid.startswith("."):
            raise HTTPException(400, "非法 run_id")
        d = RUNS_ROOT / rid
        if not d.is_dir():
            raise HTTPException(404, "run 不存在")
        return d

    def _load_report(rid: str) -> dict:
        return json.loads((run_dir(rid) / "report.json").read_text(encoding="utf-8"))

    def _rc_of(report: dict, strict: bool) -> int:
        if not report["hash_check"]["ok"]:
            return 3
        if strict and any(s.get("status") == "EXCEPTION" for s in report["stages"]):
            return 4
        return 0

    def _summary(d: Path) -> dict:
        rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        return {
            "run_id": d.name,
            "created_at": meta["created_at"],
            "data_kind": rep["provenance"].get("data_kind", "UNKNOWN"),
            "gates": {g: rep["gates"][g] for g in ("F", "D", "D1")},
            "stages_pass": sum(1 for s in rep["stages"] if s["status"] == "PASS"),
            "stages_total": len(rep["stages"]),
            "hash_ok": rep["hash_check"]["ok"],
            "hash_checked": rep["hash_check"]["checked"],
            "rc": meta["rc"],
            "verdict": rep["verdict"],
            "strict": meta.get("strict", False),
        }

    def _safe_extract(zf: zipfile.ZipFile, dest: Path) -> None:
        """验收硬项：zip-slip / symlink / 超限全部拒绝（fail-closed）。"""
        names = zf.namelist()
        if len(names) > MAX_MEMBERS:
            raise HTTPException(400, f"zip 条目数 {len(names)} 超上限 {MAX_MEMBERS}")
        total = 0
        for info in zf.infolist():
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise HTTPException(400, f"zip 含 symlink 成员（拒绝）：{info.filename}")
            p = Path(info.filename)
            if p.is_absolute() or "\\" in info.filename or str(p).startswith(("/", "~")):
                raise HTTPException(400, f"zip 含绝对/盘符路径成员（拒绝）：{info.filename}")
            if ".." in p.parts:
                raise HTTPException(400, f"zip 含路径穿越成员（拒绝）：{info.filename}")
            total += info.file_size
            if total > MAX_TOTAL_UNCOMPRESSED:
                raise HTTPException(400, f"zip 解压总量超上限 {MAX_TOTAL_UNCOMPRESSED} 字节")
        for info in zf.infolist():
            target = (dest / info.filename).resolve()
            if not str(target).startswith(str(dest.resolve())):
                raise HTTPException(400, f"解压路径越界（拒绝）：{info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)

    # ---------- API v1 ----------
    @app.get("/api/v1/health")
    def health():
        from . import __version__
        return {"service": "fin-audit", "version": __version__,
                "gates": {"F": "NOT_OPEN", "D": "BLOCKED", "D1": "PENDING"},
                "disclaimer": DISCLAIMER}

    @app.post("/api/v1/verify")
    def verify(config: UploadFile = File(...), data: UploadFile = File(...),
               strict: str = Form("false"),
               x_api_key: str | None = Header(default=None, alias="X-API-Key")):
        require_write_key(x_api_key, destructive=False)
        if not (config.filename or "").endswith(".json"):
            raise HTTPException(400, "config 必须是 .json")
        if not (data.filename or "").endswith(".zip"):
            raise HTTPException(400, "data 必须是 .zip（契约目录打包）")
        raw_cfg = config.file.read()
        raw_zip = data.file.read()
        if len(raw_zip) > MAX_ZIP_BYTES:
            raise HTTPException(400, f"data.zip 超过 50MB（{len(raw_zip)} 字节）——拒绝")
        try:
            cfg = json.loads(raw_cfg.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise HTTPException(400, f"config.json 无法解析: {e}")
        if not isinstance(cfg, dict):
            raise HTTPException(400, "config.json 顶层必须是 JSON 对象")
        strict_bool = strict.lower() in ("1", "true", "yes")

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        tmp = RUNS_ROOT / f"_incoming_{stamp}_{uuid_hex()}"
        tmp.mkdir(parents=True, exist_ok=True)
        try:
            data_dir = tmp / "data"
            data_dir.mkdir()
            with zipfile.ZipFile(io_bytes(raw_zip)) as zf:      # noqa: SIM115 - 立即使用
                _safe_extract(zf, data_dir)
            cfg["data_dir"] = str(data_dir)                    # 受控覆盖：不信任上传路径
            cfg_path = tmp / "config.json"
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n",
                                encoding="utf-8")
            from .cli import run_verify
            report = run_verify(cfg_path, tmp / "report", strict=strict_bool)
        except HTTPException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        except (IngestError, ValueError, FileNotFoundError, json.JSONDecodeError) as ex:
            shutil.rmtree(tmp, ignore_errors=True)
            raise HTTPException(400, f"结构错误: {ex}")

        rid = report["run_id"]
        report_dir = tmp / "report"
        for f in ("report.json", "report.md"):
            shutil.move(str(report_dir / f), str(tmp / f))
        report_dir.rmdir()
        dest = RUNS_ROOT / rid
        if dest.exists():
            shutil.rmtree(dest)                                # 同输入同 run_id：重跑覆盖
        tmp.rename(dest)
        (dest / "meta.json").write_text(json.dumps(
            {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "rc": _rc_of(report, strict_bool), "strict": strict_bool,
             "config_name": config.filename, "data_name": data.filename},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        s = _summary(dest)
        return {"run_id": rid, "rc": s["rc"], "gates": s["gates"],
                "stages": report["stages"], "hash_check": report["hash_check"]}

    @app.get("/api/v1/runs")
    def runs(limit: int = 20, hash_ok: str | None = None, rc: int | None = None):
        items = []
        for d in sorted(RUNS_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not d.is_dir() or d.name.startswith("_") or not (d / "report.json").is_file():
                continue
            try:
                s = _summary(d)
            except Exception:                               # noqa: BLE001 - 损坏条目跳过
                continue
            if hash_ok is not None and s["hash_ok"] != (hash_ok.lower() == "true"):
                continue
            if rc is not None and s["rc"] != rc:
                continue
            items.append(s)
        return items[:max(1, min(limit, 100))]

    @app.get("/api/v1/runs/{rid}")
    def run_detail(rid: str):
        return _load_report(rid)

    @app.get("/api/v1/runs/{rid}/report.md")
    def report_md(rid: str):
        return _report_file(rid, "report.md", "text/markdown; charset=utf-8")

    @app.get("/api/v1/runs/{rid}/report.json")
    def report_json(rid: str):
        return _report_file(rid, "report.json", "application/json")

    @app.get("/api/v1/runs/{rid}/hashes")
    def hashes(rid: str):
        rep = _load_report(rid)
        return {"hashes": rep["hashes"], "hash_check": rep["hash_check"]}

    @app.post("/api/v1/runs/{rid}/recompute-hashes")
    def recompute(rid: str, x_api_key: str | None = Header(default=None, alias="X-API-Key")):
        require_write_key(x_api_key, destructive=False)
        d = run_dir(rid)
        rep = _load_report(rid)
        live = verify_hashes(rep["hashes"], data_dir=d / "data",
                             config_path=d / "config.json")
        return {"hash_check": live.as_dict(),
                "note": "现场重算结果；已存 report.json 保持原样（哈希账目是工件，"
                        "不因重算回改——非伪造性由复跑承担）"}

    @app.get("/api/v1/runs/{rid}/provenance")
    def provenance(rid: str):
        return _load_report(rid)["provenance"]

    @app.get("/api/v1/runs/{rid}/returns")
    def returns_matrix(rid: str):
        """展示层专用：契约内的逐资产收益序列（权益曲线/回撤由前端可视化，
        展示口径算术不构成审计结论——统计裁决仍归五站流水线）。"""
        import pandas as pd
        d = run_dir(rid)
        p = d / "data" / "returns.csv"
        if not p.is_file():
            raise HTTPException(404, "该 run 未存档 returns 数据")
        df = pd.read_csv(p)
        need = {"asset_id", "pred_time", "ret"}
        if not need <= set(df.columns):
            raise HTTPException(400, "returns.csv 缺必需列")
        assets = []
        for aid, g in df.groupby("asset_id", sort=True):
            g = g.sort_values("pred_time")
            assets.append({"asset_id": str(aid),
                           "dates": [str(x)[:10] for x in g["pred_time"]],
                           "rets": [float(x) for x in g["ret"]]})
        return {"assets": assets, "rows": int(len(df))}

    @app.delete("/api/v1/runs/{rid}")
    def delete_run(rid: str, x_api_key: str | None = Header(default=None, alias="X-API-Key")):
        require_write_key(x_api_key, destructive=True)
        d = run_dir(rid)
        shutil.rmtree(d)
        return {"deleted": rid}

    # ---------- SPA（构建产物；未构建时诚实提示） ----------
    @app.get("/{spa_path:path}", include_in_schema=False)
    def spa(spa_path: str):
        if not DIST.is_dir():
            return HTMLResponse(NOT_BUILT_PAGE, status_code=503)
        candidate = (DIST / spa_path).resolve()
        if spa_path and candidate.is_file() and str(candidate).startswith(str(DIST.resolve())):
            return FileResponse(candidate)
        return FileResponse(DIST / "index.html")
    return app


def _report_file(rid: str, name: str, media: str) -> FileResponse:
    d = RUNS_ROOT / rid
    if not d.is_dir() or "/" in rid or "\\" in rid:
        raise HTTPException(404, "run 不存在")
    p = d / name
    if not p.is_file():
        raise HTTPException(404, "报告文件缺失")
    return FileResponse(p, media_type=media, filename=name)   # 原字节，不重编码


def io_bytes(b: bytes):
    import io
    return io.BytesIO(b)


def uuid_hex() -> str:
    import uuid
    return uuid.uuid4().hex[:8]


app = create_app()

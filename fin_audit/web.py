# -*- coding: utf-8 -*-
"""web.py — 最小 Web 工作台（采纳工程 round-14；总作战计划第六阶段 v0.2 预览）。

定位（诚实）：
  * 单进程、内存任务表、本地工具——**不是**面向公网的多用户服务，不替代
    CLI/CI 的可复算路径（审计报告的权威形态仍是 report.json/md + 哈希账目）；
  * 界面只做三件事：上传收益 CSV → ingest 建契约 → 后台跑五站 → 展示门状态
    与关键读数 + 报告下载。门状态硬钉：F=NOT_OPEN / D=BLOCKED / D1=PENDING，
    Web 与 CLI 同一引擎同一断言，不存在"网页版绿灯更多"；
  * 依赖走可选层（pip install -e .[web]），审计核心 REQUIREMENTS_LOCKED 不动。

运行：fin-audit serve [--port 8000]（懒加载 uvicorn）。
"""
from __future__ import annotations

import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

# 采纳工程（round-14）：Web 服务器会经 run_verify→guards 派生封板件子进程，
# 子进程继承本进程环境——裸启动（无 PYTHONUTF8 的 shell）下 GBK 会杀掉封板
# 电池的 Unicode 输出（实测 d4_sealed EXCEPTION：battery rc=1）。在此钉 UTF-8，
# 与 tests/conftest.py 的修复同族；Linux/CI 原生 UTF-8 不受影响。
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

try:                                     # 可选依赖：审计核心不 import 本模块即不受影响
    from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
except ImportError as _e:                # pragma: no cover - 审计核心环境无 web 依赖
    raise ImportError("web 界面需要可选依赖：pip install -e .[web]") from _e

from .ingest import IngestError, build_contract, load_returns

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
WORKROOT = Path(__file__).resolve().parent.parent / "web_jobs"   # .gitignore 同步排除

PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>fin-audit 工作台</title><style>
 body{font-family:system-ui, sans-serif; max-width:860px; margin:2rem auto; color:#1a1a1a}
 .banner{background:#fff3cd; border:1px solid #eee0a1; padding:.8rem 1rem; border-radius:6px; font-size:.9rem}
 h1{font-size:1.4rem} fieldset{border:1px solid #ddd; border-radius:6px; padding:1rem}
 label{display:block; margin:.6rem 0 .2rem; font-weight:600} input[type=file]{width:100%}
 button{margin-top:1rem; padding:.5rem 1.2rem; background:#1a5fb4; color:#fff; border:0; border-radius:6px; cursor:pointer}
 .muted{color:#666; font-size:.85rem}
</style></head><body>
<h1>fin-audit 工作台 <span class="muted">v__VERSION__</span></h1>
<div class="banner"><b>边界（必读）：</b>绿灯只裁<b>内部一致性</b>——不代表公式验真，不代表真实金融有效性。
门状态硬钉：F=NOT_OPEN / D=BLOCKED / D1=PENDING，网页与命令行同一引擎同一断言。
本工具不输出买卖信号、不预测价格、不训练模型。</div>
<fieldset><legend>上传回测收益并生成审计报告</legend>
<form action="/audit" method="post" enctype="multipart/form-data">
 <label>收益 CSV（wide: date,资产列… / long: asset,date,ret）</label>
 <input type="file" name="file" accept=".csv" required>
 <label>eval_lag（eval_time 滞后交易日数，默认 1 = next-bar）</label>
 <input type="number" name="eval_lag" value="1" min="1" max="10">
 <input type="hidden" name="source" value="web">
 <button type="submit">生成审计报告</button>
</form></fieldset>
<p class="muted">数据不足默认审计配置（&lt;33 交易日/资产）会响亮拒绝——审计参数绝不静默缩水。
生命周期缺省 = HAND_PICKED_POOL_ONLY（幸存者偏差声明自动降级）。单进程本地工作台，
报告的权威形态是可复算的 report.json/md（页内可下载）。</p>
</body></html>"""

JOB_PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>审计任务 __JOB__</title><meta http-equiv="refresh" content="2">
<style>body{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto}
table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.4rem .7rem;text-align:left}
.g-F{color:#8a6d00}.g-D{color:#a02c2c}.ok{color:#1a7f37}.bad{color:#a02c2c}</style></head><body>
<h1>审计任务 <code>__JOB__</code></h1><div id="c">加载中…</div>
<script>
fetch('/jobs/__JOB__/status').then(r=>r.json()).then(j=>{
 const el=document.getElementById('c');
 if(j.state==='running'){el.innerHTML='<p>五站流水线运行中…（页面每 2 秒刷新）</p>';return;}
 if(j.state==='error'){el.innerHTML='<p class="bad">失败：'+j.error+'</p>';return;}
 let h='<p class="ok">verdict: '+j.verdict+'</p><p>门状态：<b class="g-F">F='+j.gates.F+
 '</b> <b class="g-D">D='+j.gates.D+'</b> D1='+j.gates.D1+
 '（硬钉，网页不可改）</p><p>哈希账目：checked='+j.hash.checked+' mismatches='+
 j.hash.mismatches+' ok='+j.hash.ok+'</p><table><tr><th>站</th><th>状态</th><th>摘要</th></tr>';
 j.stages.forEach(s=>{h+='<tr><td>'+s.name+'</td><td>'+s.status+'</td><td>'+s.summary+'</td></tr>';});
 h+='</table><p>Provenance: '+j.provenance.data_kind+'（来源状态见报告）</p>'+
 '<p><a href="/jobs/__JOB__/report.md">下载 report.md</a> · '+
 '<a href="/jobs/__JOB__/report.json">下载 report.json</a></p>';
 el.innerHTML=h;})
</script></body></html>"""


def create_app() -> FastAPI:
    app = FastAPI(title="fin-audit 工作台", docs_url=None, redoc_url=None)
    from fin_audit import __version__

    @app.get("/", response_class=HTMLResponse)
    def index():
        return HTMLResponse(PAGE.replace("__VERSION__", __version__))

    @app.post("/audit")
    def audit(file: UploadFile = File(...), eval_lag: int = Form(1),
              source: str = Form(""),
              bg: BackgroundTasks = BackgroundTasks()):
        if not file.filename or not file.filename.lower().endswith(".csv"):
            raise HTTPException(400, "请上传 .csv 文件")
        job_id = uuid.uuid4().hex[:12]
        work = WORKROOT / job_id
        work.mkdir(parents=True, exist_ok=True)
        raw = file.file.read()
        if len(raw) > 20_000_000:
            raise HTTPException(400, "CSV 超过 20MB（本地工作台上限）")
        (work / "uploaded.csv").write_bytes(raw)
        with JOBS_LOCK:
            JOBS[job_id] = {"state": "running", "dir": str(work)}
        bg.add_task(_run_job, job_id, work, int(eval_lag))
        if source == "web":                     # 表单提交：直接落到自动刷新的任务页
            from fastapi.responses import RedirectResponse
            return RedirectResponse(f"/jobs/{job_id}", status_code=303)
        return JSONResponse({"job_id": job_id}, status_code=202)

    @app.get("/jobs/{job_id}/status")
    def status(job_id: str):
        with JOBS_LOCK:
            job = JOBS.get(job_id)
        if job is None:
            raise HTTPException(404, "任务不存在")
        payload = {k: job.get(k) for k in ("state", "error")}
        for k in ("gates", "stages", "hash", "verdict", "provenance"):
            if k in job:
                payload[k] = job[k]
        return payload

    @app.get("/jobs/{job_id}", response_class=HTMLResponse)
    def job_page(job_id: str):
        with JOBS_LOCK:
            if job_id not in JOBS:
                raise HTTPException(404, "任务不存在")
        return HTMLResponse(JOB_PAGE.replace("__JOB__", job_id))

    @app.get("/jobs/{job_id}/report.md")
    def report_md(job_id: str):
        return _report_file(job_id, "report.md", "text/markdown")

    @app.get("/jobs/{job_id}/report.json")
    def report_json(job_id: str):
        return _report_file(job_id, "report.json", "application/json")
    return app


def _report_file(job_id: str, name: str, media: str) -> FileResponse:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if job is None or job.get("state") != "done":
        raise HTTPException(404, "报告尚未生成")
    p = Path(job["dir"]) / "report" / name
    if not p.is_file():
        raise HTTPException(404, "报告文件缺失")
    return FileResponse(p, media_type=media, filename=name)


def _run_job(job_id: str, work: Path, eval_lag: int) -> None:
    """后台线程：ingest → verify。异常全部落任务状态（不静默）。"""
    from .cli import run_verify                 # 懒加载：与 CLI 同一引擎
    try:
        rets = load_returns(work / "uploaded.csv")
        summary = build_contract(rets, work / "contract", eval_lag=eval_lag)
        rep = run_verify(Path(summary["out_dir"]) / "verify_config.json",
                         work / "report")
        with JOBS_LOCK:
            JOBS[job_id].update(state="done", gates=rep["gates"],
                                stages=rep["stages"], hash=rep["hash_check"],
                                verdict=rep["verdict"], provenance=rep["provenance"])
    except IngestError as ex:
        with JOBS_LOCK:
            JOBS[job_id].update(state="error", error=f"输入不合法: {ex}")
    except Exception as ex:                     # noqa: BLE001 - 任务级兜底，状态可见
        with JOBS_LOCK:
            JOBS[job_id].update(state="error", error=f"{type(ex).__name__}: {ex}")


app = create_app()

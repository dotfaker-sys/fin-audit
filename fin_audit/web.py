# -*- coding: utf-8 -*-
"""web.py — 全功能展示层后端（round-18 可信工作台升级）。

架构原则（不变）：**Web 只做壳，统计仍由 CLI 完成，门状态永不改成 OPEN。**

round-18 关键变更（用户工单 P0）：
  1. **执行身份修复**：归档 config 的 data_dir 一律写相对路径 ``data``（配合
     cli._resolve_data_dir 的 config-dir 相对解析）——同输入 ⇒ 同内容指纹
     ⇒ 同 run_id，且保存配置可在 run 目录内离线复跑；
  2. **执行记录不覆盖历史**：存储键 = ``<content_run_id>-<seq:03d>``（执行句柄），
     报告内 run_id 仍是内容指纹；历史保留每次执行；
  3. **Job Center**：POST /api/v1/jobs 异步执行 + 每站进度回调（cli.run_verify
     新增 progress 钩子）+ 任务持久化（web_jobs/<jid>/job.json）+ 浏览器刷新可恢复；
  4. **CSV 接入向导**：POST /api/v1/ingest 直接接 ingest.build_contract（预览 +
     暂存），随后由 Job 执行；
  5. **隐私**：web_runs/web_staging/web_jobs 不入 Docker 构建上下文与 MANIFEST。

安全不变：zip-slip/symlink/超限拒绝、data_dir 受控覆盖、DELETE fail-closed、
原字节报告下载。门状态硬钉不变。
"""
from __future__ import annotations

import io
import json
import os
import shutil
import threading
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

try:                                     # 可选依赖：审计核心不 import 本模块即不受影响
    from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address
except ImportError as _e:                # pragma: no cover
    raise ImportError("web 界面需要可选依赖：pip install -e .[web]") from _e

from .fetch_tencent import FetchError
from .ingest import IngestError, build_contract, load_returns
from .report import verify_hashes
from . import sources as src_mod
from .sources import resolve_source

HERE = Path(__file__).resolve().parent          # fin_audit/
REPO = HERE.parent                              # 仓库根
# round-21：根目录可用 FIN_AUDIT_WEB_ROOT 覆写（测试密封化——不再污染仓库目录；
# xdist 并行 worker 各自独立临时根）。默认行为不变（仓库根下 web_runs/web_staging/web_jobs）。
_WEB_ROOT = Path(os.environ["FIN_AUDIT_WEB_ROOT"]) if os.environ.get("FIN_AUDIT_WEB_ROOT") else REPO
RUNS_ROOT = _WEB_ROOT / "web_runs"              # 执行记录（每 exec 一目录）
STAGING_ROOT = _WEB_ROOT / "web_staging"        # CSV 接入暂存
JOBS_ROOT = _WEB_ROOT / "web_jobs"              # 任务工作区 + job.json
DIST = REPO / "web" / "dist"

MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_MEMBERS = 2000
MAX_TOTAL_UNCOMPRESSED = 200 * 1024 * 1024
DISCLAIMER = "绿灯只裁内部一致性，不代表公式验真或真实金融有效性。"

PREVIEW_POINTS = 600                                  # 预览曲线每资产最多点数（截尾并声明）
PREVIEW_ASSETS = 12                                   # 预览曲线最多资产数


def _preview_series(returns) -> dict:
    """收益长表 → 预览曲线数据（截尾并如实声明；展示口径，非审计结论）。"""
    assets, truncated = [], False
    for aid, g in returns.groupby("asset_id", sort=True):
        g = g.sort_values("date")
        if len(g) > PREVIEW_POINTS:
            g = g.tail(PREVIEW_POINTS)
            truncated = True
        assets.append({"asset_id": str(aid),
                       "dates": [str(d) for d in g["date"]],
                       "rets": [float(x) for x in g["ret"]]})
    if len(assets) > PREVIEW_ASSETS:
        assets = assets[:PREVIEW_ASSETS]
        truncated = True
    return {"truncated": truncated, "assets": assets}

JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()

NOT_BUILT_PAGE = (
    "<!doctype html><meta charset='utf-8'><title>fin-audit</title>"
    "<body style='font-family:system-ui;padding:2rem;background:#0b1220;color:#e5e7eb'>"
    "<h2>Web 前端尚未构建</h2><p>本部署只有 /api/v1 后端。构建前端：</p>"
    "<pre>cd web && npm ci && npm run build</pre>"
    f"<p style='color:#f59e0b'>{DISCLAIMER}</p></body>")


def create_app() -> FastAPI:
    app = FastAPI(title="fin-audit API", docs_url="/api/docs", redoc_url=None)
    for d in (RUNS_ROOT, STAGING_ROOT, JOBS_ROOT):
        d.mkdir(parents=True, exist_ok=True)

    # ---- 限流（round-21：~50 条异常任务事件的悬案落地）----
    # 默认 30 次/分钟/IP，作用于重量级写端点（ingest/fetch/jobs）。
    # FIN_AUDIT_RATE_LIMIT 覆写（如 "5/minute"）；设 "0" 关闭（测试默认关闭）。
    _limit = os.environ.get("FIN_AUDIT_RATE_LIMIT", "30/minute")
    limiter: Limiter | None = None
    if _limit != "0":
        limiter = Limiter(key_func=get_remote_address)
        app.state.limiter = limiter
        app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    def rate_limited(fn):
        """限流装饰器：关闭时原样返回，避免每个端点写条件分支。"""
        if limiter is not None:
            return limiter.limit(_limit)(fn)
        return fn

    # ================= 帮助函数 =================
    def require_write_key(x_api_key: str | None, *, destructive: bool) -> None:
        expected = os.environ.get("FIN_AUDIT_API_KEY", "")
        if destructive and not expected:
            raise HTTPException(403, "删除功能需要配置 FIN_AUDIT_API_KEY 环境变量"
                                     "（未配置时一律拒绝——fail-closed）")
        if expected and (x_api_key or "") != expected:
            raise HTTPException(401, "X-API-Key 不匹配")

    def _safe_extract(zf: zipfile.ZipFile, dest: Path) -> None:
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
        root = dest.resolve()
        for info in zf.infolist():
            target = (dest / info.filename).resolve()
            if not str(target).startswith(str(root)):
                raise HTTPException(400, f"解压路径越界（拒绝）：{info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)

    def _exec_id_for(content_rid: str) -> str:
        """执行句柄 = <内容指纹>-<序号>：同输入同指纹、历史不覆盖。"""
        seq = 1 + sum(1 for d in RUNS_ROOT.iterdir()
                      if d.is_dir() and d.name.startswith(content_rid + "-"))
        return f"{content_rid}-{seq:03d}"

    def _persist_run(work: Path, *, strict: bool, rc: int,
                     config_name: str, data_name: str) -> str:
        """把 job 工作区归档为执行记录：report + config（执行时已相对化）+ data/。"""
        rep = json.loads((work / "report" / "report.json").read_text(encoding="utf-8"))
        content_rid = rep["run_id"]
        exec_dir = RUNS_ROOT / _exec_id_for(content_rid)
        exec_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy(work / "report" / "report.json", exec_dir / "report.json")
        shutil.copy(work / "report" / "report.md", exec_dir / "report.md")
        shutil.copy(work / "config.json", exec_dir / "config.json")   # 与执行同一份（相对 data）
        if (work / "data").is_dir():
            shutil.copytree(work / "data", exec_dir / "data", dirs_exist_ok=True)
        (exec_dir / "meta.json").write_text(json.dumps(
            {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "content_run_id": content_rid, "rc": rc, "strict": strict,
             "config_name": config_name, "data_name": data_name},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return exec_dir.name

    def _summary(d: Path) -> dict:
        rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        return {
            "run_id": d.name,
            "content_run_id": meta.get("content_run_id", rep["run_id"]),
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

    def _load_report(rid: str) -> dict:
        return json.loads((_exec_dir(rid) / "report.json").read_text(encoding="utf-8"))

    def _exec_dir(rid: str) -> Path:
        if not rid or "/" in rid or "\\" in rid or rid.startswith(".") or "-" not in rid:
            raise HTTPException(400, "非法 run_id")
        d = RUNS_ROOT / rid
        if not d.is_dir():
            raise HTTPException(404, "run 不存在")
        return d

    def _persist_job(jid: str) -> None:
        with JOBS_LOCK:
            job = dict(JOBS.get(jid, {}))
        if job.get("dir"):
            job.pop("dir", None)
        (JOBS_ROOT / jid).mkdir(exist_ok=True)
        (JOBS_ROOT / jid / "job.json").write_text(
            json.dumps(job, ensure_ascii=False, indent=1, default=str) + "\n",
            encoding="utf-8")

    def _job_public(job: dict) -> dict:
        keys = ("job_id", "state", "created_at", "label", "stages", "current_stage",
                "error", "exec_id", "gates", "hash_check", "strict", "rc")
        return {k: job.get(k) for k in keys if k in job}

    def _run_job(jid: str) -> None:
        with JOBS_LOCK:
            job = JOBS[jid]
            job_dir = Path(job["dir"])
            strict = job["strict"]
            job["stages"] = {}
        def progress(name: str, status: str) -> None:
            with JOBS_LOCK:
                JOBS[jid]["stages"][name] = status
                JOBS[jid]["current_stage"] = name
            _persist_job(jid)
        try:
            from .cli import run_verify
            report = run_verify(job_dir / "config.json", job_dir / "report",
                                strict=strict, progress=progress)
            rc = 0 if report["hash_check"]["ok"] else 3
            if strict and rc == 0 and any(s["status"] == "EXCEPTION" for s in report["stages"]):
                rc = 4
            exec_id = _persist_run(job_dir, strict=strict, rc=rc,
                                   config_name=job.get("config_name", ""),
                                   data_name=job.get("data_name", ""))
            with JOBS_LOCK:
                # 完成态回写：进度账目从 RUNNING 升级为各站终态（report 为准）
                JOBS[jid].update(state="done", exec_id=exec_id, rc=rc,
                                 gates={g: report["gates"][g] for g in ("F", "D", "D1")},
                                 hash_check=report["hash_check"])
                JOBS[jid]["stages"] = {s["name"]: s["status"] for s in report["stages"]}
            _persist_job(jid)
        except (IngestError, ValueError, FileNotFoundError, json.JSONDecodeError) as ex:
            with JOBS_LOCK:
                # round-31（用户复核）：失败任务清空"当前站"——进度回调只记
                # "最后开始的站"，崩在站内时该值会误导（显示 panel_split 实崩聚合）
                JOBS[jid].update(state="error", error=f"结构错误: {ex}", current_stage=None)
            _persist_job(jid)
        except Exception as ex:
            with JOBS_LOCK:
                JOBS[jid].update(state="error", error=f"{type(ex).__name__}: {ex}",
                                 current_stage=None)
            _persist_job(jid)

    def _start_job(work: Path, *, strict: bool, label: str,
                   config_name: str, data_name: str) -> str:
        jid = f"JOB-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8]}"
        with JOBS_LOCK:
            JOBS[jid] = {"job_id": jid, "state": "running", "dir": str(work),
                         "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "label": label, "strict": strict, "stages": {},
                         "config_name": config_name, "data_name": data_name}
        _persist_job(jid)
        t = threading.Thread(target=_run_job, args=(jid,), daemon=True)
        t.start()
        return jid

    # ================= API v1 =================
    @app.get("/api/v1/health")
    def health():
        from . import __version__
        return {"service": "fin-audit", "version": __version__,
                "gates": {"F": "PASS", "D": "BLOCKED", "D1": "PENDING"},
                "disclaimer": DISCLAIMER}

    # ---- CSV 接入向导（P0-2）----
    @app.post("/api/v1/ingest")
    @rate_limited
    def ingest(request: Request, file: UploadFile = File(...), eval_lag: int = Form(1),
           strategy_name: str = Form(""), n_naive: int = Form(0),
           benchmark: str = Form("")):
        if not file.filename or not file.filename.lower().endswith(".csv"):
            raise HTTPException(400, "请上传 .csv 文件")
        raw = file.file.read()
        if len(raw) > MAX_ZIP_BYTES:
            raise HTTPException(400, "CSV 超过 50MB")
        sid = uuid.uuid4().hex[:12]
        stage = STAGING_ROOT / sid
        stage.mkdir(parents=True, exist_ok=True)
        (stage / "uploaded.csv").write_bytes(raw)
        try:
            rets = load_returns(stage / "uploaded.csv")
            prereg = {k: v for k, v in [("strategy_name", strategy_name),
                        ("n_naive", n_naive), ("benchmark", benchmark)] if v}
            summary = build_contract(rets, stage / "contract", eval_lag=eval_lag,
                                     prereg=prereg or None)
        except IngestError as ex:
            shutil.rmtree(stage, ignore_errors=True)
            raise HTTPException(400, f"输入不合法: {ex}")
        preview = {
            "staging_id": sid, "assets": summary["assets"],
            "rows": summary["rows"], "calendar_days": summary["calendar_days"],
            "eval_lag": summary["eval_lag"],
            "dropped_tail_bars": summary["dropped_tail_bars"],
            "calendar_source": summary["calendar_source"],
            "meta_source": summary["meta_source"],
            "preview_series": _preview_series(rets),
            "warnings": [
                *(["日历=行情日期并集——建议提供真实交易日历（非交易日对齐=error）"]
                  if summary["calendar_source"] != "provided" else []),
                *(["未提供生命周期元数据——幸存者偏差声明资格降级 HAND_PICKED_POOL_ONLY"]
                  if summary["meta_source"] != "provided" else []),
            ],
            "next": f"POST /api/v1/jobs {{staging_id: '{sid}', strict: true|false}}",
        }
        return preview

    # ---- 在线抓取（round-19：腾讯源，出生证纪律不变）----
    @app.post("/api/v1/fetch")
    @rate_limited
    def fetch_online(request: Request, symbols: str = Form(...), beg: str = Form(...), end: str = Form(...),
                     adj: str = Form("qfq"), eval_lag: int = Form(1), source: str = Form("auto"),
                     crosscheck: str = Form("none"),
                     x_api_key: str | None = Header(default=None, alias="X-API-Key")):
        require_write_key(x_api_key, destructive=False)
        if eval_lag < 1:
            raise HTTPException(400, "eval_lag 必须 >= 1（T+1 执行纪律：eval_time 晚于 pred_time）")
        # round-31：对拍口径检查前置——在源解析/抓取之前拒绝，避免触发真实网络
        if crosscheck not in ("none", "raw"):
            raise HTTPException(400, "crosscheck 必须 none 或 raw")
        if crosscheck == "raw" and adj != "raw":
            raise HTTPException(400, "双源对拍仅支持 raw 口径（qfq/hfq 是数据商绑定的，"
                                     "跨源同口径不可比——round-11 实证）")
        codes = [c for c in symbols.replace(";", ",").split(",") if c.strip()]
        sid = uuid.uuid4().hex[:12]
        stage = STAGING_ROOT / sid
        stage.mkdir(parents=True, exist_ok=True)
        try:
            got = resolve_source(codes, beg, end, adj, stage / "contract",
                                 source=source, eval_lag=eval_lag)
        except (FetchError, IngestError) as ex:
            shutil.rmtree(stage, ignore_errors=True)
            code = 400
            raise HTTPException(code, f"抓取/建契约失败: {ex}")
        # ---- 双源对拍（round-31，用户裁定"能救 D 门"的第一格）----
        # 同口径 raw 用第二源再抓一次，逐资产逐日对撞收盘价；
        # 对拍报告随契约归档（进哈希账目）。仅 raw 口径可对拍（qfq 数据商绑定）。
        cross_report = None
        if crosscheck == "raw":
            cands = [sid2 for sid2 in src_mod.source_candidates("auto", "raw")
                     if sid2 != got["source_id"]]
            if not cands:
                shutil.rmtree(stage, ignore_errors=True)
                raise HTTPException(400, "没有第二个支持 raw 的源可对拍")
            second_id = cands[0]
            second_mod = src_mod.SOURCES[second_id]["module"]
            rows_a, rows_b, per_code = {}, {}, []
            try:
                for code6 in got["codes"]:
                    pa = src_mod.SOURCES[got["source_id"]]["module"].fetch_daily(
                        code6, beg, end, "raw")
                    pb = second_mod.fetch_daily(code6, beg, end, "raw")
                    da = {r["date"]: r["close"] for r in pa["rows"]}
                    db = {r["date"]: r["close"] for r in pb["rows"]}
                    days = sorted(set(da) & set(db))
                    max_rel = max((abs(da[x] - db[x]) / max(da[x], db[x]) for x in days),
                                  default=0.0)
                    rows_a[code6] = da
                    rows_b[code6] = db
                    per_code.append({"symbol": code6, "days_compared": len(days),
                                     "max_rel_diff": round(max_rel, 10),
                                     "verdict": "一致" if max_rel <= 5e-3 else "不一致"})
            except FetchError as ex:
                shutil.rmtree(stage, ignore_errors=True)
                raise HTTPException(400, f"对拍失败（{second_id}）: {ex}")
            n_bad = sum(1 for c in per_code if c["verdict"] != "一致")
            cross_report = {
                "schema": "fin_audit_crosscheck/1",
                "primary": got["source"], "secondary": second_mod.SOURCE,
                "caliber": "raw", "tolerance": 5e-3,
                "codes": got["codes"], "per_code": per_code,
                "verdict": ("全部一致" if n_bad == 0 else
                            f"{n_bad}/{len(per_code)} 只不一致——数据源需人工核查"),
                "note": ("对拍只出报告不改数；raw 口径跨源可比（同日收盘价），"
                         "qfq/hfq 数据商绑定不可比（round-11 实证）"),
            }
            (stage / "contract" / "cross_source_report.json").write_text(
                json.dumps(cross_report, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8")
        s = got["staging_summary"]
        warnings = [
            f"数据源={got['source']}（source_id={got['source_id']}）——接口级出生证已随契约归档，进 report SHA-256 账目（第三方可复验）",
            f"复权口径={got['adjust_method']}——前/后复权是数据商绑定的（round-11 实证）；整单 fail-over 切换来源，不做资产级混源",
            "日历=行情日期并集——建议提供真实交易日历（非交易日对齐=error）",
            "代码为手工挑选且无生命周期元数据——幸存者偏差声明资格=HAND_PICKED_POOL_ONLY",
            *(["收益=close_to_close（复权价）；公司行为已隐含在复权价中"]
              if got["adjust_method"] != "raw" else
              ["收益=close_to_close（**未复权**）——分红/拆分日存在人为跳变，读数必须随口径声明解读"]),
        ]
        return {"staging_id": sid, "source": got["source"], "source_id": got["source_id"],
                "failover_errors": got.get("failover_errors") or {},
                "adjust_method": got["adjust_method"], "window": got["window"],
                "codes": got["codes"], "fetch_at_utc": got["fetch_at_utc"],
                "assets": s["assets"], "rows": s["rows"],
                "calendar_days": s["calendar_days"], "eval_lag": s["eval_lag"],
                "dropped_tail_bars": s["dropped_tail_bars"],
                "calendar_source": s["calendar_source"], "meta_source": s["meta_source"],
                "per_code": got["per_code"], "warnings": warnings,
                "crosscheck": cross_report,
                "preview_series": _preview_series(got["returns"]),
                "next": f"POST /api/v1/jobs {{staging_id: '{sid}', strict: true|false}}"}

    # ---- 业余友好：示例 CSV 下载（只读、无副作用；round-20）----
    # CI 红灯教训（#36）：端点依赖的文件必须入库——assets/sample_returns.csv 是
    # 正式仓库资产；根目录 fa_out_demo_* 是本地演示残留（.gitignore 排除）。
    @app.get("/api/v1/sample-csv")
    def sample_csv():
        p = REPO / "assets" / "sample_returns.csv"
        if not p.is_file():
            raise HTTPException(404, "示例 CSV 不存在")
        return FileResponse(p, media_type="text/csv",
                            filename="fin-audit-sample-returns.csv")

    # ---- Job Center（P0-3）----
    @app.post("/api/v1/jobs")
    @rate_limited
    def start_job(request: Request, source: str = Form(...), sid: str | None = Form(None),
                  config: UploadFile | None = File(None), data: UploadFile | None = File(None),
                  strict: str = Form("true"), x_api_key: str | None = Header(default=None, alias="X-API-Key")):
        require_write_key(x_api_key, destructive=False)
        strict_bool = strict.lower() in ("1", "true", "yes")
        if source == "staging":
            if not sid:
                raise HTTPException(400, "staging 流程需要 sid")
            stage = STAGING_ROOT / sid
            if not (stage / "contract" / "verify_config.json").is_file():
                raise HTTPException(404, "staging 不存在或已过期")
            work = JOBS_ROOT / f"JOB-{uuid.uuid4().hex[:8]}"
            work.mkdir(parents=True, exist_ok=True)
            shutil.copytree(stage / "contract", work / "data")
            cfg = json.loads((stage / "contract" / "verify_config.json").read_text(encoding="utf-8"))
            cfg["data_dir"] = "data"                 # 执行与归档同一份配置：相对本目录（离线可复跑）
            cfg["data_dir_note"] = ("相对本执行目录（round-18 执行身份修复）；"
                                    "离线复跑：cd 到本目录后 fin-audit verify --config config.json --out report")
            (work / "config.json").write_text(
                json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            jid = _start_job(work, strict=strict_bool, label=f"CSV 接入审计（staging {sid}）",
                             config_name="staged config", data_name="uploaded.csv")
            return {"job_id": jid}
        if source == "upload":
            if not config or not data:
                raise HTTPException(400, "upload 流程需要 config 与 data 文件")
            if not (config.filename or "").endswith(".json"):
                raise HTTPException(400, "config 必须是 .json")
            if not (data.filename or "").endswith(".zip"):
                raise HTTPException(400, "data 必须是 .zip")
            raw_zip = data.file.read()
            if len(raw_zip) > MAX_ZIP_BYTES:
                raise HTTPException(400, "data.zip 超过 50MB")
            work = JOBS_ROOT / f"JOB-{uuid.uuid4().hex[:8]}"
            work.mkdir(parents=True, exist_ok=True)
            try:
                cfg = json.loads(config.file.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as e:
                raise HTTPException(400, f"config.json 无法解析: {e}")
            if not isinstance(cfg, dict):
                raise HTTPException(400, "config.json 顶层必须是 JSON 对象")
            (work / "data").mkdir()
            with zipfile.ZipFile(io.BytesIO(raw_zip)) as zf:
                _safe_extract(zf, work / "data")
            cfg["data_dir"] = "data"                 # 执行与归档同一份配置：相对本目录（离线可复跑）
            cfg["data_dir_note"] = ("相对本执行目录（round-18 执行身份修复）；"
                                    "离线复跑：cd 到本目录后 fin-audit verify --config config.json --out report")
            (work / "config.json").write_text(
                json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            jid = _start_job(work, strict=strict_bool, label="契约目录审计",
                             config_name=config.filename, data_name=data.filename)
            return {"job_id": jid}
        if source == "fixture":
            # 内置样例（合成面板）：只复制契约四件，绝不复制 conflict 变体与构建脚本
            pf = REPO / "03_EXPERIMENTS" / "panel_fixture"
            needed = ("returns.csv", "asset_meta.csv", "trading_calendar.csv",
                      "env_manifest.json")
            if not all((pf / n).is_file() for n in needed):
                raise HTTPException(404, "内置样例（03_EXPERIMENTS/panel_fixture）缺失")
            work = JOBS_ROOT / f"JOB-{uuid.uuid4().hex[:8]}"
            work.mkdir(parents=True, exist_ok=True)
            (work / "data").mkdir()
            for n in needed:
                shutil.copy(pf / n, work / "data" / n)
            cfg = json.loads((REPO / "03_EXPERIMENTS" / "cli_fixture" / "verify_config.json")
                             .read_text(encoding="utf-8"))
            cfg["data_dir"] = "data"             # 执行与归档同一份配置（离线可复跑）
            cfg["data_dir_note"] = ("相对本执行目录（round-18 执行身份修复）；"
                                    "离线复跑：cd 到本目录后 fin-audit verify --config config.json --out report")
            (work / "config.json").write_text(
                json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            jid = _start_job(work, strict=strict_bool, label="内置样例演示（合成面板，非真实数据）",
                             config_name="cli_fixture 预注册配置", data_name="panel_fixture（合成）")
            return {"job_id": jid}
        raise HTTPException(400, "source 必须是 staging、upload 或 fixture")

    @app.get("/api/v1/jobs")
    def jobs_list():
        with JOBS_LOCK:
            items = [_job_public(JOBS[k]) for k in sorted(JOBS, reverse=True)]
        # 磁盘上已完成但内存已清的任务（服务器重启后仍可查）
        for jf in sorted(JOBS_ROOT.glob("*/job.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            j = json.loads(jf.read_text(encoding="utf-8"))
            if all(i["job_id"] != j.get("job_id") for i in items):
                items.append(_job_public(j))
        return items[:50]

    @app.get("/api/v1/jobs/{jid}")
    def job_detail(jid: str):
        with JOBS_LOCK:
            if jid in JOBS:
                return _job_public(JOBS[jid])
        jf = JOBS_ROOT / jid / "job.json"
        if jf.is_file():
            return json.loads(jf.read_text(encoding="utf-8"))
        raise HTTPException(404, "任务不存在")

    # ---- 执行记录 ----
    @app.get("/api/v1/runs")
    def runs(limit: int = 20, hash_ok: str | None = None, rc: int | None = None,
             source: str | None = None, strict: str | None = None,
             search: str | None = None):
        items = []
        for d in sorted(RUNS_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not d.is_dir() or d.name.startswith("_") or not (d / "report.json").is_file():
                continue
            try:
                s = _summary(d)
            except Exception:
                continue
            if hash_ok is not None and s["hash_ok"] != (hash_ok.lower() == "true"):
                continue
            if rc is not None and s["rc"] != rc:
                continue
            if strict is not None and s.get("strict", False) != (strict.lower() == "true"):
                continue
            if source and s.get("data_kind", "") != source:
                continue
            if search and search.lower() not in json.dumps(s, ensure_ascii=False).lower():
                continue
            items.append(s)
        return items[:max(1, min(limit, 100))]

    @app.get("/api/v1/runs/count")
    def runs_count():
        total = sum(1 for d in RUNS_ROOT.iterdir()
                    if d.is_dir() and not d.name.startswith("_")
                    and (d / "report.json").is_file())
        return {"total": total}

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
        d = _exec_dir(rid)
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
        import pandas as pd
        d = _exec_dir(rid)
        p = d / "data" / "returns.csv"
        if not p.is_file():
            raise HTTPException(404, "该 run 未存档 returns 数据")
        # round-31（用户复核 bug4）：asset_id 钉死字符串——/returns 与图例曾把
        # 000001 吃成 1，报告与图表对不上号
        df = pd.read_csv(p, dtype={"asset_id": str})
        need = {"asset_id", "pred_time", "ret"}
        if not need <= set(df.columns):
            raise HTTPException(400, "returns.csv 缺必需列")
        assets = []
        for aid, g in df.groupby("asset_id", sort=True):
            g = g.sort_values("pred_time")
            assets.append({"asset_id": str(aid),
                           "dates": [str(x)[:10] for x in g["pred_time"]],
                           "rets": [float(x) for x in g["ret"]]})
        return {"assets": assets, "rows": len(df)}

    @app.get("/api/v1/runs/{rid}/review-bundle")
    def review_bundle(rid: str):
        """复核包（round-30，用户复核点名）：report + 哈希账目 + 出生证 + config
        + data/ + RECOMPUTE.md —— 第三方离线复算所需的一切，单 zip 交付。"""
        d = _exec_dir(rid)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name in ("report.json", "report.md", "config.json", "meta.json"):
                p = d / name
                if p.is_file():
                    zf.write(p, name)
            data_dir = d / "data"
            if data_dir.is_dir():
                for p in sorted(data_dir.rglob("*")):
                    if p.is_file():
                        zf.write(p, f"data/{p.relative_to(data_dir)}")
            recompute = (
                "# 复算指南（RECOMPUTE.md）\n\n"
                "## 第三方离线复算步骤\n\n"
                "```bash\n"
                "pip install -r REQUIREMENTS_LOCKED.txt   # 或 pip install fin-audit\n"
                "cd 本目录\n"
                "fin-audit verify --config config.json --out recomputed --strict\n"
                "```\n\n"
                "## 对拍\n\n"
                "- `recomputed/report.json` 与本包 `report.json` 的读数应**逐字节一致**\n"
                "  （同环境同输入；跨环境版本指纹不同属预期，走行为对拍）。\n"
                "- `data/fetch_provenance.json`（如存在）= 数据出生证：来源/接口/抓取时间/"
                "原始字节 SHA-256，可按 URL 独立复验。\n"
                "- 门状态为硬钉常量：F=PASS / D=BLOCKED / D1=PENDING。\n")
            zf.writestr("RECOMPUTE.md", recompute)
        return Response(
            content=buf.getvalue(), media_type="application/zip",
            headers={"Content-Disposition":
                     f'attachment; filename="review-bundle-{rid}.zip"'})

    @app.get("/api/v1/runs/{rid}/siblings")
    def siblings(rid: str):
        """同策略重跑族：同 content_run_id 前缀的所有 exec，返回关键读数对比。"""
        d = _exec_dir(rid)
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        content_id = meta.get("content_run_id", rid.split("-")[0])
        prefix = content_id + "-"
        sibs = []
        for sd in sorted(RUNS_ROOT.iterdir()):
            if not sd.name.startswith(prefix) or not (sd / "report.json").is_file():
                continue
            try:
                rep = json.loads((sd / "report.json").read_text(encoding="utf-8"))
                smeta = json.loads((sd / "meta.json").read_text(encoding="utf-8"))
                st = next((s for s in rep["stages"] if s["name"] == "statistics"), {})
                desc = (st.get("channels") or {}).get("descriptive", {})
                sibs.append({
                    "exec_id": sd.name, "rc": smeta.get("rc"),
                    "dsr_p_value": desc.get("dsr_p_value"),
                    "pbo": desc.get("pbo"),
                    "spa_consistent": desc.get("spa_consistent"),
                    "hash_ok": rep["hash_check"]["ok"],
                    "created_at": smeta.get("created_at", ""),
                })
            except Exception:
                continue
        return {"content_run_id": content_id, "siblings": sibs}

    @app.get("/api/v1/runs/{rid}/data-health")
    def data_health_ep(rid: str):
        d = _exec_dir(rid)
        from .ingest import data_health
        ret_path = d / "data" / "returns.csv"
        if not ret_path.is_file():
            raise HTTPException(404, "该 run 未存档 returns 数据")
        df = pd.read_csv(ret_path, dtype={"asset_id": str})
        out = data_health(df)
        # round-34：读时 pandera 契约校验（只报告不阻断渲染——老 run 形态差异如实呈现）
        from .contracts import validate_contract_long
        out["contract_check"] = validate_contract_long(df)
        return out

    @app.get("/api/v1/runs/{rid}/html-report")
    def html_report(rid: str):
        """单文件自包含 HTML 导出（round-33）：内联 CSS + 数据 + 哈希账目。"""
        d = _exec_dir(rid)
        rep = json.loads((d / "report.json").read_text(encoding="utf-8"))
        md = (d / "report.md").read_text(encoding="utf-8") if (d / "report.md").is_file() else ""
        ret_path = d / "data" / "returns.csv"
        series_data = []
        if ret_path.is_file():
            df = pd.read_csv(ret_path, dtype={"asset_id": str})
            for aid, g in df.groupby("asset_id", sort=True):
                g = g.sort_values("pred_time")
                eq = 1.0
                pts = []
                for _, row in g.iterrows():
                    eq *= 1 + float(row["ret"])
                    pts.append([str(row["pred_time"]), round(eq, 6)])
                series_data.append({"name": aid, "data": pts})
        gates = rep.get("gates", {})
        import html as html_mod
        body = html_mod.escape(md)
        chart_json = json.dumps(series_data, ensure_ascii=False)
        gate_str = " / ".join(f"{k}={v}" for k, v in gates.items() if k != "note")
        html = f"""<!doctype html><html><head><meta charset="utf-8">
<title>fin-audit {rid}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#e8e8e8;background:#0a0a0a}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #262626;padding:6px;text-align:left}}
pre{{background:#141414;padding:12px;border-radius:6px;overflow-x:auto}}code{{color:#d9d9d9}}
.gate{{display:inline-block;border:1px solid #d9d9d9;padding:2px 10px;margin:2px;border-radius:4px;font-family:monospace}}</style>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script></head><body>
<h1>fin-audit 审计报告</h1>
<p>run_id: <code>{rid}</code> | 门状态: <span class="gate">{gate_str}</span></p>
<div id="chart" style="width:100%;height:400px"></div>
<script>
var chart = echarts.init(document.getElementById('chart'));
var series = {chart_json};
chart.setOption({{title:{{text:'累计净值（展示口径 ∏(1+ret)）'}},tooltip:{{trigger:'axis'}},
  xAxis:{{type:'time'}},yAxis:{{type:'value'}},
  series: series.map(s=>({{name:s.name,type:'line',data:s.data,symbol:'none'}})),
  legend:{{data:series.map(s=>s.name)}}}});
</script>
<pre>{body}</pre>
<p style="color:#8c8c8c;font-size:11px">绿灯只裁内部一致性，不代表公式验真或真实金融有效性。本文件为自包含导出，可离线查看。</p>
</body></html>"""
        return Response(content=html, media_type="text/html",
                        headers={"Content-Disposition":
                                 f'attachment; filename="fin-audit-{rid}.html"'})

    @app.delete("/api/v1/runs/{rid}")
    def delete_run(rid: str, x_api_key: str | None = Header(default=None, alias="X-API-Key")):
        require_write_key(x_api_key, destructive=True)
        d = _exec_dir(rid)
        shutil.rmtree(d)
        return {"deleted": rid}

    # ---------- SPA ----------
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
    if not rid or "/" in rid or "\\" in rid:
        raise HTTPException(400, "非法 run_id")
    # round-21：必须走 RUNS_ROOT（密封根可覆写）——硬编码 REPO/web_runs 曾在
    # 密封根模式下捞到旧会话陈旧 run（CI 无法发现，本机陈旧数据才能触发）
    p = RUNS_ROOT / rid / name
    if not p.is_file():
        raise HTTPException(404, "报告文件缺失")
    return FileResponse(p, media_type=media, filename=name)   # 原字节，不重编码


app = create_app()

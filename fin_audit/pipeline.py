# -*- coding: utf-8 -*-
"""pipeline.py — S3 契约分桶 + S4 批量审计 + S5 聚合读数（round-23）。

纪律：
1. S3：池收益 → 分桶契约（每桶 ≤ bucket_size 资产），每桶走同一 ingest.build_contract
   （含 Panel.from_dir 回读校验）；池哈希/出生证随契约归档。
2. S4：批量审计 = 线程池逐桶 run_verify（与 Web Job Center 同一函数）；strict 可选；
   **任何桶失败都入账**（rc/异常全记录），不静默不中断其他桶。
3. S5：聚合读数只汇总已有 report 字段（rc/五站/门/DSR/PBO/SPA），不发明新统计；
   门状态由 report.py 硬钉，本层不可触碰。
4. 压力测试（后续轮）= 同一管线的场景变体池——架构已预留。
"""
from __future__ import annotations

import json
import shutil
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .fetch_tencent import FetchError
from .fetch_worker import fetch_pool_to_store
from .pools import load_pool
from .reconcile import replay_returns

__all__ = ["run_pipeline"]


def _build_bucket_contracts(returns, pool: dict, out_root: Path,
                            bucket_size: int, eval_lag: int) -> list[dict]:
    """S3：分桶契约（对齐执行记录形态：bucket_xx/{config.json, data/<契约四件>}）。

    data_dir 写相对 "data"（round-18 执行身份纪律：同输入同指纹、可离线复跑）。
    """
    from .ingest import build_contract
    codes = sorted(returns["asset_id"].unique())
    if bucket_size < 1:
        raise FetchError("bucket_size 必须 >= 1")
    buckets = [codes[i:i + bucket_size] for i in range(0, len(codes), bucket_size)]
    out = []
    for i, bcodes in enumerate(buckets, start=1):
        sub = returns[returns["asset_id"].isin(bcodes)]
        bdir = out_root / f"bucket_{i:02d}"
        cdir = bdir / "data"                       # 契约四件入 data/（执行记录同构）
        summary = build_contract(sub, cdir, eval_lag=eval_lag,
                                 fixture_note=f"S3 分桶契约（池 {pool.get('name')}，"
                                              f"pool_sha256={pool['_pool_sha256'][:12]}…）")
        # 池出生证随桶归档（审计可溯源到 S1 抓取）
        store = Path(pool.get("_store_root", out_root / "fetch_store"))
        prov_src = store / "fetch_provenance.json"
        if prov_src.is_file():
            shutil.copy(prov_src, cdir / "fetch_provenance.json")
        # config.json 对齐执行记录形态：读 build_contract 生成的 verify_config（单一参数来源），
        # data_dir 相对化为 "data"（round-18 纪律），加池溯源键
        vc = cdir / "verify_config.json"
        cfg = json.loads(vc.read_text(encoding="utf-8"))
        cfg["data_dir"] = "data"
        cfg["data_dir_note"] = ("相对本执行目录（round-18 纪律）；离线复跑：cd 到本目录后 "
                                "fin-audit verify --config config.json --out report")
        cfg["data_provenance"] = {"pipeline_stage": "S3", "pool_name": pool.get("name"),
                                  "pool_sha256": pool["_pool_sha256"], "bucket": f"{i:02d}",
                                  "codes": bcodes, "rules_note": pool.get("rules_note", "")}
        (bdir / "config.json").write_text(
            json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        out.append({"bucket": f"{i:02d}", "codes": bcodes, "bucket_dir": str(bdir),
                    "assets": summary["assets"], "rows": summary["rows"]})
    return out


def _batch_verify(buckets: list[dict], out_root: Path, *, strict: bool,
                  workers: int = 2) -> list[dict]:
    """S4：逐桶 run_verify（线程池；失败入账不中断）。"""
    from .cli import run_verify
    results: list[dict] = []

    def one(b: dict) -> dict:
        rec = {"bucket": b["bucket"], "codes": b["codes"]}
        try:
            rep = run_verify(Path(b["bucket_dir"]) / "config.json",
                             out_root / f"bucket_{b['bucket']}" / "report",
                             strict=strict)
            rc = 0 if rep["hash_check"]["ok"] else 3
            if strict and rc == 0 and any(s["status"] == "EXCEPTION" for s in rep["stages"]):
                rc = 4
            rec.update({"rc": rc, "exec_dir": str(out_root / f"bucket_{b['bucket']}" / "report"),
                        "gates": {g: rep["gates"][g] for g in ("F", "D", "D1")},
                        "stages": {s["name"]: s["status"] for s in rep["stages"]},
                        "hash_ok": rep["hash_check"]["ok"]})
            stats = next((s for s in rep["stages"] if s["name"] == "statistics"), {})
            desc = (stats.get("channels") or {}).get("descriptive", {}) if isinstance(stats, dict) else {}
            rec["descriptive"] = {k: desc.get(k) for k in ("dsr_p_value", "pbo", "spa_consistent")
                                  if k in desc}
        except Exception as ex:                          # noqa: BLE001 - 桶失败入账
            rec.update({"rc": "EXC", "error": f"{type(ex).__name__}: {ex}",
                        "trace": traceback.format_exc(limit=3)})
        return rec

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(one, b): b for b in buckets}
        for f in as_completed(futures):
            results.append(f.result())
    return sorted(results, key=lambda r: r["bucket"])


def run_pipeline(pool_path: str | Path, out_dir: str | Path, *,
                 source: str = "auto", qps: float = 2.0, workers_fetch: int = 3,
                 bucket_size: int = 8, eval_lag: int = 1, strict: bool = False,
                 verify_workers: int = 2) -> dict:
    """S1→S5 全管线。返回 pipeline_report（写 out_dir/pipeline_report.json）。"""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    pool = load_pool(pool_path)

    # S1 批量抓取（原始字节落盘 + 出生证 + 清单）
    store = out_root / "fetch_store"
    manifest = fetch_pool_to_store(pool_path, store, source=source, qps=qps,
                                   workers=workers_fetch)
    pool["_store_root"] = str(store)

    # S2 确定性回放 + 清洗报告
    returns, clean = replay_returns(store, manifest)
    (store / "clean_report.json").write_text(
        json.dumps(clean, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # S3 分桶契约
    buckets = _build_bucket_contracts(returns, pool, out_root, bucket_size, eval_lag)

    # S4 批量审计
    results = _batch_verify(buckets, out_root, strict=strict, workers=verify_workers)

    # S5 聚合读数
    ok = [r for r in results if r.get("rc") == 0]
    failed = [r for r in results if r.get("rc") != 0]
    report = {
        "schema": "fin_audit_pipeline/1",
        "pool_name": pool.get("name"), "pool_sha256": pool["_pool_sha256"],
        "rules_note": pool.get("rules_note", ""),
        "source_id": manifest["source_id"], "adjust_method": manifest["adjust_method"],
        "window": manifest["window"], "qps": manifest["qps"],
        "clean": clean, "buckets": buckets,
        "results": results,
        "aggregate": {"buckets_total": len(results), "buckets_ok": len(ok),
                      "buckets_failed": len(failed),
                      "all_gates": sorted({g for r in ok for g in r.get("gates", {})}),
                      "gates_pinned": {g: r.get("gates", {}).get(g) for r in ok[:1]
                                       for g in ("F", "D", "D1")}},
        "disclaimer": "聚合读数只汇总各桶 report 已出字段；门状态硬钉，管线层不可改写",
    }
    (out_root / "pipeline_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return report

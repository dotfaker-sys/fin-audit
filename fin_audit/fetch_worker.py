# -*- coding: utf-8 -*-
"""fetch_worker.py — S1 批量抓取（round-23）：限速 + 重试退避 + 出生证 + 抓取清单。

纪律：
1. **池级单源**：一份契约只能一个来源（round-11 口径纪律）。worker 按 auto 顺序
   找到**能覆盖整池**的第一个源；覆盖不了就如实报错并给出每源失败清单——
   不做"部分代码换源"的混池。
2. **礼貌抓取**：每源 QPS 限速（默认 2 req/s）+ 指数退避重试（1s/3s/9s）。
3. **原始字节不可变落盘**：``store/<source>/<sym>_<adj>.json``；出生证（来源/URL/
   时间/字节哈希）同步写 ``fetch_provenance.json``。
4. **失败是账目**：``FETCH_MANIFEST.json`` 记录每个代码的结果（成功/失败+原因），
   失败不清场、不静默。
5. 数据层零统计。
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from . import sources as src_mod
from .fetch_tencent import FetchError
from .pools import load_pool

__all__ = ["MANIFEST_SCHEMA", "fetch_pool_to_store"]

MANIFEST_SCHEMA = "fa.fetch-manifest/2.0"
RETRY_BACKOFF = (1.0, 3.0, 9.0)


class _SourceLimiter:
    """每源最小间隔限速器（线程安全）。"""

    def __init__(self, qps: float):
        self._min_interval = 1.0 / max(0.1, qps)
        self._lock = threading.Lock()
        self._last = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delta = self._last + self._min_interval - now
            if delta > 0:
                time.sleep(delta)
                now = time.monotonic()
            self._last = now


def _fetch_code_with_retry(mod, code6: str, beg: str, end: str, adj: str,
                           limiter: _SourceLimiter) -> dict:
    last: Exception | None = None
    for i, wait_s in enumerate((0.0, *RETRY_BACKOFF)):
        if wait_s:
            time.sleep(wait_s)
        try:
            limiter.wait()
            got = mod.fetch_daily(code6, beg, end, adj)
            return got
        except FetchError as ex:
            last = ex
            # 口径/参数类错误重试无意义——fail-fast
            if "只支持" in str(ex) or "不合法" in str(ex) or "复权口径" in str(ex):
                raise
    raise FetchError(f"{code6} 重试 {len(RETRY_BACKOFF)} 次后仍失败: {last}")


def _pool_coverable(candidates: list[str], adj: str, codes: list[str],
                    beg: str, end: str, qps: float) -> str | None:
    """找到能覆盖整池的第一个源（逐源小规模试抓第一个代码，快速排除）。

    捕获**一切**异常——第三方源（如 akshare）可能抛任意类型错误，轮换必须健壮。
    """
    for sid in candidates:
        mod = src_mod.SOURCES[sid]["module"]
        limiter = _SourceLimiter(qps)
        try:
            _fetch_code_with_retry(mod, codes[0], beg, end, adj, limiter)
            return sid
        except Exception:                                # noqa: BLE001 - 轮换需要捕获一切
            continue
    return None


def fetch_pool_to_store(pool_path: str | Path, store_root: str | Path, *,
                        source: str = "auto", qps: float = 2.0,
                        workers: int = 3) -> dict:
    """S1：整池抓取 → 原始字节落盘 + 出生证 + 抓取清单。返回 manifest dict。"""
    pool = load_pool(pool_path)
    codes: list[str] = pool["codes"]
    beg, end = pool["window"]["beg"], pool["window"]["end"]
    adj = pool["adjust"]
    store = Path(store_root)
    store.mkdir(parents=True, exist_ok=True)

    candidates = src_mod.source_candidates(source, adj)
    chosen = _pool_coverable(candidates, adj, codes, beg, end, qps)
    if chosen is None:
        raise FetchError(
            f"没有任何候选源能覆盖整池（试抓 {codes[0]} 失败）——"
            f"候选={candidates}，窗口=[{beg},{end}]，口径={adj}。"
            "失败清单在上方各源异常中；不混池（round-11 口径纪律）")
    mod = src_mod.SOURCES[chosen]["module"]
    limiter = _SourceLimiter(qps)
    t0 = time.time()

    results: dict[str, dict] = {}
    failures: dict[str, str] = {}
    lock = threading.Lock()

    def one(code6: str) -> None:
        try:
            got = _fetch_code_with_retry(mod, code6, beg, end, adj, limiter)
            fname = f"{got['sym']}_{adj}.json"
            (store / fname).write_bytes(got["raw"])
            with lock:
                results[code6] = {"sym": got["sym"], "file": fname,
                                  "url": got["url"],
                                  "bytes": len(got["raw"]),
                                  "sha256": hashlib.sha256(got["raw"]).hexdigest(),
                                  "rows": len(got["rows"]),
                                  "date_range": [got["rows"][0]["date"], got["rows"][-1]["date"]]}
        except Exception as ex:                              # noqa: BLE001 - 失败入账不静默
            with lock:
                failures[code6] = f"{type(ex).__name__}: {ex}"

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex_pool:
        futures = [ex_pool.submit(one, c) for c in codes]
        for f in as_completed(futures):
            f.result()

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "source_id": chosen, "source": mod.SOURCE,
        "adjust_method": adj, "window": {"beg": beg, "end": end},
        "pool_sha256": pool["_pool_sha256"], "pool_name": pool.get("name"),
        "rules_note": pool.get("rules_note", ""),
        "qps": qps, "workers": workers,
        "duration_sec": round(time.time() - t0, 2),
        "fetch_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ok": {c: results[c] for c in sorted(results)},
        "failures": failures,
        "store_root": str(store),
        "batch_id": uuid.uuid4().hex[:12],
    }
    (store / "FETCH_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # 出生证（与单源 build_fetch_contract 同构；池级一份）
    fetch_date = manifest["fetch_at_utc"]
    assets = []
    for code6, m in sorted(results.items()):
        assets.append({
            "symbol": code6, "market": "SSE" if m["sym"].startswith("sh") else "SZSE",
            "source": mod.SOURCE, "source_verifiable": True,
            "interface_name": mod.INTERFACE,
            "fetch_at_utc": fetch_date, "request_url": m["url"],
            "response_bytes_sha256": m["sha256"], "response_bytes": m["bytes"],
            "file": m["file"],
            "rows": m["rows"], "date_range": m["date_range"],
            "lifecycle_ref": "generated_no_lifecycle",
            "notes": f"批量抓取（S1 worker 池级单源={chosen}，QPS={qps}）出生证。",
        })
    prov = {
        "schema": "fin_audit_data_provenance/v2",
        "created_at": fetch_date,
        "origin": f"S1 批量抓取（round-23，pool_sha256={pool['_pool_sha256'][:12]}…）",
        "dataset": {"window": {"beg": beg, "end": end}, "adjust_method": adj,
                    "source": mod.SOURCE, "source_verifiable": True,
                    "interface_name": mod.INTERFACE,
                    "transform_steps": [{"step": "S1 批量抓取原始字节落盘", "deterministic": False,
                                          "note": "抓取层含 wall-clock；确定性由 S2 回放承担"}]},
        "assets": assets,
        "statement": ("幸存者偏差：池选取规则=" + pool.get("rules_note", "") +
                      "；声明资格据规则性质如实标注。本文件所有条目接口级可复验。"),
    }
    (store / "fetch_provenance.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    return manifest

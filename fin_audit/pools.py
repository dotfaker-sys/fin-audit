# -*- coding: utf-8 -*-
"""pools.py — S0 股票池定义（预注册级，round-23）。

纪律：
1. 池文件即预注册对象：**加载时计算 SHA-256 并随全管线产物钉住**——改池 = 新池版本，
   旧数据/旧报告不回改（与预注册规则同一纪律）。
2. 池文件必须写明选取规则（``rules_note``）——没有规则的池 = HAND_PICKED_POOL_ONLY，
   幸存者偏差声明资格照实降级，不许伪装。
3. 校验 fail-closed：代码格式/窗口/规模在加载时验，坏了响亮拒绝。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .fetch_tencent import FetchError, _norm_code, _validate_window

__all__ = ["POOL_SCHEMA", "load_pool", "pool_sha256"]

POOL_SCHEMA = "fin_audit_pool/1"
MAX_POOL = 64                      # 单池上限（S1 礼貌抓取：全 A 全池属后续专项，需算力预算表）
MIN_POOL = 1
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def pool_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_pool(path: str | Path) -> dict:
    """加载并校验池文件；返回 dict（附 ``_pool_sha256`` 与 ``_path``）。"""
    p = Path(path)
    if not p.is_file():
        raise FetchError(f"池文件不存在: {p}")
    raw = p.read_bytes()
    try:
        pool = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as ex:
        raise FetchError(f"池文件不是合法 JSON: {ex}") from ex
    if pool.get("schema") != POOL_SCHEMA:
        raise FetchError(f"池 schema 必须是 {POOL_SCHEMA}，收到 {pool.get('schema')!r}")
    codes_raw = pool.get("codes")
    if not isinstance(codes_raw, list) or not MIN_POOL <= len(codes_raw) <= MAX_POOL:
        raise FetchError(f"池规模必须 {MIN_POOL}..{MAX_POOL} 只，收到 {len(codes_raw) if isinstance(codes_raw, list) else type(codes_raw).__name__}")
    codes = sorted({_norm_code(c) for c in codes_raw})
    if len(codes) != len(codes_raw):
        raise FetchError("池内存在重复代码")
    win = pool.get("window") or {}
    beg, end = str(win.get("beg", "")), str(win.get("end", ""))
    beg, end = _validate_window(beg, end)
    adj = str(pool.get("adjust", "qfq")).lower()
    if adj not in ("qfq", "hfq", "raw"):
        raise FetchError(f"池口径必须是 qfq/hfq/raw，收到 {adj!r}")
    rules_note = str(pool.get("rules_note", "")).strip()
    if not rules_note:
        raise FetchError("池文件缺少 rules_note（选取规则说明）——没有规则的池不可入管线"
                         "（幸存者偏差纪律）")
    out = dict(pool)
    out["codes"] = codes
    out["window"] = {"beg": beg, "end": end}
    out["adjust"] = adj
    out["_pool_sha256"] = hashlib.sha256(raw).hexdigest()
    out["_path"] = str(p)
    return out


def write_pool(path: str | Path, *, name: str, codes: list[str], beg: str, end: str,
               adjust: str = "qfq", rules_note: str = "") -> dict:
    """写一个池文件（规则说明必填）。返回加载校验后的 dict。"""
    if not rules_note.strip():
        raise FetchError("rules_note 必填——没有选取规则的池不可入管线")
    doc = {"schema": POOL_SCHEMA, "name": name, "codes": sorted(codes),
           "window": {"beg": beg, "end": end}, "adjust": adjust,
           "rules_note": rules_note,
           "created_at_utc": datetime_now_iso()}
    p = Path(path)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p                                   # 返回路径（调用方再 load_pool 得到校验后的 dict）


def datetime_now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

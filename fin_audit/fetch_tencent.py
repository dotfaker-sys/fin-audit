# -*- coding: utf-8 -*-
"""fetch_tencent.py — Web 在线抓取层（round-19）：腾讯 ifzq fqkline 直连 + 出生证。

纪律（承 round-11 ``fetch_realdata_sources.py``，同一 fail-closed 血统）：
1. **零新增依赖**：stdlib urllib；审计核心 REQUIREMENTS_LOCKED.txt 不动。
2. **出生证（provenance-at-birth）**：抓取即记录 来源 / 接口 URL / 抓取时间(UTC) /
   原始字节 SHA-256 → 随契约目录归档，进 report 的 SHA-256 账目（可被第三方复算核对）。
3. **口径红线**：round-11 实证「前复权」是数据商绑定的（腾讯 qfq ≠ 新浪 qfq，
   发散 13% 量级）——provenance 必须钉 ``source=tencent.ifzq.fqkline`` +
   ``adjust_method``；换源/换口径属预注册级变更，本层不得静默发生。
4. **本模块是数据层**：只做 抓取 + 解析 + close-to-close 收益转换；零统计代码，
   不触碰门状态；统计仍由 run_verify 五站完成。
5. 端点行为记档（2026-12-06 本环境实测，不猜测）：
   - ``web.ifzq.gtimg.cn/appstock/app/fqkline/get`` qfq/hfq/不复权三口径可用；
   - **不复权 adj 参数必须尾随逗号**（``param=...,count,``，无逗号返回 0 行）；
   - 响应行字段序 ``[date, open, close, high, low, volume]``（可能附带额外元素，
     解析只取前 6 个字段）。
6. **非确定性说明**：本模块含 wall-clock（fetch_date）与网络字节（哈希随行），
   同参数两次抓取的字节哈希可能不同——这与审计核心的确定性纪律不冲突：
   抓取层职责是"如实记录抓到的字节"，确定性由下游复算管线（哈希锚定）承担。
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .ingest import build_contract

__all__ = ["FetchError", "build_fetch_contract", "daily_to_returns",
           "fetch_daily", "parse_fqkline"]

SOURCE = "tencent.ifzq.fqkline"
INTERFACE = "web.ifzq.gtimg.cn/appstock/app/fqkline/get"
URL_TPL = ("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
           "?param={sym},day,{beg},{end},{count},{adj}")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) fin-audit-fetch/1.6"}
CALIBERS = {"qfq": "qfq", "hfq": "hfq", "raw": ""}          # raw=不复权（尾随逗号）
RESP_KEY = {"qfq": "qfqday", "hfq": "hfqday", "raw": "day"}
CODE_RE = re.compile(r"^(?:(?:sh|sz))?(\d{6})$")
MAX_CODES = 8
MAX_SPAN_DAYS = 3 * 365 + 1                                  # 约 3 年（count 上限内）
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class FetchError(ValueError):
    """抓取/解析/参数错误（Web 层映射 400/502）。"""


def _norm_code(code: str) -> str:
    m = CODE_RE.match(code.strip().lower())
    if not m:
        raise FetchError(f"股票代码不合法: {code!r}（需要 6 位数字，可带 sh/sz 前缀，如 600519 / sz000002）")
    return m.group(1)


def pfx(code6: str) -> str:
    return "sh" if code6.startswith("6") else "sz"


def _validate_window(beg: str, end: str) -> tuple[str, str]:
    if not DATE_RE.match(beg) or not DATE_RE.match(end):
        raise FetchError("日期格式必须是 YYYY-MM-DD")
    if beg >= end:
        raise FetchError(f"起始日 {beg} 必须 早于 结束日 {end}")
    d0 = datetime.strptime(beg, "%Y-%m-%d")
    d1 = datetime.strptime(end, "%Y-%m-%d")
    if d1 > datetime.now():
        raise FetchError(f"结束日 {end} 在未来")
    if (d1 - d0).days > MAX_SPAN_DAYS:
        raise FetchError(f"窗口跨度过大（>{MAX_SPAN_DAYS} 天，上限约 3 年）——请分段抓取")
    return beg, end


def fetch_daily(code6: str, beg: str, end: str, adj: str = "qfq") -> dict:
    """抓取单只股票日线（网络调用）。返回 {raw, url, sym, response_key, rows}。"""
    if adj not in CALIBERS:
        raise FetchError(f"复权口径必须是 {sorted(CALIBERS)} 之一，收到 {adj!r}")
    sym = pfx(code6) + code6
    span_days = (datetime.strptime(end, "%Y-%m-%d")
                 - datetime.strptime(beg, "%Y-%m-%d")).days
    count = span_days + 100                                 # 交易日 ≤ 日历日；留余量
    # 端点行为（round-11 记档）：不复权 adj 位是空串 → URL 末尾自然形成尾随逗号
    url = URL_TPL.format(sym=sym, beg=beg, end=end, count=count, adj=CALIBERS[adj])
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
    except Exception as ex:
        raise FetchError(f"{sym} 抓取失败: {type(ex).__name__}: {ex}") from ex
    parsed = parse_fqkline(raw, sym, adj)
    return {"sym": sym, "raw": raw, "url": url, "rows": parsed,
            "response_key": parsed[0].get("_key") if parsed else RESP_KEY[adj]}


def parse_fqkline(raw: bytes, sym: str, adj: str = "qfq") -> list[dict]:
    """解析 fqkline 响应字节 → [{date, open, close, high, low, volume}]。

    只取每行前 6 个字段（响应可能附带额外元素）；空响应/缺 key 响亮报错（不静默）。
    """
    if adj not in RESP_KEY:
        raise FetchError(f"复权口径必须是 {sorted(RESP_KEY)} 之一")
    try:
        j = json.loads(raw)
    except json.JSONDecodeError as ex:
        raise FetchError(f"{sym} 响应不是合法 JSON: {ex}") from ex
    data = (j.get("data") or {}).get(sym) or {}
    rows_raw = data.get(RESP_KEY[adj]) or []
    if not rows_raw:
        raise FetchError(f"{sym} 响应 0 行（key={RESP_KEY[adj]}）——"
                         "核对代码/窗口/口径（不复权口径要求端点尾随逗号，已由 URL 组装保证）")
    out: list[dict] = []
    seen: set[str] = set()
    for row in rows_raw:
        if not isinstance(row, (list, tuple)) or len(row) < 6:
            raise FetchError(f"{sym} 响应行字段不足 6 个: {row!r}")
        d = str(row[0])
        if d in seen:
            raise FetchError(f"{sym} 存在重复日期 {d}——同一交易日只允许一条日线")
        seen.add(d)
        try:
            o, c, h, l, v = (float(row[1]), float(row[2]),
                             float(row[3]), float(row[4]), float(row[5]))
        except (TypeError, ValueError) as ex:
            raise FetchError(f"{sym} {d} 数值字段无法解析: {ex}") from ex
        if c <= 0:
            raise FetchError(f"{sym} {d} 收盘价非正数（{c}）——拒绝进入收益转换")
        out.append({"date": d, "open": o, "close": c, "high": h, "low": l, "volume": v})
    out.sort(key=lambda r: r["date"])
    return out


def daily_to_returns(rows: list[dict]) -> list[tuple[str, float]]:
    """close-to-close 日收益（首日无前收盘 → 跳过，不猜）。"""
    rets: list[tuple[str, float]] = []
    for prev, cur in zip(rows, rows[1:]):
        ret = cur["close"] / prev["close"] - 1.0
        rets.append((cur["date"], ret))
    return rets


def build_fetch_contract(codes: list[str], beg: str, end: str, adj: str,
                         out_dir: str | Path, *, eval_lag: int = 1,
                         fixture_note: str = "fetch 生成：生命周期信息未提供") -> dict:
    """抓取 → 收益长表 → 契约四件套 + verify_config + fetch 出生证；返回摘要。

    fail-closed：任一代码抓取/解析失败 → 整体报错，不落半份契约。
    出生证写入 <out_dir>/fetch_provenance.json（进契约 → 进 report 哈希账目）。
    """
    if not 1 <= len(codes) <= MAX_CODES:
        raise FetchError(f"代码数量必须在 1..{MAX_CODES}（在线抓取面向小组合演示与复核）")
    code6s = [_norm_code(c) for c in codes]
    if len(set(code6s)) != len(code6s):
        raise FetchError("存在重复代码")
    beg, end = _validate_window(beg, end)
    adj = adj.strip().lower()
    if adj not in CALIBERS:
        raise FetchError(f"复权口径必须是 {sorted(CALIBERS)} 之一，收到 {adj!r}")

    now = datetime.now(timezone.utc)
    fetch_date = now.date().isoformat()
    entries: list[dict] = []
    long_rows: list[tuple[str, str, float]] = []
    for code6 in code6s:
        got = fetch_daily(code6, beg, end, adj)
        rows = got["rows"]
        first, last = rows[0]["date"], rows[-1]["date"]
        entries.append({
            "symbol": code6, "market": "SSE" if got["sym"].startswith("sh") else "SZSE",
            "source": SOURCE, "source_verifiable": True,
            "interface_name": INTERFACE,
            "interface_version": "HTTP API（2026-12-06 实测）",
            "fetch_at_utc": now.isoformat(timespec="seconds"),
            "request_url": got["url"],
            "response_bytes_sha256": hashlib.sha256(got["raw"]).hexdigest(),
            "response_bytes": len(got["raw"]),
            "rows": len(rows), "date_range": [first, last],
            "fields_mapping": {"[0]": "date", "[1]": "open", "[2]": "close",
                               "[3]": "high", "[4]": "low", "[5]": "volume"},
            "lifecycle_ref": "generated_no_lifecycle",
            "notes": ("出生证：抓取时即记录来源/接口/原始字节哈希。"
                      f"adj={adj} 锚定于 {SOURCE}（前/后复权是数据商绑定的——round-11 实证，"
                      "换源/换口径属预注册级变更）。收益=close_to_close（复权价），"
                      "公司行为已隐含在复权价中。"),
        })
        for d, r in daily_to_returns(rows):
            long_rows.append((code6, d, r))

    if not long_rows:
        raise FetchError("窗口内没有可用的收益观测（数据行不足以构成 close-to-close 序列）")
    returns = pd.DataFrame(long_rows, columns=["asset_id", "date", "ret"])
    summary = build_contract(returns, out_dir, eval_lag=eval_lag,
                             fixture_note=fixture_note)

    prov = {
        "schema": "fin_audit_data_provenance/v2",
        "created_at": fetch_date,
        "origin": "web 在线抓取（round-19）——出生证随契约归档，进 report 哈希账目",
        "dataset": {
            "window": [beg, end], "adjust_method": adj, "price_unit": "CNY",
            "return_calc": "close_to_close",
            "corporate_actions": "implicit_in_adjusted_prices",
            "source": SOURCE, "source_verifiable": True,
            "interface_name": INTERFACE,
            "caliber_binding_note": ("前/后复权是数据商绑定的（round-11：腾讯 qfq ≠ 新浪 qfq，"
                                     "发散 13% 量级）；本数据集读数只对该 source+口径负责。"),
            "transform_steps": [
                {"step": "fqkline HTTP JSON → 日线行 [date,open,close,high,low,volume]",
                 "deterministic": True},
                {"step": "close_to_close 日收益（首日无前收盘跳过）", "deterministic": True},
            ],
        },
        "assets": entries,
        "statement": ("UNKNOWN 表示来源无法核实，不得事后补全。本文件所有条目"
                      " source_verifiable=true（接口级：URL+原始字节哈希可复验）。"
                      "幸存者偏差：代码由用户手工挑选且无生命周期元数据——"
                      "声明资格=HAND_PICKED_POOL_ONLY。"),
    }
    (Path(out_dir) / "fetch_provenance.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # 出生证摘要钉进 verify_config.json：config 本就进 report 哈希账目（inputs/verify_config.json）
    # 且随执行记录归档、随离线复跑同源——round-18 data_dir_note 已有先例（配置可携带说明键）。
    # round-30（用户复核）：出生证必须落进报告——env_manifest 钉 data_kind=
    # vendor_snapshot 与 provenance_ref=fetch_provenance.json；report.input_hashes
    # 会把 fetch_provenance.json 计入哈希账目（"随契约归档并进账目"兑现）。
    _mf = Path(out_dir) / "env_manifest.json"
    if _mf.is_file():
        _man = json.loads(_mf.read_text(encoding="utf-8"))
        _man["data_kind"] = "vendor_snapshot"
        _man["provenance_ref"] = "fetch_provenance.json"
        _mf.write_text(json.dumps(_man, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")

    cfg_path = Path(out_dir) / "verify_config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["data_provenance"] = {
        "source": SOURCE, "source_verifiable": True, "interface_name": INTERFACE,
        "adjust_method": adj, "window": [beg, end], "return_calc": "close_to_close",
        "fetch_at_utc": now.isoformat(timespec="seconds"),
        "birth_certificate_file": "fetch_provenance.json",
        "per_code": [{"symbol": e["symbol"], "rows": e["rows"],
                      "date_range": e["date_range"],
                      "response_bytes_sha256": e["response_bytes_sha256"]}
                     for e in entries],
    }
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")

    return dict(
        staging_summary=summary, source=SOURCE, adjust_method=adj,
        window=[beg, end], codes=code6s, fetch_at_utc=now.isoformat(timespec="seconds"),
        per_code=[{k: e[k] for k in ("symbol", "rows", "date_range",
                                     "response_bytes_sha256")} for e in entries],
        returns=returns)

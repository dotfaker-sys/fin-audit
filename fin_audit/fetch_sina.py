# -*- coding: utf-8 -*-
"""fetch_sina.py — 第二数据源（round-22）：新浪 getKLineData 日线（raw 口径）。

纪律（承 fetch_tencent.py 同一血统）：
1. 零新增依赖（stdlib urllib）；出生证同构（来源/URL/时间/字节哈希）。
2. **口径边界（round-11 实证）**：本端点只提供**未复权**日线——qfq/hfq 是数据商
   绑定的，本源不支持；跨源混用同口径属预注册级变更，本层不做资产级混源。
3. **端点行为（2026-12-07 本环境实测，记档不猜测）**：
   - ``quotes.sina.cn/cn/api/jsonp_v2.php/var%20_<name>=/CN_MarketDataService.getKLineData``
     ``scale=240``（日线），返回 JSONP ``var _<name>=([{day,open,high,low,close,volume},...]);``
   - **datalen 上限在 1900–1999 行之间**（实测 1900 → 2019-02-01 起可得；2000 → null）
     ——窗口早于可得范围时 fail-closed 报错并提示改用腾讯源；
   - 价格为**未复权**（实测 600519 现价 1465→1518 元，与不复权一致）。
4. 数据层零统计；门状态不可触及。
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .fetch_tencent import FetchError, _norm_code, _validate_window, daily_to_returns
from .ingest import build_contract

__all__ = ["SOURCE", "build_fetch_contract", "daily_to_returns", "fetch_daily", "parse_klinedata"]

SOURCE = "sina.cnmktdatasvc.klinedata"
INTERFACE = "quotes.sina.cn/cn/api/jsonp_v2.php/CN_MarketDataService.getKLineData"
URL_TPL = ("https://quotes.sina.cn/cn/api/jsonp_v2.php/var%20_{name}=/"
           "CN_MarketDataService.getKLineData?symbol={sym}&scale=240&ma=no&datalen={datalen}")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) fin-audit-fetch/1.9"}
DATALen_SAFE = 1900                      # 实测上限区间 1900–1999；取 1900（约 7.7 年日线）
_CALIBERS = ("raw",)
_NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,32}$")


def fetch_daily(code6: str, beg: str, end: str, adj: str = "raw") -> dict:
    """抓取单只股票日线（raw 口径；网络调用）。返回结构与 fetch_tencent 一致。"""
    if adj not in _CALIBERS:
        raise FetchError(
            f"新浪源只支持未复权(raw)——qfq/hfq 是数据商绑定的（round-11 实证），"
            f"跨源同口径不可互换；收到 adj={adj!r}")
    sym = ("sh" if code6.startswith("6") else "sz") + code6
    name = f"_{sym}daily"
    if not _NAME_RE.match(name):
        raise FetchError("内部错误：jsonp 变量名不合法")
    url = URL_TPL.format(name=name, sym=sym, datalen=DATALen_SAFE)
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
    except Exception as ex:
        raise FetchError(f"{sym} 抓取失败: {type(ex).__name__}: {ex}") from ex
    rows = parse_klinedata(raw, sym)
    rows = [r_ for r_ in rows if beg <= r_["date"] <= end]
    if not rows:
        raise FetchError(
            f"{sym} 窗口 [{beg},{end}] 在新浪源可得范围内无数据（该端点仅提供最近约 "
            f"{DATALen_SAFE} 根日线，实测约 7.7 年）——更早窗口请用腾讯源")
    return {"sym": sym, "raw": raw, "url": url, "rows": rows, "response_key": "day"}


def parse_klinedata(raw: bytes, sym: str) -> list[dict]:
    """解析 JSONP 字节 → [{date, open, close, high, low, volume}]（fail-closed）。"""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as ex:
        raise FetchError(f"{sym} 响应不是 UTF-8: {ex}") from ex
    if "(" not in text or ")" not in text:
        raise FetchError(f"{sym} 响应不是合法 JSONP")
    payload = text[text.index("(") + 1:text.rindex(")")]
    try:
        rows_raw = json.loads(payload)
    except json.JSONDecodeError as ex:
        raise FetchError(f"{sym} JSONP 载荷解析失败: {ex}") from ex
    if rows_raw is None:                                    # 实测：datalen 超上限返回 (null)
        raise FetchError(f"{sym} 端点返回 null（datalen 超上限，实测 ≥2000 返回 null）")
    if not isinstance(rows_raw, list) or not rows_raw:
        raise FetchError(f"{sym} 响应 0 行")
    out: list[dict] = []
    seen: set[str] = set()
    for row in rows_raw:
        d = str(row.get("day", ""))[:10]
        if not d:
            raise FetchError(f"{sym} 行缺 day 字段: {row!r}")
        if d in seen:
            raise FetchError(f"{sym} 存在重复日期 {d}——同一交易日只允许一条日线")
        seen.add(d)
        try:
            o, c, h, l, v = (float(row["open"]), float(row["close"]),
                             float(row["high"]), float(row["low"]), float(row["volume"]))
        except (KeyError, TypeError, ValueError) as ex:
            raise FetchError(f"{sym} {d} 数值字段无法解析: {ex}") from ex
        if c <= 0:
            raise FetchError(f"{sym} {d} 收盘价非正数（{c}）——拒绝进入收益转换")
        out.append({"date": d, "open": o, "close": c, "high": h, "low": l, "volume": v})
    out.sort(key=lambda r_: r_["date"])
    return out


def build_fetch_contract(codes: list[str], beg: str, end: str, adj: str,
                         out_dir: str | Path, *, eval_lag: int = 1,
                         fixture_note: str = "fetch(sina) 生成：生命周期信息未提供") -> dict:
    """新浪源契约构建（与 fetch_tencent.build_fetch_contract 同构；raw-only）。"""
    code6s = [_norm_code(c) for c in codes]
    if len(set(code6s)) != len(code6s):
        raise FetchError("存在重复代码")
    beg, end = _validate_window(beg, end)
    adj = adj.strip().lower()

    now = datetime.now(timezone.utc)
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
            "interface_version": "HTTP JSONP（2026-12-07 本环境实测：raw 口径，datalen≤1900 行）",
            "fetch_at_utc": now.isoformat(timespec="seconds"),
            "request_url": got["url"],
            "response_bytes_sha256": hashlib.sha256(got["raw"]).hexdigest(),
            "response_bytes": len(got["raw"]),
            "rows": len(rows), "date_range": [first, last],
            "fields_mapping": {"day[:10]": "date", "open": "open", "close": "close",
                               "high": "high", "low": "low", "volume": "volume"},
            "lifecycle_ref": "generated_no_lifecycle",
            "notes": ("出生证：抓取时即记录来源/接口/原始字节哈希。本源只提供未复权"
                      "(raw)——收益=close_to_close（未复权价），**分红/拆分日存在人为跳变，"
                      "读数必须随 provenance 口径声明解读**；幸存者偏差声明资格=HAND_PICKED_POOL_ONLY。"),
        })
        for d, r_ in daily_to_returns(rows):
            long_rows.append((code6, d, r_))

    if not long_rows:
        raise FetchError("窗口内没有可用的收益观测")
    import pandas as pd
    returns = pd.DataFrame(long_rows, columns=["asset_id", "date", "ret"])
    summary = build_contract(returns, out_dir, eval_lag=eval_lag, fixture_note=fixture_note)

    prov = {
        "schema": "fin_audit_data_provenance/v2",
        "created_at": now.date().isoformat(),
        "origin": "web 在线抓取（round-22 第二源；fail-over 整单切换，不做资产级混源）",
        "dataset": {
            "window": [beg, end], "adjust_method": adj, "price_unit": "CNY",
            "return_calc": "close_to_close",
            "corporate_actions": ("NOT_ADJUSTED_RAW——未复权：分红/拆分日存在人为价格跳变，"
                                  "读数解读必须携带本声明"),
            "source": SOURCE, "source_verifiable": True,
            "interface_name": INTERFACE,
            "transform_steps": [
                {"step": "JSONP → 日线行 [day,open,close,high,low,volume] → 窗口过滤",
                 "deterministic": True},
                {"step": "close_to_close 日收益（首日无前收盘跳过）", "deterministic": True},
            ],
        },
        "assets": entries,
        "statement": ("本文件所有条目 source_verifiable=true（接口级：URL+原始字节哈希可复验）。"
                      "幸存者偏差：代码由用户手工挑选且无生命周期元数据——"
                      "声明资格=HAND_PICKED_POOL_ONLY。"),
    }
    (Path(out_dir) / "fetch_provenance.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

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
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    return dict(
        staging_summary=summary, source=SOURCE, adjust_method=adj,
        window=[beg, end], codes=code6s, fetch_at_utc=now.isoformat(timespec="seconds"),
        per_code=[{k: e[k] for k in ("symbol", "rows", "date_range",
                                     "response_bytes_sha256")} for e in entries],
        returns=returns)

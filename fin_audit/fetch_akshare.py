# -*- coding: utf-8 -*-
"""fetch_akshare.py — 第三数据源（round-23，可选依赖）：akshare 东财日线。

纪律：
1. **可选依赖**：akshare 不进 REQUIREMENTS_LOCKED（它自带 pandas 版本约束，
   强装可能破坏审计核心的锁定环境）——未安装时注册表如实缺少本源，
   想用请单独安装：``pip install akshare``（版本自锁并记录于出生证）。
2. **端点行为记档不猜测**：本环境 round-11 实测东财 push2his 曾 ECONNRESET；
   本源可用性随网络/akshare 版本浮动——失败走 sources 整单 fail-over，
   失败原因入账。
3. 出生证同构（来源=akshare.emoney.hist / 接口名 / akshare 版本 / 字节哈希）。
4. 数据层零统计。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .fetch_tencent import FetchError, _norm_code, _validate_window, daily_to_returns
from .ingest import IngestError, build_contract

__all__ = ["SOURCE", "build_fetch_contract", "daily_to_returns", "fetch_daily"]

SOURCE = "akshare.emoney.hist"
INTERFACE = "akshare.stock_zh_a_hist（东财 emoney）"
_CALIBERS = ("qfq", "hfq", "raw")


def _ak():
    try:
        import akshare as ak                                  # 可选依赖，懒加载
    except ImportError as ex:
        raise FetchError(
            "akshare 未安装（本源为可选依赖，不随 [web] 安装）——"
            "如需使用请单独 `pip install akshare` 并锁定版本") from ex
    return ak


def fetch_daily(code6: str, beg: str, end: str, adj: str = "qfq") -> dict:
    """akshare 东财日线（网络调用）。返回结构与 fetch_tencent 一致。"""
    if adj not in _CALIBERS:
        raise FetchError(f"akshare 源口径必须是 {_CALIBERS}，收到 {adj!r}")
    ak = _ak()
    try:
        import akshare as _akmod
        ver = _akmod.__version__
    except Exception:                                        # noqa: BLE001 - 版本探测尽力而为
        ver = "UNKNOWN"
    # akshare 1.20.46 起 stock_zh_a_hist 更名为 stock_zh_a_hist_em（实测 AttributeError
    # 提示）；做兼容调用并记录实际使用的 API 名——端点行为随版本浮动，锁版本纪律。
    api_name = "stock_zh_a_hist"
    try:
        df = ak.stock_zh_a_hist(symbol=code6, period="daily",
                                start_date=beg.replace("-", ""),
                                end_date=end.replace("-", ""), adjust=adj)
    except AttributeError:
        api_name = "stock_zh_a_hist_em"
        df = ak.stock_zh_a_hist_em(symbol=code6, period="daily",
                                   start_date=beg.replace("-", ""),
                                   end_date=end.replace("-", ""), adjust=adj)
    if df is None or len(df) == 0:
        raise FetchError(f"{code6} akshare 返回 0 行（窗口 [{beg},{end}]，adjust={adj}）")
    need = {"日期", "开盘", "收盘", "最高", "最低", "成交量"}
    if not need <= set(df.columns):
        raise FetchError(f"{code6} akshare 列名不符（{sorted(df.columns)[:8]}…）——"
                         "akshare 版本行为浮动，请锁版本并核对列名")
    rows = []
    seen: set[str] = set()
    for _, r in df.iterrows():
        d = str(r["日期"])[:10]
        if d in seen:
            raise FetchError(f"{code6} 重复日期 {d}")
        seen.add(d)
        c = float(r["收盘"])
        if c <= 0:
            raise FetchError(f"{code6} {d} 收盘价非正数（{c}）")
        rows.append({"date": d, "open": float(r["开盘"]), "close": c,
                     "high": float(r["最高"]), "low": float(r["最低"]),
                     "volume": float(r["成交量"])})
    rows.sort(key=lambda x: x["date"])
    # 原始字节：把规范化行重序列化为稳定 JSON（akshare 不给原始 HTTP 字节，
    # 出生证以规范化字节为准并如实声明）
    raw = json.dumps(rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
    sym = ("sh" if code6.startswith("6") else "sz") + code6
    return {"sym": sym, "raw": raw,
            "url": f"akshare://{ver}/{api_name}/{sym}?adj={adj}&beg={beg}&end={end}",
            "rows": rows, "response_key": "day", "akshare_version": f"{ver}/{api_name}"}


def build_fetch_contract(codes: list[str], beg: str, end: str, adj: str,
                         out_dir: str | Path, *, eval_lag: int = 1,
                         fixture_note: str = "fetch(akshare) 生成：生命周期信息未提供") -> dict:
    code6s = [_norm_code(c) for c in codes]
    if len(set(code6s)) != len(code6s):
        raise FetchError("存在重复代码")
    beg, end = _validate_window(beg, end)
    now = datetime.now(timezone.utc)
    entries, long_rows = [], []
    for code6 in code6s:
        got = fetch_daily(code6, beg, end, adj)
        rows = got["rows"]
        entries.append({
            "symbol": code6, "market": "SSE" if got["sym"].startswith("sh") else "SZSE",
            "source": SOURCE, "source_verifiable": True,
            "interface_name": INTERFACE,
            "interface_version": f"akshare {got['akshare_version']}（端点行为随版本浮动，锁版本）",
            "fetch_at_utc": now.isoformat(timespec="seconds"),
            "request_url": got["url"],
            "response_bytes_sha256": hashlib.sha256(got["raw"]).hexdigest(),
            "response_bytes": len(got["raw"]),
            "rows": len(rows), "date_range": [rows[0]["date"], rows[-1]["date"]],
            "lifecycle_ref": "generated_no_lifecycle",
            "notes": ("出生证：规范化字节哈希（akshare 不暴露原始 HTTP 字节，如实声明）；"
                      "adjust 沿用东财口径——qfq 数据商绑定，换源属预注册级变更。"),
        })
        for d, r_ in daily_to_returns(rows):
            long_rows.append((code6, d, r_))
    if not long_rows:
        raise FetchError("窗口内没有可用的收益观测")
    import pandas as pd
    returns = pd.DataFrame(long_rows, columns=["asset_id", "date", "ret"])
    summary = build_contract(returns, out_dir, eval_lag=eval_lag, fixture_note=fixture_note)
    prov = {"schema": "fin_audit_data_provenance/v2", "created_at": now.date().isoformat(),
            "origin": "S1 可选第三源（round-23）",
            "dataset": {"window": {"beg": beg, "end": end}, "adjust_method": adj,
                        "source": SOURCE, "source_verifiable": True,
                        "interface_name": INTERFACE,
                        "transform_steps": [{"step": "akshare DataFrame → 规范化行 → close_to_close",
                                             "deterministic": True}]},
            "assets": entries,
            "statement": "幸存者偏差声明资格=HAND_PICKED_POOL_ONLY（除非池规则另有预注册）"}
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
    cfg["data_provenance"] = {"source": SOURCE, "source_verifiable": True,
                              "interface_name": INTERFACE, "adjust_method": adj,
                              "window": {"beg": beg, "end": end},
                              "fetch_at_utc": now.isoformat(timespec="seconds"),
                              "birth_certificate_file": "fetch_provenance.json",
                              "per_code": [{"symbol": e["symbol"], "rows": e["rows"],
                                            "date_range": e["date_range"],
                                            "response_bytes_sha256": e["response_bytes_sha256"]}
                                           for e in entries]}
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return dict(staging_summary=summary, source=SOURCE, adjust_method=adj,
                window={"beg": beg, "end": end}, codes=code6s,
                fetch_at_utc=now.isoformat(timespec="seconds"),
                per_code=[{k: e[k] for k in ("symbol", "rows", "date_range",
                                             "response_bytes_sha256")} for e in entries],
                returns=returns)

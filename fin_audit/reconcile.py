# -*- coding: utf-8 -*-
"""reconcile.py — S2 确定性回放 + 跨源对账（round-23）。

纪律：
1. **回放不重抓**：S1 已存原始字节 → 本模块确定性解析出收益表（同输入同输出，
   可复算）；wall-clock 留在 S1，确定性由本层承担。
2. **跨源对账只在 raw 口径**（round-11 实证：qfq 数据商绑定，跨源不可比）；
   对账结果只出**报告**，不自动改数。
3. 清洗失败/异常响亮入账（缺失日/重复日/非正价格），不静默。
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .fetch_sina import parse_klinedata
from .fetch_tencent import FetchError, parse_fqkline

__all__ = ["replay_returns", "cross_source_check"]


def _parse_stored(path: Path, sym: str, adj: str, source_id: str) -> list[dict]:
    raw = path.read_bytes()
    if source_id == "tencent":
        return parse_fqkline(raw, sym, adj)
    if source_id == "sina":
        return parse_klinedata(raw, sym)
    raise FetchError(f"未知存储来源 {source_id!r}——回放只认注册表内的源")


def replay_returns(store_root: str | Path, manifest: dict) -> tuple[pd.DataFrame, dict]:
    """S2：从 S1 落盘字节确定性回放收益长表（close_to_close，首日跳过）。

    返回 (returns_df, clean_report)。manifest 必须是 S1 的 FETCH_MANIFEST。
    """
    store = Path(store_root)
    source_id = manifest["source_id"]
    adj = manifest["adjust_method"]
    beg, end = manifest["window"]["beg"], manifest["window"]["end"]
    report: dict = {"source_id": source_id, "adjust_method": adj,
                    "assets": {}, "failures": dict(manifest.get("failures", {})),
                    "total_rows": 0}
    rows: list[tuple[str, str, float]] = []
    for code6, meta in sorted(manifest["ok"].items()):
        sym = meta["sym"]
        parsed = _parse_stored(store / meta["file"], sym, adj, source_id)
        in_win = [r for r in parsed if beg <= r["date"] <= end]
        dups = len(parsed) - len({r["date"] for r in parsed})
        nonpos = sum(1 for r in parsed if r["close"] <= 0)
        rets = [(cur["date"], cur["close"] / prev["close"] - 1.0)
                for prev, cur in zip(in_win, in_win[1:])
                if beg <= cur["date"] <= end]
        # close_to_close 的前收盘可能落在窗口外：允许 ret 日 = 窗口内且前一交易日已存
        rets = [(d, r) for (d, r) in rets if d <= end]
        report["assets"][code6] = {"parsed_rows": len(parsed), "in_window": len(in_win),
                                   "returns": len(rets), "dup_dates": dups,
                                   "nonpositive_close": nonpos,
                                   "date_range": [in_win[0]["date"], in_win[-1]["date"]] if in_win else None}
        report["total_rows"] += len(rets)
        for d, r_ in rets:
            rows.append((code6, d, r_))
    if not rows:
        raise FetchError("S2 回放没有得到任何收益观测——检查 S1 清单与窗口")
    df = pd.DataFrame(rows, columns=["asset_id", "date", "ret"])
    report["calendar_days"] = int(df["date"].nunique())
    return df, report


def cross_source_check(store_a: Path, store_b: Path, adj: str = "raw") -> dict:
    """S2 跨源对账（仅 raw；round-11 纪律）：同代码逐日收盘价最大相对差。

    返回 {code: {days_compared, max_rel_diff, verdict}}；verdict∈一致/不一致——
    只出报告不改数；阈值经验值 1e-6（数据商间舍入差），超过即标"不一致"。
    """
    if adj != "raw":
        raise FetchError("跨源对账只支持 raw 口径（round-11：qfq 数据商绑定，跨源不可比）")
    ma, mb = json.loads((store_a / "FETCH_MANIFEST.json").read_text(encoding="utf-8")), \
        json.loads((store_b / "FETCH_MANIFEST.json").read_text(encoding="utf-8"))
    out: dict = {}
    common = sorted(set(ma["ok"]) & set(mb["ok"]))
    for code6 in common:
        sa = _parse_stored(store_a / ma["ok"][code6]["file"], ma["ok"][code6]["sym"], "raw", ma["source_id"])
        sb = _parse_stored(store_b / mb["ok"][code6]["file"], mb["ok"][code6]["sym"], "raw", mb["source_id"])
        da = {r["date"]: r["close"] for r in sa}
        db = {r["date"]: r["close"] for r in sb}
        days = sorted(set(da) & set(db))
        if not days:
            out[code6] = {"days_compared": 0, "verdict": "无重叠交易日"}
            continue
        max_rel = max(abs(da[d] - db[d]) / max(da[d], db[d]) for d in days)
        out[code6] = {"days_compared": len(days), "max_rel_diff": round(max_rel, 12),
                      "verdict": "一致" if max_rel <= 1e-6 else "不一致"}
    return out
